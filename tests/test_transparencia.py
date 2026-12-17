"""Transparência das etiquetas, conferida pixel a pixel na imagem RGBA exibida."""
import numpy as np
import pytest
from PIL import Image

from configuracoes.config import Config
from overlay.posicionamento import cruza
from overlay.renderizacao import compor
from overlay.windows import (WS_EX_LAYERED, WS_EX_NOACTIVATE, WS_EX_TRANSPARENT, estilo_estendido)
from traducao.tradutor import Resultado

TAM = (800, 400)


def item(texto="Fale com o chefe da aldeia", caixa=(100, 100, 260, 20), traduzido=True):
    return Resultado("Talk to the village chief", texto, traduzido, caixa=caixa)


def desenhar(itens, **cfg):
    camada, pos, sobras = compor(TAM, itens, [i.caixa for i in itens], Config(fonte_nome="DejaVu Sans", **cfg))
    return np.asarray(camada), pos, sobras


def test_fora_das_etiquetas_e_totalmente_transparente():
    a, pos, _ = desenhar([item(), item("Mochila cheia", (100, 250, 120, 20))])
    fora = np.ones(a.shape[:2], bool)
    for (x, y, w, h), _, _ in pos.values():
        fora[y:y + h, x:x + w] = False
    assert len(pos) == 2 and a[..., 3][fora].max() == 0


def test_o_texto_original_continua_descoberto():
    a, _, _ = desenhar([item()])
    assert a[100:120, 100:360, 3].max() == 0


@pytest.mark.parametrize("opacidade", [0, 40, 75, 100])
def test_opacidade_do_fundo(opacidade):
    a, pos, _ = desenhar([item()], opacidade_fundo=opacidade)
    (x, y, w, h), _, _ = next(iter(pos.values()))
    assert abs(int(a[y + h // 2, x + 2, 3]) - round(255 * opacidade / 100)) <= 1


def test_com_fundo_invisivel_o_texto_continua_visivel():
    a, _, _ = desenhar([item()], opacidade_fundo=0)
    assert a[..., 3].max() == 255 and 0 < (a[..., 3] > 0).sum() < 260 * 60


def test_opacidade_do_texto():
    a, _, _ = desenhar([item()], opacidade_fundo=0, opacidade_texto=50)
    assert 120 <= a[..., 3].max() <= 200 and a[..., 3].max() < 255


def test_cor_tamanho_e_fonte_sao_aplicados():
    a, pos, _ = desenhar([item()], cor_texto="#00ff00")
    assert ((a[..., 1] > 240) & (a[..., 0] < 20) & (a[..., 3] > 240)).sum() > 100
    pequeno = next(iter(desenhar([item()], fonte_tamanho=10)[1].values()))[0]
    grande = next(iter(desenhar([item()], fonte_tamanho=22)[1].values()))[0]
    assert grande[3] > pequeno[3] and grande[2] * grande[3] > pequeno[2] * pequeno[3]


def test_sem_traducao_nao_desenha_nada():
    a, pos, sobras = desenhar([item(traduzido=False)])
    assert not pos and not sobras and a[..., 3].max() == 0


def test_area_protegida_nunca_e_coberta():
    barra = (80, 121, 400, 60)
    _, pos, _ = compor(TAM, [item()], [item().caixa], Config(fonte_nome="DejaVu Sans"), protegidas=[barra])
    assert not cruza(next(iter(pos.values()))[0], barra)


def test_estilos_do_windows():
    travada, livre = estilo_estendido(0x40000, True), estilo_estendido(0x40020, False)
    for e in (travada, livre):
        assert e & WS_EX_NOACTIVATE and e & WS_EX_LAYERED and not e & 0x40000
    assert travada & WS_EX_TRANSPARENT and not livre & WS_EX_TRANSPARENT


def test_etiqueta_nao_repete_o_numero_ja_visivel_no_jogo():
    r = item("Couro de fera  x112")
    r.etiqueta = "Couro de fera"
    _, pos, _ = desenhar([r])
    assert [chave[0] for chave in pos] == ["Couro de fera"]
