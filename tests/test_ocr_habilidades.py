from PIL import Image, ImageDraw

from reconhecimento.categorias import classificar_categoria
from reconhecimento.ocr import Bloco, combinar_blocos_habilidades, variantes_habilidades


def test_cabecalho_skill_ativa_categoria_habilidades():
    assert classificar_categoria("Skill") == "habilidades"
    assert classificar_categoria("Skills") == "habilidades"


def test_complementa_nome_com_descricao_sem_duplicar_titulo():
    nome = Bloco("Hard Hit", 94, 30, 20, 110, 24)
    descricao = Bloco("Deal physical damage to the target.", 73, 30, 55, 260, 35)
    nome_repetido = Bloco("Hard Hit", 91, 31, 21, 109, 23)

    resultado = combinar_blocos_habilidades([nome], [[nome_repetido, descricao]])

    assert [b.texto for b in resultado] == ["Hard Hit", "Deal physical damage to the target."]
    assert resultado.categoria == "habilidades"


def test_variantes_de_habilidades_preservam_dimensoes_em_escala():
    img = Image.new("RGB", (240, 100), "#777777")
    draw = ImageDraw.Draw(img)
    draw.text((10, 20), "Skill description", fill="#d0d0d0")

    variantes = variantes_habilidades(img, escala=2.0)

    assert len(variantes) == 3
    assert all(v.size == (480, 200) for v in variantes)
    assert all(v.mode == "L" for v in variantes)


def test_variante_nitidificada_fica_disponivel_para_descricoes_pequenas():
    img = Image.new("RGB", (160, 70), "#777777")
    draw = ImageDraw.Draw(img)
    draw.text((8, 18), "Skill effect", fill="#c8c8c8")
    variantes = variantes_habilidades(img, escala=1.5)
    # A segunda variante é a versão com nitidez reforçada, distinta da base.
    assert len(variantes) == 3
    assert variantes[1].size == (240, 105)
    assert variantes[1].tobytes() != variantes[0].tobytes()
