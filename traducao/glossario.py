"""Glossário: termos preservados, termos fixos e rótulos de menu."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

MARCA = re.compile(r"\[\s*#\s*(\d+)\s*\]")


class Glossario:
    def __init__(self, preservar=(), termos=None, rotulos=None, termos_por_categoria=None):
        self.preservar = [p for p in preservar if p.strip()]
        self.termos = dict(termos or {})    # termos gerais dentro de frases
        self.rotulos = dict(rotulos or {})  # só quando é o texto inteiro
        self.termos_por_categoria = {str(k): dict(v) for k, v in (termos_por_categoria or {}).items()}

    @classmethod
    def carregar(cls, usuario: Path, padrao: Path) -> "Glossario":
        for caminho in (usuario, padrao):
            try:
                d = json.loads(Path(caminho).read_text(encoding="utf-8"))
                return cls(d.get("preservar", []), d.get("termos"), d.get("rotulos"), d.get("termos_por_categoria"))
            except (OSError, ValueError, AttributeError):
                continue
        return cls()

    def salvar(self, caminho: Path) -> None:
        Path(caminho).write_text(json.dumps(
            {"preservar": self.preservar, "termos": self.termos, "rotulos": self.rotulos,
             "termos_por_categoria": self.termos_por_categoria},
            ensure_ascii=False, indent=2), encoding="utf-8")

    def assinatura(self) -> str:
        s = json.dumps([sorted(self.preservar), self.termos, self.rotulos, self.termos_por_categoria], sort_keys=True)
        return hashlib.sha1(s.encode()).hexdigest()[:10]

    def rotulo(self, texto: str) -> str | None:
        t = texto.strip().lower()
        return next((v for k, v in self.rotulos.items() if k.lower() == t), None)

    def proteger(self, texto: str, categoria: str = "geral") -> tuple[str, list[str]]:
        """Troca termos por marcas, priorizando o vocabulário da categoria."""
        trocas = {p: p for p in self.preservar}
        trocas.update(self.termos)
        trocas.update(self.termos_por_categoria.get(categoria, {}))
        valores: list[str] = []
        if not trocas:
            return texto, valores
        # mais longos primeiro; comparação sensível a maiúsculas (DEF != def)
        padrao = "|".join(re.escape(k) for k in sorted(trocas, key=len, reverse=True))

        def trocar(m):
            valores.append(trocas[m.group(0)])
            return f"[#{len(valores) - 1}]"

        return re.sub(rf"(?<!\w)(?:{padrao})(?!\w)", trocar, texto), valores

    @staticmethod
    def restaurar(texto: str, valores: list[str]) -> str | None:
        """None se o serviço perdeu ou duplicou alguma marca."""
        achadas = sorted(int(n) for n in MARCA.findall(texto))
        if achadas != list(range(len(valores))):
            return None
        return MARCA.sub(lambda m: valores[int(m.group(1))], texto)
