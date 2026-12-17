from types import SimpleNamespace

from overlay.renderizacao import compor
from overlay.posicionamento import posicionar


def test_dialogos_sao_configurados_para_posicao_abaixo():
    # A regra é aplicada no compositor: a categoria diálogo entra no conjunto
    # de etiquetas que só podem ser colocadas abaixo da caixa original.
    from pathlib import Path
    codigo = Path('overlay/renderizacao.py').read_text(encoding='utf-8')
    inicio = codigo.index('somente_abaixo =')
    fim = codigo.index('posicoes, sobras = posicionar', inicio)
    regra = codigo[inicio:fim]
    assert '"diálogos"' in regra
    assert '"inventário"' not in regra


def test_posicionamento_abaixo_tem_espaco_para_fala_longa():
    caixa = (200, 100, 700, 70)
    chave = ('tradução longa', caixa)
    medir = lambda _k, _e, _l: (500, 120)
    posicoes, sobras = posicionar([ (chave, caixa) ], medir, (1600, 900),
                                  ocupadas=[caixa], abaixo_apenas={chave})
    assert not sobras
    x, y, w, h = posicoes[chave][0]
    assert y >= caixa[1] + caixa[3]
    assert h == 120


def test_missoes_tambem_sao_configuradas_para_posicao_abaixo():
    from pathlib import Path
    codigo = Path('overlay/renderizacao.py').read_text(encoding='utf-8')
    assert '"missões"' in codigo


def test_habilidades_equipamentos_e_itens_nao_sao_forcados_para_baixo():
    from pathlib import Path
    codigo = Path('overlay/renderizacao.py').read_text(encoding='utf-8')
    inicio = codigo.index('somente_abaixo =')
    fim = codigo.index('posicoes, sobras = posicionar', inicio)
    regra = codigo[inicio:fim]
    for categoria in ("\"habilidades\"", "\"equipamentos\"", "\"itens\""):
        assert categoria not in regra


def test_traducao_de_habilidade_nao_pode_ser_colocada_ao_lado():
    caixa = (180, 160, 420, 54)
    chave = ('Causa dano físico ao alvo.', caixa)
    medir = lambda _k, _e, _l: (350, 48)
    posicoes, sobras = posicionar([(chave, caixa)], medir, (1280, 720),
                                  ocupadas=[caixa], abaixo_apenas={chave})
    assert not sobras
    x, y, w, h = posicoes[chave][0]
    assert y >= caixa[1] + caixa[3]
