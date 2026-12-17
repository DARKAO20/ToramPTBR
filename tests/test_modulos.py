import pytest
from PIL import Image, ImageDraw

from banco.banco import Banco
from captura.janela_jogo import escolher_titulo
from captura.mudancas import DetectorMudanca
from captura.regioes import recortes
from configuracoes import config
from nucleo.atalhos import interpretar
from traducao.glossario import Glossario
from traducao.provedores import DeepL, ErroTraducao, Google, LibreTranslate, MyMemory
from traducao.tradutor import Tradutor, equivalente


class Falso:
    nome = "falso"

    def __init__(self, resposta=lambda t: "PT " + t):
        self.resposta, self.pedidos = resposta, []

    def traduzir(self, texto, origem, destino):
        self.pedidos.append(texto)
        return self.resposta(texto)


def novo(provedor, tmp_path, glossario=None, **kw):
    return Tradutor(provedor, Banco(tmp_path / "t.db"), glossario or Glossario(), **kw)


def test_config_ida_e_volta_e_arquivo_corrompido(tmp_path):
    c = config.Config(intervalo=2.5, atalhos={"parar": "f8"})
    config.salvar(c, tmp_path / "c.json")
    lido = config.carregar(tmp_path / "c.json")
    assert lido.intervalo == 2.5 and lido.atalhos["parar"] == "f8" and "traduzir_agora" in lido.atalhos
    (tmp_path / "c.json").write_text("{quebrado")
    assert config.carregar(tmp_path / "c.json").intervalo == 0.6
    assert (tmp_path / "c.invalido").exists()


def test_cache_evita_segundo_pedido_e_persiste(tmp_path):
    p = Falso()
    t = novo(p, tmp_path)
    assert t.traduzir("Defeat the  boss").origem == "servico"
    assert t.traduzir("Defeat the boss").origem == "cache"
    assert novo(p, tmp_path).traduzir("Defeat the boss").origem == "cache"
    assert len(p.pedidos) == 1


def test_glossario_preserva_e_usa_rotulo(tmp_path):
    g = Glossario(preservar=["ATK", "El Scaro"], rotulos={"Equip": "Equipar"})
    p = Falso()
    t = novo(p, tmp_path, g)
    r = t.traduzir("El Scaro raises ATK by 10%")
    assert p.pedidos == ["[#0] raises [#1] by 10%"]
    assert r.traducao == "PT El Scaro raises ATK by 10%"
    assert t.traduzir("equip").traducao == "Equipar" and len(p.pedidos) == 1


@pytest.mark.parametrize("resposta", [lambda t: "perdi a marca 10", lambda t: t.replace("10", "100")])
def test_nao_aceita_traducao_que_altera_termo_ou_numero(tmp_path, resposta):
    t = novo(Falso(resposta), tmp_path, Glossario(preservar=["ATK"]))
    r = t.traduzir("ATK +10")
    assert not r.traduzido and r.traducao == "ATK +10"


def test_separador_decimal_pode_mudar(tmp_path):
    t = novo(Falso(lambda s: "Aumenta 1,5 vez"), tmp_path)
    assert t.traduzir("Raises 1.5 times").traduzido


def test_chat_preserva_nome(tmp_path):
    p = Falso()
    r = novo(p, tmp_path).traduzir("Kirito: need help", "chat")
    assert p.pedidos == ["need help"] and r.traducao == "Kirito: PT need help"


def test_falha_do_servico_mantem_original_e_espera(tmp_path):
    def quebra(_):
        raise ErroTraducao("fora do ar")
    p, agora = Falso(quebra), [0.0]
    t = novo(p, tmp_path, relogio=lambda: agora[0])
    assert t.traduzir("Hello there").traducao == "Hello there"
    t.traduzir("Another one")
    assert len(p.pedidos) == 1
    agora[0] = 30
    t.traduzir("Another one")
    assert len(p.pedidos) == 2


class Sessao:
    def __init__(self, corpo, status=200):
        self.corpo, self.status, self.pedido = corpo, status, None

    def request(self, metodo, url, **kw):
        self.pedido = (metodo, url, kw)
        s = self
        return type("R", (), {"status_code": s.status, "json": lambda self: s.corpo})()


def test_provedores_montam_pedido_e_leem_resposta():
    s = Sessao([[["Olá ", "Hello "], ["mundo", "world"]]])
    assert Google(s).traduzir("Hello world", "en", "pt-BR") == "Olá mundo"
    s = Sessao({"translations": [{"text": 'A &amp; <x i="0"/>'}]})
    assert DeepL("abc:fx", s).traduzir("A & [#0]", "en", "pt-BR") == "A & [#0]"
    assert s.pedido[1] == "https://api-free.deepl.com/v2/translate"
    assert s.pedido[2]["headers"]["Authorization"] == "DeepL-Auth-Key abc:fx"
    assert s.pedido[2]["json"]["text"] == ['A &amp; <x i="0"/>']
    s = Sessao({"translatedText": "oi"})
    assert LibreTranslate("http://x/", sessao=s).traduzir("hi", "en", "pt-BR") == "oi"
    assert s.pedido[2]["json"]["target"] == "pb"
    s = Sessao({"responseStatus": 200, "responseData": {"translatedText": "Olá"}})
    assert MyMemory(s).traduzir("Hello", "en", "pt-BR") == "Olá"
    assert s.pedido[2]["params"]["langpair"] == "en|pt-BR"
    with pytest.raises(ErroTraducao, match="cota"):
        DeepL("abc", Sessao({}, 456)).traduzir("hi", "en", "pt-BR")


