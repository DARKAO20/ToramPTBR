"""Janela principal: controles, configurações e histórico."""
from __future__ import annotations

import logging
import threading
import time

from PySide6.QtCore import QEvent, QObject, Qt, QTimer, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QDoubleSpinBox, QFileDialog,
                               QApplication, QFormLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
                               QMainWindow, QMessageBox, QPlainTextEdit, QPushButton, QSlider,
                               QSpinBox, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout,
                               QWidget)

from banco.banco import Banco
from banco.coryn import SincronizadorCoryn, ErroCoryn
from captura import janela_jogo, tela
from configuracoes import config
from interface.seletor_regioes import SeletorRegioes
from nucleo.atalhos import Atalhos, interpretar
from nucleo.pipeline import Pipeline
from overlay.camada import CamadaProxima
from overlay.janela import Overlay, excluir_da_captura, retangulo_fisico
from overlay.renderizacao import FONTES
from overlay.windows import manter_no_topo
from reconhecimento.ocr import MotorTesseract
from traducao.glossario import Glossario
from traducao.provedores import criar_provedor
from traducao.tradutor import Tradutor

log = logging.getLogger("toram.interface")

NOMES_ATALHOS = {"iniciar_pausar": "Iniciar / pausar", "parar": "Parar",
                 "ocultar_overlay": "Ocultar / mostrar janela", "traduzir_agora": "Traduzir agora",
                 "travar_overlay": "Travar / destravar janela",
                 "alternar_modo": "Alternar perto do texto / painel"}


class Ponte(QObject):
    """Leva eventos das threads para a thread da interface."""
    itens = Signal(object)
    status = Signal(str)
    atalho = Signal(str)
    cena = Signal(object)
    teste = Signal(str)
    coryn_status = Signal(str)
    coryn_concluido = Signal(object)


def combo(opcoes: list[tuple[str, str]], atual: str) -> QComboBox:
    c = QComboBox()
    for rotulo, valor in opcoes:
        c.addItem(rotulo, valor)
    c.setCurrentIndex(max(0, c.findData(atual)))
    return c


def numero(classe, minimo, maximo, valor, passo=1):
    s = classe()
    s.setRange(minimo, maximo)
    s.setSingleStep(passo)
    s.setValue(valor)
    return s


