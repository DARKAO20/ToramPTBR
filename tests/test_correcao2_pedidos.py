"""Correção 2: o mesmo texto não é enviado repetidamente ao serviço."""
from PIL import Image

from apoio import Provedor
from banco.banco import Banco
from configuracoes.config import Config
from nucleo.pipeline import Pipeline
from reconhecimento.ocr import Bloco
from traducao.glossario import Glossario
from traducao.provedores import ErroTraducao
from traducao.tradutor import Tradutor


def montar(tmp_path, provedor, textos=("Sell price: 1500 Spina",), quadro=None, **kw):
    agora = [0.0]

    class OCR:
        def reconhecer(self, *_):
            return [Bloco(t, 95, 0, i * 20) for i, t in enumerate(textos)]

    banco = Banco(tmp_path / "r.db")
    tradutor = Tradutor(provedor, banco, Glossario(), relogio=lambda: agora[0], **kw)
    parado = Image.new("RGB", (300, 200))
    p = Pipeline(Config(), quadro or (lambda: (parado, (0, 0), "")), OCR(), tradutor, banco)
    return p, agora


def ciclos(p, agora, n=600, segundos=1.0):
    for _ in range(n):   # 600 ciclos = 10 minutos de tela parada
        p.passo()
        agora[0] += segundos


def falha(temporario):
    def f(_):
        raise ErroTraducao("falha simulada", temporario)
    return f


def test_traducao_recusada_e_pedida_uma_unica_vez(tmp_path):
    prov = Provedor(lambda _: "sem o número")
    ciclos(*montar(tmp_path, prov))
    assert len(prov.pedidos) == 1


def test_erro_definitivo_nao_e_repetido(tmp_path):
    prov = Provedor(falha(False))
    ciclos(*montar(tmp_path, prov))
    assert len(prov.pedidos) == 1


def test_erro_temporario_tem_no_maximo_duas_repeticoes(tmp_path):
    prov = Provedor(falha(True))
    ciclos(*montar(tmp_path, prov))
    assert len(prov.pedidos) == 3


def test_erro_inesperado_do_provedor_tambem_e_limitado(tmp_path):
    prov = Provedor(lambda _: 1 / 0)
    ciclos(*montar(tmp_path, prov))
    assert len(prov.pedidos) == 3


def test_recupera_quando_o_servico_volta(tmp_path):
    respostas = [falha(True), lambda t: "Preço: 1500 Spina"]
    prov = Provedor(lambda t: (respostas.pop(0) if len(respostas) > 1 else respostas[0])(t))
    p, agora = montar(tmp_path, prov)
    ciclos(p, agora)
    assert len(prov.pedidos) == 2 and len(p.banco.historico()) == 1


def test_traduzir_agora_permite_nova_tentativa(tmp_path):
    prov = Provedor(falha(False))
    p, agora = montar(tmp_path, prov)
    ciclos(p, agora, 20)
    p.passo(forcar=True)
    ciclos(p, agora, 20)
    assert len(prov.pedidos) == 2


def test_texto_repetido_na_tela_gera_um_pedido(tmp_path):
    prov = Provedor()
    ciclos(*montar(tmp_path, prov, textos=("Beast Hide",) * 5), n=20)
    assert prov.pedidos == ["Beast Hide"]


def test_fundo_animado_sem_cache_em_disco_nao_repete_pedido(tmp_path):
    n = [0]

    def quadro():   # imagem muda a cada dois ciclos, texto continua igual
        n[0] += 1
        return Image.new("RGB", (300, 200), (n[0] // 2 % 2 * 255,) * 3), (0, 0), ""

    prov = Provedor()
    ciclos(*montar(tmp_path, prov, quadro=quadro, usar_cache=False), n=60)
    assert len(prov.pedidos) == 1


def test_texto_que_some_e_volta_nao_e_pedido_de_novo(tmp_path):
    prov = Provedor(lambda t: "ok")
    banco = Banco(tmp_path / "v.db")
    t = Tradutor(prov, banco, Glossario(), usar_cache=False)
    for texto in ("Open the map", "Close the map", "Open the map"):
        t.traduzir(texto)
    assert prov.pedidos == ["Open the map", "Close the map"]


def test_limite_google_nao_bloqueia_frase_permanentemente(tmp_path):
    agora = [0.0]
    chamadas = [0]
    def responder(_):
        chamadas[0] += 1
        if chamadas[0] == 1:
            raise ErroTraducao("Google (não oficial): limite de pedidos atingido", True, 300)
        return "Preço: 1500 Spina"
    banco = Banco(tmp_path / "limite.db")
    tradutor = Tradutor(Provedor(responder), banco, Glossario(), relogio=lambda: agora[0])
    primeira = tradutor.traduzir("Sell price: 1500 Spina")
    assert not primeira.traduzido
    agora[0] = 299
    segunda = tradutor.traduzir("Sell price: 1500 Spina")
    assert not segunda.traduzido and chamadas[0] == 1
    agora[0] = 301
    terceira = tradutor.traduzir("Sell price: 1500 Spina")
    assert terceira.traduzido and chamadas[0] == 2
