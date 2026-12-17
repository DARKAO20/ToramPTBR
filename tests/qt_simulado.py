"""PySide6 de mentira, só com o estado que a interface usa. Serve para executar a lógica
da janela principal sem Qt. NÃO verifica aparência, foco nem comportamento do Windows."""
import queue
import sys
import threading
import types

FILA: queue.Queue = queue.Queue()   # sinais vindos de outras threads
ATIVA = [None]                      # janela do próprio app que está ativa


class _Sinal:
    def __init__(self):
        self.destinos = []

    def connect(self, f):
        self.destinos.append(f)

    def emit(self, *a):
        if threading.current_thread() is threading.main_thread():
            for f in list(self.destinos):
                f(*a)
        else:
            FILA.put((self, a))


class Signal:
    def __init__(self, *_):
        pass

    def __set_name__(self, _, nome):
        self.nome = "_sinal_" + nome

    def __get__(self, obj, _):
        return obj.__dict__.setdefault(self.nome, _Sinal())


def processar():
    while not FILA.empty():
        sinal, a = FILA.get()
        for f in list(sinal.destinos):
            f(*a)


class _Meta(type):
    def __getattr__(cls, nome):
        if nome[:1].isupper():
            return 1            # enumerações do Qt
        raise AttributeError(nome)


class Nada(metaclass=_Meta):
    def __init__(self, *a, **kw):
        self._visivel = False
        for nome in ("clicked", "toggled", "valueChanged", "currentIndexChanged",
                     "currentChanged", "accepted", "rejected"):
            setattr(self, nome, _Sinal())

    def __getattr__(self, nome):
        if nome.startswith("_"):
            raise AttributeError(nome)
        return lambda *a, **kw: Nada()

    def __call__(self, *a, **kw):
        return Nada()


class QWidget(Nada):
    def show(self):
        self._visivel = True

    def hide(self):
        self._visivel = False

    close = hide

    def isVisible(self):
        return self._visivel

    def isMinimized(self):
        return False

    def winId(self):
        return 1

    def setGeometry(self, *g):
        self._geo = g

    def geometry(self):
        g = getattr(self, "_geo", (0, 0, 100, 100))
        return types.SimpleNamespace(x=lambda: g[0], y=lambda: g[1], width=lambda: g[2], height=lambda: g[3])

    def changeEvent(self, e):
        pass

    showEvent = closeEvent = changeEvent


class QComboBox(QWidget):
    def __init__(self, *a):
        super().__init__()
        self.itens, self.i = [], -1

    def addItem(self, rotulo, dado=None):
        self.itens.append((rotulo, dado))
        self.i = max(self.i, 0)

    def addItems(self, lista):
        for x in lista:
            self.addItem(x)

    def clear(self):
        self.itens, self.i = [], -1

    def findData(self, d):
        return next((n for n, (_, v) in enumerate(self.itens) if v == d), -1)

    def setCurrentIndex(self, i):
        if i != self.i:
            self.i = i
            self.currentIndexChanged.emit(i)

    def currentIndex(self):
        return self.i

    def currentData(self):
        return self.itens[self.i][1]


class QCheckBox(QWidget):
    marcado = False

    def isChecked(self):
        return self.marcado

    def setChecked(self, v):
        if v != self.marcado:
            self.marcado = v
            self.toggled.emit(v)

    def toggle(self):
        self.setChecked(not self.marcado)


class QSpinBox(QWidget):
    v = 0

    def value(self):
        return self.v

    def setValue(self, v):
        if v != self.v:
            self.v = v
            self.valueChanged.emit(v)


class QLineEdit(QWidget):
    def __init__(self, texto="", *a):
        super().__init__()
        self.t = texto if isinstance(texto, str) else ""

    def text(self):
        return self.t

    def setText(self, t):
        self.t = t


class QPlainTextEdit(QLineEdit):
    def toPlainText(self):
        return self.t


class QPushButton(QLineEdit):
    ligado = True

    def setEnabled(self, v):
        self.ligado = v

    def isEnabled(self):
        return self.ligado


class QTimer(Nada):
    @staticmethod
    def singleShot(_, f):
        f()


class QImage(Nada):
    def copy(self):
        return self


class _Tela:
    def geometry(self):
        return types.SimpleNamespace(x=lambda: 0, y=lambda: 0, width=lambda: 1920, height=lambda: 1080)

    def devicePixelRatio(self):
        return 1.0


class QGuiApplication(Nada):
    @staticmethod
    def screens():
        return [_Tela()]


class QApplication(QGuiApplication):
    @staticmethod
    def activeWindow():
        return ATIVA[0]


class QEvent(Nada):
    ActivationChange = 99


def instalar():
    conhecidos = {c.__name__: c for c in (
        QWidget, QComboBox, QCheckBox, QSpinBox, QLineEdit, QPlainTextEdit, QPushButton, QTimer,
        QImage, QGuiApplication, QApplication, QEvent, Signal)}
    conhecidos.update(QDoubleSpinBox=QSpinBox, QSlider=QSpinBox, QLabel=QLineEdit, QObject=Nada,
                      QMainWindow=QWidget, QDialog=QWidget)
    raiz = types.ModuleType("PySide6")
    sys.modules["PySide6"] = raiz
    for nome in ("QtCore", "QtGui", "QtWidgets"):
        mod = types.ModuleType("PySide6." + nome)
        mod.__getattr__ = lambda n: conhecidos.get(n) or conhecidos.setdefault(n, _Meta(n, (QWidget,), {}))
        sys.modules["PySide6." + nome] = mod
        setattr(raiz, nome, mod)
