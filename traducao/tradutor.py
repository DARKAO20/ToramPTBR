"""Orquestra rótulos, cache, glossário, serviço e validação."""
from __future__ import annotations

import re
import time
import unicodedata
from dataclasses import dataclass

# uma falha temporária é repetida no máximo duas vezes, com esperas crescentes
ESPERAS = (20, 60)


@dataclass
class Resultado:
    original: str
    traducao: str
    traduzido: bool          # False = mostrando o original
    origem: str = ""         # rotulo | cache | servico
    aviso: str = ""
    caixa: tuple | None = None   # posição do original na janela do jogo
    etiqueta: str = ""           # texto da etiqueta, sem o número já visível no jogo
    categoria: str = ""          # região de origem, usada para regras de posicionamento


def normalizar(texto: str) -> str:
    return re.sub(r"\s+", " ", texto).strip()


def numeros(texto: str) -> list[str]:
    """Sequências de dígitos; separadores podem mudar (1.5 -> 1,5)."""
    return sorted(re.sub(r"[.,\s]", "", n) for n in re.findall(r"\d+(?:[.,]\d+)*", texto))


def equivalente(a: str, b: str) -> bool:
    """Duas leituras são o mesmo texto? Só ignora diferenças tipográficas e o ponto
    final. Nada de semelhança aproximada: "can" e "cannot" são textos diferentes."""
    def forma(s):
        s = unicodedata.normalize("NFKC", s).translate(_TIPOGRAFIA)
        s = normalizar(s)
        return s[:-1] if s.endswith(".") and not s.endswith("..") else s
    return forma(a) == forma(b)


_TIPOGRAFIA = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-"})
_NEGACAO_EN = re.compile(r"\b(?:not|cannot|never)\b|n['’]t\b", re.IGNORECASE)
_NEGACAO_PT = re.compile(
    r"\b(?:não|nunca|jamais|nem|sem|nenhum\w*|nada|ninguém|tampouco|impossível|incapaz\w*|proibid\w+|"
    r"indisponíve\w+|insuficiente\w*|inválid\w+|evite)\b", re.IGNORECASE)


def perdeu_negacao(original: str, traducao: str, origem: str, destino: str) -> bool:
    """Original em inglês com negação e tradução sem nenhuma marca negativa."""
    return (origem == "en" and destino.lower().startswith("pt")
            and bool(_NEGACAO_EN.search(original)) and not _NEGACAO_PT.search(traducao))


_CHAT = re.compile(r"^(\s*(?:\[[^\]]{1,20}\]\s*)?[^:]{1,24}:\s*)(.+)$")


