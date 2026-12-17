"""Classificação conservadora de telas do Toram a partir do texto OCR.

Não tenta adivinhar a tela com poucas pistas: em caso de dúvida mantém `geral`.
"""
from __future__ import annotations
import re

_PISTAS = {
    "habilidades": {
        "skill", "skills", "skill tree", "skill level", "skill points", "mp cost",
        "combo", "passive skill", "active skill", "skill book", "proficiency",
        "skill effect", "next level", "learn skill", "skill description", "familiar", "magic device", "mp cost",
    },
    "inventário": {
        "inventory", "bag", "item list", "use item", "sort", "storage", "collect",
        "material", "consumable", "equipment list", "item", "items",
    },
    "equipamentos": {
        "equipment", "equip", "weapon", "armor", "armour", "additional gear",
        "special gear", "refine", "crysta", "avatar", "dye", "slot",
        "critical rate", "critical damage", "physical resistance", "magic resistance", "sub weapon", "sub-weapon", "crysta abilities",
        "attack speed", "motion speed", "weapon attack", "element", "potential",
        "two-handed sword", "one-handed sword", "untradable", "base atk",
        "equipment for", "main weapon", "please select main weapon", "unequip",
        "wind element", "refine", "slot", "atk", "matk", "mdef",
    },
    "itens": {
        "item info", "item details", "consumable", "material points", "sell price",
        "buy price", "usable item", "item effect", "drop item", "quantity",
    },
    "missões": {
        "quest", "quests", "quest list", "quest progress", "reward", "rewards",
        "accept quest", "complete quest", "mission", "main quest", "side quest",
        "goal", "description", "check goals", "abandon quest", "view details",
    },
    "chat": {"world", "guild", "party", "whisper", "say", "shout", "chat"},
    "menus": {
        "settings", "options", "system", "character", "status", "map", "menu", "maxhp", "maxmp", "str", "int", "vit", "agi", "dex", "luk", "flee", "hit", "aspd", "cspd",
        "config", "graphics", "sound", "controls", "logout", "log out",
    },
    "monstros": {"monster", "boss", "drop", "drops", "level", "weakness", "element"},
}


def classificar_categoria(texto: str) -> str:
    """Retorna categoria apenas quando há evidência lexical suficiente."""
    t = re.sub(r"\s+", " ", (texto or "").casefold()).strip()
    if not t:
        return "geral"
    pontuacoes = {cat: 0 for cat in _PISTAS}
    for categoria, pistas in _PISTAS.items():
        for pista in pistas:
            if re.search(r"(?<![\w])" + re.escape(pista) + r"(?![\w])", t):
                # Expressões específicas valem mais do que rótulos genéricos.
                peso = 2 if " " in pista else 1
                if categoria == "equipamentos" and pista in {"atk", "matk", "mdef", "refine", "slot"}:
                    peso = 1
                pontuacoes[categoria] += peso
    # O cabeçalho "Skill" / "Skills" costuma ser a única pista textual
    # reconhecida no primeiro quadro da tela. É uma âncora suficientemente
    # específica no Toram para ativar a leitura complementar dessa tela.
    if t in {"skill", "skills"}:
        pontuacoes["habilidades"] = max(pontuacoes["habilidades"], 2)
    melhor = max(pontuacoes, key=pontuacoes.get)
    maior = pontuacoes[melhor]
    if maior < 2:
        return "geral"
    empatadas = [c for c, p in pontuacoes.items() if p == maior]
    if len(empatadas) != 1:
        return "geral"
    return melhor
