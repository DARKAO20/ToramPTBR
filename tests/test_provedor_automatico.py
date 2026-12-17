from traducao.provedores import ErroTraducao, ProvedorAutomatico


class Falso:
    def __init__(self, nome, resultado=None, erro=None):
        self.nome, self.resultado, self.erro = nome, resultado, erro
        self.pedidos = 0

    def traduzir(self, texto, origem, destino):
        self.pedidos += 1
        if self.erro:
            raise self.erro
        return self.resultado


def test_automatico_muda_para_alternativa_quando_google_limita():
    google = Falso("Google", erro=ErroTraducao("limite", retry_after=300))
    memoria = Falso("MyMemory", resultado="Olá")
    auto = ProvedorAutomatico([google, memoria])
    assert auto.traduzir("Hello", "en", "pt-BR") == "Olá"
    assert auto.ultimo_provedor == "MyMemory"
    assert google.pedidos == memoria.pedidos == 1


def test_automatico_prioriza_ultimo_provedor_que_funcionou():
    google = Falso("Google", erro=ErroTraducao("limite", retry_after=300))
    memoria = Falso("MyMemory", resultado="Olá")
    auto = ProvedorAutomatico([google, memoria])
    auto.traduzir("Hello", "en", "pt-BR")
    auto.traduzir("Goodbye", "en", "pt-BR")
    assert memoria.pedidos == 2
    assert google.pedidos == 1


def test_automatico_informa_tempo_de_espera_quando_todos_falham():
    a = Falso("Google", erro=ErroTraducao("limite", retry_after=300))
    b = Falso("MyMemory", erro=ErroTraducao("limite", retry_after=600))
    auto = ProvedorAutomatico([a, b])
    try:
        auto.traduzir("Hello", "en", "pt-BR")
    except ErroTraducao as e:
        assert e.retry_after == 600
        assert "Todos os serviços falharam" in str(e)
    else:
        assert False, "deveria informar falha"