class JanelaPrincipal(QMainWindow):
    def __init__(self):
        super().__init__()
        self.cfg = config.carregar()
        self.banco = Banco(config.pasta_dados() / "toram.db")
        self.caminho_glossario = config.pasta_dados() / "glossario.json"
        self.glossario = Glossario.carregar(self.caminho_glossario,
                                            config.pasta_app() / "assets" / "glossario_toram.json")
        self.pipeline: Pipeline | None = None
        self.atalhos: Atalhos | None = None
        self._areas: list = []
        self._excluida = False
        self.ponte = Ponte()
        self.overlay = Overlay(self.cfg)
        self.camada = CamadaProxima(self.cfg)
        self.oculto = False
        self._selecionando = False
        self._cena = None
        self._itens: list = []

        self.setWindowTitle("Toram PT-BR")
        self.resize(720, 560)
        self.abas = QTabWidget()
        self.setCentralWidget(self.abas)
        self._aba_inicio()
        self._aba_ocr()
        self._aba_traducao()
        self._aba_sobreposicao()
        self._aba_glossario()
        self._aba_coryn()
        self._aba_atalhos()
        self._aba_historico()
        self._aba_diagnostico()
        self._aba_correcoes()
        self._aba_backup()

        self.ponte.itens.connect(self._ao_itens)
        self.ponte.cena.connect(self._ao_cena)
        self.ponte.status.connect(self.status.setText)
        self.ponte.atalho.connect(self._ao_atalho)
        self.ponte.teste.connect(lambda t: self.resultado_teste.setText(t))
        self.ponte.coryn_status.connect(self.coryn_status.setText)
        self.ponte.coryn_concluido.connect(self._coryn_finalizado)
        # posição das janelas próprias é lida na thread da interface
        self.relogio = QTimer(self, interval=200, timeout=self._atualizar_areas)
        self.relogio.start()
        self._registrar_atalhos()
        self._botoes()

    # ---------------- abas
    def _pagina(self, titulo: str) -> QFormLayout:
        w = QWidget()
        f = QFormLayout(w)
        f.setSpacing(10)
        self.abas.addTab(w, titulo)
        return f

    def _linha(self, *widgets) -> QWidget:
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 0, 0)
        for item in widgets:
            h.addWidget(item)
        return w

    def _botao(self, texto, acao, nome=""):
        b = QPushButton(texto)
        b.setObjectName(nome)
        b.clicked.connect(lambda _=False: acao())
        return b

    def _aba_inicio(self):
        f = self._pagina("Início")
        self.status = QLabel("Parado")
        self.status.setObjectName("status")
        self.status.setWordWrap(True)
        f.addRow(self.status)
        self.b_iniciar = self._botao("Iniciar", self.iniciar, "primario")
        self.b_pausar = self._botao("Pausar", self.pausar)
        self.b_parar = self._botao("Parar", self.parar)
        f.addRow(self._linha(self.b_iniciar, self.b_pausar, self.b_parar))
        self.origem = combo([("Inglês", "en"), ("Japonês", "ja"), ("Espanhol", "es"), ("Coreano", "ko"),
                             ("Tailandês", "th"), ("Indonésio", "id")], self.cfg.idioma_origem)
        f.addRow("Idioma de origem", self.origem)
        f.addRow("Idioma de destino", QLabel("Português (Brasil)"))
        self.intervalo = numero(QDoubleSpinBox, 0.3, 10, self.cfg.intervalo, 0.1)
        self.intervalo.setSuffix(" s")
        f.addRow("Velocidade de atualização", self.intervalo)
        f.addRow("Perfil de desempenho", self._linha(
            self._botao("Equilibrado", lambda: self.aplicar_perfil("equilibrado")),
            self._botao("Rápido", lambda: self.aplicar_perfil("rapido")),
            self._botao("Qualidade", lambda: self.aplicar_perfil("qualidade"))))
        f.addRow("Perfil de tradução", self._linha(
            self._botao("História", lambda: self.aplicar_perfil_traducao("historia")),
            self._botao("Combate", lambda: self.aplicar_perfil_traducao("combate")),
            self._botao("Habilidades", lambda: self.aplicar_perfil_traducao("habilidades")),
            self._botao("Completo", lambda: self.aplicar_perfil_traducao("completo"))))
        self.janela = QComboBox()
        self._listar_janelas()
        f.addRow("Janela do jogo", self._linha(self.janela, self._botao("Atualizar lista", self._listar_janelas)))
        self.foco = QCheckBox("Capturar só quando o jogo estiver em foco")
        self.foco.setChecked(self.cfg.so_em_foco)
        f.addRow(self.foco)
        f.addRow(self._botao("Definir regiões de leitura e ignoradas…", self.definir_regioes))
        f.addRow(self._botao("Mostrar / ocultar traduções", self.alternar_oculto))

    def aplicar_perfil(self, perfil: str):
        """Presets simples: rapidez x precisão sem alterar outras preferências."""
        valores = {
            "equilibrado": (0.6, 2.0, 65),
            "rapido": (0.35, 1.5, 60),
            "qualidade": (0.9, 3.0, 72),
        }
        intervalo, escala, confianca = valores[perfil]
        self.intervalo.setValue(intervalo)
        self.escala.setValue(escala)
        self.confianca.setValue(confianca)
        self.salvar()
        self.status.setText(f"Perfil {perfil} aplicado.")

    def aplicar_perfil_traducao(self, perfil: str):
        self.cfg.perfil_traducao = perfil
        ajustes = {
            "historia": (0.75, 2.5, 68),
            "combate": (0.35, 1.5, 60),
            "habilidades": (0.85, 3.0, 70),
            "completo": (0.6, 2.0, 65),
        }
        intervalo, escala, confianca = ajustes[perfil]
        self.intervalo.setValue(intervalo)
        self.escala.setValue(escala)
        self.confianca.setValue(confianca)
        self.salvar()
        self.status.setText(f"Perfil de tradução {perfil} aplicado. As áreas continuam configuráveis.")

    def _listar_janelas(self):
        self.janela.clear()
        self.janela.addItem("Detectar o Toram automaticamente", "")
        for t in janela_jogo.listar_titulos():
            self.janela.addItem(t, t)
        if self.cfg.titulo_janela and self.janela.findData(self.cfg.titulo_janela) < 0:
            self.janela.addItem(self.cfg.titulo_janela, self.cfg.titulo_janela)
        self.janela.setCurrentIndex(max(0, self.janela.findData(self.cfg.titulo_janela)))

    def _aba_ocr(self):
        f = self._pagina("OCR")
        self.confianca = numero(QSpinBox, 30, 95, self.cfg.confianca_minima)
        f.addRow("Confiança mínima (%)", self.confianca)
        self.escala = numero(QDoubleSpinBox, 1, 4, self.cfg.escala_ocr, 0.5)
        f.addRow("Ampliação da imagem", self.escala)
        self.modo = combo([("Automático", "auto"), ("Letras claras sobre fundo variado", "texto_claro"),
                           ("Letras escuras", "texto_escuro"), ("Imagem original", "original")],
                          self.cfg.modo_imagem)
        f.addRow("Tratamento", self.modo)
        self.tesseract = QLineEdit(self.cfg.caminho_tesseract)
        self.tesseract.setPlaceholderText("Detectar automaticamente")
        f.addRow("tesseract.exe", self._linha(self.tesseract, self._botao("Procurar…", self._procurar)))
        self.confirmar_ocr = QCheckBox("Filtrar blocos OCR claramente suspeitos antes de traduzir")
        self.confirmar_ocr.setChecked(self.cfg.confirmar_ocr_baixa_confianca)
        f.addRow(self.confirmar_ocr)
        f.addRow(self._botao("Salvar configurações", self.salvar))

    def _procurar(self):
        caminho, _ = QFileDialog.getOpenFileName(self, "Localizar tesseract.exe", "", "Programa (*.exe)")
        if caminho:
            self.tesseract.setText(caminho)

    def _aba_traducao(self):
        f = self._pagina("Tradução")
        self.provedor = combo([("Automático (Google + alternativas)", "automatico"),
                               ("Google (sem chave, não oficial)", "google"),
                               ("MyMemory (alternativa gratuita, sem chave)", "mymemory"),
                               ("Apertium (gratuito; disponibilidade variável)", "apertium"),
                               ("Microsoft Translator / Azure (chave própria)", "azure"),
                               ("DeepL (chave da API)", "deepl"),
                               ("LibreTranslate", "libretranslate"),
                               ("OPUS-MT (modelo neural local; baixa na primeira utilização)", "opus"),
                               ("Argos Translate (offline; requer pacote instalado)", "argos"),
                               ("Só glossário (offline)", "nenhum")], self.cfg.provedor)
        f.addRow("Serviço", self.provedor)
        self.chave_deepl = QLineEdit(self.cfg.chave_deepl)
        self.chave_deepl.setEchoMode(QLineEdit.Password)
        f.addRow("Chave DeepL", self.chave_deepl)
        self.chave_azure = QLineEdit(getattr(self.cfg, "chave_azure", ""))
        self.chave_azure.setEchoMode(QLineEdit.Password)
        f.addRow("Chave Azure Translator", self.chave_azure)
        self.regiao_azure = QLineEdit(getattr(self.cfg, "regiao_azure", ""))
        self.regiao_azure.setPlaceholderText("Região do recurso Azure, se exigida")
        f.addRow("Região Azure", self.regiao_azure)
        self.url_libre = QLineEdit(self.cfg.url_libretranslate)
        f.addRow("Endereço LibreTranslate", self.url_libre)
        self.chave_libre = QLineEdit(self.cfg.chave_libretranslate)
        self.chave_libre.setEchoMode(QLineEdit.Password)
        f.addRow("Chave LibreTranslate", self.chave_libre)
        self.cache = QCheckBox("Usar cache local (compartilhado entre provedores)")
        self.cache.setChecked(self.cfg.usar_cache)
        f.addRow(self._linha(self.cache, self._botao("Limpar cache", self.banco.limpar_cache)))
        self.privacidade_chat = QCheckBox("Não enviar mensagens do chat para serviços externos")
        self.privacidade_chat.setChecked(getattr(self.cfg, "nao_enviar_chat_externo", False))
        f.addRow(self.privacidade_chat)
        f.addRow(self._botao("Testar serviço", self.testar))
        self.resultado_teste = QLabel()
        self.resultado_teste.setWordWrap(True)
        f.addRow(self.resultado_teste)
        ajuda = QLabel("OPUS-MT é o provedor padrão e recomendado para tradução local: após baixar o modelo na primeira utilização, o texto é processado no próprio computador.\\n\\nAutomático é uma opção diferente: tenta Argos offline, se instalado, e depois Google, Apertium e MyMemory. Azure, DeepL e LibreTranslate também podem ser usados conforme a configuração. Automático não usa OPUS-MT como fallback. Serviços externos recebem o texto reconhecido e podem ter limites, indisponibilidade ou custos.\\n\\nMyMemory e Apertium não exigem chave, mas podem limitar pedidos ou não oferecer o par en→pt em todos os momentos. Azure e DeepL exigem conta/chave; planos gratuitos dependem das condições da sua conta. Argos funciona offline após instalar o pacote de idioma. OPUS-MT exige instalar requirements-opus.txt e internet somente para baixar o modelo na primeira utilização. Você pode proteger o chat: marque a opção para não enviar mensagens a serviços externos. O cache local é compartilhado entre provedores para evitar gastar cotas repetindo traduções.")
        ajuda.setWordWrap(True)
        f.addRow(ajuda)
        f.addRow(self._botao("Salvar configurações", self.salvar))

    def testar(self):
        self._ler_campos()
        self.resultado_teste.setText("Testando…")
        tradutor = Tradutor(criar_provedor(self.cfg), self.banco, self.glossario,
                            self.cfg.idioma_origem, self.cfg.idioma_destino, usar_cache=False,
                            nao_enviar_chat_externo=self.cfg.nao_enviar_chat_externo)
        exemplo = {"ja": "村長と話してください", "es": "Habla con el jefe de la aldea"}.get(
            self.cfg.idioma_origem, "Talk to the village chief.")

        def rodar():
            try:
                r = tradutor.traduzir(exemplo)
                if r.traduzido:
                    usado = getattr(tradutor.provedor, "ultimo_provedor", "") or getattr(tradutor.provedor, "nome", "")
                    mensagem = f"Serviço funcionando ({usado}): {r.traducao}"
                else:
                    mensagem = r.aviso
                self.ponte.teste.emit(mensagem)
            except Exception as e:
                log.exception("teste")
                self.ponte.teste.emit(str(e))

        threading.Thread(target=rodar, daemon=True).start()

    def _aba_sobreposicao(self):
        f = self._pagina("Sobreposição")
        self.fonte = numero(QSpinBox, 8, 40, self.cfg.fonte_tamanho)
        self.modo_exibicao = combo([("Perto do texto original", "proximo"), ("Painel lateral", "painel")],
                                   self.cfg.modo_exibicao)
        f.insertRow(0, "Exibição", self.modo_exibicao)
        self.sobras = QCheckBox("Mostrar no painel o que não couber perto do texto")
        self.sobras.setChecked(self.cfg.sobras_no_painel)
        f.addRow(self.sobras)
        f.addRow("Tamanho da fonte", self.fonte)
        self.fonte_nome = combo([(n, n) for n in FONTES], self.cfg.fonte_nome)
        f.addRow("Fonte", self.fonte_nome)
        self.opacidade_texto = numero(lambda: QSlider(Qt.Horizontal), 30, 100, self.cfg.opacidade_texto)
        f.addRow("Opacidade do texto", self.opacidade_texto)
        for rotulo, campo in (("Cor do texto", "cor_texto"), ("Cor do fundo", "cor_fundo")):
            f.addRow(rotulo, self._botao("Escolher…", lambda c=campo: self._cor(c)))
        self.opacidade = numero(lambda: QSlider(Qt.Horizontal), 0, 100, self.cfg.opacidade_fundo)
        f.addRow("Opacidade do fundo", self.opacidade)
        self.original = QCheckBox("Mostrar também o texto original")
        self.original.setChecked(self.cfg.mostrar_original)
        f.addRow(self.original)
        self.travado = QCheckBox("Travar (os cliques atravessam para o jogo)")
        self.travado.setChecked(self.cfg.overlay_travado)
        f.addRow(self.travado)
        for sinal in (self.fonte.valueChanged, self.opacidade.valueChanged,
                      self.original.toggled, self.travado.toggled, self.sobras.toggled,
                      self.modo_exibicao.currentIndexChanged, self.fonte_nome.currentIndexChanged,
                      self.opacidade_texto.valueChanged):
            sinal.connect(lambda *_: self._aplicar_overlay())

    def _cor(self, campo):
        cor = QColorDialog.getColor(QColor(getattr(self.cfg, campo)), self)
        if cor.isValid():
            setattr(self.cfg, campo, cor.name())
            self._aplicar_overlay()

    def _aplicar_overlay(self):
        self.cfg.fonte_tamanho = self.fonte.value()
        self.cfg.opacidade_fundo = self.opacidade.value()
        self.cfg.mostrar_original = self.original.isChecked()
        self.cfg.overlay_travado = self.travado.isChecked()
        self.cfg.modo_exibicao = self.modo_exibicao.currentData()
        self.cfg.sobras_no_painel = self.sobras.isChecked()
        self.cfg.fonte_nome = self.fonte_nome.currentData()
        self.cfg.opacidade_texto = self.opacidade_texto.value()
        self.overlay.aplicar_config()
        self.overlay.update()
        self.camada.posicoes = {}
        self._exibir()
        config.salvar(self.cfg)

    # ---------------- exibição
    def _traduzindo(self) -> bool:
        return bool(self.pipeline and self.pipeline.rodando and not self.pipeline.pausado)

    def _exibir(self):
        """Atualiza camada e painel conforme o modo. Nunca ativa nenhuma janela."""
        ativo = self._traduzindo() and not self.oculto
        if self.cfg.modo_exibicao == "painel":
            self.camada.limpar()
            self.overlay.mostrar_itens(self._itens)
            if self._traduzindo():
                self.overlay.definir_visivel(not self.oculto)
            return
        # com uma janela do tradutor em uso, as etiquetas saem da frente
        em_uso = self._selecionando or QApplication.activeWindow() is not None
        if not (ativo and not em_uso and self._cena and self._cena.itens):
            self.camada.limpar()
            self.overlay.definir_visivel(False)
            return
        estava = self.overlay.isVisible()
        sobras = self._desenhar_etiquetas(estava)
        mostrar = self.cfg.sobras_no_painel and bool(sobras)
        self.overlay.mostrar_itens(sobras)
        self.overlay.definir_visivel(mostrar)
        if mostrar and not estava:   # o painel acabou de abrir: tira as etiquetas de baixo dele
            self.overlay.mostrar_itens(self._desenhar_etiquetas(True))

    def _desenhar_etiquetas(self, desviar_do_painel: bool) -> list:
        protegidas = []
        if desviar_do_painel and (r := retangulo_fisico(self.overlay)):
            ox, oy = self._cena.origem
            protegidas = [(r[0] - ox, r[1] - oy, r[2], r[3])]
        return self.camada.mostrar_cena(self._cena, protegidas)

    def _ao_cena(self, cena):
        self._cena = cena
        if self.cfg.modo_exibicao == "proximo":
            self._exibir()

    def alternar_oculto(self):
        if not (self.pipeline and self.pipeline.rodando):
            # parado: mostra o painel para o usuário posicionar
            self.overlay.alternar_visibilidade()
            return
        self.oculto = not self.oculto
        if self.cfg.modo_exibicao == "painel":
            self.overlay.definir_visivel(not self.oculto)
        else:
            self._exibir()

    def changeEvent(self, e):
        super().changeEvent(e)
        if e.type() == QEvent.ActivationChange and getattr(self, "pipeline", None):
            self._exibir()

    def _aba_glossario(self):
        f = self._pagina("Glossário")
        self.g_preservar = QPlainTextEdit("\n".join(self.glossario.preservar))
        self.g_termos = QPlainTextEdit("\n".join(f"{k} = {v}" for k, v in self.glossario.termos.items()))
        self.g_rotulos = QPlainTextEdit("\n".join(f"{k} = {v}" for k, v in self.glossario.rotulos.items()))
        f.addRow("Nunca traduzir\n(um por linha)", self.g_preservar)
        f.addRow("Termos fixos\n(inglês = português)", self.g_termos)
        f.addRow("Botões e menus\n(texto inteiro)", self.g_rotulos)
        f.addRow(self._botao("Salvar glossário", self.salvar_glossario))

    def salvar_glossario(self):
        def pares(texto):
            return {k.strip(): v.strip() for k, sep, v in (l.partition("=") for l in texto.splitlines())
                    if sep and k.strip() and v.strip()}

        self.glossario.preservar = [l.strip() for l in self.g_preservar.toPlainText().splitlines() if l.strip()]
        self.glossario.termos = pares(self.g_termos.toPlainText())
        self.glossario.rotulos = pares(self.g_rotulos.toPlainText())
        self.glossario.salvar(self.caminho_glossario)
        self.status.setText("Glossário salvo")


    def _aba_coryn(self):
        w = QWidget()
        v = QVBoxLayout(w)
        aviso = QLabel("Banco local do Coryn Club. A sincronização usa a internet somente quando você clicar em Atualizar. "
                       "Depois, a pesquisa do catálogo funciona offline. Os dados do Coryn são majoritariamente em inglês; "
                       "as traduções em português são aprendidas e salvas conforme você joga ou podem ser corrigidas no glossário.")
        aviso.setWordWrap(True)
        v.addWidget(aviso)
        self.coryn_status = QLabel("Banco local ainda não sincronizado. Atualize quando estiver conectado à internet.")
        self.coryn_status.setWordWrap(True)
        v.addWidget(self.coryn_status)
        v.addWidget(self._linha(self._botao("Baixar / atualizar banco", self.sincronizar_coryn),
                                self._botao("Ver estatísticas", self.atualizar_estatisticas_coryn)))
        self.coryn_busca = QLineEdit()
        self.coryn_busca.setPlaceholderText("Pesquisar item, monstro ou mapa salvo no computador")
        v.addWidget(self._linha(self.coryn_busca, self._botao("Pesquisar", self.pesquisar_coryn)))
        self.coryn_tabela = QTableWidget(0, 4)
        self.coryn_tabela.setHorizontalHeaderLabels(["Categoria", "ID", "Nome original", "Tradução aprendida"])
        self.coryn_tabela.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.coryn_tabela.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.coryn_tabela.setEditTriggers(QTableWidget.NoEditTriggers)
        v.addWidget(self.coryn_tabela)
        self.abas.addTab(w, "Banco Toram")
        self.atualizar_estatisticas_coryn()

    def atualizar_estatisticas_coryn(self):
        dados = self.banco.estatisticas_entidades()
        total = sum(x["total"] for x in dados.values())
        traduzidos = sum(x["traduzidos"] for x in dados.values())
        partes = [f"{tipo}: {item['total']} registros / {item['traduzidos']} traduzidos"
                  for tipo, item in sorted(dados.items())]
        self.coryn_status.setText(("Banco offline: " + str(total) + " registros; " +
                                   str(traduzidos) + " traduções aprendidas. " + " | ".join(partes))
                                  if total else "Banco local ainda não sincronizado. Atualize quando estiver conectado à internet.")

    def sincronizar_coryn(self):
        if getattr(self, "_coryn_thread", None) and self._coryn_thread.is_alive():
            return
        self.coryn_status.setText("Conectando ao Coryn Club e baixando os dados. Isso pode levar alguns minutos…")
        def trabalho():
            try:
                resultado = SincronizadorCoryn(self.banco).sincronizar(
                    progresso=lambda msg: self.ponte.coryn_status.emit(msg))
                self.ponte.coryn_concluido.emit({"ok": True, "dados": resultado})
            except Exception as exc:
                self.ponte.coryn_concluido.emit({"ok": False, "erro": str(exc)})
        self._coryn_thread = threading.Thread(target=trabalho, daemon=True)
        self._coryn_thread.start()

    def _coryn_finalizado(self, resultado):
        if resultado.get("ok"):
            dados = resultado.get("dados", {})
            self.coryn_status.setText("Atualização concluída: " + ", ".join(
                f"{k}: {v}" for k, v in dados.items()) + ". Agora o catálogo fica disponível offline.")
            self.atualizar_estatisticas_coryn()
        else:
            self.coryn_status.setText("Não foi possível atualizar o banco. Os dados já baixados continuam disponíveis offline. "
                                      + resultado.get("erro", "Erro desconhecido"))

    def pesquisar_coryn(self):
        termo = self.coryn_busca.text().strip()
        linhas = self.banco.pesquisar_entidades(termo) if termo else []
        self.coryn_tabela.setRowCount(len(linhas))
        for i, (tipo, externo_id, nome, traducao) in enumerate(linhas):
            for j, valor in enumerate((tipo, externo_id, nome, traducao or "—")):
                self.coryn_tabela.setItem(i, j, QTableWidgetItem(str(valor)))
        if not linhas:
            self.coryn_status.setText("Nenhum resultado local para essa pesquisa.")

    def _aba_atalhos(self):
        f = self._pagina("Atalhos")
        self.campos_atalhos = {}
        for acao, nome in NOMES_ATALHOS.items():
            self.campos_atalhos[acao] = QLineEdit(self.cfg.atalhos[acao])
            f.addRow(nome, self.campos_atalhos[acao])
        f.addRow(self._botao("Salvar atalhos", self.salvar_atalhos))

    def salvar_atalhos(self):
        novos = {a: c.text().strip() for a, c in self.campos_atalhos.items()}
        try:
            interpretados = [interpretar(t) for t in novos.values()]
            if len(set(interpretados)) != len(interpretados):
                raise ValueError("há atalhos repetidos")
        except ValueError as e:
            QMessageBox.warning(self, "Atalhos", str(e))
            return
        self.cfg.atalhos = novos
        config.salvar(self.cfg)
        self._registrar_atalhos()

    def _registrar_atalhos(self):
        if self.atalhos:
            self.atalhos.parar()
        self.atalhos = Atalhos(self.cfg.atalhos, self.ponte.atalho.emit)
        falhas = self.atalhos.iniciar()
        if falhas:
            self.status.setText("Atalhos: " + "; ".join(falhas))

    def _aba_historico(self):
        w = QWidget()
        v = QVBoxLayout(w)
        self.tabela = QTableWidget(0, 4)
        self.tabela.setHorizontalHeaderLabels(["Hora", "Categoria", "Original", "Tradução"])
        self.tabela.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.tabela.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.tabela.setEditTriggers(QTableWidget.NoEditTriggers)
        v.addWidget(self.tabela)
        v.addWidget(self._botao("Limpar histórico", lambda: (self.banco.limpar_historico(), self._historico())))
        self.abas.addTab(w, "Histórico")
        self.abas.currentChanged.connect(lambda i: self.abas.widget(i) is w and self._historico())

    def _aba_correcoes(self):
        w = QWidget(); v = QVBoxLayout(w)
        aviso = QLabel("Correções salvas localmente. Elas têm prioridade sobre glossário, cache e serviços externos.")
        aviso.setWordWrap(True); v.addWidget(aviso)
        linha = QHBoxLayout()
        self.cor_original = QLineEdit(); self.cor_original.setPlaceholderText("Texto original em inglês")
        self.cor_traducao = QLineEdit(); self.cor_traducao.setPlaceholderText("Tradução correta em português")
        self.cor_categoria = QComboBox()
        self.cor_categoria.addItems(["geral", "diálogos", "missões", "habilidades", "inventário", "equipamentos", "itens", "menus", "chat", "monstros"])
        linha.addWidget(self.cor_original); linha.addWidget(self.cor_traducao); linha.addWidget(self.cor_categoria); v.addLayout(linha)
        v.addWidget(self._linha(self._botao("Salvar correção", self.salvar_correcao),
                                self._botao("Carregar selecionada", self._selecionar_correcao),
                                self._botao("Atualizar lista", self.atualizar_correcoes),
                                self._botao("Excluir selecionada", self.excluir_correcao)))
        v.addWidget(self._linha(self._botao("Exportar pacote…", self.exportar_correcoes),
                                self._botao("Importar pacote…", self.importar_correcoes)))
        self.correcoes_tabela = QTableWidget(0, 3)
        self.correcoes_tabela.setHorizontalHeaderLabels(["Original", "Tradução", "Categoria"])
        self.correcoes_tabela.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.correcoes_tabela.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        v.addWidget(self.correcoes_tabela)
        self.abas.addTab(w, "Correções")
        self.atualizar_correcoes()

    def salvar_correcao(self):
        original, traducao = self.cor_original.text().strip(), self.cor_traducao.text().strip()
        if not original or not traducao:
            self.status.setText("Preencha o texto original e a tradução."); return
        try:
            self.banco.guardar_correcao(original, traducao, self.cor_categoria.currentText())
            self.cor_original.clear(); self.cor_traducao.clear(); self.atualizar_correcoes()
            self.status.setText("Correção salva e disponível offline.")
        except Exception as exc:
            self.status.setText(f"Não foi possível salvar: {exc}")

    def exportar_correcoes(self):
        caminho, _ = QFileDialog.getSaveFileName(
            self, "Exportar correções do ToramPTBR", "ToramPTBR-correcoes.json", "Pacote JSON (*.json)")
        if not caminho:
            return
        try:
            total = self.banco.exportar_pacote_correcoes(caminho)
            self.status.setText(f"Pacote exportado: {total} correções.")
        except Exception as exc:
            self.status.setText(f"Falha ao exportar correções: {exc}")

    def importar_correcoes(self):
        caminho, _ = QFileDialog.getOpenFileName(
            self, "Importar correções do ToramPTBR", "", "Pacote JSON (*.json)")
        if not caminho:
            return
        try:
            total = self.banco.importar_pacote_correcoes(caminho)
            self.atualizar_correcoes()
            self.status.setText(f"Importação concluída: {total} correções adicionadas/atualizadas.")
        except Exception as exc:
            self.status.setText(f"Não foi possível importar o pacote: {exc}")

    def atualizar_correcoes(self):
        linhas = self.banco.listar_correcoes()
        self.correcoes_tabela.setRowCount(len(linhas))
        for i, (original, traducao, categoria, _) in enumerate(linhas):
            for j, valor in enumerate((original, traducao, categoria)):
                self.correcoes_tabela.setItem(i, j, QTableWidgetItem(str(valor)))

    def _selecionar_correcao(self):
        row = self.correcoes_tabela.currentRow()
        if row >= 0:
            self.cor_original.setText(self.correcoes_tabela.item(row, 0).text())
            self.cor_traducao.setText(self.correcoes_tabela.item(row, 1).text())
            indice = self.cor_categoria.findText(self.correcoes_tabela.item(row, 2).text())
            if indice >= 0:
                self.cor_categoria.setCurrentIndex(indice)

    def excluir_correcao(self):
        row = self.correcoes_tabela.currentRow()
        if row < 0: return
        original = self.correcoes_tabela.item(row, 0).text()
        self.banco.excluir_correcao(original); self.atualizar_correcoes()
        self.status.setText("Correção excluída.")

    def _aba_backup(self):
        w = QWidget(); f = QFormLayout(w)
        f.addRow(QLabel("Faça uma cópia do banco local para preservar cache, histórico, catálogo Coryn e correções."))
        f.addRow(self._botao("Criar backup do banco", self.criar_backup))
        f.addRow(self._botao("Abrir pasta de dados", self.abrir_pasta_dados))
        self.backup_status = QLabel("Backup nunca criado nesta sessão."); self.backup_status.setWordWrap(True)
        f.addRow(self.backup_status)
        self.abas.addTab(w, "Backup")

    def criar_backup(self):
        destino, _ = QFileDialog.getSaveFileName(self, "Salvar backup", str(config.pasta_dados() / "ToramPTBR_backup.db"), "Banco SQLite (*.db)")
        if destino:
            try:
                self.banco.fazer_backup(destino)
                self.backup_status.setText(f"Backup criado: {destino}")
            except Exception as exc:
                self.backup_status.setText(f"Falha no backup: {exc}")

    def abrir_pasta_dados(self):
        import os
        os.startfile(str(config.pasta_dados()))

    def _aba_diagnostico(self):
        w = QWidget()
        v = QVBoxLayout(w)
        aviso = QLabel("Diagnóstico local: registra duração do OCR, categoria reconhecida e falhas dos serviços. "
                       "As capturas de regiões sem leitura são opcionais, ficam somente neste computador "
                       "e podem conter texto do jogo. Desative quando não precisar mais delas.")
        aviso.setWordWrap(True)
        self.log_diagnostico = QPlainTextEdit()
        self.log_diagnostico.setReadOnly(True)
        v.addWidget(aviso)
        self.salvar_capturas_ocr = QCheckBox("Guardar imagens das regiões que o OCR não conseguir ler (máximo 80)")
        self.salvar_capturas_ocr.setChecked(self.cfg.salvar_capturas_ocr)
        self.salvar_capturas_ocr.toggled.connect(self._alternar_capturas_ocr)
        v.addWidget(self.salvar_capturas_ocr)
        v.addWidget(self.log_diagnostico)
        v.addWidget(self._linha(self._botao("Atualizar", self.atualizar_diagnostico),
                                self._botao("Copiar relatório", self.copiar_diagnostico),
                                self._botao("Testar uma captura…", self.testar_captura_ocr)))
        self.abas.addTab(w, "Diagnóstico")
        self.atualizar_diagnostico()

    def _alternar_capturas_ocr(self, ativo):
        self.cfg.salvar_capturas_ocr = bool(ativo)
        config.salvar(self.cfg)
        self.status.setText("Diagnóstico de imagens ativado." if ativo else "Diagnóstico de imagens desativado.")

    def atualizar_diagnostico(self):
        caminho = config.pasta_dados() / "toram_ptbr.log"
        try:
            linhas = caminho.read_text(encoding="utf-8", errors="replace").splitlines()
            resumo = self.banco.estatisticas_gerais()
            pasta_caps = config.pasta_dados() / "diagnostico_ocr"
            total_caps = len(list(pasta_caps.glob("ocr_falha_*.png"))) if pasta_caps.exists() else 0
            cabecalho = (f"Memória local: {resumo['cache']} traduções em cache | "
                         f"{resumo['correcoes']} correções manuais | {resumo['historico']} registros no histórico\n"
                         f"Capturas OCR guardadas: {total_caps} (pasta: {pasta_caps})\n\n")
            self.log_diagnostico.setPlainText(cabecalho + ("\n".join(linhas[-500:]) or "Ainda não há registros."))
        except OSError as e:
            self.log_diagnostico.setPlainText(f"Não foi possível ler o relatório: {e}")


    def testar_captura_ocr(self):
        caminho, _ = QFileDialog.getOpenFileName(self, "Escolher captura do Toram", "", "Imagens (*.png *.jpg *.jpeg *.bmp)")
        if not caminho:
            return
        try:
            from PIL import Image
            from reconhecimento.qualidade import avaliar_texto
            motor = MotorTesseract(self.cfg.caminho_tesseract)
            blocos = motor.reconhecer(Image.open(caminho), self.cfg.idioma_origem,
                                      self.cfg.confianca_minima, self.cfg.escala_ocr,
                                      self.cfg.modo_imagem, "geral")
            linhas = [f"{avaliar_texto(b.texto, b.confianca)['status']} | {avaliar_texto(b.texto, b.confianca)['pontuacao']}% | {b.texto}" for b in blocos]
            self.log_diagnostico.setPlainText("LABORATÓRIO OCR — resultado local\n\n" + ("\n".join(linhas) or "Nenhum texto reconhecido."))
            self.abas.setCurrentWidget(self.log_diagnostico.parentWidget().parentWidget())
        except Exception as exc:
            QMessageBox.warning(self, "Laboratório OCR", str(exc))

    def copiar_diagnostico(self):
        from PySide6.QtWidgets import QApplication
        QApplication.clipboard().setText(self.log_diagnostico.toPlainText())
        self.status.setText("Relatório de diagnóstico copiado")

    def _historico(self):
        linhas = self.banco.historico()
        self.tabela.setRowCount(len(linhas))
        for i, (quando, cat, original, traducao) in enumerate(linhas):
            for j, valor in enumerate((time.strftime("%d/%m %H:%M:%S", time.localtime(quando)),
                                       cat, original, traducao)):
                self.tabela.setItem(i, j, QTableWidgetItem(valor))

    # ---------------- ações
    def _ler_campos(self):
        c = self.cfg
        c.idioma_origem, c.intervalo = self.origem.currentData(), self.intervalo.value()
        c.titulo_janela, c.so_em_foco = self.janela.currentData() or "", self.foco.isChecked()
        c.confianca_minima, c.escala_ocr = self.confianca.value(), self.escala.value()
        c.modo_imagem, c.caminho_tesseract = self.modo.currentData(), self.tesseract.text().strip()
        c.confirmar_ocr_baixa_confianca = self.confirmar_ocr.isChecked()
        c.provedor, c.chave_deepl = self.provedor.currentData(), self.chave_deepl.text().strip()
        c.chave_azure = self.chave_azure.text().strip()
        c.regiao_azure = self.regiao_azure.text().strip()
        c.url_libretranslate = self.url_libre.text().strip()
        c.chave_libretranslate = self.chave_libre.text().strip()
        c.usar_cache = self.cache.isChecked()
        c.nao_enviar_chat_externo = self.privacidade_chat.isChecked()

    def salvar(self):
        """Salva e, se estiver traduzindo, reinicia com as novas opções."""
        self._ler_campos()
        config.salvar(self.cfg)
        if self.pipeline and self.pipeline.rodando:
            self.parar()
            self.iniciar()

    def _quadro(self):
        j = janela_jogo.localizar(self.cfg.titulo_janela)
        if j is None:
            return None, (0, 0), "Janela do Toram não encontrada"
        if j.minimizada or j.largura < 50:
            return None, (0, 0), "Jogo minimizado"
        if self.cfg.so_em_foco and not j.em_foco:
            return None, (0, 0), "Aguardando o jogo ficar em foco"
        return tela.capturar(j.x, j.y, j.largura, j.altura), (j.x, j.y), ""

    def _atualizar_areas(self):
        """Janelas próprias que ainda aparecem na captura (Windows antigo)."""
        areas = []
        for w in (self.overlay, self):
            if w.isVisible() and not w.isMinimized():
                excluida = self.overlay.excluida if w is self.overlay else self._excluida
                if not excluida and (r := retangulo_fisico(w)):
                    areas.append(r)
        if self.camada.isVisible():
            # A exclusão do Windows protege capturas externas, mas o MSS pode
            # continuar enxergando a camada. Mascare sempre as etiquetas para
            # impedir que uma tradução vire entrada do próprio OCR no ciclo seguinte.
            areas += self.camada.areas
            manter_no_topo(int(self.camada.winId()))
        self._areas = areas

    def showEvent(self, e):
        super().showEvent(e)
        self._excluida = excluir_da_captura(self)

    def iniciar(self):
        if self.pipeline and self.pipeline.rodando:
            self.pipeline.retomar()
            self.status.setText("Traduzindo")
            self._exibir()
            return self._botoes()
        self._cena, self._itens = None, []
        self._ler_campos()
        config.salvar(self.cfg)
        motor = MotorTesseract(self.cfg.caminho_tesseract)
        if not motor.caminho:
            QMessageBox.warning(self, "OCR", "Tesseract não encontrado. Veja a aba OCR.")
            return
        tradutor = Tradutor(criar_provedor(self.cfg), self.banco, self.glossario,
                            self.cfg.idioma_origem, self.cfg.idioma_destino, self.cfg.usar_cache,
                            nao_enviar_chat_externo=self.cfg.nao_enviar_chat_externo)
        self.pipeline = Pipeline(self.cfg, self._quadro, motor, tradutor, self.banco,
                                 self.ponte.itens.emit, self.ponte.status.emit, lambda: self._areas,
                                 ao_cena=self.ponte.cena.emit, assincrono=True)
        self.oculto = False
        self.pipeline.iniciar()
        self._exibir()
        self._botoes()

    def pausar(self):
        if self.pipeline and self.pipeline.rodando:
            self.pipeline.pausar()
            if self.cfg.modo_exibicao == "proximo":
                self._cena = None   # ao retomar, espera uma leitura nova
                self._exibir()   # pausado: etiquetas envelheceriam sobre o jogo
        self._botoes()

    def parar(self):
        if self.pipeline:
            self.pipeline.parar()
        self._cena, self._itens = None, []
        self.camada.limpar()
        self.overlay.mostrar_itens([])
        self._botoes()

    def _botoes(self):
        rodando = bool(self.pipeline and self.pipeline.rodando)
        pausado = rodando and self.pipeline.pausado
        self.b_iniciar.setEnabled(not rodando or pausado)
        self.b_iniciar.setText("Retomar" if pausado else "Iniciar")
        self.b_pausar.setEnabled(rodando and not pausado)
        self.b_parar.setEnabled(rodando)

    def _ao_itens(self, itens):
        if self.pipeline and self.pipeline.rodando:
            self._itens = itens
            if self.cfg.modo_exibicao == "painel":
                self.overlay.mostrar_itens(itens)

    def _ao_atalho(self, acao):
        rodando = bool(self.pipeline and self.pipeline.rodando)
        if acao == "iniciar_pausar":
            self.pausar() if rodando and not self.pipeline.pausado else self.iniciar()
        elif acao == "parar":
            self.parar()
        elif acao == "ocultar_overlay":
            self.alternar_oculto()
        elif acao == "alternar_modo":
            self.modo_exibicao.setCurrentIndex(1 - self.modo_exibicao.currentIndex())
        elif acao == "traduzir_agora" and rodando:
            self.pipeline.traduzir_agora()
        elif acao == "travar_overlay":
            self.travado.toggle()

    def definir_regioes(self):
        self._ler_campos()
        j = janela_jogo.localizar(self.cfg.titulo_janela)
        if j is None or j.minimizada:
            QMessageBox.information(self, "Regiões", "Abra o Toram (sem minimizar) e tente de novo.")
            return
        estava = self.overlay.isVisible()
        self._selecionando = True
        self.overlay.hide()
        self.camada.limpar()
        self.hide()

        def abrir():  # espera as janelas próprias sumirem da tela
            try:
                img = tela.capturar(j.x, j.y, j.largura, j.altura)
                self.show()
                d = SeletorRegioes(img, self.cfg.regioes, self)
                if d.exec():
                    self.cfg.regioes = d.regioes
                    config.salvar(self.cfg)
            except Exception as e:
                log.exception("regiões")
                self.show()
                QMessageBox.warning(self, "Regiões", str(e))
            self._selecionando = False
            if estava:
                self.overlay.definir_visivel(True)
            if self.pipeline and self.pipeline.rodando:
                if not self.pipeline.pausado:
                    self.pipeline.retomar()   # reenvia a tela com as novas regiões
                self._exibir()

        # o usuário precisa trazer o jogo para frente antes da captura
        self.status.setText("Capturando em 3 segundos: deixe o jogo visível")
        QTimer.singleShot(3000, abrir)

    def closeEvent(self, e):
        self.relogio.stop()
        if self.pipeline:
            self.pipeline.parar()
        if self.atalhos:
            self.atalhos.parar()
        self.overlay.guardar_geometria()
        self._ler_campos()
        config.salvar(self.cfg)
        try:
            destino = self.banco.fazer_backup_rotativo(config.pasta_dados() / "backups", manter=5)
            log.info("backup automático criado: %s", destino)
        except Exception:
            log.exception("não foi possível criar backup automático do banco")
        self.overlay.close()
        self.camada.close()
        self.banco.fechar()
        super().closeEvent(e)
