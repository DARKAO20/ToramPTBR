"""Fluxo da janela principal (modos, pausa, ocultar, parar) com Qt simulado."""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.skipif(not shutil.which("tesseract"), reason="sem Tesseract")
def test_fluxo_da_interface():
    r = subprocess.run([sys.executable, str(Path(__file__).parent / "cenario_interface.py")],
                       capture_output=True, text=True, timeout=90, encoding="utf-8", errors="replace")
    assert r.returncode == 0 and r.stdout.strip().endswith("FIM"), r.stdout + r.stderr[-3000:]
