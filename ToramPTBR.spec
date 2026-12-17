# Uso: pyinstaller --noconfirm ToramPTBR.spec
import os
from pathlib import Path

datas = [("assets", "assets")]
tess = Path(os.environ.get("TESSERACT_DIR", r"C:\Program Files\Tesseract-OCR"))
if not (tess / "tesseract.exe").is_file():
    raise SystemExit(f"Tesseract não encontrado em {tess}. Instale-o ou defina TESSERACT_DIR.")
datas.append((str(tess), "tesseract"))

a = Analysis(["main.py"], pathex=["."], datas=datas, hiddenimports=["mss.windows"],
             excludes=["tkinter", "pytest"])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="ToramPTBR", console=False)
coll = COLLECT(exe, a.binaries, a.datas, name="ToramPTBR")
