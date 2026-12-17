import json
from pathlib import Path

from reconhecimento.categorias import classificar_categoria
from traducao.glossario import Glossario


def carregar():
    p = Path(__file__).parents[1] / "assets" / "glossario_toram.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    return Glossario(d.get("preservar", []), d.get("termos", {}),
                     d.get("rotulos", {}), d.get("termos_por_categoria", {}))


def traduzir_exato(texto, categoria):
    g = carregar()
    rotulo = g.rotulo(texto)
    if rotulo is not None:
        return rotulo
    protegido, valores = g.proteger(texto, categoria)
    return g.restaurar(protegido, valores)


def test_atributos_e_status_do_personagem():
    g = carregar()
    for original, esperado in {
        "STR": "Força", "INT": "Inteligência", "VIT": "Vitalidade",
        "AGI": "Agilidade", "DEX": "Destreza", "LUK": "Sorte",
        "ATK": "Ataque", "MATK": "Ataque Mágico", "DEF": "Defesa",
        "MDEF": "Defesa Mágica", "HIT": "Precisão", "FLEE": "Esquiva",
        "ASPD": "Velocidade de Ataque", "CSPD": "Velocidade de Conjuração",
    }.items():
        protegido, valores = g.proteger(original, "status")
        assert g.restaurar(protegido, valores) == esperado


def test_termos_de_equipamento_e_habilidade():
    g = carregar()
    for original, esperado in {
        "Staff": "Cajado",
        "Magic Device": "Dispositivo Mágico",
        "Sub-Weapon": "Arma secundária",
        "Untradable": "Não negociável",
        "Remove Equipment": "Remover equipamento",
        "Xmas": "Natal",
    }.items():
        protegido, valores = g.proteger(original, "equipamentos")
        assert g.restaurar(protegido, valores) == esperado


def test_preserva_nome_proprio_e_nao_substitui_parte_de_palavra():
    g = carregar()
    texto = "Santa Potum uses a staff. Staff is not the same as Staffer."
    protegido, valores = g.proteger(texto, "equipamentos")
    resultado = g.restaurar(protegido, valores)
    assert "Santa Potum" in resultado
    assert "Cajado" in resultado
    assert "Staffer" in resultado


def test_categoria_reconhece_status_e_telas_de_equipamento():
    assert classificar_categoria("MaxHP MaxMP STR INT VIT AGI DEX LUK ATK MATK DEF MDEF") == "menus"
    assert classificar_categoria("Sub Weapon Crysta abilities Untradable") == "equipamentos"
