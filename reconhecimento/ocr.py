"""OCR com Tesseract, com filtro de confiança (nunca adivinha texto ilegível)."""
from __future__ import annotations

import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

from configuracoes.config import pasta_app
from reconhecimento.layout import Palavra, agrupar, montar_linhas
from reconhecimento.categorias import classificar_categoria

IDIOMAS_TESSERACT = {"en": "eng", "ja": "jpn", "es": "spa", "ko": "kor", "th": "tha", "id": "ind"}


class ErroOCR(RuntimeError):
    pass


@dataclass
class Bloco:
    texto: str
    confianca: float
    x: int
    y: int
    largura: int = 0
    altura: int = 0
    valor: str = ""   # número da coluna ao lado (ex.: x25): exibido, não traduzido


class Leitura(list):
    """Lista de Blocos, mais as áreas de todo texto visto (mesmo o não traduzido)."""

    def __init__(self, blocos=(), ocupadas=(), categoria="geral"):
        super().__init__(blocos)
        self.ocupadas = list(ocupadas)
        self.categoria = categoria


def variantes_habilidades(img: Image.Image, escala: float = 2.0) -> list[Image.Image]:
    """Gera versões de alto contraste para descrições pequenas/acinzentadas.

    Não altera a captura original. As versões mantêm a mesma escala para que
    as coordenadas retornadas pelo Tesseract continuem conversíveis por
    ``montar_blocos``.
    """
    cinza = img.convert("L")
    if escala != 1:
        cinza = cinza.resize((round(img.width * escala), round(img.height * escala)), Image.LANCZOS)
    contraste = ImageOps.autocontrast(cinza, cutoff=1)
    contraste = ImageEnhance.Contrast(contraste).enhance(1.7)
    nitido = contraste.filter(ImageFilter.UnsharpMask(radius=1.2, percent=150, threshold=3))
    arr = np.asarray(contraste)
    # Limiar baseado na distribuição da própria imagem; ajuda texto cinza
    # claro sem assumir que todo o fundo é preto ou branco.
    limiar = int(np.clip(np.percentile(arr, 58), 105, 205))
    binaria = Image.fromarray(np.where(arr >= limiar, 255, 0).astype(np.uint8))
    return [contraste, nitido, binaria]


def variantes_categoria(img: Image.Image, escala: float = 2.0, categoria: str = "geral") -> list[Image.Image]:
    """Prepara duas leituras complementares para textos pequenos por categoria.

    Habilidades/equipamentos costumam usar letras finas e cinzas; inventário e
    menus misturam linhas e fundos coloridos. A imagem original nunca é alterada.
    """
    cinza = img.convert("L")
    if escala != 1:
        cinza = cinza.resize((round(img.width * escala), round(img.height * escala)), Image.LANCZOS)
    contraste = ImageOps.autocontrast(cinza, cutoff=1)
    contraste = ImageEnhance.Contrast(contraste).enhance(1.45)
    nitido = contraste.filter(ImageFilter.UnsharpMask(radius=1.0, percent=125, threshold=4))
    if categoria in {"inventário", "itens", "menus", "equipamentos", "monstros"}:
        # Limiar moderado: preserva detalhes de letras pequenas sem binarizar
        # agressivamente fundos que contenham ícones e bordas.
        arr = np.asarray(contraste)
        limiar = int(np.clip(np.percentile(arr, 62), 115, 210))
        alto_contraste = Image.fromarray(np.where(arr >= limiar, 255, 0).astype(np.uint8))
        return [nitido, alto_contraste]
    return [contraste, nitido]


