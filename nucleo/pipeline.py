"""Integra captura, OCR e tradução em segundo plano (sem depender da interface).

Com `assincrono=True` a tradução roda em outra thread: a captura continua, cada
tradução aparece assim que fica pronta e textos que sumiram são retirados.
"""
from __future__ import annotations

import logging
import queue
import time
from difflib import SequenceMatcher
import threading
from dataclasses import dataclass, field, replace

import numpy as np

from captura.mudancas import DetectorMudanca, miniatura, fracao_diferente
from captura.presenca import assinatura, presente
from captura.regioes import cobrir, origens, para_pixels, recortes
from traducao.tradutor import equivalente
from diagnostico.capturas import GravadorFalhasOCR
from configuracoes.config import pasta_dados
from reconhecimento.qualidade import avaliar_texto
from reconhecimento.estabilidade import ConfirmadorLeituras

log = logging.getLogger("toram.pipeline")


_PRIORIDADE_TRADUCAO = {
    "diálogos": 0, "missões": 0, "habilidades": 1,
    "equipamentos": 2, "itens": 2, "inventário": 3,
    "menus": 4, "monstros": 4, "chat": 5, "geral": 6,
}


def prioridade_traducao(categoria: str) -> int:
    """Menor valor representa texto mais urgente para traduzir."""
    return _PRIORIDADE_TRADUCAO.get(categoria, 6)


@dataclass
class Item:
    texto: str
    categoria: str
    valor: str
    caixa: tuple          # (x, y, largura, altura) na janela do jogo
    assin: object = None
    res: object = None
    falhas_ocr: int = 0
    leituras_parciais: int = 0


@dataclass
class Cena:
    """Tudo que a camada de etiquetas precisa para desenhar."""
    itens: list
    ocupadas: list = field(default_factory=list)    # textos do jogo
    protegidas: list = field(default_factory=list)  # regiões marcadas como ignoradas
    origem: tuple = (0, 0)
    tamanho: tuple = (0, 0)
    imagem: object = None


