from reconhecimento.categorias import classificar_categoria


def test_classifica_habilidades_por_pistas_fortes():
    assert classificar_categoria("Skill Tree Skill Points MP Cost") == "habilidades"


def test_classifica_inventario_sem_regiao_manual():
    assert classificar_categoria("Inventory Item List Use Item Storage") == "inventário"


def test_classifica_equipamentos():
    assert classificar_categoria("Equipment Weapon Additional Gear Refine") == "equipamentos"


def test_classifica_missoes():
    assert classificar_categoria("Quest List Quest Progress Rewards") == "missões"


def test_nao_adivinha_com_texto_generico_ou_ambíguo():
    assert classificar_categoria("Welcome to the world") == "geral"
    assert classificar_categoria("Item Quest Skill") == "geral"


def test_classificacao_ignora_maiusculas_e_espacos():
    assert classificar_categoria("  SKILL   TREE  / SKILL POINTS ") == "habilidades"


def test_leitura_preserva_categoria_detectada():
    from reconhecimento.ocr import Leitura
    leitura = Leitura([], [], "habilidades")
    assert leitura.categoria == "habilidades"
