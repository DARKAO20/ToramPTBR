import json
from pathlib import Path

from traducao.glossario import Glossario
from traducao.tradutor import Tradutor


class Banco:
    def buscar(self, chave):
        return None
    def guardar(self, chave, valor):
        pass


class Provedor:
    nome = 'teste'
    def __init__(self):
        self.chamadas = []
    def traduzir(self, texto, origem, destino):
        self.chamadas.append(texto)
        # Simula provedor: os termos protegidos são restaurados pelo glossário.
        return texto.replace('Can be processed into', 'Pode ser processado em') \
                    .replace('Restores', 'Restaura') \
                    .replace('Max Stack', 'Limite máximo')


def carregar():
    p = Path(__file__).parents[1] / 'assets' / 'glossario_toram.json'
    d = json.loads(p.read_text(encoding='utf-8'))
    return Glossario(d['preservar'], d['termos'], d['rotulos'])


def test_rotulos_comuns_do_inventario_sao_fixos():
    prov = Provedor()
    tradutor = Tradutor(prov, Banco(), carregar())
    assert tradutor.traduzir('Add a Slot', 'inventário').traducao == 'Adicionar espaço'
    assert tradutor.traduzir('Favorites', 'inventário').traducao == 'Favoritos'
    assert tradutor.traduzir('Equipped', 'inventário').traducao == 'Equipado'
    assert prov.chamadas == []


def test_descricoes_de_itens_preservam_numeros_e_termos():
    prov = Provedor()
    tradutor = Tradutor(prov, Banco(), carregar())
    r = tradutor.traduzir('Restores 11000 HP.', 'itens')
    assert r.traduzido
    assert r.traducao == 'Restaura 11000 HP.'


def test_limite_maximo_e_processamento_de_materiais():
    prov = Provedor()
    tradutor = Tradutor(prov, Banco(), carregar())
    a = tradutor.traduzir('Max Stack: (99)', 'itens')
    b = tradutor.traduzir('Can be processed into [Medicine]', 'itens')
    assert a.traducao == 'Limite máximo: (99)'
    assert b.traducao == 'Pode ser processado em [Medicine]'
