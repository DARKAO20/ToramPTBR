"""Serviços de tradução intercambiáveis. Para criar outro, herde de Provedor."""
from __future__ import annotations

import html
import re
import threading
import time

import requests

from traducao.glossario import MARCA


class ErroTraducao(RuntimeError):
    def __init__(self, mensagem: str, temporario: bool = True, retry_after: float | None = None):
        super().__init__(mensagem)
        self.temporario = temporario   # False = repetir o pedido não adianta
        self.retry_after = retry_after


class Provedor:
    nome = "base"
    intervalo_minimo = 1.2  # evita rajadas de pedidos ao serviço público

    def __init__(self, sessao=None):
        self.sessao = sessao or requests.Session()
        self._trava_pedidos = threading.Lock()
        self._ultimo_pedido = 0.0

    def traduzir(self, texto: str, origem: str, destino: str) -> str:
        raise NotImplementedError

    def _pedir(self, metodo: str, url: str, **kw):
        try:
            # Uma única sessão/instância nunca dispara pedidos em rajada.
            with self._trava_pedidos:
                espera = self.intervalo_minimo - (time.monotonic() - self._ultimo_pedido)
                if espera > 0:
                    time.sleep(espera)
                self._ultimo_pedido = time.monotonic()
                r = self.sessao.request(metodo, url, timeout=10, **kw)
        except requests.RequestException as e:
            raise ErroTraducao(f"{self.nome}: sem conexão ({type(e).__name__})") from e
        if r.status_code != 200:
            motivo = {403: "chave inválida ou acesso negado", 429: "limite de pedidos atingido",
                      456: "cota mensal esgotada"}.get(r.status_code, f"erro HTTP {r.status_code}")
            retry = None
            if r.status_code == 429:
                try:
                    retry = max(1.0, float(r.headers.get("Retry-After", "300")))
                except (TypeError, ValueError):
                    retry = 300.0
            raise ErroTraducao(f"{self.nome}: {motivo}",
                               temporario=r.status_code == 429 or r.status_code >= 500,
                               retry_after=retry)
        try:
            return r.json()
        except ValueError as e:
            raise ErroTraducao(f"{self.nome}: resposta inválida") from e


class Google(Provedor):
    """Endpoint público NÃO oficial: sem chave, mas pode falhar ou mudar."""
    nome = "Google (não oficial)"

    def traduzir(self, texto, origem, destino):
        d = self._pedir("GET", "https://translate.googleapis.com/translate_a/single",
                        params={"client": "gtx", "sl": origem, "tl": destino, "dt": "t", "q": texto})
        try:
            return "".join(parte[0] for parte in d[0] if parte[0])
        except (TypeError, IndexError, KeyError) as e:
            raise ErroTraducao(f"{self.nome}: formato inesperado") from e


class DeepL(Provedor):
    nome = "DeepL"

    def __init__(self, chave: str, sessao=None):
        super().__init__(sessao)
        self.chave = chave.strip()

    def traduzir(self, texto, origem, destino):
        if not self.chave:
            raise ErroTraducao("DeepL: informe a chave da API na aba Tradução", temporario=False)
        host = "api-free.deepl.com" if self.chave.endswith(":fx") else "api.deepl.com"
        # as marcas viram tags XML, que o DeepL mantém intactas
        xml = MARCA.sub(lambda m: f'<x i="{m.group(1)}"/>', html.escape(texto, quote=False))
        d = self._pedir("POST", f"https://{host}/v2/translate",
                        headers={"Authorization": f"DeepL-Auth-Key {self.chave}"},
                        json={"text": [xml], "source_lang": origem.upper(),
                              "target_lang": destino.upper(), "tag_handling": "xml"})
        try:
            saida = d["translations"][0]["text"]
        except (KeyError, IndexError, TypeError) as e:
            raise ErroTraducao("DeepL: formato inesperado") from e
        saida = re.sub(r'<x i="(\d+)"\s*(?:/>|>\s*</x>)', r"[#\1]", saida)
        return html.unescape(saida)


