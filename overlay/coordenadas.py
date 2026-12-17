"""Converte pixels reais da tela para as coordenadas lógicas do Qt (escala 125%, 150%...)."""
from __future__ import annotations


def fisico_para_logico(ret: tuple, telas: list[tuple]) -> tuple[tuple, float]:
    """telas: [(x, y, largura_logica, altura_logica, escala)]. No Windows o Qt mantém a
    origem de cada monitor em pixels reais e divide só as distâncias pela escala."""
    x, y, w, h = ret
    cx, cy = x + w / 2, y + h / 2
    sx, sy, _, _, e = next((t for t in telas if t[0] <= cx < t[0] + t[2] * t[4]
                            and t[1] <= cy < t[1] + t[3] * t[4]), telas[0])
    return (round(sx + (x - sx) / e), round(sy + (y - sy) / e), round(w / e), round(h / e)), e
