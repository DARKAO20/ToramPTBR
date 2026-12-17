"""OCR real (Tesseract) sobre telas sintéticas + pipeline completo."""
import shutil
import time
from pathlib import Path

import pytest
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from banco.banco import Banco
from configuracoes.config import Config
from nucleo.pipeline import Pipeline
from reconhecimento.ocr import MotorTesseract, montar_blocos
from traducao.glossario import Glossario
from traducao.tradutor import Tradutor

pytestmark = pytest.mark.skipif(not shutil.which("tesseract"), reason="sem Tesseract")


def fonte(tam):
    for nome in ("DejaVuSans.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(nome, tam)
        except OSError:
            pass
    return ImageFont.load_default(tam)


def tela(*linhas, fundo=(28, 32, 48), cor="white", tam=22):
    img = Image.new("RGB", (900, 500), fundo)
    d = ImageDraw.Draw(img)
    for i, linha in enumerate(linhas):
        d.text((40, 40 + i * 110), linha, font=fonte(tam), fill=cor)
    return img


@pytest.mark.parametrize("fundo,cor", [((28, 32, 48), "white"), ((235, 225, 200), (40, 30, 20))])
def test_ocr_le_texto_claro_e_escuro(fundo, cor):
    blocos = MotorTesseract().reconhecer(tela("Defeat 10 monsters in the forest", "Open your inventory",
                                              fundo=fundo, cor=cor))
    assert [b.texto for b in blocos] == ["Defeat 10 monsters in the forest", "Open your inventory"]


def test_ocr_nao_inventa_em_imagem_ilegivel():
    borrada = tela("Defeat 10 monsters in the forest", tam=14).filter(ImageFilter.GaussianBlur(5))
    assert MotorTesseract().reconhecer(borrada) == []


def test_filtro_descarta_paragrafo_com_palavra_duvidosa():
    d = {"text": ["Defeat", "the", "xq#z"], "conf": [96, 95, 12], "block_num": [1] * 3,
         "par_num": [1] * 3, "left": [0, 50, 90], "top": [0] * 3, "width": [45, 30, 35], "height": [20] * 3}
    assert montar_blocos(d, 65) == []


class Falso:
    nome = "falso"

    def __init__(self):
        self.pedidos = []

    def traduzir(self, texto, *_):
        self.pedidos.append(texto)
        return "PT: " + texto


def montar(tmp_path, estado, areas=lambda: []):
    banco, prov, saidas = Banco(tmp_path / "p.db"), Falso(), []
    p = Pipeline(Config(intervalo=0.3), lambda: (estado["img"], (100, 50), "Jogo não encontrado"),
                 MotorTesseract(), Tradutor(prov, banco, Glossario()), banco,
                 ao_atualizar=lambda i: saidas.append([r.traducao for r in i]), areas_proprias=areas)
    return p, prov, banco, saidas


def test_fluxo_completo_traduz_so_texto_novo(tmp_path):
    estado = {"img": tela("Talk to the village chief")}
    p, prov, banco, saidas = montar(tmp_path, estado)
    for _ in range(4):
        p.passo()
    assert saidas == [["PT: Talk to the village chief"]]
    assert len(prov.pedidos) == 1
    estado["img"] = tela("Talk to the village chief", "Your bag is full")
    p.passo()
    p.passo()
    assert saidas[-1] == ["PT: Talk to the village chief", "PT: Your bag is full"]
    assert prov.pedidos == ["Talk to the village chief", "Your bag is full"]
    assert len(banco.historico()) == 2


def test_nao_le_a_propria_janela_flutuante(tmp_path):
    estado = {"img": tela("Talk to the village chief", "Traducao antiga na tela")}
    # janela própria em coordenadas de tela, sobre a segunda linha
    p, prov, *_ = montar(tmp_path, estado, areas=lambda: [(100, 50 + 130, 600, 80)])
    p.passo(forcar=True)
    assert prov.pedidos == ["Talk to the village chief"]


def test_thread_inicia_pausa_e_para(tmp_path):
    p, prov, _, saidas = montar(tmp_path, {"img": tela("Talk to the village chief")})
    p.iniciar()
    limite = time.time() + 20
    while not saidas and time.time() < limite:
        time.sleep(0.1)
    p.pausar()
    assert p.pausado and saidas
    p.parar()
    assert not p.rodando


def test_troca_de_um_unico_numero_e_percebida(tmp_path):
    estado = {"img": tela("Quest progress: 3 of 10")}
    p, prov, *_ = montar(tmp_path, estado)
    p.passo(), p.passo()
    estado["img"] = tela("Quest progress: 8 of 10")
    p.passo(), p.passo()
    assert prov.pedidos == ["Quest progress: 3 of 10", "Quest progress: 8 of 10"]
