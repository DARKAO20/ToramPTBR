from nucleo.pipeline import prioridade_traducao


def test_dialogos_e_missoes_tem_prioridade_maxima():
    assert prioridade_traducao("diálogos") == 0
    assert prioridade_traducao("missões") == 0


def test_habilidades_vem_antes_de_inventario_e_chat():
    assert prioridade_traducao("habilidades") < prioridade_traducao("inventário")
    assert prioridade_traducao("inventário") < prioridade_traducao("chat")


def test_categoria_desconhecida_usa_prioridade_geral():
    assert prioridade_traducao("desconhecida") == prioridade_traducao("geral")
