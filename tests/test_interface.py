"""Roda onde o PySide6 estiver instalado (sem abrir janelas reais)."""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")


def test_janela_abre_aplica_opcoes_e_fecha():
    from PySide6.QtWidgets import QApplication

    from interface.janela_principal import JanelaPrincipal
    from traducao.tradutor import Resultado

    app = QApplication.instance() or QApplication([])
    j = JanelaPrincipal()
    j.show()
    j.fonte.setValue(20)
    j.travado.setChecked(True)
    j.overlay.alternar_visibilidade()
    j.overlay.mostrar_itens([Resultado("<a>", "olá", True), Resultado("x", "x", False)])
    app.processEvents()
    assert "olá" in j.overlay.texto.text() and j.cfg.fonte_tamanho == 20
    assert j.b_iniciar.isEnabled() and not j.b_parar.isEnabled()
    j.travado.setChecked(False)
    cena = __import__("nucleo.pipeline", fromlist=["Cena"]).Cena(
        [Resultado("Open", "Abrir", True, caixa=(50, 50, 60, 20))], [(50, 50, 60, 20)],
        origem=(0, 0), tamanho=(640, 480))
    assert j.camada.mostrar_cena(cena) == [] and j.camada.isVisible() and len(j.camada.posicoes) == 1
    app.processEvents()
    j.camada.limpar()
    j.close()
