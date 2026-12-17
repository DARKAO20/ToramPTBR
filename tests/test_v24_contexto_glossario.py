import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def test_glossario_v24_contem_termos_das_capturas():
    data = json.loads((ROOT / "assets" / "glossario_toram.json").read_text(encoding="utf-8"))
    termos = data["termos"]
    assert termos["Holy Stone"] == "Pedra Sagrada"
    assert termos["Item Search"] == "Busca de itens"
    assert termos["Tomte Pavilion: Entrance"] == "Pavilhão Tomte: Entrada"
    assert termos["Staff"] == "Cajado"
    assert termos["Magic Device"] == "Dispositivo Mágico"
    assert "Lefina" in data["preservar"]
    assert "Santabby" in data["preservar"]

def test_filtro_de_caminhos_windows_esta_integrado():
    codigo = (ROOT / "reconhecimento" / "ocr.py").read_text(encoding="utf-8")
    assert "texto_normalizado" in codigo
    assert "program files" in codigo.lower()
    assert "https?://" in codigo
