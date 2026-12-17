import json
from pathlib import Path


def test_glossario_expandido_cobre_as_telas_principais():
    dados = json.loads((Path(__file__).parents[1] / 'assets' / 'glossario_toram.json').read_text(encoding='utf-8'))
    termos = dados['termos']
    rotulos = dados['rotulos']
    esperados = {
        'Skill Effect': 'Efeito da habilidade',
        'MP Cost': 'Custo de MP',
        'Weapon': 'Arma',
        'Potential': 'Potencial',
        'Quest Objective': 'Objetivo da missão',
        'Required Materials': 'Materiais necessários',
        'Success Rate': 'Taxa de sucesso',
        'Party Invitation': 'Convite para grupo',
    }
    for original, traducao in esperados.items():
        assert termos.get(original) == traducao
    assert rotulos['Skill List'] == 'Lista de habilidades'
    assert rotulos['Quest Progress'] == 'Progresso da missão'
