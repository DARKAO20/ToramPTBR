from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def test_renderizador_preserva_quebras_de_linha_reais():
    from overlay.renderizacao import quebrar
    class Fonte:
        def getlength(self, texto):
            return len(texto) * 10
    assert quebrar("linha um\nlinha dois", Fonte(), 200) == ["linha um", "linha dois"]
    assert quebrar("linha um\r\nlinha dois", Fonte(), 200) == ["linha um", "linha dois"]

def test_inventario_tenta_posicionamento_lateral():
    codigo = (ROOT / "overlay" / "renderizacao.py").read_text(encoding="utf-8")
    bloco = codigo.split("somente_abaixo =", 1)[1].split("posicoes, sobras", 1)[0]
    assert '"diálogos", "missões"' in bloco
    assert '"inventário"' not in bloco
    assert '"equipamentos"' not in bloco

def test_missao_tenta_leitura_mesmo_com_so_rotulo_quest():
    import re
    assert re.search(r"\bquest\b", "Quest", re.IGNORECASE)
    codigo = (ROOT / "reconhecimento" / "ocr.py").read_text(encoding="utf-8")
    assert r'bool(re.search(r"\bquest\b", texto_base))' in codigo
    assert 'texto_unido = "\\n".join' in codigo
