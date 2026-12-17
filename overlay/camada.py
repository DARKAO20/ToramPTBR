"""Camada transparente sobre o jogo: exibe as etiquetas, sem foco e sem receber cliques."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtWidgets import QWidget

from overlay.coordenadas import fisico_para_logico
from overlay.janela import excluir_da_captura
from overlay.renderizacao import compor
from overlay.windows import sem_foco


class CamadaProxima(QWidget):
    def __init__(self, cfg):
        super().__init__(None)
        self.cfg = cfg
        self.imagem: QImage | None = None
        self.posicoes: dict = {}
        self.areas: list = []       # etiquetas em pixels reais da tela
        self.excluida = False
        self.setWindowTitle("Toram PT-BR - Traduções")
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                            | Qt.WindowDoesNotAcceptFocus | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)

    def mostrar_cena(self, cena, protegidas=()) -> list:
        """Desenha a cena e devolve as traduções que não couberam."""
        telas = [(g.x(), g.y(), g.width(), g.height(), s.devicePixelRatio())
                 for s in QGuiApplication.screens() for g in (s.geometry(),)]
        ox, oy = cena.origem
        logico, escala = fisico_para_logico((ox, oy, *cena.tamanho), telas)
        rgba, self.posicoes, sobras = compor(
            cena.tamanho, cena.itens, cena.ocupadas, self.cfg, escala, cena.imagem,
            list(cena.protegidas) + list(protegidas), self.posicoes)
        self.areas = [(ox + x, oy + y, w, h) for (x, y, w, h), _, _ in self.posicoes.values()]
        self.imagem = QImage(rgba.tobytes(), rgba.width, rgba.height, rgba.width * 4,
                             QImage.Format_RGBA8888).copy()
        self.imagem.setDevicePixelRatio(escala)
        self.setGeometry(*logico)
        if not self.posicoes:
            self.hide()
        elif not self.isVisible():
            self.show()
            self._preparar()
        self.update()
        return sobras

    def _preparar(self) -> None:
        sem_foco(int(self.winId()), atravessar=True)
        self.excluida = excluir_da_captura(self)

    def limpar(self) -> None:
        self.imagem, self.posicoes, self.areas = None, {}, []
        self.hide()

    def paintEvent(self, _):
        if self.imagem is not None:
            p = QPainter(self)
            p.drawImage(0, 0, self.imagem)
