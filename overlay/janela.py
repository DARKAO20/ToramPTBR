"""Janela flutuante transparente com as traduções."""
from __future__ import annotations

import html
import sys

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QLabel, QSizeGrip, QVBoxLayout, QWidget

from overlay.windows import sem_foco


def excluir_da_captura(widget: QWidget) -> bool:
    """Impede que a captura de tela enxergue a própria janela (Windows 10 2004+)."""
    if sys.platform != "win32":
        return False
    import ctypes
    from ctypes import wintypes

    return bool(ctypes.windll.user32.SetWindowDisplayAffinity(wintypes.HWND(int(widget.winId())), 0x11))


def retangulo_fisico(widget: QWidget) -> tuple[int, int, int, int] | None:
    """Retângulo em pixels reais da tela (para mascarar quando a exclusão falha)."""
    if sys.platform != "win32" or not widget.isVisible():
        return None
    import ctypes
    from ctypes import wintypes

    r = wintypes.RECT()
    ctypes.windll.user32.GetWindowRect(wintypes.HWND(int(widget.winId())), ctypes.byref(r))
    return r.left, r.top, r.right - r.left, r.bottom - r.top


class Overlay(QWidget):
    def __init__(self, cfg):
        super().__init__(None)
        self.cfg = cfg
        self._arrasto: QPoint | None = None
        self.itens = []
        self.excluida = False
        self.setWindowTitle("Toram PT-BR - Sobreposição")
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.texto = QLabel()
        self.texto.setWordWrap(True)
        self.texto.setTextFormat(Qt.RichText)
        self.texto.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.texto.setAttribute(Qt.WA_TransparentForMouseEvents)
        # evita que um texto longo aumente a janela sozinho
        self.texto.setMinimumSize(1, 1)
        self.alca = QSizeGrip(self)
        layout = QVBoxLayout(self)
        layout.addWidget(self.texto, 1)
        layout.addWidget(self.alca, 0, Qt.AlignRight | Qt.AlignBottom)
        self.setGeometry(*cfg.overlay_geometria)
        self.aplicar_config()

    def aplicar_config(self) -> None:
        visivel = self.isVisible()
        flags = (Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                 | Qt.WindowDoesNotAcceptFocus)
        if self.cfg.overlay_travado:
            flags |= Qt.WindowTransparentForInput
        self.setWindowFlags(flags)  # recria a janela nativa
        self.alca.setVisible(not self.cfg.overlay_travado)
        self.texto.setStyleSheet(f"color:{self.cfg.cor_texto}; font-size:{self.cfg.fonte_tamanho}pt;"
                                 f" font-family:'{self.cfg.fonte_nome}'; background:transparent;")
        self.mostrar_itens(self.itens)
        if visivel:
            self.show()
        self._preparar()

    def mostrar_itens(self, itens) -> None:
        self.itens = itens
        partes = []
        for r in itens:
            if not r.traduzido:
                partes.append(f"<p style='color:#ffc35c'>(sem tradução) {html.escape(r.original)}</p>")
                continue
            extra = (f"<br><span style='font-size:small;color:#9aa4b2'>{html.escape(r.original)}</span>"
                     if self.cfg.mostrar_original else "")
            partes.append(f"<p>{html.escape(r.traducao)}{extra}</p>")
        self.texto.setText("".join(partes) or "<p style='color:#9aa4b2'>Aguardando texto…</p>")

    def alternar_visibilidade(self) -> None:
        self.definir_visivel(not self.isVisible())

    def definir_visivel(self, visivel: bool) -> None:
        if visivel and not self.isVisible():
            self.show()
            self._preparar()
        elif not visivel:
            self.hide()

    def _preparar(self) -> None:
        """Nunca recebe foco (nem ao arrastar); click-through quando travada."""
        sem_foco(int(self.winId()), self.cfg.overlay_travado)
        self.excluida = excluir_da_captura(self)

    def guardar_geometria(self) -> None:
        g = self.geometry()
        self.cfg.overlay_geometria = [g.x(), g.y(), g.width(), g.height()]

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cor = QColor(self.cfg.cor_fundo)
        # alfa mínimo 1: com 0 o Windows não deixaria arrastar a janela
        cor.setAlpha(max(1, round(255 * self.cfg.opacidade_fundo / 100)))
        p.setBrush(cor)
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(self.rect(), 10, 10)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._arrasto = e.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self._arrasto is not None and e.buttons() & Qt.LeftButton:
            self.move(e.globalPosition().toPoint() - self._arrasto)

    def mouseReleaseEvent(self, _):
        self._arrasto = None
        self.guardar_geometria()
