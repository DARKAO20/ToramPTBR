"""Diálogo para desenhar regiões de leitura e regiões ignoradas sobre a captura."""
from __future__ import annotations

from PIL import Image
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QHBoxLayout, QLabel,
                               QPushButton, QVBoxLayout, QWidget)

from captura.regioes import CATEGORIAS


class Tela(QWidget):
    def __init__(self, pixmap: QPixmap, regioes: list, escolha):
        super().__init__()
        self.pixmap, self.regioes, self.escolha = pixmap, regioes, escolha
        self.inicio: QPoint | None = None
        self.atual = QRect()
        self.setFixedSize(pixmap.size())

    def paintEvent(self, _):
        p = QPainter(self)
        p.drawPixmap(0, 0, self.pixmap)
        for r in self.regioes:
            ler = r["tipo"] == "ler"
            ret = QRect(round(r["x"] * self.width()), round(r["y"] * self.height()),
                        round(r["w"] * self.width()), round(r["h"] * self.height()))
            p.fillRect(ret, QColor(60, 140, 255, 60) if ler else QColor(255, 70, 70, 90))
            p.setPen(QColor("white"))
            p.drawText(ret.adjusted(4, 4, 0, 0), r["categoria"] if ler else "ignorar")
        if self.inicio is not None:
            p.setPen(QColor("yellow"))
            p.drawRect(self.atual)

    def mousePressEvent(self, e):
        self.inicio = e.position().toPoint()
        self.atual = QRect(self.inicio, self.inicio)

    def mouseMoveEvent(self, e):
        if self.inicio is not None:
            self.atual = QRect(self.inicio, e.position().toPoint()).normalized() & self.rect()
            self.update()

    def mouseReleaseEvent(self, _):
        if self.atual.width() > 15 and self.atual.height() > 10:
            tipo, categoria = self.escolha()
            self.regioes.append({"x": self.atual.x() / self.width(), "y": self.atual.y() / self.height(),
                                 "w": self.atual.width() / self.width(),
                                 "h": self.atual.height() / self.height(),
                                 "tipo": tipo, "categoria": categoria})
        self.inicio = None
        self.update()


class SeletorRegioes(QDialog):
    def __init__(self, img: Image.Image, regioes: list, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Regiões da tela")
        self.regioes = [dict(r) for r in regioes]
        rgb = img.convert("RGB")
        q = QImage(rgb.tobytes(), rgb.width, rgb.height, rgb.width * 3, QImage.Format_RGB888).copy()
        livre = self.screen().availableGeometry()
        pix = QPixmap.fromImage(q).scaled(int(livre.width() * .85), int(livre.height() * .7),
                                          Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.tipo = QComboBox()
        self.tipo.addItem("Ler esta região", "ler")
        self.tipo.addItem("Ignorar esta região", "ignorar")
        self.categoria = QComboBox()
        self.categoria.addItems(CATEGORIAS)
        self.tela = Tela(pix, self.regioes, lambda: (self.tipo.currentData(), self.categoria.currentText()))
        desfazer, limpar = QPushButton("Desfazer"), QPushButton("Limpar tudo")
        desfazer.clicked.connect(lambda: (self.regioes[-1:] and self.regioes.pop(), self.tela.update()))
        limpar.clicked.connect(lambda: (self.regioes.clear(), self.tela.update()))
        topo = QHBoxLayout()
        for w in (self.tipo, QLabel("Categoria:"), self.categoria, desfazer, limpar):
            topo.addWidget(w)
        topo.addStretch()
        botoes = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        botoes.accepted.connect(self.accept)
        botoes.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(topo)
        layout.addWidget(self.tela, 0, Qt.AlignCenter)
        layout.addWidget(botoes)
