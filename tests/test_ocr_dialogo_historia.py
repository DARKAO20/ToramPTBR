from PIL import Image
import pytesseract

from reconhecimento.ocr import MotorTesseract


def _dados(palavras, linhas):
    xs, ys, larguras, alturas = [], [], [], []
    x_atual = 10
    linha_atual = 0
    for palavra, linha in zip(palavras, linhas):
        if linha != linha_atual:
            linha_atual = linha
            x_atual = 10
        xs.append(x_atual)
        ys.append(8 + linha * 34)
        larguras.append(max(24, len(palavra) * 11))
        alturas.append(22)
        x_atual += larguras[-1] + 8
    n = len(palavras)
    return {"text": palavras, "conf": ["92"] * n, "left": xs, "top": ys,
            "width": larguras, "height": alturas}


def test_rele_dialogo_superior_e_reconstroi_linhas(monkeypatch):
    chamadas = {"n": 0}

    def fake_image_to_data(*args, **kwargs):
        chamadas["n"] += 1
        if chamadas["n"] == 1:  # OCR geral
            return _dados([], [])
        palavras = [
            "What", "you", "see", "up", "there", "is", "a", "huge", "rock", "mass", "in",
            "Movere", "forest.", "We're", "now", "above", "a", "smaller", "rock", "mass",
            "connected", "by", "a", "large", "rock", "pillar", "in", "the", "forest."
        ]
        linhas = [0] * 11 + [1] * 9 + [2] * 9
        return _dados(palavras, linhas)

    monkeypatch.setattr(pytesseract, "image_to_data", fake_image_to_data)
    motor = MotorTesseract()
    motor.caminho = "tesseract-simulado"
    tela = Image.new("RGB", (1648, 928), (20, 20, 20))
    blocos = motor.reconhecer(tela, "en", 65, 2, "auto", "geral")

    assert chamadas["n"] == 3  # geral + PSM 6 + PSM 4
    assert len(blocos) == 1
    assert "What you see" in blocos[0].texto
    assert "connected by a large rock pillar" in blocos[0].texto


def test_dialogo_de_historia_descarta_palavras_fora_da_caixa(monkeypatch):
    chamadas = {"n": 0}

    def fake_image_to_data(*args, **kwargs):
        chamadas["n"] += 1
        if chamadas["n"] == 1:  # OCR geral encontra ruído no cenário
            return _dados(["para", "esteja", "Mufongo"], [0, 1, 2])
        return _dados(["Oh!", "It's", "you", "Zianga!", "What's", "up?"], [0] * 6)

    monkeypatch.setattr(pytesseract, "image_to_data", fake_image_to_data)
    motor = MotorTesseract()
    motor.caminho = "tesseract-simulado"
    tela = Image.new("RGB", (1920, 1080), (20, 20, 20))
    blocos = motor.reconhecer(tela, "en", 65, 2, "auto", "geral")

    textos = [b.texto for b in blocos]
    assert any("Oh! It's you Zianga! What's up?" in t for t in textos)
    assert not any(t in ("para", "esteja") for t in textos)
    assert all(b.y < 300 for b in blocos)
