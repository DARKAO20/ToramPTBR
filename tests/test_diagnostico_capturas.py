from PIL import Image

from diagnostico.capturas import GravadorFalhasOCR


def test_gravador_salva_captura_local_e_limita_quantidade(tmp_path):
    gravador = GravadorFalhasOCR(tmp_path, limite=2, intervalo=0)
    img = Image.new("RGB", (40, 20), "white")
    assert gravador.registrar(img, "tela", "habilidades") is not None
    assert gravador.registrar(img, "tela2", "inventário") is not None
    assert gravador.registrar(img, "tela3", "diálogos") is not None
    assert len(list(tmp_path.glob("ocr_falha_*.png"))) == 2
    assert (tmp_path / "indice.jsonl").exists()


def test_gravador_aplica_intervalo_para_nao_repetir_mesma_falha(tmp_path):
    gravador = GravadorFalhasOCR(tmp_path, intervalo=60)
    img = Image.new("RGB", (40, 20), "black")
    assert gravador.registrar(img, "tela", "geral") is not None
    assert gravador.registrar(img, "tela", "geral") is None
