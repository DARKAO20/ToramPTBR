import json

import pytest

from banco.banco import Banco


def novo_banco(tmp_path):
    tmp_path.mkdir(parents=True, exist_ok=True)
    return Banco(tmp_path / "toram.sqlite3")


def test_exporta_e_importa_correcoes_sem_perder_local(tmp_path):
    banco_a = novo_banco(tmp_path / "a")
    banco_b = novo_banco(tmp_path / "b")
    banco_a.guardar_correcao("Hard Hit", "Golpe Pesado", "habilidades")
    banco_a.guardar_correcao("Critical Rate", "Taxa Crítica", "equipamentos")
    banco_b.guardar_correcao("MP Cost", "Custo de PM", "habilidades")

    arquivo = tmp_path / "pacote.json"
    assert banco_a.exportar_pacote_correcoes(arquivo) == 2
    assert banco_b.importar_pacote_correcoes(arquivo) == 2

    assert banco_b.buscar_correcao("Hard Hit")["traducao"] == "Golpe Pesado"
    assert banco_b.buscar_correcao("Critical Rate")["categoria"] == "equipamentos"
    assert banco_b.buscar_correcao("MP Cost")["traducao"] == "Custo de PM"


def test_importacao_rejeita_pacote_invalido_sem_alterar_banco(tmp_path):
    banco = novo_banco(tmp_path / "db")
    banco.guardar_correcao("Hard Hit", "Golpe Pesado")
    arquivo = tmp_path / "ruim.json"
    arquivo.write_text(json.dumps({"formato": "outro", "versao": 1, "correcoes": []}), encoding="utf-8")

    with pytest.raises(ValueError):
        banco.importar_pacote_correcoes(arquivo)
    assert banco.buscar_correcao("Hard Hit")["traducao"] == "Golpe Pesado"
    assert banco.buscar_correcao("New Text") is None


def test_importacao_rejeita_linha_invalida_sem_importacao_parcial(tmp_path):
    banco = novo_banco(tmp_path / "db")
    arquivo = tmp_path / "parcial.json"
    arquivo.write_text(json.dumps({
        "formato": "ToramPTBR-correcoes", "versao": 1,
        "correcoes": [
            {"original": "Hard Hit", "traducao": "Golpe Pesado", "categoria": "habilidades"},
            {"original": "Broken", "traducao": 4, "categoria": "geral"},
        ],
    }), encoding="utf-8")

    with pytest.raises(ValueError):
        banco.importar_pacote_correcoes(arquivo)
    assert banco.buscar_correcao("Hard Hit") is None


def test_sugestoes_de_correcao_sao_apenas_sugestoes_e_nao_aplicam_traducao(tmp_path):
    banco = novo_banco(tmp_path / "db")
    banco.guardar_correcao("Critical Rate", "Taxa Crítica", "equipamentos")
    sugestoes = banco.sugerir_correcao("Critcal Rate")
    assert sugestoes
    assert sugestoes[0]["original"] == "Critical Rate"
    assert sugestoes[0]["similaridade"] >= 0.88
    # A consulta exata continua sem retornar correção para a grafia incorreta.
    assert banco.buscar_correcao("Critcal Rate") is None

