from pathlib import Path
import shutil

import pytest
from PIL import Image

from reconhecimento.categorias import classificar_categoria
from reconhecimento.ocr import Bloco, combinar_blocos_missoes, MotorTesseract


def test_tela_quest_com_goal_e_description_e_classificada_como_missoes():
    texto = "Quest The Survived Soldiers Goal Find Tenert Description Check Goals Abandon Quest"
    assert classificar_categoria(texto) == "missões"


def test_blocos_de_regioes_da_missao_nao_sao_unidos_numa_frase():
    leituras = [
        [],
        [Bloco("[Goal]", 95, 10, 10, 60, 20), Bloco("Find Tenert.", 92, 10, 35, 130, 22)],
        [Bloco("[Description]", 95, 10, 70, 130, 20),
         Bloco("You rescued Libera and Virgo from the ice cage!", 90, 10, 95, 400, 25)],
    ]
    resultado = combinar_blocos_missoes(leituras)
    assert resultado.categoria == "missões"
    assert "[Goal] Find Tenert." in [b.texto for b in resultado]
    assert "[Description] You rescued Libera and Virgo from the ice cage!" in [b.texto for b in resultado]


def test_captura_real_da_janela_de_missao_reconhece_objetivo_e_descricao():
    if not shutil.which("tesseract"):
        pytest.skip("Tesseract não instalado")
    captura = Path(__file__).parent / "fixtures" / "quest_details_sample.webp"
    imagem = Image.open(captura).convert("RGB")
    blocos = MotorTesseract().reconhecer(imagem, confianca_minima=45, escala=2.0, categoria="geral")
    texto = " ".join(b.texto for b in blocos).casefold()
    assert blocos.categoria == "missões"
    assert "find tenert" in texto
    assert "you rescued libera and virgo" in texto
    assert "but tenert is missing" in texto
    assert "let's go find and save him" in texto


def test_glossario_tem_traducoes_offline_da_captura_de_missao():
    import json
    glossario = json.loads((Path(__file__).parents[1] / "assets" / "glossario_toram.json").read_text(encoding="utf-8"))
    rotulos = glossario["rotulos"]
    assert rotulos["Find Tenert."] == "Encontre Tenert."
    assert rotulos["You rescued Libera and Virgo from the ice cage!"] == "Você resgatou Libera e Virgo da jaula de gelo!"
    assert rotulos["Abandon Quest"] == "Abandonar missão"



def test_objetivo_e_descricao_sao_agrupados_em_blocos_unicos():
    leituras = [
        [],
        [Bloco("[Goal]", 95, 10, 10, 60, 20), Bloco("Find Tenert.", 92, 10, 35, 130, 22)],
        [Bloco("[Description]", 95, 10, 10, 130, 20),
         Bloco("You rescued Libera and Virgo from the ice cage!", 90, 10, 40, 400, 24),
         Bloco("But Tenert is missing after chasing the monsters.", 91, 10, 70, 420, 24),
         Bloco("Let's go find and save him!", 92, 10, 100, 300, 24)],
    ]
    resultado = combinar_blocos_missoes(leituras)
    assert "[Goal] Find Tenert." in [b.texto for b in resultado]
    descricao = next(b for b in resultado if b.texto.startswith("[Description]"))
    assert descricao.texto == (
        "[Description] You rescued Libera and Virgo from the ice cage! "
        "But Tenert is missing after chasing the monsters. "
        "Let's go find and save him!")
    assert descricao.y == 10
    assert descricao.altura == 114
