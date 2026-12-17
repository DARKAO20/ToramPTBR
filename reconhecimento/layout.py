"""Reconstrói linhas, colunas e frases a partir da posição de cada palavra.

O agrupamento do Tesseract junta colunas e mensagens diferentes numa frase só,
por isso aqui ele é ignorado.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from statistics import median

SEPARAR_SEMPRE = {"menus", "inventário", "equipamentos", "configurações"}
TEXTO_CORRIDO = {"diálogos", "missões"}
# palavras com que uma frase não costuma terminar: indicam quebra de linha
CONTINUA = {"a", "an", "the", "to", "of", "and", "or", "in", "on", "with", "your", "my", "our", "their",
            "his", "her", "its", "for", "from", "by", "at", "is", "are", "was", "were", "be", "been",
            "has", "have", "had", "will", "would", "can", "could", "not", "that", "this", "if", "as"}
PREFIXO_CHAT = re.compile(r"^\s*(?:\[[^\]]{1,20}\]\s*)?[^:\s][^:]{0,23}:(?:\s|$)")


@dataclass
class Palavra:
    texto: str
    conf: float
    x: int
    y: int
    w: int
    h: int


@dataclass
class Linha:
    palavras: list

    @property
    def texto(self) -> str:
        return " ".join(p.texto for p in self.palavras)

    @property
    def x(self) -> int:
        return min(p.x for p in self.palavras)

    @property
    def y(self) -> int:
        return min(p.y for p in self.palavras)

    @property
    def direita(self) -> int:
        return max(p.x + p.w for p in self.palavras)

    @property
    def base(self) -> int:
        return max(p.y + p.h for p in self.palavras)

    @property
    def altura(self) -> float:
        return median(p.h for p in self.palavras)


def montar_linhas(palavras: list[Palavra], vao: float = 1.5) -> list[Linha]:
    """Palavras na mesma altura formam uma linha; um vão largo separa colunas."""
    faixas: list[list[Palavra]] = []
    for p in sorted(palavras, key=lambda p: p.y + p.h / 2):
        centro = p.y + p.h / 2
        for faixa in reversed(faixas):
            meio = median(q.y + q.h / 2 for q in faixa)
            if abs(centro - meio) <= 0.5 * max(p.h, median(q.h for q in faixa)):
                faixa.append(p)
                break
        else:
            faixas.append([p])
    linhas = []
    for faixa in faixas:
        faixa.sort(key=lambda p: p.x)
        altura = median(p.h for p in faixa)
        atual = [faixa[0]]
        for p in faixa[1:]:
            if p.x - (atual[-1].x + atual[-1].w) > vao * altura:
                linhas.append(Linha(atual))
                atual = []
            atual.append(p)
        linhas.append(Linha(atual))
    return sorted(linhas, key=lambda l: (l.y, l.x))


def _continua(grupo: list[Linha], nova: Linha, categoria: str, largura: int) -> bool:
    """A linha `nova` é a continuação (quebra automática) da frase do grupo?"""
    if categoria in SEPARAR_SEMPRE:
        return False
    # números soltos empilhados (quantidades de uma coluna) não formam frase
    if not re.search(r"[^\W\d_]{2,}", grupo[-1].texto) and re.search(r"\d", grupo[-1].texto):
        return False
    ultima = grupo[-1]
    h = max(ultima.altura, nova.altura)
    if not (-0.3 * h <= nova.y - ultima.base <= 1.3 * h):
        return False
    if abs(nova.altura - ultima.altura) > 0.4 * h or abs(nova.x - grupo[0].x) > 2 * h:
        return False
    if PREFIXO_CHAT.match(nova.texto):
        return False
    if categoria == "chat":
        # só é continuação se a mensagem encheu a largura da região
        return bool(PREFIXO_CHAT.match(grupo[0].texto)) and ultima.direita >= 0.8 * largura
    anterior = ultima.texto.rstrip()
    if anterior.endswith((".", "!", "?", "…", ":", "。", "！", "？")):
        return False
    final = re.sub(r"[^\w]", "", anterior.split()[-1]).lower()
    if nova.texto[:1].islower() or anterior.endswith((",", "-")) or final in CONTINUA:
        return True
    return categoria in TEXTO_CORRIDO and len(ultima.palavras) >= 4


def agrupar(linhas: list[Linha], categoria: str, largura: int) -> list[list[Linha]]:
    grupos: list[list[Linha]] = []
    for linha in linhas:
        for grupo in reversed(grupos):
            if _continua(grupo, linha, categoria, largura):
                grupo.append(linha)
                break
        else:
            grupos.append([linha])
    return grupos
