"""Avaliação conservadora da qualidade de blocos OCR, sem inventar correções."""
from __future__ import annotations
import re

PALAVRAS_COMUNS = {"the", "and", "you", "your", "skill", "level", "cost", "item", "use", "buy", "sell", "quest", "hp", "mp", "atk", "def"}

def avaliar_texto(texto: str, confianca: float | None = None) -> dict:
    texto = re.sub(r"\s+", " ", (texto or "")).strip()
    tokens = re.findall(r"[A-Za-z]+|\d+|[^\w\s]", texto)
    letras = [t for t in tokens if t.isalpha()]
    if confianca is None:
        confianca = 65.0
    score = max(0.0, min(100.0, float(confianca)))
    if not texto:
        score = 0
    if len(letras) == 1 and len(letras[0]) <= 2 and letras[0].casefold() not in PALAVRAS_COMUNS:
        score -= 25
    if len(re.findall(r"[^\w\s]", texto)) > max(3, len(tokens) * .45):
        score -= 20
    if re.search(r"(.)\1{4,}", texto):
        score -= 25
    if len(texto) >= 8 and not letras and not any(t.isdigit() for t in tokens):
        score -= 30
    score = round(max(0.0, min(100.0, score)), 1)
    status = "confiavel" if score >= 80 else "revisar" if score >= 55 else "nao_reconhecido"
    return {"pontuacao": score, "status": status}
