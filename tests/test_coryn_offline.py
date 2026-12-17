from banco.banco import Banco
from banco.coryn import SincronizadorCoryn, ErroCoryn
from traducao.glossario import Glossario
from traducao.tradutor import Tradutor


class ProvedorFalso:
    nome = "fake"
    def __init__(self): self.pedidos = []
    def traduzir(self, texto, origem, destino):
        self.pedidos.append(texto)
        return "PT:" + texto


class Resposta:
    def __init__(self, corpo): self.corpo = corpo
    def raise_for_status(self): pass
    def json(self): return self.corpo


class SessaoFake:
    def __init__(self): self.chamadas = []
    def get(self, url, params, timeout):
        self.chamadas.append((url, params, timeout))
        if "items.php" in url:
            if params["offset"] == 0:
                return Resposta({"success": True, "data": [{"id": 10, "name": "Flame Dragon Sword"}],
                                 "meta": {"total": 1, "limit": 100, "offset": 0}})
            return Resposta({"success": True, "data": [], "meta": {"total": 1}})
        return Resposta({"success": True, "data": [], "meta": {"total": 0}})


def test_importa_catalogo_coryn_e_pesquisa_offline(tmp_path):
    banco = Banco(tmp_path / "toram.db")
    resumo = SincronizadorCoryn(banco, sessao=SessaoFake()).sincronizar()
    assert resumo["itens"] == 1
    achados = banco.pesquisar_entidades("Flame")
    assert achados[0][2] == "Flame Dragon Sword"
    banco.fechar()


def test_traducao_aprendida_no_catalogo_nao_chama_provedor_de_novo(tmp_path):
    banco = Banco(tmp_path / "toram.db")
    banco.importar_entidades("itens", [{"id": 10, "name": "Flame Dragon Sword"}])
    provedor = ProvedorFalso()
    tradutor = Tradutor(provedor, banco, Glossario())
    primeira = tradutor.traduzir("Flame Dragon Sword")
    assert primeira.traduzido and provedor.pedidos == ["Flame Dragon Sword"]
    banco2 = banco.buscar_entidade("Flame Dragon Sword")
    assert banco2["traducao"] == "PT:Flame Dragon Sword"
    outro_provedor = ProvedorFalso()
    offline = Tradutor(outro_provedor, banco, Glossario(), usar_cache=False)
    segunda = offline.traduzir("Flame Dragon Sword")
    assert segunda.traduzido and segunda.origem == "coryn_local"
    assert segunda.traducao == "PT:Flame Dragon Sword"
    assert outro_provedor.pedidos == []
    banco.fechar()


def test_catalogo_local_funciona_sem_provedor(tmp_path):
    banco = Banco(tmp_path / "toram.db")
    banco.importar_entidades("monstros", [{"id": 22, "name": "Proto Leon"}])
    banco.guardar_traducao_entidade("monstros", "22", "Proto Leão")
    tradutor = Tradutor(None, banco, Glossario())
    resultado = tradutor.traduzir("Proto Leon")
    assert resultado.traduzido and resultado.traducao == "Proto Leão"
    banco.fechar()


def test_correcao_manual_tem_prioridade_e_funciona_offline(tmp_path):
    banco = Banco(tmp_path / "toram.db")
    banco.guardar_correcao("Sword Mastery", "Maestria com Espada")
    provedor = ProvedorFalso()
    tradutor = Tradutor(provedor, banco, Glossario(), usar_cache=False)
    resultado = tradutor.traduzir("sword mastery")
    assert resultado.traduzido
    assert resultado.traducao == "Maestria com Espada"
    assert resultado.origem == "correcao_usuario"
    assert provedor.pedidos == []
    banco.fechar()


def test_backup_preserva_correcoes_e_cache(tmp_path):
    banco = Banco(tmp_path / "toram.db")
    banco.guardar("chave", "tradução")
    banco.guardar_correcao("Skill", "Habilidade")
    destino = tmp_path / "backup.db"
    banco.fazer_backup(destino)
    copia = Banco(destino)
    assert copia.buscar("chave") == "tradução"
    assert copia.buscar_correcao("Skill")["traducao"] == "Habilidade"
    banco.fechar(); copia.fechar()
