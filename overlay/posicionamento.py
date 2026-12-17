"""Escolhe onde desenhar cada tradução sem cobrir o jogo (sem dependência de Qt).

Coordenadas em pixels da janela do jogo; retângulos são (x, y, largura, altura).
"""
from __future__ import annotations

import numpy as np
from PIL import Image

LIMITE_DETALHE = 0.06   # fração de bordas fortes a partir da qual a área tem "informação"


def mapa_detalhe(img: Image.Image) -> np.ndarray:
    """Imagem integral das bordas fortes: ícones, barras e textos não lidos."""
    a = np.asarray(img.convert("L"), dtype=np.int16)
    bordas = np.zeros(a.shape, dtype=bool)
    bordas[:, 1:] |= np.abs(np.diff(a, axis=1)) > 60
    bordas[1:, :] |= np.abs(np.diff(a, axis=0)) > 60
    return np.pad(bordas.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0)))


def detalhe(integral: np.ndarray, r: tuple) -> float:
    x, y, w, h = r
    soma = integral[y + h, x + w] - integral[y, x + w] - integral[y + h, x] + integral[y, x]
    return float(soma) / max(1, w * h)


def cruza(a: tuple, b: tuple, folga: int = 0) -> bool:
    return (a[0] < b[0] + b[2] + folga and b[0] < a[0] + a[2] + folga
            and a[1] < b[1] + b[3] + folga and b[1] < a[1] + a[3] + folga)


def distancia(a: tuple, b: tuple) -> float:
    dx = max(b[0] - (a[0] + a[2]), a[0] - (b[0] + b[2]), 0)
    dy = max(b[1] - (a[1] + a[3]), a[1] - (b[1] + b[3]), 0)
    return (dx * dx + dy * dy) ** 0.5


def candidatos(origem: tuple, w: int, h: int, alcance: int):
    """Abaixo, ao lado direito, acima e à esquerda, afastando-se aos poucos."""
    x, y, ow, oh = origem
    for d in range(3, alcance + 1, 5):
        for dx in (0, (ow - w) // 2, ow - w):          # abaixo
            yield x + dx, y + oh + d
        for dy in ((oh - h) // 2, 0, oh - h):          # direita
            yield x + ow + d + 2, y + dy
        for dx in (0, (ow - w) // 2, ow - w):          # acima
            yield x + dx, y - h - d
        for dy in ((oh - h) // 2, 0, oh - h):          # esquerda
            yield x - w - d - 2, y + dy


def posicionar(itens, medir, tamanho, ocupadas=(), integral=None, anteriores=None,
               abaixo_apenas=()):
    """itens: [(chave, caixa_do_original)]. medir(chave, escala, largura_max) -> (w, h).

    Devolve ({chave: (retangulo, escala, largura_max)}, [chaves sem espaço]).
    """
    largura, altura = tamanho
    anteriores = anteriores or {}
    colocados: dict = {}

    def livre(r):
        if r[0] < 0 or r[1] < 0 or r[0] + r[2] > largura or r[1] + r[3] > altura:
            return False
        if any(cruza(r, o, 1) for o in ocupadas):
            return False
        if any(cruza(r, c[0], 2) for c in colocados.values()):
            return False
        return integral is None or detalhe(integral, r) <= LIMITE_DETALHE

    def alcance(caixa):
        return int(min(90, max(30, 2.5 * caixa[3])))

    def confusa(r, caixa):
        """Outro texto está tão perto quanto o original? Ao lado do original só contam
        textos da mesma linha; acima ou abaixo, só os da mesma coluna."""
        def alinhado(o, eixo):
            sobra = min(r[eixo] + r[eixo + 2], o[eixo] + o[eixo + 2]) - max(r[eixo], o[eixo])
            return sobra >= 0.5 * min(r[eixo + 2], o[eixo + 2])

        eixo = 1 if alinhado(caixa, 1) else 0
        d = distancia(caixa, r) + 3
        return any(distancia(r, o) <= d and alinhado(o, eixo) for o in ocupadas if not cruza(o, caixa))

    def melhor_posicao(caixa, w, h, somente_abaixo=False):
        reserva = None
        if somente_abaixo:
            x, y, ow, oh = caixa
            # Diálogos longos precisam de espaço vertical para a tradução inteira.
            # Procura abaixo do bloco original, sem colocar a etiqueta entre linhas.
            limite = max(alcance(caixa), min(240, 5 * max(oh, 18)))
            opcoes = ((x + dx, y + oh + d)
                      for d in range(3, limite + 1, 5)
                      for dx in (0, (ow - w) // 2, ow - w))
        else:
            opcoes = candidatos(caixa, w, h, alcance(caixa))
        for px, py in opcoes:
            r = (int(px), int(py), int(w), int(h))
            if reserva and distancia(caixa, r) > distancia(caixa, reserva) + 12:
                break
            if livre(r):
                if not confusa(r, caixa):
                    return r, False
                reserva = reserva or r
        return reserva, True

    # quem continua válido fica no mesmo lugar (as etiquetas não "pulam")
    for chave, caixa in itens:
        ant = anteriores.get(chave)
        if ant and distancia(caixa, ant[0]) <= alcance(caixa) and livre(ant[0]):
            if tuple(medir(chave, ant[1], ant[2])) == tuple(ant[0][2:]):
                colocados[chave] = ant

    sobras = []
    for chave, caixa in sorted(itens, key=lambda i: (i[1][1], i[1][0])):
        if chave in colocados:
            continue
        if caixa[2] <= 0 or caixa[3] <= 0:
            sobras.append(chave)
            continue
        achou = None
        larguras = [max(caixa[2], 220), max(int(caixa[2] * 1.6), 420), max(int(caixa[2] * 0.7), 130)]
        for escala in (1.0, 0.85):          # só encolhe a fonte se não couber normal
            opcoes = []
            for lmax in larguras:
                w, h = medir(chave, escala, lmax)
                r, duvida = melhor_posicao(caixa, w, h, chave in abaixo_apenas)
                if r:
                    # sem ambiguidade primeiro; depois mais perto e com menos linhas
                    opcoes.append((duvida, distancia(caixa, r), h, len(opcoes), r, lmax))
            if opcoes:
                *_, r, lmax = min(opcoes)
                achou = (r, escala, lmax)
                break
        if achou:
            colocados[chave] = achou
        else:
            sobras.append(chave)
    return colocados, sobras