class LibreTranslate(Provedor):
    nome = "LibreTranslate"

    def __init__(self, url: str, chave: str = "", sessao=None):
        super().__init__(sessao)
        self.url, self.chave = url.rstrip("/"), chave

    def traduzir(self, texto, origem, destino):
        corpo = {"q": texto, "source": origem, "target": "pb" if destino.lower() == "pt-br" else destino,
                 "format": "text"}
        if self.chave:
            corpo["api_key"] = self.chave
        d = self._pedir("POST", f"{self.url}/translate", json=corpo)
        try:
            return d["translatedText"]
        except (KeyError, TypeError) as e:
            raise ErroTraducao("LibreTranslate: formato inesperado") from e



class MyMemory(Provedor):
    """Alternativa pública sem chave. Possui cota gratuita e limites próprios."""
    nome = "MyMemory (gratuito)"
    intervalo_minimo = 2.0

    def traduzir(self, texto, origem, destino):
        # A API usa pares no formato en|pt-BR e devolve JSON mesmo em alguns erros.
        d = self._pedir("GET", "https://api.mymemory.translated.net/get",
                        params={"q": texto, "langpair": f"{origem}|{destino}"})
        status = d.get("responseStatus", 200) if isinstance(d, dict) else 200
        if status != 200:
            detalhe = d.get("responseDetails", "resposta recusada")
            temporario = status in (429, 500, 502, 503, 504)
            raise ErroTraducao(f"{self.nome}: {detalhe}", temporario=temporario,
                               retry_after=300 if status == 429 else None)
        try:
            saida = d["responseData"]["translatedText"]
        except (KeyError, TypeError) as e:
            raise ErroTraducao(f"{self.nome}: formato inesperado") from e
        if not isinstance(saida, str) or not saida.strip():
            raise ErroTraducao(f"{self.nome}: tradução vazia")
        return html.unescape(saida)



class Apertium(Provedor):
    """API pública do Apertium; disponibilidade e pares linguísticos variam."""
    nome = "Apertium (gratuito)"
    intervalo_minimo = 1.5

    def traduzir(self, texto, origem, destino):
        src = origem.split("-")[0].lower()
        dst = destino.split("-")[0].lower()
        d = self._pedir("GET", "https://apertium.org/apy/translate",
                        params={"langpair": f"{src}|{dst}", "q": texto})
        try:
            saida = d["responseData"]["translatedText"]
        except (KeyError, TypeError) as e:
            raise ErroTraducao(f"{self.nome}: par {src}→{dst} indisponível ou resposta inválida") from e
        if not isinstance(saida, str) or not saida.strip():
            raise ErroTraducao(f"{self.nome}: tradução vazia")
        return html.unescape(saida)


class AzureTranslator(Provedor):
    """Microsoft Translator; exige chave própria do Azure e região quando aplicável."""
    nome = "Microsoft Translator (Azure)"
    intervalo_minimo = 0.2

    def __init__(self, chave: str, regiao: str = "", sessao=None):
        super().__init__(sessao)
        self.chave, self.regiao = chave.strip(), regiao.strip()

    def traduzir(self, texto, origem, destino):
        if not self.chave:
            raise ErroTraducao("Azure Translator: configure sua chave na aba Tradução", temporario=False)
        params = {"api-version": "3.0", "from": origem.split("-")[0],
                  "to": destino.split("-")[0]}
        headers = {"Ocp-Apim-Subscription-Key": self.chave, "Content-Type": "application/json"}
        if self.regiao:
            headers["Ocp-Apim-Subscription-Region"] = self.regiao
        d = self._pedir("POST", "https://api.cognitive.microsofttranslator.com/translate",
                        params=params, headers=headers, json=[{"Text": texto}])
        try:
            saida = d[0]["translations"][0]["text"]
        except (KeyError, IndexError, TypeError) as e:
            raise ErroTraducao(f"{self.nome}: formato inesperado") from e
        if not isinstance(saida, str) or not saida.strip():
            raise ErroTraducao(f"{self.nome}: tradução vazia")
        return html.unescape(saida)