def quadro(texto=""):
    img = Image.new("RGB", (400, 200), "black")
    ImageDraw.Draw(img).rectangle([10, 10, 10 + 20 * len(texto), 60], fill="white" if texto else "black")
    return img


def test_detector_espera_estabilizar_e_nao_repete():
    agora = [0.0]
    d = DetectorMudanca(relogio=lambda: agora[0])
    assert not d.deve_processar(quadro("a"))
    assert d.deve_processar(quadro("a"))
    assert not d.deve_processar(quadro("a"))
    assert not d.deve_processar(quadro("abcdef"))
    assert d.deve_processar(quadro("abcdef"))
    for i in range(3):  # sempre animado: libera depois da espera máxima
        liberou = d.deve_processar(quadro("a" * (3 + i * 4)))
        agora[0] += 1.5
    assert liberou


def test_regioes_de_leitura_e_ignoradas():
    img = quadro("abcdefgh")
    zonas = recortes(img, [{"x": 0, "y": 0, "w": .5, "h": .5, "tipo": "ler", "categoria": "chat"},
                           {"x": 0, "y": 0, "w": 1, "h": 1, "tipo": "ignorar"}])
    assert [(z[1], z[2].size) for z in zonas] == [("chat", (200, 100))]
    assert zonas[0][2].getextrema() == ((0, 0), (0, 0), (0, 0))


def test_janela_do_jogo_nao_confunde():
    assert escolher_titulo(["Toram PT-BR", "Toram Online wiki - Google Chrome", "ToramOnline"]) == "ToramOnline"
    assert escolher_titulo(["Toram PT-BR", "Toram Online wiki - Google Chrome"]) is None


def test_atalhos_e_semelhanca():
    assert interpretar("Ctrl+Alt+P") == (3, ord("P"))
    assert interpretar("f8") == (0, 0x77)
    for ruim in ("p", "ctrl+", "ctrl+foo", "ctrl+a+b"):
        with pytest.raises(ValueError):
            interpretar(ruim)
    assert equivalente("Defeat the Colon boss now", "Defeat the Colon boss now.")
    assert not equivalente("You received 100 Spina from the quest", "You received 900 Spina from the quest")


def test_historico_limitado(tmp_path):
    b = Banco(tmp_path / "h.db", limite_historico=3)
    for i in range(5):
        b.registrar("geral", str(i), str(i))
    assert [r[2] for r in b.historico()] == ["4", "3", "2"]


def test_veredito_do_monitor_de_foco():
    from ferramentas.monitor_foco import veredito

    assert veredito(["ToramOnline", "Toram PT-BR", "ToramOnline"])[0]
    assert not veredito(["ToramOnline", "Toram PT-BR - Traduções"])[0]


def test_glossario_termos_toram_protege_termos_especificos():
    from pathlib import Path
    glossario = Glossario.carregar(Path('/caminho/inexistente/usuario.json'), Path('assets/glossario_toram.json'))
    protegido, valores = glossario.proteger('Weredragons and cheap traps')
    assert 'Weredragons' not in protegido
    assert 'cheap traps' not in protegido
    assert Glossario.restaurar(protegido, valores) == 'dragões metamorfos and armadilhas baratas'


def test_glossario_rotulos_de_telas_toram():
    from pathlib import Path
    glossario = Glossario.carregar(Path('/caminho/inexistente/usuario.json'), Path('assets/glossario_toram.json'))
    assert glossario.rotulo('Character') == 'Personagem'
    assert glossario.rotulo('Consignment Board') == 'Quadro de vendas'


def test_dialogo_longo_e_dividido_sem_perder_trechos(tmp_path):
    texto = " ".join(["The traveler entered the forest and found a mysterious ancient monument."] * 12)
    provedor = Falso(lambda trecho: "PT(" + trecho + ")")
    tradutor = novo(provedor, tmp_path)
    resultado = tradutor.traduzir(texto, "diálogos")
    assert resultado.traduzido
    assert len(provedor.pedidos) > 1
    assert all(len(pedido) <= Tradutor.LIMITE_TRECHO for pedido in provedor.pedidos)
    assert resultado.original == texto
    assert resultado.traducao.count("PT(") == len(Tradutor._dividir_texto_longo(texto))
    assert all(trecho in resultado.traducao for trecho in provedor.pedidos)


def test_dialogo_longo_nao_exibe_traducao_parcial_se_um_trecho_falhar(tmp_path):
    chamadas = {"n": 0}

    def resposta(trecho):
        chamadas["n"] += 1
        if chamadas["n"] == 2:
            raise ErroTraducao("serviço temporariamente indisponível")
        return "PT " + trecho

    texto = " ".join(["A long story sentence about the world of Toram Online."] * 12)
    tradutor = novo(Falso(resposta), tmp_path)
    resultado = tradutor.traduzir(texto, "diálogos")
    assert not resultado.traduzido
    assert resultado.traducao == texto
    assert "uma parte não foi traduzida" in resultado.aviso


def test_config_persiste_perfil_de_traducao(tmp_path):
    c = config.Config(perfil_traducao="habilidades")
    config.salvar(c, tmp_path / "perfil.json")
    assert config.carregar(tmp_path / "perfil.json").perfil_traducao == "habilidades"
