"""Posicionamento das traduções: perto, sem cobrir, estável."""
import random

import pytest
from PIL import Image, ImageDraw

from overlay.coordenadas import fisico_para_logico
from overlay.posicionamento import cruza, distancia, mapa_detalhe, posicionar

TELA = (800, 600)


def medir(w=120, h=24):
    return lambda chave, escala, lmax: (int(w * escala), int(h * escala))


def um(caixa, ocupadas=(), tamanho=TELA, **kw):
    return posicionar([("a", caixa)], medir(), tamanho, [caixa, *ocupadas], **kw)


def test_primeira_escolha_e_logo_abaixo():
    r = um((100, 100, 120, 20))[0]["a"][0]
    assert r[1] >= 120 and r[1] - 120 <= 5 and r[0] == 100


def test_com_texto_abaixo_vai_para_o_lado():
    caixa = (100, 100, 120, 20)
    r = um(caixa, [(0, 122, 800, 300)])[0]["a"][0]
    assert r[0] >= 220 and not cruza(r, (0, 122, 800, 300))


@pytest.mark.parametrize("caixa", [(0, 0, 120, 20), (680, 580, 120, 20), (0, 580, 90, 20), (700, 0, 100, 20)])
def test_nos_cantos_fica_dentro_da_tela(caixa):
    x, y, w, h = um(caixa)[0]["a"][0]
    assert x >= 0 and y >= 0 and x + w <= 800 and y + h <= 600


def test_sem_espaco_vai_para_a_lista_de_sobras():
    cheio = [(0, 0, 800, 99), (0, 121, 800, 479), (0, 99, 99, 22), (221, 99, 579, 22)]
    colocados, sobras = um((100, 100, 120, 20), cheio)
    assert colocados == {} and sobras == ["a"]


def test_muitas_caixas_aleatorias_sem_nenhuma_sobreposicao():
    for semente in range(30):
        r = random.Random(semente)
        caixas = []
        while len(caixas) < 25:
            c = (r.randrange(0, 700), r.randrange(0, 570), r.randrange(40, 100), r.randrange(12, 24))
            if not any(cruza(c, o) for o in caixas):
                caixas.append(c)
        colocados, sobras = posicionar(list(enumerate(caixas)), medir(90, 18), TELA, caixas)
        assert len(colocados) + len(sobras) == 25 and colocados
        rets = [(k, v[0]) for k, v in colocados.items()]
        for k, ret in rets:
            assert not any(cruza(ret, c) for c in caixas)
            assert not any(cruza(ret, o) for j, o in rets if j != k)
            assert distancia(caixas[k], ret) <= 92 and ret[0] + ret[2] <= 800 and ret[1] + ret[3] <= 600


def test_nao_cobre_icone_que_o_ocr_nao_leu():
    img = Image.new("RGB", TELA, (30, 30, 40))
    d = ImageDraw.Draw(img)
    for x in range(90, 260, 8):      # fileira de ícones logo abaixo do texto
        d.rectangle([x, 124, x + 4, 160], fill="white")
    r = um((100, 100, 120, 20), integral=mapa_detalhe(img))[0]["a"][0]
    assert not cruza(r, (90, 124, 174, 36))


def test_etiqueta_ja_colocada_nao_pula_quando_chega_outra():
    caixas = [(100, 100, 120, 20), (100, 150, 120, 20)]
    primeiro = posicionar([("b", caixas[1])], medir(), TELA, caixas)[0]
    depois = posicionar(list(zip("ab", caixas)), medir(), TELA, caixas, anteriores=primeiro)[0]
    assert depois["b"] == primeiro["b"] and not cruza(depois["a"][0], depois["b"][0])


@pytest.mark.parametrize("escala", [1.0, 1.25, 1.5, 2.0])
def test_conversao_de_escala_do_windows(escala):
    telas = [(0, 0, round(1920 / escala), round(1080 / escala), escala)]
    logico, e = fisico_para_logico((300, 150, 1280, 720), telas)
    assert e == escala and logico == tuple(round(v / escala) for v in (300, 150, 1280, 720))


def test_conversao_no_segundo_monitor():
    telas = [(0, 0, 1920, 1080, 1.0), (1920, 0, 1280, 720, 1.5)]
    assert fisico_para_logico((2070, 150, 600, 300), telas) == ((2020, 100, 400, 200), 1.5)


def test_em_lista_apertada_prefere_o_lado_para_nao_confundir():
    de_cima, de_baixo = (100, 100, 60, 18), (100, 146, 60, 18)
    r = posicionar([("a", de_cima)], medir(100, 22), TELA, [de_cima, de_baixo])[0]["a"][0]
    assert distancia(de_cima, r) < distancia(de_baixo, r) - 3 and r[0] >= 160


def test_modo_abaixo_apenas_nao_coloca_etiqueta_ao_lado():
    caixa = (100, 100, 120, 20)
    colocados, sobras = posicionar([("a", caixa)], medir(100, 18), TELA,
                                  [caixa], abaixo_apenas={"a"})
    assert "a" in colocados and not sobras
    x, y, w, h = colocados["a"][0]
    assert y >= caixa[1] + caixa[3] and x >= caixa[0] - w


def test_modo_abaixo_apenas_manda_para_painel_se_nao_houver_espaco():
    caixa = (100, 100, 120, 20)
    ocupadas = [caixa, (0, 123, 800, 477)]
    colocados, sobras = posicionar([("a", caixa)], medir(100, 18), TELA,
                                  ocupadas, abaixo_apenas={"a"})
    assert colocados == {} and sobras == ["a"]
