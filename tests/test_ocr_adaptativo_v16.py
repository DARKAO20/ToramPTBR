from PIL import Image, ImageDraw

from reconhecimento.ocr import Bloco, combinar_blocos_categoria, variantes_categoria


def test_variantes_categoria_preservam_escala_e_criam_leituras_complementares():
    imagem = Image.new("RGB", (240, 100), "#777777")
    ImageDraw.Draw(imagem).text((8, 20), "Item Description", fill="#d0d0d0")
    variantes = variantes_categoria(imagem, escala=2, categoria="inventário")
    assert len(variantes) == 2
    assert all(v.size == (480, 200) and v.mode == "L" for v in variantes)
    assert variantes[0].tobytes() != variantes[1].tobytes()


def test_combinacao_adaptativa_nao_duplica_texto_da_mesma_regiao():
    base = [Bloco("Flame Sword", 90, 10, 10, 120, 24)]
    variante = [Bloco("Flame Sword", 88, 11, 10, 119, 24),
                Bloco("Critical Rate +10%", 75, 10, 45, 160, 22)]
    resultado = combinar_blocos_categoria(base, [variante], "equipamentos")
    assert len(resultado) == 2
    assert resultado.categoria == "equipamentos"
    assert {b.texto for b in resultado} == {"Flame Sword", "Critical Rate +10%"}


def test_leitura_completa_de_maior_qualidade_substitui_fragmento():
    base = [Bloco("Critical Rate", 65, 10, 10, 100, 20)]
    variante = [[Bloco("Critical Rate +10%", 72, 10, 10, 130, 20)]]
    resultado = combinar_blocos_categoria(base, variante, "equipamentos")
    assert len(resultado) == 1
    assert resultado[0].texto == "Critical Rate +10%"
