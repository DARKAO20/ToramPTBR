from configuracoes.config import Config
from traducao.provedores import OpusMTLocal, criar_provedor


def test_instalacao_nova_usa_opus_como_padrao():
    assert Config().provedor == "opus"


def test_provedor_padrao_cria_opus_sem_carregar_modelo_antecipadamente():
    provedor = criar_provedor(Config())
    assert isinstance(provedor, OpusMTLocal)
    # A carga dos pesos deve continuar sob demanda, para não atrasar a abertura.
    assert provedor._modelo is None
    assert provedor._tokenizador is None