class Tradutor:
    def __init__(self, provedor, banco, glossario, origem="en", destino="pt-BR",
                 usar_cache=True, relogio=time.monotonic, nao_enviar_chat_externo=False):
        self.provedor, self.banco, self.glossario = provedor, banco, glossario
        self.origem, self.destino, self.usar_cache = origem, destino, usar_cache
        self.nao_enviar_chat_externo = bool(nao_enviar_chat_externo)
        self._relogio = relogio
        self._bloqueado_ate = 0.0
        self._ultimo_erro = ""
        self._memoria: dict[str, str] = {}      # traduções desta sessão, mesmo sem cache em disco
        self._recusados: dict[str, str] = {}    # chave -> motivo: não pedir de novo
        self._falhas: dict[str, tuple] = {}     # chave -> (tentativas, próxima tentativa)

    def liberar(self) -> None:
        """Pedido explícito do usuário (Traduzir agora): permite tentar de novo."""
        self._recusados.clear()
        self._falhas.clear()
        self._bloqueado_ate = 0.0

    def traduzir(self, texto: str, categoria: str = "geral") -> Resultado:
        texto = normalizar(texto)
        if categoria == "chat" and (m := _CHAT.match(texto)):
            nome, mensagem = m.groups()
            r = self._traduzir(mensagem, categoria)
            return Resultado(texto, nome + r.traducao, r.traduzido, r.origem, r.aviso)
        return self._traduzir(texto, categoria)

    # Serviços públicos como o MyMemory têm limites práticos de tamanho por
    # requisição. Diálogos longos são divididos em trechos menores, sem cortar
    # palavras; a legenda só é considerada traduzida quando TODOS os trechos
    # retornam com sucesso.
    LIMITE_TRECHO = 420

    @classmethod
    def _dividir_texto_longo(cls, texto: str) -> list[str]:
        if len(texto) <= cls.LIMITE_TRECHO:
            return [texto]
        import re
        frases = re.split(r"(?<=[.!?])\s+", texto)
        partes: list[str] = []
        atual = ""
        for frase in frases:
            frase = frase.strip()
            if not frase:
                continue
            # Frase excepcionalmente grande: divide apenas entre palavras.
            unidades = [frase]
            if len(frase) > cls.LIMITE_TRECHO:
                unidades, pedaco = [], ""
                for palavra in frase.split():
                    candidato = f"{pedaco} {palavra}".strip()
                    if len(candidato) > cls.LIMITE_TRECHO and pedaco:
                        unidades.append(pedaco)
                        pedaco = palavra
                    else:
                        pedaco = candidato
                if pedaco:
                    unidades.append(pedaco)
            for unidade in unidades:
                candidato = f"{atual} {unidade}".strip()
                if len(candidato) > cls.LIMITE_TRECHO and atual:
                    partes.append(atual)
                    atual = unidade
                else:
                    atual = candidato
        if atual:
            partes.append(atual)
        return partes

    def _traduzir(self, texto: str, categoria: str = "geral") -> Resultado:
        partes = self._dividir_texto_longo(texto)
        if len(partes) == 1:
            return self._traduzir_curto(texto, categoria)
        traducoes = []
        origens = []
        for parte in partes:
            resultado = self._traduzir_curto(parte, categoria)
            if not resultado.traduzido:
                # Não publica tradução parcial: mantém o texto original inteiro
                # e deixa a tentativa elegível para uma nova leitura/retentativa.
                return Resultado(texto, texto, False, aviso=(
                    f"diálogo longo: uma parte não foi traduzida ({resultado.aviso or 'serviço indisponível'})"))
            traducoes.append(resultado.traducao)
            if resultado.origem:
                origens.append(resultado.origem)
        return Resultado(texto, " ".join(traducoes), True,
                         origens[-1] if origens else "servico")

    def _traduzir_curto(self, texto: str, categoria: str = "geral") -> Resultado:
        # Correções manuais do usuário têm prioridade máxima e funcionam offline.
        correcao = self.banco.buscar_correcao(texto, categoria) if hasattr(self.banco, "buscar_correcao") else None
        if correcao:
            return Resultado(texto, correcao["traducao"], True, "correcao_usuario")
        fixo = self.glossario.rotulo(texto)
        if fixo is not None:
            return Resultado(texto, fixo, True, "rotulo")
        # Consulta primeiro o catálogo offline, inclusive quando nenhum provedor online está ativo.
        entidade = self.banco.buscar_entidade(texto) if hasattr(self.banco, "buscar_entidade") else None
        if entidade and entidade.get("traducao"):
            return Resultado(texto, entidade["traducao"], True, "coryn_local")
        if self.provedor is None:
            return Resultado(texto, texto, False, aviso="nenhum serviço de tradução selecionado")
        # Cache independente do provedor: uma frase traduzida uma vez não consome
        # outra cota ao alternar Google, MyMemory, Apertium ou Azure.
        chave = "\x1f".join(["cache-v2", self.origem, self.destino, categoria,
                             self.glossario.assinatura(), texto])

        def original(aviso):
            return Resultado(texto, texto, False, aviso=aviso)

        # O catálogo local e o cache têm prioridade sobre qualquer pedido externo.
        guardada = self._memoria.get(chave)
        if guardada is None and self.usar_cache:
            guardada = self.banco.buscar(chave)
        if guardada is not None:
            if entidade and hasattr(self.banco, "guardar_traducao_entidade"):
                self.banco.guardar_traducao_entidade(entidade["tipo"], entidade["id"], guardada)
            return Resultado(texto, guardada, True, "cache")
        if categoria == "chat" and self.nao_enviar_chat_externo:
            return original("chat protegido: tradução externa desativada nas configurações")
        if chave in self._recusados:
            return original(self._recusados[chave])
        agora = self._relogio()
        tentativas, proxima = self._falhas.get(chave, (0, 0.0))
        if agora < max(proxima, self._bloqueado_ate):
            return original(self._ultimo_erro)
        protegido, valores = self.glossario.proteger(texto, categoria)
        try:
            bruto = self.provedor.traduzir(protegido, self.origem, self.destino)
        except Exception as e:  # inclui falhas inesperadas do provedor
            self._ultimo_erro = str(e)
            tentativas += 1
            limite = "limite de pedidos atingido" in str(e).lower() or getattr(e, "retry_after", None) is not None
            if limite:
                # Limite do Google não é falha definitiva: mantém a frase elegível
                # e tenta novamente com espera crescente enquanto ela estiver visível.
                espera = getattr(e, "retry_after", None) or min(900, 300 * (2 ** min(tentativas - 1, 2)))
                self._bloqueado_ate = agora + espera
                self._falhas[chave] = (tentativas, agora + espera)
            elif not getattr(e, "temporario", True) or tentativas > len(ESPERAS):
                self._recusados[chave] = f"{e} (use Traduzir agora para tentar de novo)"
            else:
                espera = ESPERAS[tentativas - 1]
                self._bloqueado_ate = agora + espera
                self._falhas[chave] = (tentativas, agora + espera)
            return original(str(e))
        self._falhas.pop(chave, None)
        final = self.glossario.restaurar(bruto.strip(), valores)
        if not final or numeros(final) != numeros(self._esperado(protegido, valores)):
            motivo = "tradução alterou termos ou números; mantido o original"
        elif perdeu_negacao(texto, final, self.origem, self.destino):
            motivo = "a tradução parece ter perdido uma negação; mantido o original"
        else:
            self._memoria[chave] = final
            if len(self._memoria) > 5000:
                del self._memoria[next(iter(self._memoria))]
            if self.usar_cache:
                self.banco.guardar(chave, final)
            if entidade and hasattr(self.banco, "guardar_traducao_entidade"):
                self.banco.guardar_traducao_entidade(entidade["tipo"], entidade["id"], final)
            return Resultado(texto, final, True, "servico")
        self._recusados[chave] = motivo
        return original(motivo)

    def _esperado(self, protegido: str, valores: list[str]) -> str:
        return self.glossario.restaurar(protegido, valores) or protegido
