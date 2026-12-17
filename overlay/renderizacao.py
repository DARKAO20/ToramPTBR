"""Desenha as etiquetas numa imagem RGBA transparente (sem dependência de Qt)."""
from __future__ import annotations

import os
from functools import lru_cache

from PIL import Image, ImageColor, ImageDraw, ImageFont

from overlay.posicionamento import mapa_detalhe, posicionar

FONTES = {"Segoe UI": "segoeui.ttf", "Arial": "arial.ttf", "Verdana": "verdana.ttf",
          "Tahoma": "tahoma.ttf", "Calibri": "calibri.ttf", "Consolas": "consola.ttf",
          "DejaVu Sans": "DejaVuSans.ttf"}
MARGEM = (5, 2)


@lru_cache(maxsize=64)
def fonte(nome: str, pixels: int) -> ImageFont.FreeTypeFont:
    pasta = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    arquivo = FONTES.get(nome, "segoeui.ttf")
    for tentativa in (os.path.join(pasta, arquivo), arquivo, "segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(tentativa, pixels)
        except OSError:
            continue
    return ImageFont.load_default(pixels)


def quebrar(texto: str, f, largura_max: int) -> list[str]:
    """Quebra por largura sem apagar quebras de linha vindas do OCR."""
    linhas_finais = []
    texto = str(texto).replace("\r\n", "\n").replace("\r", "\n")
    for paragrafo in texto.split("\n"):
        palavras = paragrafo.split()
        if not palavras:
            linhas_finais.append("")
            continue
        atual = ""
        for palavra in palavras:
            teste = f"{atual} {palavra}".strip()
            if atual and f.getlength(teste) > largura_max:
                linhas_finais.append(atual)
                atual = palavra
            else:
                atual = teste
        if atual:
            linhas_finais.append(atual)
    while linhas_finais and linhas_finais[-1] == "":
        linhas_finais.pop()
    return linhas_finais

def _bloco(texto, f, largura_max):
    linhas = quebrar(texto, f, largura_max)
    sobe, desce = f.getmetrics()
    w = max((int(f.getlength(l) + 0.999) for l in linhas), default=0)
    return linhas, w + 2 * MARGEM[0], (sobe + desce) * len(linhas) + 2 * MARGEM[1]


def compor(tamanho, itens, ocupadas, cfg, escala_tela=1.0, imagem=None, protegidas=(), anteriores=None):
    """itens: Resultados traduzidos com `.caixa`.

    Devolve (imagem RGBA, posições, itens que não couberam).
    """
    pontos = cfg.fonte_tamanho * escala_tela * 96 / 72
    por_chave = {}
    for r in itens:
        if r.traduzido and r.caixa:
            por_chave[(r.etiqueta or r.traducao, tuple(r.caixa))] = r

    def fonte_de(escala):
        return fonte(cfg.fonte_nome, max(9, round(pontos * escala)))

    def medir(chave, escala, largura_max):
        _, w, h = _bloco(chave[0], fonte_de(escala), largura_max)
        return w, h

    # Diálogos e missões são blocos de leitura: a tradução fica abaixo
    # do bloco original, respeitando suas quebras de linha.
    # Inventário/equipamentos tentam primeiro o posicionamento lateral para
    # evitar que a tradução seja empurrada para cima do item seguinte.
    somente_abaixo = {k for k, r in por_chave.items()
                      if r.categoria in ("diálogos", "missões")}
    posicoes, sobras = posicionar(
        [(k, k[1]) for k in por_chave], medir, tamanho, list(ocupadas) + list(protegidas),
        mapa_detalhe(imagem) if imagem is not None else None, anteriores, somente_abaixo)

    camada = Image.new("RGBA", tamanho, (0, 0, 0, 0))
    fundo = ImageColor.getrgb(cfg.cor_fundo)[:3] + (round(255 * cfg.opacidade_fundo / 100),)
    cor = ImageColor.getrgb(cfg.cor_texto)[:3] + (round(255 * cfg.opacidade_texto / 100),)
    for chave, ((x, y, w, h), escala, largura_max) in posicoes.items():
        f = fonte_de(escala)
        etiqueta = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(etiqueta).rounded_rectangle([0, 0, w - 1, h - 1], 5, fill=fundo)
        letras = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        dl = ImageDraw.Draw(letras)
        linha_h = sum(f.getmetrics())
        for i, linha in enumerate(_bloco(chave[0], f, largura_max)[0]):
            # contorno escuro mantém a leitura mesmo com fundo transparente
            dl.text((MARGEM[0], MARGEM[1] + i * linha_h), linha, font=f, fill=cor,
                    stroke_width=1, stroke_fill=(0, 0, 0, cor[3]))
        camada.paste(Image.alpha_composite(etiqueta, letras), (x, y))
    return camada, posicoes, [por_chave[k] for k in sobras]
