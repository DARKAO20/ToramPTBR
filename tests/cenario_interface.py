"""Executado em processo separado por test_fluxo_interface.py (usa o Qt simulado)."""
import sys
import time
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent.parent)]
import qt_simulado as qt

qt.instalar()

from apoio import desenhar
from captura.janela_jogo import Janela
from interface import janela_principal as ui

ESTADO = {"img": desenhar([(40, 40, "Open the north gate"), (40, 200, "Your bag is full")])}
ui.janela_jogo.localizar = lambda *_: Janela("ToramOnline", 100, 50, 900, 500, False, True)
ui.tela.capturar = lambda *_: ESTADO["img"]


class Provedor:
    nome = "falso"

    def traduzir(self, t, *_):
        return "PT " + t


ui.criar_provedor = lambda cfg: Provedor()


def esperar(condicao, descricao):
    fim = time.time() + 8
    while not condicao():
        qt.processar()
        assert time.time() < fim, "FALHOU: " + descricao
        time.sleep(0.02)
    print("ok -", descricao)


j = ui.JanelaPrincipal()
j.cfg.intervalo = 0.3
j.intervalo.setValue(0.3)
camada, painel = j.camada, j.overlay


def ativar(janela):
    qt.ATIVA[0] = janela
    j.changeEvent(type("E", (), {"type": lambda self: 99})())


def etiquetas():
    return camada.isVisible() and len(camada.posicoes) == 2


j.alternar_oculto()
assert painel.isVisible(), "FALHOU: botão mostrar antes de iniciar (para posicionar o painel)"
j.alternar_oculto()
assert not painel.isVisible()
print("ok - antes de iniciar, o botão mostra e oculta o painel")

qt.ATIVA[0] = j
j.iniciar()
ativar(None)                       # o usuário volta para o jogo
esperar(etiquetas, "etiquetas perto do texto")
assert not painel.isVisible(), "FALHOU: painel aberto sem sobras"

ativar(j)
assert not camada.isVisible(), "FALHOU: etiquetas sobre a janela do tradutor"
ativar(None)
esperar(etiquetas, "etiquetas somem ao usar o tradutor e voltam no jogo")

j._ao_atalho("alternar_modo")
esperar(lambda: painel.isVisible() and not camada.isVisible() and len(painel.itens) == 2, "modo painel")
j._ao_atalho("alternar_modo")
esperar(lambda: etiquetas() and not painel.isVisible(), "volta ao modo perto do texto")

j._ao_atalho("ocultar_overlay")
assert not camada.isVisible(), "FALHOU: atalho ocultar"
j._ao_atalho("ocultar_overlay")
esperar(etiquetas, "atalho ocultar e mostrar")

j.pausar()
assert not camada.isVisible(), "FALHOU: etiquetas durante a pausa"
ESTADO["img"], antiga = desenhar([]), ESTADO["img"]
j.iniciar()
assert not camada.isVisible(), "FALHOU: retomar mostrou tradução velha"
print("ok - retomar não mostra tradução velha")
ESTADO["img"] = antiga
esperar(etiquetas, "reaparecem depois de retomar")

j.pausar()
j._ao_atalho("alternar_modo")
j.iniciar()
esperar(lambda: painel.isVisible(), "painel aparece ao retomar depois de trocar de modo na pausa")
j._ao_atalho("alternar_modo")
esperar(etiquetas, "modo perto do texto outra vez")

# painel das sobras não pode ficar sobre as etiquetas
ESTADO["img"] = desenhar([])
esperar(lambda: not camada.isVisible(), "texto sumiu, etiquetas somem")
ESTADO["img"] = antiga
esperar(etiquetas, "texto voltou")

abertas = []


class Seletor:
    def __init__(self, *a):
        self.regioes = []

    def exec(self):
        qt.ATIVA[0] = self
        j._ao_cena(j._cena)        # chega uma atualização com o seletor aberto
        abertas.append(camada.isVisible())
        return False


ui.SeletorRegioes = Seletor
j.definir_regioes()
assert abertas == [False], "FALHOU: etiquetas sobre o seletor de regiões"
print("ok - seletor de regiões fica livre")
ativar(None)

j.parar()
assert not camada.isVisible() and not painel.isVisible(), "FALHOU: sobrou janela depois de parar"
print("ok - parar limpa tudo")
j.closeEvent(None)
print("FIM")
