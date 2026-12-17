"""Exibição individual, sem espera pelas demais, e remoção de traduções antigas."""
import shutil
import threading
import time

import numpy as np
import pytest
from PIL import Image

from apoio import Provedor, desenhar
from banco.banco import Banco
from captura.presenca import assinatura, presente
from configuracoes.config import Config
from nucleo.pipeline import Pipeline
from reconhecimento.ocr import MotorTesseract
from traducao.glossario import Glossario
from traducao.tradutor import Tradutor

pytestmark = pytest.mark.skipif(not shutil.which("tesseract"), reason="sem Tesseract")
LINHAS = [(40, 40, "Open the north gate"), (40, 160, "Your bag is full"), (40, 280, "Talk to the chief")]


def montar(tmp_path, estado, provedor, **kw):
    banco, saidas, cenas = Banco(tmp_path / "e.db"), [], []
    p = Pipeline(Config(intervalo=0.3), lambda: (estado["img"], (50, 60), "Jogo minimizado"),
                 MotorTesseract(), Tradutor(provedor, banco, Glossario()), banco,
                 ao_atualizar=lambda i: saidas.append([r.traducao for r in i]),
                 ao_cena=cenas.append, **kw)
    return p, saidas, cenas


def esperar(condicao, limite=15):
    fim = time.time() + limite
    while not condicao():
        assert time.time() < fim, "tempo esgotado"
        time.sleep(0.02)


def test_cada_traducao_aparece_sem_esperar_as_outras(tmp_path):
    liberar = [threading.Event() for _ in range(3)]
    prov = Provedor()
    prov.resposta = lambda t: (liberar[len(prov.pedidos) - 1].wait(20), "PT " + t)[1]
    p, saidas, _ = montar(tmp_path, {"img": desenhar(LINHAS)}, prov, assincrono=True)
    p.iniciar()
    try:
        for n in (1, 2, 3):
            liberar[n - 1].set()
            esperar(lambda: saidas and len(saidas[-1]) == n)
    finally:
        for e in liberar:
            e.set()
        p.parar()
    assert [len(s) for s in saidas] == [1, 2, 3] and len(prov.pedidos) == 3


def test_texto_que_some_e_retirado_mesmo_com_servico_travado(tmp_path):
    trava = threading.Event()
    prov = Provedor(lambda t: (t.startswith("Open") or trava.wait(20), "PT " + t)[1])
    estado = {"img": desenhar(LINHAS[:2])}
    p, saidas, _ = montar(tmp_path, estado, prov, assincrono=True)
    p.iniciar()
    try:
        esperar(lambda: saidas and saidas[-1] == ["PT Open the north gate"])
        estado["img"] = desenhar([])
        esperar(lambda: saidas[-1] == [], 5)
    finally:
        trava.set()
        p.parar()


def test_some_no_primeiro_ciclo_antes_de_novo_ocr(tmp_path):
    estado = {"img": desenhar(LINHAS)}
    p, saidas, _ = montar(tmp_path, estado, Provedor())
    p.passo(forcar=True)
    assert len(saidas[-1]) == 3
    estado["img"] = desenhar(LINHAS[1:])     # a primeira linha desapareceu
    p.passo()
    assert saidas[-1] == ["PT Your bag is full", "PT Talk to the chief"]


@pytest.mark.parametrize("quadro", [None, "vazio"])
def test_jogo_minimizado_ou_tela_sem_texto_limpa_tudo(tmp_path, quadro):
    estado = {"img": desenhar(LINHAS)}
    p, saidas, cenas = montar(tmp_path, estado, Provedor())
    p.passo(forcar=True)
    estado["img"] = None if quadro is None else desenhar([])
    p.passo()
    assert saidas[-1] == [] and cenas[-1].itens == []


def test_ao_voltar_ao_jogo_as_traducoes_reaparecem_sem_novo_pedido(tmp_path):
    img = desenhar(LINHAS)
    estado, prov = {"img": img}, Provedor()
    p, saidas, _ = montar(tmp_path, estado, prov)
    p.passo(forcar=True)
    for quadro in (None, img):
        estado["img"] = quadro
        p.passo()
    assert len(saidas[-1]) == 3 and len(prov.pedidos) == 3


def test_coordenadas_da_regiao_viram_coordenadas_da_janela(tmp_path):
    estado = {"img": desenhar([(520, 330, "Talk to the chief")])}
    p, _, cenas = montar(tmp_path, estado, Provedor())
    p.cfg.regioes = [dict(x=500 / 900, y=300 / 500, w=300 / 900, h=90 / 500, tipo="ler", categoria="diálogos")]
    p.passo(forcar=True)
    x, y, w, h = cenas[-1].itens[0].caixa
    assert 515 <= x <= 525 and 328 <= y <= 340 and 150 <= w <= 200 and 12 <= h <= 28
    assert cenas[-1].origem == (50, 60) and cenas[-1].tamanho == (900, 500)


def test_cenario_animado_nao_conta_como_texto_sumido():
    base = np.asarray(desenhar([(40, 40, "Open the north gate")]).convert("L"), dtype=np.int16)
    a = assinatura(base, (38, 38, 220, 28))
    mudado = base.copy()
    mudado[mudado < 60] += 90            # só o fundo muda
    assert presente(mudado, a)
    assert not presente(np.full_like(base, 30), a)