class Pipeline:
    def __init__(self, cfg, obter_quadro, motor_ocr, tradutor, banco,
                 ao_atualizar=lambda itens: None, ao_status=lambda texto: None,
                 areas_proprias=lambda: [], ao_cena=lambda cena: None, assincrono=False):
        """obter_quadro() -> (imagem | None, (x, y) na tela, motivo)."""
        self.cfg, self.obter_quadro, self.ocr = cfg, obter_quadro, motor_ocr
        self.tradutor, self.banco = tradutor, banco
        self._gravador_ocr = GravadorFalhasOCR(pasta_dados() / "diagnostico_ocr")
        self.ao_atualizar, self.ao_status, self.ao_cena = ao_atualizar, ao_status, ao_cena
        self.areas_proprias = areas_proprias   # retângulos de tela a ignorar
        self.assincrono = assincrono
        self._detectores: dict[str, DetectorMudanca] = {}
        self._confirmador_ocr = ConfirmadorLeituras(2, 82)
        self._zonas_confirmacao: set[str] = set()
        self._visiveis: dict[str, list[Item]] = {}
        self._ocupadas: dict[str, list] = {}
        self._ultimo_envio: list | None = []
        self._ultima_cena = None
        self._ultimo_status = ""
        self._parar = threading.Event()
        self._pausado = threading.Event()
        self._agora = threading.Event()
        self._acordar = threading.Event()
        self._thread = None
        self._fila: queue.Queue = queue.Queue()
        self._prontos: queue.Queue = queue.Queue()
        self._em_voo: set = set()
        self._desejados: set = set()
        self._trabalhador = None

    # ---- controle
    @property
    def rodando(self) -> bool:
        return bool(self._thread and self._thread.is_alive()) and not self._parar.is_set()

    @property
    def pausado(self) -> bool:
        return self._pausado.is_set()

    def iniciar(self) -> None:
        if self.rodando:
            return self.retomar()
        self._parar.clear()
        self._pausado.clear()
        self._fila, self._em_voo = queue.Queue(), set()
        self._thread = threading.Thread(target=self._laco, daemon=True, name="toram-pipeline")
        self._thread.start()

    def pausar(self) -> None:
        self._pausado.set()
        self._status("Pausado")

    def retomar(self) -> None:
        self._ultimo_envio = self._ultima_cena = None   # reenvia o que está na tela
        self._pausado.clear()
        self._acordar.set()

    def parar(self, esperar: float = 3.0) -> None:
        self._parar.set()
        self._acordar.set()
        self._fila.put(None)
        if self._thread:
            self._thread.join(esperar)
        if self._trabalhador:
            self._trabalhador.join(0.5)
        self._status("Parado")

    def traduzir_agora(self) -> None:
        self._agora.set()
        self._acordar.set()

    # ---- processamento
    def _status(self, texto: str) -> None:
        # um ciclo em andamento não sobrescreve "Pausado" nem "Parado"
        if (self._parar.is_set() and texto != "Parado") or (
                self._pausado.is_set() and texto not in ("Pausado", "Parado")):
            return
        if texto != self._ultimo_status:
            self._ultimo_status = texto
            self.ao_status(texto)

    def _laco(self) -> None:
        while not self._parar.is_set():
            if not self._pausado.is_set():
                try:
                    forcar = self._agora.is_set()
                    self._agora.clear()
                    self.passo(forcar=forcar)
                except Exception as e:  # um erro num ciclo não derruba o tradutor
                    log.exception("erro no ciclo")
                    self._detectores.clear()   # tenta o mesmo quadro de novo
                    self._status(f"Erro: {e}")
                    self._parar.wait(3)
            self._acordar.wait(self.cfg.intervalo)
            self._acordar.clear()

    def passo(self, forcar: bool = False) -> None:
        img, origem, motivo = self.obter_quadro()
        if img is None:
            # sem o jogo visível, nenhuma tradução antiga pode ficar na tela
            self._desejados = set()   # não gasta pedidos com o que não está visível
            self._emitir([], Cena([], origem=origem))
            self._status(motivo)
            return
        ox, oy = origem
        proprias = [(x - ox, y - oy, x - ox + w, y - oy + h) for x, y, w, h in self.areas_proprias()]
        img = cobrir(img, [(max(0, a), max(0, b), min(img.width, c), min(img.height, d))
                           for a, b, c, d in proprias])
        cinza = np.asarray(img.convert("L"), dtype=np.int16)
        zonas = recortes(img, self.cfg.regioes)
        cantos = origens(img.size, self.cfg.regioes)
        ativas = {z[0] for z in zonas}
        for antiga in set(self._visiveis) - ativas:
            del self._visiveis[antiga]
            self._ocupadas.pop(antiga, None)
        if forcar:
            getattr(self.tradutor, "liberar", lambda: None)()
        processadas = set()
        for zona, categoria, recorte in zonas:
            det = self._detectores.setdefault(zona, DetectorMudanca(self.cfg.limiar_mudanca, espera_maxima=1.0))
            if forcar:
                det.reiniciar()
            mudou = det.deve_processar(recorte)
            # Uma mudança nítida pode ser a remoção/substituição de uma linha.
            # Não esperamos a estabilização completa para retirar a tradução velha.
            processado = getattr(det, "_processado", None)
            mudou_significativamente = (processado is not None and
                fracao_diferente(miniatura(recorte), processado) > det.limiar)
            if mudou or mudou_significativamente or forcar or zona in self._zonas_confirmacao:
                self._ler(zona, categoria, recorte, cantos[zona], cinza)
                processadas.add(zona)
        # Mesmo quando a imagem ainda não estabilizou para uma nova leitura OCR,
        # remove rótulos cujos pixels originais já desapareceram. Diálogos têm
        # tolerância de um quadro para não piscar durante animações.
        for zona in set(self._visiveis) - processadas:
            mantidos = []
            for item in self._visiveis[zona]:
                if presente(cinza, item.assin):
                    item.falhas_ocr = 0
                    mantidos.append(item)
                else:
                    item.falhas_ocr += 1
                    limite = 2 if item.categoria == "diálogos" and len(item.texto) >= 40 else 1
                    if item.falhas_ocr < limite:
                        mantidos.append(item)
            self._visiveis[zona] = mantidos
        self._receber()
        protegidas = [(a, b, c - a, d - b) for a, b, c, d in
                      (para_pixels(r, *img.size) for r in self.cfg.regioes if r.get("tipo") == "ignorar")]

        def emitir():
            self._publicar(img, cinza, origem, protegidas)

        emitir()
        pendentes = [i for z, _, _ in zonas for i in self._visiveis.get(z, [])
                     if i.res is None or not i.res.traduzido]
        # Prioriza o texto que normalmente exige atenção imediata do jogador.
        # A ordenação é estável: itens da mesma categoria mantêm a ordem visual.
        pendentes.sort(key=lambda item: prioridade_traducao(item.categoria))
        if self.assincrono:
            self._enviar(pendentes)
        else:
            for item in pendentes:
                if self._parar.is_set():
                    break
                self._concluir(item, self.tradutor.traduzir(item.texto, item.categoria))
                emitir()
        falhas = [i.res.aviso for z, _, _ in zonas for i in self._visiveis.get(z, [])
                  if i.res and i.res.aviso]
        self._status(f"Aviso: {falhas[0]}" if falhas else "Traduzindo")

    def _ler(self, zona, categoria, recorte, canto, cinza) -> None:
        inicio_ocr = time.perf_counter()
        try:
            blocos = self.ocr.reconhecer(recorte, self.cfg.idioma_origem, self.cfg.confianca_minima,
                                         self.cfg.escala_ocr, self.cfg.modo_imagem, categoria)
        except Exception as exc:
            if getattr(self.cfg, "salvar_capturas_ocr", False):
                self._gravador_ocr.registrar(recorte, zona, categoria, "erro_ocr")
            log.exception("falha OCR zona=%s categoria=%s", zona, categoria)
            self._status(f"Falha no OCR: {exc}")
            return
        duracao_ocr = (time.perf_counter() - inicio_ocr) * 1000
        # Avalia cada bloco antes de enviar ao tradutor. Fragmentos claramente
        # suspeitos são descartados; os limítrofes ficam registrados no log.
        filtrados = []
        aguardando_confirmacao = False
        for bloco in blocos:
            confianca = getattr(bloco, "confianca", 100)
            avaliacao = avaliar_texto(bloco.texto, confianca)
            if getattr(self.cfg, "confirmar_ocr_baixa_confianca", True):
                if not self._confirmador_ocr.aceitar(zona, bloco.texto, confianca):
                    aguardando_confirmacao = True
                    continue
            if avaliacao["status"] == "nao_reconhecido":
                if getattr(self.cfg, "salvar_capturas_ocr", False):
                    self._gravador_ocr.registrar(recorte, zona, categoria, "baixa_qualidade")
                log.debug("OCR descartado zona=%s score=%s texto=%r", zona, avaliacao["pontuacao"], bloco.texto[:100])
                continue
            filtrados.append(bloco)
            if avaliacao["status"] == "revisar":
                log.info("OCR revisar zona=%s score=%s texto=%r", zona, avaliacao["pontuacao"], bloco.texto[:100])
        if aguardando_confirmacao:
            self._zonas_confirmacao.add(zona)
        else:
            self._zonas_confirmacao.discard(zona)
        if len(filtrados) != len(blocos):
            classe = type(blocos)
            try:
                blocos = classe(filtrados, getattr(blocos, "ocupadas", []), getattr(blocos, "categoria", categoria))
            except Exception:
                blocos = filtrados
        if blocos:
            log.info("OCR zona=%s categoria=%s blocos=%d caracteres=%d duracao_ms=%.1f",
                     zona, getattr(blocos, "categoria", categoria), len(blocos),
                     sum(len(b.texto) for b in blocos), duracao_ocr)
        else:
            log.debug("OCR zona=%s sem_texto duracao_ms=%.1f", zona, duracao_ocr)
            if getattr(self.cfg, "salvar_capturas_ocr", False):
                self._gravador_ocr.registrar(recorte, zona, categoria, "sem_texto")
        cx, cy = canto
        anteriores = self._visiveis.get(zona, [])
        itens = []
        usados = set()
        categoria_lida = getattr(blocos, "categoria", None) or categoria
        if categoria_lida == "geral" and categoria != "geral":
            categoria_lida = categoria
        for b in blocos:
            categoria_item = getattr(b, "categoria", categoria_lida)
            caixa = (b.x + cx, b.y + cy, b.largura, b.altura)

            # Em falas de história, efeitos/animações podem fazer o OCR ler
            # apenas a primeira linha de um bloco multilinha. Depois que o bloco
            # completo foi traduzido, uma leitura que seja apenas um fragmento
            # dele nunca deve substituir a tradução completa. A retenção termina
            # quando o OCR reconhece texto realmente diferente ou a região some.
            parcial = None
            if categoria_item == "diálogos" and len(b.texto) >= 20:
                for antigo in anteriores:
                    if (id(antigo) in usados or antigo.categoria != "diálogos"
                            or not (antigo.res and antigo.res.traduzido)
                            or len(antigo.texto) < 40
                            or len(b.texto) >= len(antigo.texto) * 0.85):
                        continue
                    ax, ay, aw, ah = antigo.caixa
                    nx, ny, nw, nh = caixa
                    inter = max(0, min(ax + aw, nx + nw) - max(ax, nx)) * max(0, min(ay + ah, ny + nh) - max(ay, ny))
                    menor = max(1, min(aw * ah, nw * nh))
                    similaridade = SequenceMatcher(None, antigo.texto.casefold(), b.texto.casefold()).ratio()
                    contem_fragmento = b.texto.casefold() in antigo.texto.casefold()
                    if inter / menor >= 0.60 and (similaridade >= 0.60 or contem_fragmento):
                        parcial = antigo
                        break
            if parcial is not None:
                usados.add(id(parcial))
                itens.append(Item(parcial.texto, categoria_item, b.valor, caixa,
                                  assinatura(cinza, caixa), parcial.res, 0,
                                  parcial.leituras_parciais + 1))
                continue

            igual = next((a for a in anteriores if id(a) not in usados and a.res and a.res.traduzido
                          and equivalente(a.texto, b.texto)), None)
            # Em blocos longos, o OCR pode trocar uma ou duas letras entre quadros.
            # Se a caixa é praticamente a mesma e a frase é muito semelhante, reutiliza
            # a tradução pronta em vez de apagar a legenda e pedir tudo novamente.
            if igual is None and len(b.texto) >= 28:
                melhor, pontuacao = None, 0.0
                for a in anteriores:
                    if id(a) in usados or not (a.res and a.res.traduzido):
                        continue
                    ax, ay, aw, ah = a.caixa
                    nx, ny, nw, nh = caixa
                    inter = max(0, min(ax + aw, nx + nw) - max(ax, nx)) * max(0, min(ay + ah, ny + nh) - max(ay, ny))
                    menor = max(1, min(aw * ah, nw * nh))
                    sobreposicao = inter / menor
                    similaridade = SequenceMatcher(None, a.texto.casefold(), b.texto.casefold()).ratio()
                    if sobreposicao >= 0.55 and similaridade >= 0.90 and similaridade > pontuacao:
                        melhor, pontuacao = a, similaridade
                igual = melhor
            if igual is not None:
                usados.add(id(igual))
                # Mantém a frase original já traduzida; atualiza apenas a caixa e a
                # assinatura visual para tolerar pequenas oscilações do reconhecimento.
                itens.append(Item(igual.texto, categoria_item, b.valor, caixa, assinatura(cinza, caixa),
                                  igual.res, 0, 0))
            else:
                itens.append(Item(b.texto, categoria_item, b.valor, caixa, assinatura(cinza, caixa)))

        # O OCR pode falhar em um único quadro por causa de animação, brilho ou
        # pequenas mudanças no fundo. Não apague uma tradução já pronta se os
        # pixels das letras originais ainda estiverem presentes na mesma caixa.
        # Se houver outro texto ocupando essa caixa, consideramos que a fala mudou.
        for antigo in anteriores:
            if not (antigo.res and antigo.res.traduzido):
                continue
            if id(antigo) in usados or any(equivalente(antigo.texto, novo.texto) for novo in itens):
                continue
            ainda_visivel = presente(cinza, antigo.assin)
            antigo.falhas_ocr = 0 if ainda_visivel else antigo.falhas_ocr + 1
            # A assinatura visual já confirma se os pixels do texto original
            # continuam presentes. Se continuam, a tradução é preservada mesmo
            # quando o OCR falha; se desapareceram, remover imediatamente evita
            # manter etiquetas antigas ou mostrar texto de uma tela anterior.
            # Diálogos animados podem perder a assinatura por um quadro; os
            # demais rótulos são removidos assim que os pixels originais somem.
            limite_falhas = 2 if antigo.categoria == "diálogos" and (len(antigo.texto) >= 40 or not blocos) else 1
            if not ainda_visivel and antigo.falhas_ocr >= limite_falhas:
                continue
            ax, ay, aw, ah = antigo.caixa
            substituido = False
            for novo in itens:
                nx, ny, nw, nh = novo.caixa
                inter_w = max(0, min(ax + aw, nx + nw) - max(ax, nx))
                inter_h = max(0, min(ay + ah, ny + nh) - max(ay, ny))
                area_minima = max(1, min(aw * ah, nw * nh))
                mesma_origem = (abs(ax - nx) <= 8 and abs(ay - ny) <= 8)
                if inter_w * inter_h >= 0.15 * area_minima or ((aw <= 0 or ah <= 0 or nw <= 0 or nh <= 0) and mesma_origem):
                    substituido = True
                    break
            if not substituido:
                itens.append(antigo)

        self._visiveis[zona] = itens
        lidas = getattr(blocos, "ocupadas", [])
        self._ocupadas[zona] = [(x + cx, y + cy, w, h) for x, y, w, h in lidas] + [
            i.caixa for i in itens]

    def _concluir(self, item: Item, res) -> None:
        item.res = res
        if res.traduzido:
            self.banco.registrar(item.categoria, res.original, res.traducao)
            log.info("TRADUCAO ok categoria=%s caracteres=%d origem=%s",
                     item.categoria, len(item.texto), res.origem)
        elif res.aviso:
            log.warning("TRADUCAO pendente categoria=%s caracteres=%d motivo=%s",
                        item.categoria, len(item.texto), res.aviso[:180])

    def _publicar(self, img, cinza, origem, protegidas) -> None:
        saida = []
        for zona in self._visiveis:
            for i in self._visiveis[zona]:
                if i.res is None or (not presente(cinza, i.assin) and i.falhas_ocr >= (2 if i.categoria == "diálogos" and len(i.texto) >= 40 else 1)):
                    continue
                v = f"  {i.valor}" if i.valor else ""
                saida.append(replace(i.res, original=i.res.original + v, traducao=i.res.traducao + v,
                                     caixa=i.caixa, etiqueta=i.res.traducao, categoria=i.categoria))
        ocupadas = [r for lista in self._ocupadas.values() for r in lista]
        self._emitir(saida, Cena(saida, ocupadas, protegidas, origem, img.size, img))

    def _emitir(self, itens: list, cena: Cena) -> None:
        envio = [(r.original, r.traducao) for r in itens]
        if envio != self._ultimo_envio:
            self._ultimo_envio = envio
            self.ao_atualizar(itens)
        marca = (envio, [r.caixa for r in itens], cena.ocupadas, cena.protegidas, cena.origem, cena.tamanho)
        if marca != self._ultima_cena:
            self._ultima_cena = marca
            self.ao_cena(cena)

    # ---- tradução em segundo plano
    def _enviar(self, pendentes: list) -> None:
        self._desejados = {(i.texto, i.categoria) for i in pendentes}
        if pendentes and not (self._trabalhador and self._trabalhador.is_alive()):
            self._trabalhador = threading.Thread(target=self._traduzir_fila, daemon=True,
                                                 name="toram-traducao")
            self._trabalhador.start()
        for item in pendentes:
            chave = (item.texto, item.categoria)
            if chave not in self._em_voo:
                self._em_voo.add(chave)
                self._fila.put((chave, item.res))

    def _traduzir_fila(self) -> None:
        while not self._parar.is_set():
            pedido = self._fila.get()
            if pedido is None:
                break
            chave, anterior = pedido
            res = None
            try:
                # só pede se o texto ainda está na tela e o tradutor não foi pausado
                if chave in self._desejados and not self._pausado.is_set():
                    res = self.tradutor.traduzir(*chave)
            except Exception:
                log.exception("erro na tradução")
            if res is not None and res != anterior:
                self._prontos.put((chave, res))
                self._acordar.set()            # mostra já, sem esperar as outras
            self._em_voo.discard(chave)

    def _receber(self) -> None:
        while not self._prontos.empty():
            chave, res = self._prontos.get()
            for itens in self._visiveis.values():
                for i in itens:
                    if (i.texto, i.categoria) == chave and not (i.res and i.res.traduzido):
                        self._concluir(i, res)
