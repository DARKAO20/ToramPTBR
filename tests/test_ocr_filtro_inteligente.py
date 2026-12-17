import pytest

from reconhecimento.ocr import montar_blocos, texto_curto_valido


def dados(palavras):
    # palavras: (texto, x, y, largura)
    n = len(palavras)
    return {
        "text": [p[0] for p in palavras],
        "conf": ["95"] * n,
        "left": [p[1] for p in palavras],
        "top": [p[2] for p in palavras],
        "width": [p[3] for p in palavras],
        "height": [24] * n,
    }


@pytest.mark.parametrize("ruido", ["CAS", "Sy", "meu"])
def test_descarta_fragmentos_curto_isolados(ruido):
    assert not texto_curto_valido(ruido)
    leitura = montar_blocos(dados([(ruido, 20, 20, 40)]), 65)
    assert leitura == []


@pytest.mark.parametrize("rotulo", ["HP", "MP", "ATK", "DEF", "EXP", "Lv", "Buy", "Use", "OK"])
def test_preserva_abreviacoes_e_rotulos_validos(rotulo):
    assert texto_curto_valido(rotulo)
    leitura = montar_blocos(dados([(rotulo, 20, 20, 40)]), 65)
    assert [b.texto for b in leitura] == [rotulo]


def test_preserva_frases_com_palavras_curta_e_pronome_i():
    leitura = montar_blocos(dados([("I", 20, 20, 8), ("can", 38, 20, 40)]), 65)
    assert [b.texto for b in leitura] == ["I can"]


def test_nao_descarta_palavra_maior_que_tres_letras():
    leitura = montar_blocos(dados([("Look", 20, 20, 45)]), 65)
    assert [b.texto for b in leitura] == ["Look"]


def test_sem_regioes_configuradas_usa_tela_inteira():
    from PIL import Image
    from captura.regioes import recortes

    tela = Image.new("RGB", (1280, 720), "black")
    zonas = recortes(tela, [])
    assert len(zonas) == 1
    assert zonas[0][0:2] == ("tela", "geral")
    assert zonas[0][2].size == (1280, 720)

@pytest.mark.parametrize("ruido", ["Lage,", "xpto.", "Rge,"])
def test_descarta_palavra_curta_isolada_com_pontuacao_suspeita(ruido):
    assert not texto_curto_valido(ruido)
    leitura = montar_blocos(dados([(ruido, 20, 20, 45)]), 65)
    assert leitura == []


@pytest.mark.parametrize("fala", ["Look!", "Wait,", "Hello,"])
def test_preserva_falas_curta_com_pontuacao(fala):
    assert texto_curto_valido(fala)
    leitura = montar_blocos(dados([(fala, 20, 20, 45)]), 65)
    assert [b.texto for b in leitura] == [fala]