def combinar_blocos_categoria(base: list[Bloco], leituras: list[list[Bloco]], categoria: str) -> Leitura:
    """Combina variantes por posição, evitando duplicar o mesmo texto."""
    existentes = list(base)
    for leitura in leituras:
        for candidato in leitura:
            duplicado = False
            for atual in existentes:
                ax, ay, aw, ah = atual.x, atual.y, max(1, atual.largura), max(1, atual.altura)
                bx, by, bw, bh = candidato.x, candidato.y, max(1, candidato.largura), max(1, candidato.altura)
                inter = max(0, min(ax + aw, bx + bw) - max(ax, bx)) * max(0, min(ay + ah, by + bh) - max(ay, by))
                menor = min(aw * ah, bw * bh)
                sobreposicao = inter / max(1, menor)
                parecido = (candidato.texto.casefold() in atual.texto.casefold()
                            or atual.texto.casefold() in candidato.texto.casefold())
                mesma_area = (abs((ax + aw / 2) - (bx + bw / 2)) <= max(aw, bw) * .65
                              and abs((ay + ah / 2) - (by + bh / 2)) <= max(ah, bh) * .8)
                if sobreposicao >= .25 or (mesma_area and parecido):
                    duplicado = True
                    # Só substitui por leitura que contenha mais informação e
                    # não seja apenas uma versão truncada do bloco atual.
                    if len(candidato.texto) > len(atual.texto) and candidato.confianca >= atual.confianca - 12:
                        atual.texto, atual.confianca = candidato.texto, candidato.confianca
                    break
            if not duplicado:
                existentes.append(candidato)
    existentes.sort(key=lambda b: (b.y, b.x))
    return Leitura(existentes, [(b.x, b.y, b.largura, b.altura) for b in existentes], categoria)


def combinar_blocos_habilidades(base: list[Bloco], leituras: list[list[Bloco]]) -> Leitura:
    """Une leituras OCR alternativas sem duplicar título/descrição."""
    existentes = list(base)
    for leitura in leituras:
        for candidato in leitura:
            cx = candidato.x + candidato.largura / 2
            cy = candidato.y + candidato.altura / 2
            duplicado = False
            for atual in existentes:
                ax, ay = atual.x, atual.y
                aw, ah = max(1, atual.largura), max(1, atual.altura)
                bx, by = candidato.x, candidato.y
                bw, bh = max(1, candidato.largura), max(1, candidato.altura)
                inter = max(0, min(ax + aw, bx + bw) - max(ax, bx)) * max(
                    0, min(ay + ah, by + bh) - max(ay, by))
                menor = min(aw * ah, bw * bh)
                mesma_posicao = (abs(cx - (ax + aw / 2)) <= max(aw, bw) * 0.6
                                 and abs(cy - (ay + ah / 2)) <= max(ah, bh) * 0.8)
                parecido = (candidato.texto.casefold() in atual.texto.casefold()
                            or atual.texto.casefold() in candidato.texto.casefold())
                if inter / max(1, menor) >= 0.25 or (mesma_posicao and parecido):
                    duplicado = True
                    break
            if not duplicado:
                existentes.append(candidato)
    existentes.sort(key=lambda b: (b.y, b.x))
    return Leitura(existentes,
                   [(b.x, b.y, b.largura, b.altura) for b in existentes], "habilidades")



def combinar_blocos_missoes(leituras: list[list[Bloco]]) -> Leitura:
    """Combina leituras da missão em unidades visuais completas.

    Cabeçalho, objetivo e descrição continuam separados entre si, mas as
    linhas de cada bloco (Goal/Description) viram uma única unidade. Assim a
    tradução pode ser desenhada abaixo do bloco inteiro, sem etiquetas ao lado
    de cada linha original.
    """
    resultado: list[Bloco] = []
    for indice_leitura, leitura in enumerate(leituras):
        candidatos_leitura = list(leitura)
        if indice_leitura in (1, 2) and len(candidatos_leitura) > 1:
            candidatos_leitura.sort(key=lambda b: (b.y, b.x))
            texto_unido = "\n".join(re.sub(r"\s+", " ", b.texto).strip()
                                    for b in candidatos_leitura if b.texto.strip())
            if texto_unido:
                x0 = min(b.x for b in candidatos_leitura)
                y0 = min(b.y for b in candidatos_leitura)
                x1 = max(b.x + b.largura for b in candidatos_leitura)
                y1 = max(b.y + b.altura for b in candidatos_leitura)
                confianca = sum(b.confianca for b in candidatos_leitura) / len(candidatos_leitura)
                candidatos_leitura = [Bloco(texto_unido, confianca, x0, y0, x1 - x0, y1 - y0)]
        for candidato in candidatos_leitura:
            texto = re.sub(r"\s+", " ", candidato.texto).strip()
            # Tesseract às vezes introduz pontuação no meio de rótulos de
            # botão por causa do brilho/gradiente azul. Corrige só padrões
            # conhecidos da interface, sem alterar frases comuns.
            texto = re.sub(r"\bAbandon[.,]\s+Quest\b", "Abandon Quest", texto, flags=re.IGNORECASE)
            texto = re.sub(r"\bCheck[.,]\s+Goals\b", "Check Goals", texto, flags=re.IGNORECASE)
            if not texto:
                continue
            chave = re.sub(r"[^a-z0-9]+", "", texto.casefold())
            duplicado = False
            for atual in resultado:
                outra = re.sub(r"[^a-z0-9]+", "", atual.texto.casefold())
                if chave == outra or (len(chave) > 8 and (chave in outra or outra in chave)):
                    duplicado = True
                    if candidato.confianca > atual.confianca:
                        atual.texto, atual.confianca = texto, candidato.confianca
                    break
            if not duplicado:
                candidato.texto = texto
                resultado.append(candidato)
    resultado.sort(key=lambda b: (b.y, b.x))
    return Leitura(resultado, [(b.x, b.y, b.largura, b.altura) for b in resultado], "missões")

