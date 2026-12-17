"""Toram PT-BR: tradutor de tela para o Toram Online."""
import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from interface.janela_principal import JanelaPrincipal
from interface.tema import ESCURO
from logs.registro import configurar_logs


def main() -> int:
    log = configurar_logs()
    app = QApplication(sys.argv)
    app.setStyleSheet(ESCURO)

    def erro_nao_tratado(tipo, valor, rastro):
        log.error("erro não tratado", exc_info=(tipo, valor, rastro))
        if QApplication.activeWindow() is None:
            return   # jogando: só registra, para não roubar o foco com um aviso
        QMessageBox.critical(None, "Toram PT-BR", f"Ocorreu um erro: {valor}")

    sys.excepthook = erro_nao_tratado
    janela = JanelaPrincipal()
    janela.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
