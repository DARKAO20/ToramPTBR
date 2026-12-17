from banco.banco import Banco
from traducao.glossario import Glossario
from traducao.tradutor import Tradutor
from apoio import Provedor


def test_mesmo_termo_pode_ter_correcao_por_categoria(tmp_path):
    banco = Banco(tmp_path / "contexto.db")
    banco.guardar_correcao("Charge", "Carga", "habilidades")
    banco.guardar_correcao("Charge", "Cobrar", "itens")
    tradutor = Tradutor(Provedor(), banco, Glossario())
    assert tradutor.traduzir("Charge", "habilidades").traducao == "Carga"
    assert tradutor.traduzir("Charge", "itens").traducao == "Cobrar"
    assert banco.buscar_correcao("Charge", "menus") is None
    banco.fechar()


def test_correcao_geral_e_fallback_de_categoria(tmp_path):
    banco = Banco(tmp_path / "geral.db")
    banco.guardar_correcao("Critical Rate", "Taxa crítica", "geral")
    assert banco.buscar_correcao("Critical Rate", "equipamentos")["traducao"] == "Taxa crítica"
    banco.fechar()


def test_backup_rotativo_conserva_apenas_quantidade_configurada(tmp_path):
    banco = Banco(tmp_path / "principal.db")
    pasta = tmp_path / "backups"
    caminhos = [banco.fazer_backup_rotativo(pasta, manter=2) for _ in range(4)]
    assert len(list(pasta.glob("toram-*.db"))) <= 2
    assert all(__import__('pathlib').Path(c).exists() for c in caminhos[-2:])
    banco.fechar()


def test_migra_correcoes_antigas_para_categoria_geral(tmp_path):
    import sqlite3
    caminho = tmp_path / "antigo.db"
    db = sqlite3.connect(caminho)
    db.execute("CREATE TABLE correcoes (chave TEXT PRIMARY KEY, original TEXT NOT NULL, traducao TEXT NOT NULL, categoria TEXT NOT NULL DEFAULT 'geral', atualizado REAL NOT NULL)")
    db.execute("INSERT INTO correcoes VALUES(?,?,?,?,?)", ("hard hit", "Hard Hit", "Golpe Pesado", "geral", 1.0))
    db.commit(); db.close()
    banco = Banco(caminho)
    assert banco.buscar_correcao("Hard Hit", "habilidades")["traducao"] == "Golpe Pesado"
    banco.fechar()