def localizar_tesseract(configurado: str = "") -> str | None:
    candidatos = [configurado,
                  str(pasta_app() / "tesseract" / "tesseract.exe"),
                  os.path.expandvars(r"%ProgramFiles%\Tesseract-OCR\tesseract.exe"),
                  os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe")]
    for c in candidatos:
        if c and Path(c).is_file():
            return c
    return shutil.which("tesseract")


def preparar(img: Image.Image, escala: float, modo: str) -> Image.Image:
    if modo == "original":
        cinza = img.convert("RGB")
    else:
        cinza = img.convert("L")
    if escala != 1:
        cinza = cinza.resize((round(img.width * escala), round(img.height * escala)), Image.LANCZOS)
    if modo == "original":
        return cinza
    a = np.asarray(cinza)
    if modo == "texto_claro":       # letras claras sobre fundo variado
        return Image.fromarray(np.where(a > 175, 0, 255).astype(np.uint8))
    if modo == "texto_escuro":
        return cinza
    return Image.fromarray(255 - a) if np.median(a) < 128 else cinza  # auto




# Palavras curtas legítimas que aparecem isoladas em menus e diálogos.
# O filtro atua sobre o bloco inteiro: preserva frases com palavras reconhecíveis
# e números de interface, mas evita enviar fragmentos de cenário ao tradutor.
_PALAVRAS_CURTAS_TEXTO = {
    "i", "a", "an", "as", "at", "be", "by", "do", "go", "he", "if", "in",
    "is", "it", "me", "my", "no", "of", "on", "or", "so", "to", "up", "us",
    "we", "can", "the", "you", "why", "how", "are", "not", "and", "but", "for",
    "was", "who", "she", "him", "her", "our", "out", "one", "two", "too",
    "oh", "ok", "hp", "mp", "sp", "ep", "lv", "atk", "def", "exp",
    "buy", "use", "all", "new", "yes", "max", "min",
}

def texto_plausivel(texto: str) -> bool:
    """Descarta fragmentos curtos que parecem ruído visual do OCR."""
    limpo = texto.strip()
    if not limpo:
        return False
    tokens = re.findall(r"[A-Za-z]+|[0-9]+", limpo)
    if not tokens:
        return False
    palavras = [t.casefold() for t in tokens if t.isalpha()]
    if any(len(p) >= 4 for p in palavras):
        return True
    if any(t.isdigit() for t in tokens):
        return True
    return bool(palavras) and all(p in _PALAVRAS_CURTAS_TEXTO for p in palavras)


def tem_palavra(texto: str) -> bool:
    return bool(re.search(r"[^\W\d_]{2,}", texto)) or bool(re.search(r"[぀-ヿ一-鿿]", texto))


# Rótulos curtos comuns no Toram e em interfaces de jogos. Um token curto
# fora desta lista, isolado, costuma ser fragmento de cenário/ícone reconhecido
# pelo OCR (ex.: "CAS", "Sy", "meu") e não deve gerar uma chamada de tradução.
_PALAVRAS_CURTAS_VALIDAS = {
    "i", "a", "no", "ok", "hp", "mp", "sp", "ep", "exp", "lv", "atk", "matk",
    "def", "mdef", "str", "int", "vit", "agi", "dex", "luk", "yes", "buy",
    "use", "all", "new", "set", "get", "max", "min", "off", "on", "up", "go",
    "to", "in", "of", "at", "is", "it", "be", "or", "an", "as", "we", "me",
    "my", "he", "do", "if", "vs", "th", "st", "nd", "rd",
}


_PALAVRAS_DIALOGO_COM_PONTUACAO = {
    "hello", "hi", "hey", "look", "wait", "help", "stop", "sorry", "thanks",
    "please", "right", "well", "what", "where", "when", "why", "yes", "yeah",
    "no", "okay", "ok", "hmm", "oh", "ah", "wow", "go", "run", "come",
}


def texto_curto_valido(texto: str) -> bool:
    """Filtra palavras isoladas curtas com pontuação suspeita do OCR."""
    limpo = texto.strip()
    tokens = re.findall(r"[^\W\d_]+", limpo, flags=re.UNICODE)
    if len(tokens) != 1:
        return True
    token = tokens[0].casefold()
    pontuacao_terminal = bool(re.search(r"[,;:]$|\.$", limpo))
    if (pontuacao_terminal and len(token) <= 6
            and token not in _PALAVRAS_DIALOGO_COM_PONTUACAO
            and token not in _PALAVRAS_CURTAS_VALIDAS):
        return False
    return len(token) >= 4 or token in _PALAVRAS_CURTAS_VALIDAS


# palavras que só fazem sentido depois do pronome "I", que o OCR confunde com "|"
_APOS_EU = {"am", "will", "would", "can", "can't", "cannot", "could", "have", "had", "was", "need",
            "want", "think", "know", "do", "don't", "did", "found", "got", "just"}


def _corrigir_pronome(dados: dict) -> list[str]:
    textos = [t.strip() for t in dados["text"]]
    for i, t in enumerate(textos[:-1]):
        if (t == "|" and textos[i + 1].lower().replace("’", "'") in _APOS_EU
                and 0 <= dados["left"][i + 1] - dados["left"][i] - dados["width"][i] <= dados["height"][i]):
            textos[i] = "I"
    return textos


def montar_blocos(dados: dict, confianca_minima: int, escala: float = 1.0,
                  categoria: str = "geral", largura: int | None = None) -> list[Bloco]:
    """Monta frases pela posição das palavras. Se qualquer linha de uma frase for
    duvidosa, a frase inteira é descartada, em vez de traduzida pela metade.
    `largura` é a da região, em pixels da imagem original."""
    palavras = []
    for i, texto in enumerate(_corrigir_pronome(dados)):
        conf = float(dados["conf"][i])
        if not texto or conf < 0:
            continue
        # remove ruído de ícones/bordas: símbolos soltos e pouco confiáveis
        if not re.search(r"[^\W_]", texto) and conf < confianca_minima:
            continue
        palavras.append(Palavra(texto, conf, dados["left"][i], dados["top"][i],
                                dados["width"][i], dados["height"][i]))
    if not palavras:
        return Leitura(categoria=categoria)
    ocupadas = [(round(l.x / escala), round(l.y / escala), round((l.direita - l.x) / escala),
                 round((l.base - l.y) / escala))
                for l in montar_linhas([p for p in palavras if p.conf >= 30])] if any(
        p.conf >= 30 for p in palavras) else []
    largura_px = largura * escala if largura else max(p.x + p.w for p in palavras)

    def duvidosa(linha):
        media = sum(p.conf for p in linha.palavras) / len(linha.palavras)
        return media < confianca_minima or any(
            p.conf < confianca_minima - 30 and re.search(r"[^\W\d_]", p.texto) for p in linha.palavras)

    blocos, valores = [], []
    for grupo in agrupar(montar_linhas(palavras), categoria, largura_px):
        texto = " ".join(l.texto for l in grupo)
        if not texto_plausivel(texto):
            continue
        if any(duvidosa(l) for l in grupo):
            continue
        # Evita traduzir conteúdo externo ao jogo que pode aparecer em capturas
        # (por exemplo, caminhos do Windows, URLs e identificadores de arquivos).
        # O filtro é aplicado ao bloco completo para não descartar rótulos normais.
        texto_normalizado = re.sub(r"\s+", " ", texto).strip()
        if re.search(r"(?i)(?:[a-z]:\\|\\\\[^\\]+\\|https?://|www\.)", texto_normalizado):
            continue
        if re.search(r"(?i)\b(?:users|appdata|program files|windows\\system32)\b", texto_normalizado):
            continue
        if not tem_palavra(texto):
            if len(grupo) == 1 and re.search(r"\d", texto):
                valores.append(grupo[0])
            continue
        # Fragmentos de 1 a 3 letras só são aceitos quando são rótulos
        # conhecidos. Frases compostas ("I can", "HP Cost") não são afetadas.
        if len(grupo) == 1 and len(grupo[0].palavras) == 1 and not texto_curto_valido(texto):
            continue
        todas = [p for l in grupo for p in l.palavras]
        x, y = min(l.x for l in grupo), min(l.y for l in grupo)
        blocos.append(Bloco(texto, sum(p.conf for p in todas) / len(todas),
                            round(x / escala), round(y / escala),
                            round((max(l.direita for l in grupo) - x) / escala),
                            round((max(l.base for l in grupo) - y) / escala)))
    # cada número solto pertence ao texto mais próximo à sua esquerda, na mesma altura
    for v in sorted(valores, key=lambda l: l.x):
        meio = (v.y + v.base) / 2 / escala
        donos = [b for b in blocos if b.y <= meio <= b.y + b.altura and b.x < v.x / escala]
        if donos:
            dono = max(donos, key=lambda b: b.x)
            dono.valor = f"{dono.valor} {v.texto}".strip()
    return Leitura(sorted(blocos, key=lambda b: (b.y, b.x)), ocupadas, categoria)


class MotorTesseract:
    def __init__(self, caminho: str = ""):
        self.caminho = localizar_tesseract(caminho)

    def reconhecer(self, img: Image.Image, idioma: str = "en", confianca_minima: int = 65,
                   escala: float = 2.0, modo: str = "auto",
                   categoria: str = "geral") -> list[Bloco]:
        if not self.caminho:
            raise ErroOCR("Tesseract não encontrado. Instale-o ou informe o caminho na aba OCR.")
        import pytesseract

        pytesseract.pytesseract.tesseract_cmd = self.caminho
        try:
            dados = pytesseract.image_to_data(
                preparar(img, escala, modo), lang=IDIOMAS_TESSERACT.get(idioma, "eng"),
                config="--psm 11" if min(img.size) > 400 else "--psm 6",
                output_type=pytesseract.Output.DICT, timeout=20)
            base = montar_blocos(dados, confianca_minima, escala, categoria, img.width)
            # Classifica usando também os tokens brutos do Tesseract. A janela
            # de missão tem uma caixa escura que pode parecer diálogo; detectar
            # Quest/Goal/Description antes evita que o leitor de história tome
            # conta da tela inteira.
            categoria_detectada = classificar_categoria(" ".join(
                str(t) for t in dados.get("text", []) if str(t).strip()))

            # Menus, inventário e listas do Toram costumam ter várias linhas
            # alinhadas. O PSM 11 é bom para texto espalhado, mas pode perder
            # linhas de tabelas/listas. Quando a primeira leitura vier vazia ou
            # muito curta, fazemos uma segunda tentativa em modo de bloco.
            # A segunda leitura só substitui a primeira se trouxer mais texto
            # plausível; assim evitamos trocar uma leitura boa por ruído.
            total_base = sum(len(b.texto) for b in base)
            if categoria != "geral" and (not base or total_base < 12):
                dados_bloco = pytesseract.image_to_data(
                    preparar(img, escala, modo),
                    lang=IDIOMAS_TESSERACT.get(idioma, "eng"),
                    config="--psm 6",
                    output_type=pytesseract.Output.DICT, timeout=15)
                alternativa = montar_blocos(
                    dados_bloco, max(35, confianca_minima - 15), escala, categoria, img.width)
                total_alt = sum(len(b.texto) for b in alternativa)
                if total_alt > total_base and alternativa:
                    base = alternativa

            # A tela de habilidades frequentemente apresenta o título com boa
            # confiança, mas perde a descrição menor em PSM 11. Uma leitura
            # complementar em bloco recupera linhas contínuas sem substituir
            # a leitura principal por uma alternativa menor.
            if categoria == "habilidades" and (not base or sum(len(b.texto) for b in base) < 28):
                dados_skill = pytesseract.image_to_data(
                    preparar(img, escala, modo),
                    lang=IDIOMAS_TESSERACT.get(idioma, "eng"),
                    config="--psm 6",
                    output_type=pytesseract.Output.DICT, timeout=15)
                alternativa_skill = montar_blocos(
                    dados_skill, max(32, confianca_minima - 18), escala,
                    "habilidades", img.width)
                if sum(len(b.texto) for b in alternativa_skill) > sum(len(b.texto) for b in base):
                    base = combinar_blocos_categoria(
                        list(base), [list(alternativa_skill)], "habilidades")
                    base.categoria = "habilidades"

            # A história do Toram usa uma caixa larga e escura no topo da tela.
            # O OCR geral (PSM 11) trata cada linha como texto independente e
            # pode descartar linhas por confiança baixa. Releitura focada:
            # recorta a caixa, usa PSM 6 (bloco de texto) e agrupa como diálogo.
            if (categoria == "geral" and categoria_detectada != "missões"
                    and img.width >= 900 and img.height >= 500):
                x0 = round(img.width * 0.105)
                x1 = round(img.width * 0.895)
                y0 = round(img.height * 0.005)
                y1 = round(img.height * 0.32)
                recorte = img.crop((x0, y0, x1, y1))
                cinza = np.asarray(recorte.convert("L"))
                # A caixa do diálogo tem fundo predominantemente escuro.
                if float(np.mean(cinza < 95)) >= 0.22:
                    resultados = []
                    for psm in (6, 4):
                        dados_d = pytesseract.image_to_data(
                            preparar(recorte, escala, modo),
                            lang=IDIOMAS_TESSERACT.get(idioma, "eng"),
                            config=f"--psm {psm}",
                            output_type=pytesseract.Output.DICT, timeout=12)
                        blocos_d = montar_blocos(
                            dados_d, max(35, confianca_minima - 25), escala,
                            "diálogos", recorte.width)
                        # Prioriza leitura que recupera uma frase contínua, não
                        # um punhado de palavras isoladas.
                        pontuacao = sum(
                            len(b.texto) + min(len(b.texto.split()), 30) * 4
                            for b in blocos_d if len(b.texto.split()) >= 3
                        )
                        resultados.append((pontuacao, blocos_d))
                    _, dialogo = max(resultados, key=lambda item: item[0])
                    if dialogo:
                        # Em diálogos grandes, o OCR pode capturar palavras do
                        # cenário e ornamentos próximos à caixa. A fala costuma
                        # ocupar a faixa central do recorte; descartamos fragmentos
                        # nas bordas e palavras curtas isoladas antes de unir linhas.
                        frases = []
                        for b in dialogo:
                            palavras = b.texto.split()
                            centro_x = b.x + b.largura / 2
                            centro_y = b.y + b.altura / 2
                            dentro = (recorte.width * 0.045 <= centro_x <= recorte.width * 0.955
                                      and recorte.height * 0.16 <= centro_y <= recorte.height * 0.96)
                            frase_completa = len(palavras) >= 3
                            frase_curta_forte = (len(palavras) == 2 and len(b.texto) >= 10
                                                 and b.confianca >= max(55, confianca_minima - 15))
                            if dentro and (frase_completa or frase_curta_forte):
                                frases.append(b)
                        if frases:
                            dialogo = frases
                        # Uma caixa de história não deve produzir várias legendas
                        # independentes para cada linha: combina os blocos em uma
                        # única fala, respeitando a ordem visual.
                        if len(dialogo) > 1:
                            dialogo = [Bloco(
                                " ".join(b.texto.strip() for b in sorted(dialogo, key=lambda v: (v.y, v.x))),
                                sum(b.confianca for b in dialogo) / len(dialogo),
                                min(b.x for b in dialogo), min(b.y for b in dialogo),
                                max(b.x + b.largura for b in dialogo) - min(b.x for b in dialogo),
                                max(b.y + b.altura for b in dialogo) - min(b.y for b in dialogo))]
                        # Restaura as coordenadas da leitura focada para a
                        # captura inteira. Se o OCR geral também encontrou texto
                        # fora da faixa superior, não descartamos esses blocos:
                        # isso pode ser inventário, lista ou menu na mesma tela.
                        # Quando toda a leitura geral está na faixa do diálogo,
                        # a leitura focada continua sendo prioritária para evitar
                        # palavras incidentais do cenário.
                        dialogo_global = [
                            Bloco(b.texto, b.confianca, b.x + x0, b.y + y0,
                                  b.largura, b.altura, b.valor)
                            for b in dialogo
                        ]
                        fora_da_faixa_dialogo = [
                            b for b in base
                            if b.y + max(1, b.altura) > img.height * 0.32
                        ]
                        if fora_da_faixa_dialogo:
                            base = combinar_blocos_categoria(
                                base, [dialogo_global], "diálogos")
                        else:
                            base = Leitura(
                                dialogo_global,
                                [(b.x, b.y, b.largura, b.altura) for b in dialogo_global],
                                "diálogos"
                            )
            # Classifica a tela sem exigir regiões desenhadas pelo usuário.
            # Só muda de categoria com pelo menos duas pistas consistentes;
            # isso evita que palavras isoladas do cenário escolham um perfil errado.
            if categoria == "geral" and base and getattr(base, "categoria", "geral") == "geral":
                categoria_auto = classificar_categoria(" ".join(b.texto for b in base))
                if categoria_auto != "geral":
                    base = montar_blocos(dados, confianca_minima, escala, categoria_auto, img.width)
                    base.categoria = categoria_auto

            # A janela de detalhes da missão tem áreas previsíveis: título no
            # cabeçalho, objetivo, descrição em várias linhas e botões. O OCR
            # da tela inteira costuma privilegiar o título e perder o corpo.
            # Fazemos leituras independentes dessas regiões e restauramos as
            # coordenadas para a captura original.
            categoria_lida = getattr(base, "categoria", "geral")
            texto_base = " ".join(b.texto for b in base).casefold()
            # O primeiro OCR pode reconhecer apenas o rótulo "Quest" ou o título.
            # Ainda assim, tentamos ler as regiões de Goal e Description.
            tela_missoes = (categoria == "missões" or categoria_lida == "missões"
                            or categoria_detectada == "missões"
                            or bool(re.search(r"\bquest\b", texto_base)))
            if tela_missoes and img.width >= 700 and img.height >= 400:
                regioes_missao = [
                    (0.30, 0.205, 0.86, 0.285),  # título da missão
                    (0.12, 0.325, 0.88, 0.445), # [Goal] + objetivo
                    (0.12, 0.455, 0.88, 0.715), # [Description] + texto longo
                    (0.14, 0.835, 0.86, 0.99),  # botões inferiores
                    (0.89, 0.485, 0.995, 0.625),# View Details
                ]
                leituras_missao = []
                for rx0, ry0, rx1, ry1 in regioes_missao:
                    x0, y0 = round(img.width * rx0), round(img.height * ry0)
                    x1, y1 = round(img.width * rx1), round(img.height * ry1)
                    if x1 - x0 < 25 or y1 - y0 < 15:
                        continue
                    recorte_missao = img.crop((x0, y0, x1, y1))
                    # PSM 6 mantém linhas de descrição no mesmo bloco; PSM 11
                    # recupera títulos e rótulos curtos dos botões.
                    modos = (6, 11) if (ry0 in (0.325, 0.455, 0.875)) else (11, 6)
                    melhor = []
                    melhor_pontuacao = -1
                    for psm in modos:
                        dados_m = pytesseract.image_to_data(
                            preparar(recorte_missao, escala, modo),
                            lang=IDIOMAS_TESSERACT.get(idioma, "eng"),
                            config=f"--psm {psm}",
                            output_type=pytesseract.Output.DICT, timeout=12)
                        blocos_m = montar_blocos(dados_m, max(28, confianca_minima - 25),
                                                 escala, "missões", recorte_missao.width)
                        pontuacao = sum(len(b.texto) + max(0, b.confianca - 40) / 10 for b in blocos_m)
                        if pontuacao > melhor_pontuacao:
                            melhor, melhor_pontuacao = blocos_m, pontuacao
                    for b in melhor:
                        b.x += x0
                        b.y += y0
                    leituras_missao.append(melhor)
                especializada = combinar_blocos_missoes(leituras_missao)
                # Só substitui a leitura geral quando a leitura especializada
                # realmente recupera conteúdo; caso contrário, preserva o OCR
                # original para não apagar texto útil.
                if especializada and sum(len(b.texto) for b in especializada) >= max(8, len(texto_base) // 3):
                    base = especializada

            # Segunda passagem adaptativa para inventário, equipamentos, itens,
            # menus e monstros. Só roda quando a leitura normal parece incompleta
            # ou pouco confiável, para não aumentar o custo em cada quadro.
            categoria_base = getattr(base, "categoria", categoria)
            categorias_adaptativas = {"inventário", "equipamentos", "itens", "menus", "monstros"}
            if categoria_base in categorias_adaptativas:
                confiancas = [b.confianca for b in base]
                media_confianca = sum(confiancas) / len(confiancas) if confiancas else 0
                caracteres = sum(len(b.texto) for b in base)
                if not base or caracteres < 45 or media_confianca < max(58, confianca_minima + 5):
                    extras_categoria = []
                    for variante in variantes_categoria(img, escala, categoria_base):
                        for psm in (6, 11):
                            dados_var = pytesseract.image_to_data(
                                variante, lang=IDIOMAS_TESSERACT.get(idioma, "eng"),
                                config=f"--psm {psm}", output_type=pytesseract.Output.DICT, timeout=12)
                            extras_categoria.append(montar_blocos(
                                dados_var, max(30, confianca_minima - 25), escala,
                                categoria_base, img.width))
                    base = combinar_blocos_categoria(base, extras_categoria, categoria_base)

            # A tela de equipamento do Toram tem dois painéis densos: detalhes
            # do item à esquerda e seleção/lista de armas à direita. A leitura
            # da tela inteira pode perder linhas pequenas sobre o fundo do jogo.
            # Fazemos leituras focadas nessas áreas e combinamos por posição,
            # sem substituir texto já reconhecido por fragmentos menores.
            if (categoria == "equipamentos" or getattr(base, "categoria", "geral") == "equipamentos") and img.width >= 900 and img.height >= 500:
                regioes_equipamento = [
                    (0.00, 0.14, 0.45, 0.90),  # nome e atributos do equipamento
                    (0.60, 0.14, 0.995, 0.30), # cabeçalho/seleção da arma
                    (0.60, 0.25, 0.995, 0.86), # lista de equipamentos
                    (0.66, 0.87, 0.96, 0.99), # botão de troca
                ]
                leituras_equipamento = []
                for rx0, ry0, rx1, ry1 in regioes_equipamento:
                    x0, y0 = round(img.width * rx0), round(img.height * ry0)
                    x1, y1 = round(img.width * rx1), round(img.height * ry1)
                    if x1 - x0 < 30 or y1 - y0 < 18:
                        continue
                    recorte_eq = img.crop((x0, y0, x1, y1))
                    # PSM 11 detecta rótulos isolados; PSM 6 recupera linhas
                    # de atributos que pertencem ao mesmo painel.
                    for psm in (11, 6):
                        dados_eq = pytesseract.image_to_data(
                            preparar(recorte_eq, escala, modo),
                            lang=IDIOMAS_TESSERACT.get(idioma, "eng"),
                            config=f"--psm {psm}", output_type=pytesseract.Output.DICT, timeout=12)
                        blocos_eq = montar_blocos(
                            dados_eq, max(28, confianca_minima - 28), escala,
                            "equipamentos", recorte_eq.width)
                        for b in blocos_eq:
                            b.x += x0
                            b.y += y0
                        leituras_equipamento.append(blocos_eq)
                if leituras_equipamento:
                    base = combinar_blocos_categoria(
                        list(base), leituras_equipamento, "equipamentos")
                    base.categoria = "equipamentos"

            # A tela de habilidades mistura títulos grandes com descrições
            # menores e de baixo contraste. Além do OCR normal, lê versões
            # realçadas com vários modos de segmentação e confiança reduzida.
            if categoria == "habilidades" or getattr(base, "categoria", "geral") == "habilidades":
                leituras_extra = []
                # PSM 6/4 na captura original recuperam parágrafos e colunas.
                for psm in (6, 4):
                    dados_extra = pytesseract.image_to_data(
                        preparar(img, escala, modo),
                        lang=IDIOMAS_TESSERACT.get(idioma, "eng"),
                        config=f"--psm {psm}",
                        output_type=pytesseract.Output.DICT, timeout=15)
                    leituras_extra.append(montar_blocos(
                        dados_extra, max(30, confianca_minima - 30), escala,
                        "habilidades", img.width))
                # Duas imagens realçadas + PSM 6/12: melhora letras cinza,
                # pequenas e sobre fundos texturizados sem mexer na captura.
                for indice, variante in enumerate(variantes_habilidades(img, escala)):
                    # A versão nitidificada é mais útil como leitura de linhas
                    # (PSM 6); as versões de contraste/binária também tentam
                    # PSM 12 para recuperar descrições curtas e rótulos isolados.
                    modos_psm = (6,) if indice == 1 else (6, 12)
                    for psm in modos_psm:
                        dados_extra = pytesseract.image_to_data(
                            variante, lang=IDIOMAS_TESSERACT.get(idioma, "eng"),
                            config=f"--psm {psm}",
                            output_type=pytesseract.Output.DICT, timeout=15)
                        leituras_extra.append(montar_blocos(
                            dados_extra, max(28, confianca_minima - 32), escala,
                            "habilidades", img.width))
                base = combinar_blocos_habilidades(base, leituras_extra)
        except Exception as e:
            raise ErroOCR(f"Falha no OCR: {e}") from e
        return base
