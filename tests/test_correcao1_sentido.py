"""Correção 1: frases com sentidos diferentes nunca são tratadas como a mesma."""
import pytest
from PIL import Image

from apoio import Provedor
from banco.banco import Banco
from configuracoes.config import Config
from nucleo.pipeline import Pipeline
from reconhecimento.ocr import Bloco
from traducao.glossario import Glossario
from traducao.tradutor import Tradutor, equivalente, perdeu_negacao

OPOSTOS = [
    ("You can trade this item with other players", "You cannot trade this item with other players"),
    ("This effect increases the damage that you receive from enemies",
     "This effect decreases the damage that you receive from enemies"),
    ("This equipment can be refined by the blacksmith", "This equipment can't be refined by the blacksmith"),
    ("The party leader is able to invite new members", "The party leader is unable to invite new members"),
    ("Damage dealt is raised while HP is above half", "Damage dealt is raised while HP is below half"),
    ("Raises attack of all party members nearby +10%", "Raises attack of all party members nearby -10%"),
    ("Do you want to accept this quest from the chief?", "Do you want to accept this quest from the chief."),
    ("Enable automatic item pickup for your character", "Disable automatic item pickup for your character"),
]


@pytest.mark.parametrize("a,b", OPOSTOS)
def test_sentidos_diferentes_nao_sao_equivalentes(a, b):
    assert not equivalente(a, b)


@pytest.mark.parametrize("a,b", [
    ("Talk to the chief.", "Talk to the chief"),
    ("Talk  to the   chief", "Talk to the chief"),
    ("The chief’s house", "The chief's house"),
])
def test_diferencas_apenas_tipograficas_sao_equivalentes(a, b):
    assert equivalente(a, b)


@pytest.mark.parametrize("a,b", OPOSTOS)
def test_tela_que_muda_de_sentido_recebe_nova_traducao(tmp_path, a, b):
    estado = {"texto": a, "cor": 0}

    class OCR:
        def reconhecer(self, *_):
            return [Bloco(estado["texto"], 95, 0, 0)]

    banco, prov, saidas = Banco(tmp_path / "a.db"), Provedor(), []
    p = Pipeline(Config(), lambda: (Image.new("RGB", (300, 200), (estado["cor"],) * 3), (0, 0), ""),
                 OCR(), Tradutor(prov, banco, Glossario(), origem="xx"), banco,
                 ao_atualizar=lambda itens: saidas.append([r.traducao for r in itens]))
    p.passo(), p.passo()
    estado.update(texto=b, cor=200)
    p.passo(), p.passo()
    assert prov.pedidos == [a, b]
    assert saidas[-1] == ["PT " + b]
    assert [] in saidas   # a tradução antiga saiu da tela antes da nova chegar


@pytest.mark.parametrize("original,errada", [
    ("You cannot trade this item", "Você pode trocar este item"),
    ("This can't be undone", "Isso pode ser desfeito"),
    ("Do not leave the party", "Saia do grupo"),
])
def test_recusa_traducao_que_perde_a_negacao(tmp_path, original, errada):
    banco = Banco(tmp_path / "n.db")
    t = Tradutor(Provedor(lambda _: errada), banco, Glossario())
    r = t.traduzir(original)
    assert not r.traduzido and r.traducao == original and "negação" in r.aviso


@pytest.mark.parametrize("original,boa", [
    ("You cannot trade this item", "Você não pode trocar este item"),
    ("This item cannot be sold", "É proibido vender este item"),
    ("It can't be done", "É impossível fazer isso"),
    ("Never give up", "Jamais desista"),
])
def test_aceita_formas_comuns_de_negacao(original, boa):
    assert not perdeu_negacao(original, boa, "en", "pt-BR")


def test_texto_antigo_some_quando_novo_ocupa_mesma_origem_sem_caixa(tmp_path):
    estado = {"texto": "Old description of the item", "cor": 0}

    class OCR:
        def reconhecer(self, *_):
            return [Bloco(estado["texto"], 95, 0, 0)]

    banco, prov, saidas = Banco(tmp_path / "troca.db"), Provedor(), []
    p = Pipeline(Config(), lambda: (Image.new("RGB", (300, 200), (estado["cor"],) * 3), (0, 0), ""),
                 OCR(), Tradutor(prov, banco, Glossario(), origem="xx"), banco,
                 ao_atualizar=lambda itens: saidas.append([r.traducao for r in itens]))
    p.passo(); p.passo()
    estado.update(texto="New description of the item", cor=200)
    p.passo(); p.passo()
    assert saidas[-1] == ["PT New description of the item"]
