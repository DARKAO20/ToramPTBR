import json
from pathlib import Path

from reconhecimento.categorias import classificar_categoria
from traducao.glossario import Glossario
from traducao.tradutor import Tradutor


class Banco:
    def buscar(self, chave):
        return None

    def guardar(self, chave, valor):
        pass


class Provedor:
    nome = "teste"

    def traduzir(self, texto, origem, destino):
        # O glossário deve proteger estes termos antes de chegar ao provedor.
        return texto


def carregar_glossario():
    caminho = Path(__file__).parents[1] / "assets" / "glossario_toram.json"
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    return Glossario(
        dados.get("preservar", []), dados.get("termos"), dados.get("rotulos"),
        dados.get("termos_por_categoria"),
    )


def test_tela_de_equipamento_classificada_por_assinaturas_da_interface():
    texto = "Bone Blade Two-Handed Sword ATK 72 Untradable Wind Element Base ATK Refine Slot"
    assert classificar_categoria(texto) == "equipamentos"


def test_glossario_de_equipamentos_e_habilidades():
    tradutor = Tradutor(Provedor(), Banco(), carregar_glossario())
    assert tradutor.traduzir("Two-Handed Sword", "equipamentos").traducao == "Espada de duas mãos"
    assert tradutor.traduzir("Untradable", "equipamentos").traducao == "Não negociável"
    assert tradutor.traduzir("Wind Element", "equipamentos").traducao == "Elemento Vento"
    assert tradutor.traduzir("Base ATK", "equipamentos").traducao == "ATK base"
    assert tradutor.traduzir("Skill Points Left", "habilidades").traducao == "Pontos de habilidade restantes"
    assert tradutor.traduzir("Flinch", "habilidades").traducao == "Recuo"


def test_rotulos_de_selecao_de_arma_e_missoes():
    tradutor = Tradutor(Provedor(), Banco(), carregar_glossario())
    assert tradutor.traduzir("Unequip", "equipamentos").traducao == "Desequipar"
    assert tradutor.traduzir("View Details", "missões").traducao == "Ver detalhes"
    assert tradutor.traduzir("Check Goals", "missões").traducao == "Ver objetivos"
