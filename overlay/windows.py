"""Estilos de janela do Windows aplicados somente às janelas do próprio tradutor."""
from __future__ import annotations

import sys

GWL_EXSTYLE = -20
WS_EX_TOPMOST, WS_EX_TRANSPARENT, WS_EX_TOOLWINDOW = 0x8, 0x20, 0x80
WS_EX_APPWINDOW, WS_EX_LAYERED, WS_EX_NOACTIVATE = 0x40000, 0x80000, 0x08000000


def estilo_estendido(atual: int, atravessar: bool) -> int:
    """Nunca ativa, fica no topo, fora da barra de tarefas; opcionalmente click-through."""
    estilo = (atual | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | WS_EX_LAYERED | WS_EX_TOPMOST) & ~WS_EX_APPWINDOW
    return estilo | WS_EX_TRANSPARENT if atravessar else estilo & ~WS_EX_TRANSPARENT


def sem_foco(hwnd: int, atravessar: bool) -> bool:
    if sys.platform != "win32":
        return False
    import ctypes
    from ctypes import wintypes

    u = ctypes.windll.user32
    ler = getattr(u, "GetWindowLongPtrW", u.GetWindowLongW)
    gravar = getattr(u, "SetWindowLongPtrW", u.SetWindowLongW)
    ler.restype = gravar.restype = ctypes.c_ssize_t
    ler.argtypes = [wintypes.HWND, ctypes.c_int]
    gravar.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
    gravar(hwnd, GWL_EXSTYLE, estilo_estendido(ler(hwnd, GWL_EXSTYLE), atravessar))
    manter_no_topo(hwnd)
    return True


def manter_no_topo(hwnd: int) -> None:
    if sys.platform != "win32":
        return
    import ctypes
    from ctypes import wintypes

    # HWND_TOPMOST com SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE
    ctypes.windll.user32.SetWindowPos(wintypes.HWND(hwnd), wintypes.HWND(-1), 0, 0, 0, 0, 0x13)
