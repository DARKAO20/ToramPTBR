from types import SimpleNamespace
import pytest
from traducao.provedores import Apertium, AzureTranslator, ErroTraducao, criar_provedor

class Resposta:
    status_code = 200
    headers = {}
    def __init__(self, dados): self.dados = dados
    def json(self): return self.dados

class Sessao:
    def __init__(self, dados): self.dados, self.chamada = dados, None
    def request(self, metodo, url, **kw):
        self.chamada = (metodo, url, kw)
        return Resposta(self.dados)

def test_apertium_parseia_resposta_e_par_en_pt():
    sessao = Sessao({"responseData": {"translatedText": "Olá"}})
    p = Apertium(sessao)
    assert p.traduzir("Hello", "en", "pt-BR") == "Olá"
    assert sessao.chamada[2]["params"]["langpair"] == "en|pt"

def test_azure_envia_chave_regiao_e_idiomas():
    sessao = Sessao([{"translations": [{"text": "Olá"}]}])
    p = AzureTranslator("segredo", "brazilsouth", sessao)
    assert p.traduzir("Hello", "en", "pt-BR") == "Olá"
    metodo, url, kw = sessao.chamada
    assert metodo == "POST" and kw["headers"]["Ocp-Apim-Subscription-Key"] == "segredo"
    assert kw["headers"]["Ocp-Apim-Subscription-Region"] == "brazilsouth"
    assert kw["params"]["to"] == "pt"

def test_azure_sem_chave_nao_faz_requisicao():
    with pytest.raises(ErroTraducao, match="configure sua chave"):
        AzureTranslator("").traduzir("Hello", "en", "pt-BR")

def test_criacao_direta_apertium():
    cfg = SimpleNamespace(provedor="apertium")
    assert isinstance(criar_provedor(cfg), Apertium)
