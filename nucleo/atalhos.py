"""Atalhos globais com RegisterHotKey do Windows (sem hook de teclado)."""
from __future__ import annotations

import sys
import threading

MODS = {"alt": 0x1, "ctrl": 0x2, "shift": 0x4, "win": 0x8}


def interpretar(atalho: str) -> tuple[int, int]:
    """'ctrl+alt+p' -> (modificadores, código virtual). ValueError se inválido."""
    partes = [p.strip().lower() for p in atalho.split("+") if p.strip()]
    mods, tecla = 0, None
    for p in partes:
        if p in MODS:
            mods |= MODS[p]
        elif tecla is not None:
            raise ValueError(f"mais de uma tecla em '{atalho}'")
        elif len(p) == 1 and p.isascii() and p.isalnum():
            tecla = ord(p.upper())
        elif p.startswith("f") and p[1:].isdigit() and 1 <= int(p[1:]) <= 12:
            tecla = 0x6F + int(p[1:])
        else:
            raise ValueError(f"tecla desconhecida: '{p}'")
    if tecla is None or (not mods and tecla < 0x70):
        raise ValueError(f"'{atalho}' precisa de uma tecla com Ctrl, Alt ou Shift (ou F1-F12)")
    return mods, tecla


class Atalhos:
    def __init__(self, mapa: dict[str, str], ao_acionar):
        self.mapa, self.ao_acionar = mapa, ao_acionar
        self.falhas: list[str] = []
        self._pronto = threading.Event()
        self._tid = None
        self._thread = None

    def iniciar(self) -> list[str]:
        if sys.platform != "win32":
            return []
        self._thread = threading.Thread(target=self._laco, daemon=True)
        self._thread.start()
        self._pronto.wait(2)
        return self.falhas

    def _laco(self) -> None:
        import ctypes
        from ctypes import wintypes

        u = ctypes.windll.user32
        self._tid = ctypes.windll.kernel32.GetCurrentThreadId()
        msg = wintypes.MSG()
        u.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)  # cria a fila de mensagens
        acoes = {}
        for i, (acao, texto) in enumerate(self.mapa.items(), 1):
            try:
                mods, vk = interpretar(texto)
            except ValueError as e:
                self.falhas.append(str(e))
                continue
            if u.RegisterHotKey(None, i, mods | 0x4000, vk):  # MOD_NOREPEAT
                acoes[i] = acao
            else:
                self.falhas.append(f"'{texto}' já está em uso por outro programa")
        self._pronto.set()
        while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == 0x0312 and msg.wParam in acoes:
                self.ao_acionar(acoes[msg.wParam])
        for i in acoes:
            u.UnregisterHotKey(None, i)

    def parar(self) -> None:
        if self._thread and self._tid:
            import ctypes

            ctypes.windll.user32.PostThreadMessageW(self._tid, 0x0012, 0, 0)  # WM_QUIT
            self._thread.join(2)
            self._thread = None