class OpusMTLocal(Provedor):
    """Modelo neural OPUS-MT local. Baixa os pesos do Hugging Face no primeiro uso.

    Requer: pip install -r requirements-opus.txt. O modelo fica em cache local.
    """
    nome = "OPUS-MT (modelo local)"
    intervalo_minimo = 0.0
    modelo_id = "Helsinki-NLP/opus-mt-tc-big-en-pt"

    def __init__(self, sessao=None, modelo_id: str | None = None):
        super().__init__(sessao)
        self.modelo_id = modelo_id or self.modelo_id
        self._modelo = None
        self._tokenizador = None
        self._dispositivo = None
        self._trava_modelo = threading.RLock()

    def _carregar(self):
        if self._modelo is not None:
            return
        with self._trava_modelo:
            if self._modelo is not None:
                return
            try:
                import torch
                from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
            except ImportError as exc:
                modulo = getattr(exc, "name", None) or "biblioteca desconhecida"
                raise ErroTraducao(
                    f"OPUS-MT: falta a biblioteca '{modulo}' no Python usado pelo ToramPTBR. "
                    "Feche o programa e abra novamente pelo rodar.bat para instalar as dependências "
                    "no ambiente correto (requirements-opus.txt).",
                    temporario=False
                ) from exc
            try:
                self._tokenizador = AutoTokenizer.from_pretrained(self.modelo_id)
                self._modelo = AutoModelForSeq2SeqLM.from_pretrained(
                    self.modelo_id, torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32
                )
                self._dispositivo = "cuda" if torch.cuda.is_available() else "cpu"
                self._modelo.to(self._dispositivo)
                self._modelo.eval()
            except Exception as exc:
                self._modelo = self._tokenizador = None
                raise ErroTraducao(
                    f"OPUS-MT: não foi possível baixar/carregar o modelo ({type(exc).__name__}: {exc})"
                ) from exc

    def traduzir(self, texto, origem, destino):
        if origem.split("-")[0].lower() != "en" or not destino.lower().startswith("pt"):
            raise ErroTraducao("OPUS-MT: este modelo está configurado somente para inglês → português",
                               temporario=False)
        if not texto or not texto.strip():
            return texto
        self._carregar()
        try:
            import torch
            # pob = português brasileiro; o modelo também aceita por (português).
            entrada = f">>pob<< {texto.strip()}"
            with self._trava_modelo, torch.inference_mode():
                lote = self._tokenizador(entrada, return_tensors="pt", truncation=True,
                                         max_length=512).to(self._dispositivo)
                saida = self._modelo.generate(**lote, max_new_tokens=512, num_beams=4)
                traducao = self._tokenizador.decode(saida[0], skip_special_tokens=True).strip()
            if not traducao:
                raise ErroTraducao("OPUS-MT: o modelo retornou uma tradução vazia")
            return traducao
        except ErroTraducao:
            raise
        except Exception as exc:
            raise ErroTraducao(f"OPUS-MT: falha durante a tradução ({type(exc).__name__})") from exc