def test_pausar_nao_envia_os_pedidos_que_estavam_na_fila(tmp_path):
    trava = threading.Event()
    prov = Provedor(lambda t: (trava.wait(20), "PT " + t)[1])
    p, _, _ = montar(tmp_path, {"img": desenhar(LINHAS)}, prov, assincrono=True)
    p.iniciar()
    try:
        esperar(lambda: len(prov.pedidos) == 1)
        p.pausar()
        trava.set()
        time.sleep(1)
        assert len(prov.pedidos) == 1
        p.retomar()
        esperar(lambda: len(prov.pedidos) == 3)
    finally:
        trava.set()
        p.parar()


def test_mantem_traducao_quando_ocr_falha_em_um_quadro(tmp_path):
    """Uma falha isolada do OCR não deve fazer a legenda piscar."""
    from reconhecimento.ocr import Bloco, Leitura

    class OCRSequencial:
        def __init__(self):
            self.resultados = [Leitura([Bloco("Open the north gate", 95, 40, 40, 220, 28)]),
                               Leitura(), Leitura()]

        def reconhecer(self, *args):
            return self.resultados.pop(0)

    img = desenhar([(40, 40, "Open the north gate")])
    estado = {"img": img}
    p, saidas, _ = montar(tmp_path, estado, Provedor())
    p.ocr = OCRSequencial()
    cinza = np.asarray(img.convert("L"), dtype=np.int16)

    p._ler("tela", "geral", img, (0, 0), cinza)
    item = p._visiveis["tela"][0]
    p._concluir(item, p.tradutor.traduzir(item.texto, item.categoria))

    # OCR não encontra nada no quadro seguinte, mas as letras continuam visíveis.
    p._ler("tela", "geral", img, (0, 0), cinza)
    assert len(p._visiveis["tela"]) == 1
    assert p._visiveis["tela"][0].res.traducao == "PT Open the north gate"

    # Quando o texto realmente some da imagem, a tradução também é removida.
    vazio = desenhar([])
    cinza_vazio = np.asarray(vazio.convert("L"), dtype=np.int16)
    p._ler("tela", "geral", vazio, (0, 0), cinza_vazio)
    assert p._visiveis["tela"] == []


def test_frase_longa_com_pequeno_erro_ocr_reutiliza_traducao(tmp_path):
    """Oscilação de uma letra no OCR não deve reiniciar a tradução longa."""
    from reconhecimento.ocr import Bloco, Leitura

    frase = "The ancient machine is located beyond the northern mountain"
    variante = "The ancient machlne is located beyond the northern mountain"

    class OCRSequencial:
        def __init__(self):
            self.resultados = [Leitura([Bloco(frase, 95, 40, 40, 520, 28)]),
                               Leitura([Bloco(variante, 94, 40, 40, 520, 28)])]

        def reconhecer(self, *args):
            return self.resultados.pop(0)

    img = desenhar([(40, 40, frase)])
    p, _, _ = montar(tmp_path, {"img": img}, Provedor())
    p.ocr = OCRSequencial()
    cinza = np.asarray(img.convert("L"), dtype=np.int16)
    p._ler("tela", "diálogos", img, (0, 0), cinza)
    item = p._visiveis["tela"][0]
    resultado = p.tradutor.traduzir(item.texto, item.categoria)
    p._concluir(item, resultado)

    p._ler("tela", "diálogos", img, (0, 0), cinza)
    assert len(p._visiveis["tela"]) == 1
    assert p._visiveis["tela"][0].res is resultado
    assert p._visiveis["tela"][0].texto == frase


def test_frase_longa_suporta_uma_falha_visual_sem_piscar(tmp_path):
    """Uma falha de leitura de um quadro mantém a legenda longa por um ciclo."""
    from reconhecimento.ocr import Bloco, Leitura

    frase = "The ancient machine is located beyond the northern mountain"

    class OCRSequencial:
        def __init__(self):
            self.resultados = [Leitura([Bloco(frase, 95, 40, 40, 520, 28)]), Leitura(), Leitura()]

        def reconhecer(self, *args):
            return self.resultados.pop(0)

    img = desenhar([(40, 40, frase)])
    vazio = desenhar([])
    p, _, cenas = montar(tmp_path, {"img": img}, Provedor())
    p.ocr = OCRSequencial()
    cinza = np.asarray(img.convert("L"), dtype=np.int16)
    p._ler("tela", "diálogos", img, (0, 0), cinza)
    item = p._visiveis["tela"][0]
    p._concluir(item, p.tradutor.traduzir(item.texto, item.categoria))

    cinza_vazio = np.asarray(vazio.convert("L"), dtype=np.int16)
    p._ler("tela", "diálogos", vazio, (0, 0), cinza_vazio)
    assert len(p._visiveis["tela"]) == 1
    assert p._visiveis["tela"][0].falhas_ocr == 1
    p._ler("tela", "diálogos", vazio, (0, 0), cinza_vazio)
    assert p._visiveis["tela"] == []
