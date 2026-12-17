"""Captura local e opcional de regiões que o OCR não conseguiu ler.

As imagens ficam somente no computador do usuário. O módulo mantém um limite
fixo de arquivos e nunca registra a tela inteira quando recebe um recorte.
"""
from __future__ import annotations

import json
import re
import threading
import time
from pathlib import Path


class GravadorFalhasOCR:
    def __init__(self, pasta: str | Path, limite: int = 80, intervalo: float = 5.0):
        self.pasta = Path(pasta)
        self.limite = max(1, int(limite))
        self.intervalo = max(0.0, float(intervalo))
        self._lock = threading.Lock()
        self._ultima: dict[str, float] = {}

    def registrar(self, imagem, zona: str, categoria: str, motivo: str = "sem_texto") -> Path | None:
        """Salva a região problemática; retorna None se repetida/indisponível."""
        chave = f"{zona}:{categoria}:{motivo}"
        agora = time.time()
        with self._lock:
            if agora - self._ultima.get(chave, 0) < self.intervalo:
                return None
            try:
                self.pasta.mkdir(parents=True, exist_ok=True)
                arquivos = sorted(self.pasta.glob("ocr_falha_*.png"), key=lambda p: p.stat().st_mtime)
                while len(arquivos) >= self.limite:
                    arquivos.pop(0).unlink(missing_ok=True)
                nome = f"ocr_falha_{time.strftime('%Y%m%d_%H%M%S')}_{time.time_ns() % 1000000:06d}.png"
                destino = self.pasta / nome
                imagem.convert("RGB").save(destino, format="PNG")
                meta = {"arquivo": nome, "zona": str(zona)[:80],
                        "categoria": str(categoria)[:40], "motivo": str(motivo)[:80],
                        "quando": time.strftime("%Y-%m-%d %H:%M:%S")}
                with (self.pasta / "indice.jsonl").open("a", encoding="utf-8") as f:
                    f.write(json.dumps(meta, ensure_ascii=False) + "\n")
                self._ultima[chave] = agora
                return destino
            except (OSError, ValueError):
                return None
