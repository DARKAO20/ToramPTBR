"""Configurações persistidas em JSON na pasta de dados do usuário."""
from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path


def pasta_dados() -> Path:
    base = os.environ.get("TORAM_PTBR_DADOS")
    if not base:
        raiz = os.environ.get("APPDATA") or str(Path.home() / ".config")
        base = str(Path(raiz) / "ToramPTBR")
    p = Path(base)
    p.mkdir(parents=True, exist_ok=True)
    return p


def pasta_app() -> Path:
    """Pasta do programa (código-fonte ou executável do PyInstaller)."""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


ATALHOS_PADRAO = {
    "iniciar_pausar": "ctrl+alt+p",
    "parar": "ctrl+alt+s",
    "ocultar_overlay": "ctrl+alt+h",
    "traduzir_agora": "ctrl+alt+t",
    "travar_overlay": "ctrl+alt+l",
    "alternar_modo": "ctrl+alt+m",
}


@dataclass
class Config:
    # captura
    titulo_janela: str = ""            # vazio = detectar o Toram automaticamente
    intervalo: float = 0.6             # segundos; atualização mais responsiva por padrão
    so_em_foco: bool = True
    limiar_mudanca: float = 0.03       # fração alterada num bloco da imagem
    regioes: list = field(default_factory=list)  # {x,y,w,h,tipo,categoria}
    # OCR
    confianca_minima: int = 65
    confirmar_ocr_baixa_confianca: bool = True
    escala_ocr: float = 2.0
    modo_imagem: str = "auto"          # auto | texto_claro | texto_escuro | original
    caminho_tesseract: str = ""
    salvar_capturas_ocr: bool = False  # diagnóstico opcional; imagens ficam somente no PC
    # tradução
    perfil_traducao: str = "completo"
    idioma_origem: str = "en"
    idioma_destino: str = "pt-BR"
    provedor: str = "opus"             # padrão local: inglês → português; serviços externos são opcionais
    chave_deepl: str = ""
    chave_azure: str = ""
    regiao_azure: str = ""
    url_libretranslate: str = "http://localhost:5000"
    chave_libretranslate: str = ""
    usar_cache: bool = True
    nao_enviar_chat_externo: bool = False  # privacidade: chat fica local por padrão
    # sobreposição
    modo_exibicao: str = "proximo"     # proximo | painel
    sobras_no_painel: bool = True      # o que não couber perto vai para o painel
    fonte_nome: str = "Segoe UI"
    opacidade_texto: int = 100         # %
    fonte_tamanho: int = 15
    cor_texto: str = "#ffffff"
    cor_fundo: str = "#10131a"
    opacidade_fundo: int = 75          # %
    overlay_geometria: list = field(default_factory=lambda: [60, 60, 460, 260])
    overlay_travado: bool = False      # travado = cliques atravessam
    mostrar_original: bool = False
    atalhos: dict = field(default_factory=lambda: dict(ATALHOS_PADRAO))

    def validar(self) -> "Config":
        self.intervalo = min(10.0, max(0.3, float(self.intervalo)))
        self.confianca_minima = min(95, max(30, int(self.confianca_minima)))
        self.escala_ocr = min(4.0, max(1.0, float(self.escala_ocr)))
        self.opacidade_fundo = min(100, max(0, int(self.opacidade_fundo)))
        self.fonte_tamanho = min(40, max(8, int(self.fonte_tamanho)))
        self.atalhos = {**ATALHOS_PADRAO, **(self.atalhos or {})}
        self.opacidade_texto = min(100, max(30, int(self.opacidade_texto)))
        if self.modo_exibicao not in ("proximo", "painel"):
            self.modo_exibicao = "proximo"
        return self


def carregar(caminho: Path | None = None) -> Config:
    caminho = caminho or pasta_dados() / "config.json"
    try:
        dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
        nomes = {f.name for f in fields(Config)}
        return Config(**{k: v for k, v in dados.items() if k in nomes}).validar()
    except FileNotFoundError:
        return Config()
    except (ValueError, TypeError, AttributeError, OSError):
        # arquivo corrompido: guarda uma cópia e volta ao padrão
        try:
            Path(caminho).replace(Path(caminho).with_suffix(".invalido"))
        except OSError:
            pass
        return Config()


def salvar(cfg: Config, caminho: Path | None = None) -> None:
    caminho = Path(caminho or pasta_dados() / "config.json")
    tmp = caminho.with_suffix(".tmp")
    tmp.write_text(json.dumps(asdict(cfg), ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(caminho)
