from reconhecimento.ocr import texto_plausivel


def test_descarta_fragmentos_curto_isolados_da_tela_inteira():
    assert not texto_plausivel("CAS")
    assert not texto_plausivel("Sy")
    assert not texto_plausivel("- meu")


def test_preserva_frases_validas_e_palavras_curtas_conhecidas():
    assert texto_plausivel("Oh?! Look!")
    assert texto_plausivel("No!")
    assert texto_plausivel("I")
    assert texto_plausivel("HP")


def test_preserva_abreviacoes_e_valores_do_toram():
    assert texto_plausivel("x25")
    assert texto_plausivel("Lv5")
    assert texto_plausivel("ATK")
    assert texto_plausivel("MP Cost: 300")
