"""Correção 3: linhas, colunas, chat e regiões separados (OCR real do Tesseract)."""
import shutil

import pytest

from apoio import Provedor, desenhar
from banco.banco import Banco
from configuracoes.config import Config
from nucleo.pipeline import Pipeline
from reconhecimento.ocr import MotorTesseract
from traducao.glossario import Glossario
from traducao.tradutor import Tradutor

pytestmark = pytest.mark.skipif(not shutil.which("tesseract"), reason="sem Tesseract")


def ler(itens, categoria="geral", tamanho=(500, 300), **kw):
    img = desenhar(itens, tamanho, **kw)
    return [b.texto for b in MotorTesseract().reconhecer(img, categoria=categoria)]


@pytest.mark.parametrize("categoria", ["menus", "geral"])
def test_menu_em_duas_colunas(categoria):
    itens = [(20, 20, "Items"), (200, 20, "Equip"), (20, 70, "Skills"), (200, 70, "Party"),
             (20, 120, "Settings"), (200, 120, "Close")]
    assert ler(itens, categoria) == ["Items", "Equip", "Skills", "Party", "Settings", "Close"]


@pytest.mark.parametrize("categoria", ["inventário", "geral"])
def test_inventario_um_item_por_linha(categoria):
    nomes = ["Beast Hide", "Orichalcum Ore", "Warp Ticket"]
    itens = [(20, 20 + i * 30, n) for i, n in enumerate(nomes)] + [(380, 20 + i * 30, "x25") for i in range(3)]
    assert ler(itens, categoria) == nomes
    blocos = MotorTesseract().reconhecer(desenhar(itens, (500, 300)), categoria=categoria)
    assert [b.valor for b in blocos] == ["x25"] * 3


def test_mudar_quantidade_atualiza_a_tela_sem_novo_pedido(tmp_path):
    estado = {"img": desenhar([(20, 20, "Beast Hide"), (380, 20, "x25")], (500, 100))}
    banco, prov, saidas = Banco(tmp_path / "q.db"), Provedor(), []
    p = Pipeline(Config(), lambda: (estado["img"], (0, 0), ""), MotorTesseract(),
                 Tradutor(prov, banco, Glossario()), banco,
                 ao_atualizar=lambda i: saidas.append([r.traducao for r in i]))
    p.passo(forcar=True)
    estado["img"] = desenhar([(20, 20, "Beast Hide"), (380, 20, "x24")], (500, 100))
    p.passo(), p.passo()
    assert saidas == [["PT Beast Hide  x25"], ["PT Beast Hide  x24"]]
    assert prov.pedidos == ["Beast Hide"]


@pytest.mark.parametrize("categoria", ["chat", "geral"])
def test_cada_mensagem_do_chat_separada(categoria):
    msgs = ["Kirito: selling rare ore", "Asuna: need party for boss",
            "Leafa: where is the blacksmith", "Klein: thanks for the help"]
    assert ler([(10, 10 + i * 28, m) for i, m in enumerate(msgs)], categoria) == msgs


def test_mensagem_longa_do_chat_quebrada_em_duas_linhas():
    itens = [(10, 10, "Kirito: I am looking for a group to"), (10, 38, "defeat the dragon tonight"),
             (10, 66, "Asuna: count me in")]
    assert ler(itens, "chat", tamanho=(400, 120)) == [
        "Kirito: I am looking for a group to defeat the dragon tonight", "Asuna: count me in"]


def test_aviso_curto_no_chat_nao_gruda_na_mensagem_anterior():
    itens = [(10, 10, "Kirito: hello"), (10, 38, "Leafa joined the party")]
    assert ler(itens, "chat", tamanho=(500, 100)) == ["Kirito: hello", "Leafa joined the party"]


@pytest.mark.parametrize("categoria", ["diálogos", "geral"])
def test_frase_quebrada_vira_uma_so(categoria):
    itens = [(20, 20, "The village has been attacked by the"), (20, 52, "monsters from the old forest."),
             (20, 84, "Will you help us?")]
    assert ler(itens, categoria, tamanho=(600, 140)) == [
        "The village has been attacked by the monsters from the old forest.", "Will you help us?"]


def test_rotulos_curtos_empilhados_nao_se_juntam():
    itens = [(20, 20, "Hard Hit"), (20, 50, "MP Cost: 100"), (20, 80, "Range: 2m")]
    assert ler(itens, "habilidades") == ["Hard Hit", "MP Cost: 100", "Range: 2m"]


def test_regioes_diferentes_nunca_se_misturam(tmp_path):
    img = desenhar([(20, 40, "Talk to the"), (320, 40, "village chief"),
                    (20, 300, "Kirito: hello there")], (900, 500))
    regiao = lambda x, y, w, h, cat: dict(x=x / 900, y=y / 500, w=w / 900, h=h / 500, tipo="ler", categoria=cat)
    cfg = Config(regioes=[regiao(0, 20, 250, 70, "diálogos"), regiao(300, 20, 250, 70, "diálogos"),
                          regiao(0, 280, 400, 70, "chat")])
    banco, prov, saidas = Banco(tmp_path / "z.db"), Provedor(), []
    p = Pipeline(cfg, lambda: (img, (0, 0), ""), MotorTesseract(), Tradutor(prov, banco, Glossario()),
                 banco, ao_atualizar=lambda i: saidas.append([r.traducao for r in i]))
    p.passo(forcar=True)
    assert prov.pedidos == ["Talk to the", "village chief", "hello there"]
    assert saidas[-1] == ["PT Talk to the", "PT village chief", "Kirito: PT hello there"]


def test_pronome_I_nao_se_perde():
    assert ler([(20, 20, "I will reward you when you return.")], "diálogos", tamanho=(600, 70)) == [
        "I will reward you when you return."]
