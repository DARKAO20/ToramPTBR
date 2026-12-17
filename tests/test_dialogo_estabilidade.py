from types import SimpleNamespace

import numpy as np
from PIL import Image

from nucleo.pipeline import Item, Pipeline
from traducao.tradutor import Resultado


class Leitura(list):
    categoria = "diálogos"


class OCR:
    def __init__(self, texto):
        self.texto = texto

    def reconhecer(self, *_):
        return Leitura([SimpleNamespace(texto=self.texto, categoria="diálogos",
                                         x=0, y=0, largura=100, altura=30, valor="")])


def test_dialogo_completo_nao_e_substituido_por_primeira_linha_em_leituras_repetidas():
    cfg = SimpleNamespace(idioma_origem="en", confianca_minima=60, escala_ocr=1,
                          modo_imagem="auto")
    antigo = "The traveler entered the forest and discovered an ancient monument near the river"
    parcial = "The traveler entered the forest"
    pipeline = Pipeline(cfg, lambda: None, OCR(parcial), None, None)
    item = Item(antigo, "diálogos", "", (0, 0, 100, 30), None,
                Resultado(antigo, "O viajante entrou na floresta e descobriu um monumento antigo perto do rio", True))
    pipeline._visiveis["zona"] = [item]
    imagem_cinza = np.zeros((100, 100), dtype=np.int16)

    for numero in range(1, 9):
        pipeline._ler("zona", "diálogos", Image.new("RGB", (100, 100)), (0, 0), imagem_cinza)
        atual = pipeline._visiveis["zona"][0]
        assert atual.texto == antigo
        assert atual.res.traducao.startswith("O viajante entrou")
        assert atual.leituras_parciais == numero


def test_rotulo_curto_traduzido_sobrevive_a_uma_falha_ocr():
    cfg = SimpleNamespace(idioma_origem="en", confianca_minima=60, escala_ocr=1,
                          modo_imagem="auto")
    class OCRVazio:
        def reconhecer(self, *_):
            return Leitura([])

    pipeline = Pipeline(cfg, lambda: None, OCRVazio(), None, None)
    resultado = Resultado("OK", "Certo", True)
    item = Item("OK", "diálogos", "", (0, 0, 100, 30),
                ((0, 0, 100, 30), np.ones((30, 100), dtype=bool), np.ones(3000)), resultado)
    pipeline._visiveis["zona"] = [item]

    # A assinatura não encontra os pixels: simula um quadro com brilho/efeito.
    import nucleo.pipeline as modulo
    original_presente = modulo.presente
    modulo.presente = lambda *_: False
    try:
        pipeline._ler("zona", "diálogos", Image.new("RGB", (100, 100)), (0, 0),
                      np.zeros((100, 100), dtype=np.int16))
        atual = pipeline._visiveis["zona"][0]
        assert atual.texto == "OK"
        assert atual.falhas_ocr == 1
    finally:
        modulo.presente = original_presente


def test_dialogo_multilinha_menor_que_70_caracteres_preserva_bloco_completo():
    cfg = SimpleNamespace(idioma_origem="en", confianca_minima=60, escala_ocr=1,
                          modo_imagem="auto")
    completo = "But there's no Xmas energy at that place. What should we do...?"
    primeira_linha = "But there's no Xmas energy at that place."
    pipeline = Pipeline(cfg, lambda: None, OCR(primeira_linha), None, None)
    traducao = "Mas não há energia de Natal naquele lugar. O que devemos fazer...?"
    item = Item(completo, "diálogos", "", (0, 0, 100, 30), None,
                Resultado(completo, traducao, True))
    pipeline._visiveis["zona"] = [item]
    imagem_cinza = np.zeros((100, 100), dtype=np.int16)

    for _ in range(6):
        pipeline._ler("zona", "diálogos", Image.new("RGB", (100, 100)), (0, 0), imagem_cinza)
        atual = pipeline._visiveis["zona"][0]
        assert atual.texto == completo
        assert atual.res.traducao == traducao