class ProvedorAutomatico(Provedor):
    """Tenta provedores em sequência e mantém o último que funcionou.

    Não promete disponibilidade ilimitada: respeita limites e espera do serviço.
    """
    nome = "Automático (Google + alternativas)"

    def __init__(self, provedores, sessao=None):
        # A sessão não é usada pelo orquestrador; cada provedor mantém a sua.
        super().__init__(sessao)
        self.provedores = list(provedores)
        self.indice_ativo = 0
        self.ultimo_provedor = ""
        self.ultimos_erros = []
        self._trava_fallback = threading.Lock()
        self._ultimo_teste_primario = 0.0
        self.intervalo_teste_primario = 300.0

    def traduzir(self, texto, origem, destino):
        if not self.provedores:
            raise ErroTraducao("Nenhum provedor alternativo está configurado", temporario=False)
        erros = []
        # Começa pelo último serviço que respondeu com sucesso. Se ele falhar,
        # percorre os demais sem ficar insistindo nele na mesma frase.
        with self._trava_fallback:
            agora = time.monotonic()
            if self.indice_ativo and agora - self._ultimo_teste_primario >= self.intervalo_teste_primario:
                ordem = list(range(len(self.provedores)))
                self._ultimo_teste_primario = agora
            else:
                ordem = list(range(self.indice_ativo, len(self.provedores))) + list(range(0, self.indice_ativo))
                if self.indice_ativo:
                    self._ultimo_teste_primario = agora
        retry_after = None
        for indice in ordem:
            provedor = self.provedores[indice]
            try:
                resultado = provedor.traduzir(texto, origem, destino)
                with self._trava_fallback:
                    self.indice_ativo = indice
                    self.ultimo_provedor = provedor.nome
                    self.ultimos_erros = erros
                return resultado
            except ErroTraducao as e:
                if indice == 0:
                    with self._trava_fallback:
                        self._ultimo_teste_primario = time.monotonic()
                erros.append(f"{provedor.nome}: {e}")
                if e.retry_after is not None:
                    retry_after = max(retry_after or 0, e.retry_after)
            except Exception as e:
                if indice == 0:
                    with self._trava_fallback:
                        self._ultimo_teste_primario = time.monotonic()
                erros.append(f"{provedor.nome}: {type(e).__name__}: {e}")
        self.ultimos_erros = erros
        mensagem = " | ".join(erros) if erros else "Nenhum provedor disponível"
        raise ErroTraducao("Todos os serviços falharam: " + mensagem,
                           temporario=True, retry_after=retry_after)


def criar_provedor(cfg) -> Provedor | None:
    if cfg.provedor == "automatico":
        provedores = []
        try:
            import argostranslate.translate  # noqa: F401
            provedores.append(ArgosLocal())
        except ImportError:
            pass
        provedores.extend([Google(), Apertium(), MyMemory()])
        if getattr(cfg, "chave_azure", "").strip():
            provedores.append(AzureTranslator(cfg.chave_azure, getattr(cfg, "regiao_azure", "")))
        if cfg.chave_deepl.strip():
            provedores.append(DeepL(cfg.chave_deepl))
        url = (cfg.url_libretranslate or "").strip().rstrip("/")
        if cfg.chave_libretranslate.strip() or url not in ("", "http://localhost:5000"):
            provedores.append(LibreTranslate(url, cfg.chave_libretranslate))
        return ProvedorAutomatico(provedores)
    if cfg.provedor == "opus":
        return OpusMTLocal()
    if cfg.provedor == "argos":
        return ArgosLocal()
    if cfg.provedor == "google":
        return Google()
    if cfg.provedor == "mymemory":
        return MyMemory()
    if cfg.provedor == "apertium":
        return Apertium()
    if cfg.provedor == "azure":
        return AzureTranslator(getattr(cfg, "chave_azure", ""), getattr(cfg, "regiao_azure", ""))
    if cfg.provedor == "deepl":
        return DeepL(cfg.chave_deepl)
    if cfg.provedor == "libretranslate":
        return LibreTranslate(cfg.url_libretranslate, cfg.chave_libretranslate)
    return None


class ArgosLocal(Provedor):
    """Tradutor offline opcional via Argos Translate; requer pacote de idioma instalado."""
    nome = "Argos Translate (offline)"
    intervalo_minimo = 0.0

    def traduzir(self, texto, origem, destino):
        try:
            import argostranslate.translate as argos
        except ImportError as exc:
            raise ErroTraducao("Argos Translate não instalado. Instale argostranslate e o pacote en→pt.", temporario=False) from exc
        src = "pt" if origem.lower().startswith("pt") else origem.split("-")[0].lower()
        dst = "pt" if destino.lower().startswith("pt") else destino.split("-")[0].lower()
        idiomas = argos.get_installed_languages()
        idioma_origem = next((i for i in idiomas if i.code == src), None)
        idioma_destino = next((i for i in idiomas if i.code == dst), None)
        if idioma_origem is None or idioma_destino is None:
            raise ErroTraducao(f"Argos offline: pacote {src}→{dst} não está instalado.", temporario=False)
        try:
            tradutor = idioma_origem.get_translation(idioma_destino)
            return tradutor.translate(texto)
        except Exception as exc:
            raise ErroTraducao(f"Argos offline: {exc}", temporario=False) from exc
