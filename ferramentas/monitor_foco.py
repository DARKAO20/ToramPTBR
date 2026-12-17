"""Registra qual janela está em foco durante o teste. Somente leitura (API do Windows)."""
from __future__ import annotations

import sys
import time
from pathlib import Path

# janelas que nunca podem receber o foco
PROIBIDAS = ("Toram PT-BR - Traduções", "Toram PT-BR - Sobreposição")


def veredito(titulos: list[str]) -> tuple[bool, str]:
    roubos = [t for t in titulos if t in PROIBIDAS]
    if roubos:
        return False, f"FALHOU: uma janela de tradução recebeu o foco {len(roubos)} vez(es)."
    return True, "PASSOU: nenhuma janela de tradução recebeu o foco."


def titulo_em_foco() -> str:
    import ctypes

    u = ctypes.windll.user32
    hwnd = u.GetForegroundWindow()
    buf = ctypes.create_unicode_buffer(256)
    u.GetWindowTextW(hwnd, buf, 256)
    return buf.value


def main(segundos: int = 90) -> int:
    if sys.platform != "win32":
        print("Este teste só funciona no Windows.")
        return 2
    print(f"Monitorando por {segundos} segundos. Volte para o jogo agora.")
    historico, registro, inicio = [], [], time.time()
    while time.time() - inicio < segundos:
        t = titulo_em_foco()
        if not historico or t != historico[-1]:
            historico.append(t)
            registro.append(f"{time.time() - inicio:6.1f}s  {t or '(sem título)'}")
            print(registro[-1])
        time.sleep(0.05)
    ok, texto = veredito(historico)
    registro.append(texto)
    Path("resultado_foco.txt").write_text("\n".join(registro), encoding="utf-8")
    print("\n" + texto + "\nDetalhes em resultado_foco.txt")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
