import json
from pathlib import Path

from traducao.glossario import Glossario


def carregar():
    caminho = Path(__file__).parents[1] / "assets" / "glossario_toram.json"
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    return Glossario(
        dados.get("preservar", []),
        dados.get("termos", {}),
        dados.get("rotulos", {}),
        dados.get("termos_por_categoria", {}),
    )


def test_termos_toram_adicionados():
    g = carregar()
    assert g.termos["Tumble"] == "Derrubada"
    assert g.termos["Stun"] == "Atordoamento"
    assert g.termos["Knockback"] == "Empurrão"
    assert g.termos["Guard Break"] == "Quebra de guarda"


def test_glossario_protege_termos_sem_substituir_parte_de_palavra():
    g = carregar()
    protegido, valores = g.proteger(
        "Tumble causes Stun. Stunning is not the same word.",
        "habilidades",
    )
    assert protegido.count("[#") == 2
    assert "Stunning" in protegido
    assert g.restaurar(protegido, valores) == (
        "Derrubada causes Atordoamento. Stunning is not the same word."
    )


def test_termos_preservados_e_categorias_continuam_disponiveis():
    g = carregar()
    assert "ATK" not in g.preservar
    assert g.termos["ATK"] == "Ataque"
    protegido, valores = g.proteger("Critical Rate +10%", "equipamentos")
    assert g.restaurar(protegido, valores) == "Taxa crítica +10%"
