from reconhecimento.qualidade import avaliar_texto
from reconhecimento.estabilidade import ConfirmadorLeituras


def test_texto_com_confianca_alta_e_confiavel():
    assert avaliar_texto("Skill Description", 94)["status"] == "confiavel"


def test_fragmento_de_pontuacao_e_sinalizado():
    assert avaliar_texto("!!!!!", 60)["status"] == "nao_reconhecido"


def test_texto_de_confianca_media_pede_revisao():
    assert avaliar_texto("Attack Speed", 65)["status"] == "revisar"


def test_confirmador_espera_segunda_leitura_baixa():
    c = ConfirmadorLeituras(2, 82)
    assert not c.aceitar("zona", "Attack Speed", 70)
    assert c.aceitar("zona", "Attack Speed", 70)


def test_texto_de_confianca_alta_nao_atrasado():
    c = ConfirmadorLeituras(2, 82)
    assert c.aceitar("zona", "Skill", 95)


def test_glossario_usa_termos_da_categoria():
    from traducao.glossario import Glossario
    g = Glossario(termos_por_categoria={"habilidades": {"MP Cost": "Custo de PM"}})
    protegido, valores = g.proteger("MP Cost: 10", "habilidades")
    assert "[#0]" in protegido
    assert g.restaurar(protegido, valores) == "Custo de PM: 10"


def test_glossario_antigo_continua_compativel(tmp_path):
    import json
    from traducao.glossario import Glossario
    usuario, padrao = tmp_path / "usuario.json", tmp_path / "padrao.json"
    usuario.write_text(json.dumps({"preservar": ["HP"], "termos": {"Attack": "Ataque"}, "rotulos": {}}), encoding="utf-8")
    g = Glossario.carregar(usuario, padrao)
    assert g.termos["Attack"] == "Ataque"
    assert g.termos_por_categoria == {}
