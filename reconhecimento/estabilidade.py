"""Confirma leituras OCR de baixa confiança em quadros consecutivos."""
from collections import defaultdict

class ConfirmadorLeituras:
    def __init__(self, leituras_necessarias: int = 2, limite_confianca: float = 82):
        self.necessarias = max(1, int(leituras_necessarias))
        self.limite = float(limite_confianca)
        self._contagem = defaultdict(int)

    def aceitar(self, zona: str, texto: str, confianca: float = 100) -> bool:
        chave = (str(zona), " ".join((texto or "").casefold().split()))
        if not texto or confianca >= self.limite or self.necessarias <= 1:
            self._contagem.pop(chave, None)
            return bool(texto)
        self._contagem[chave] += 1
        # Limita memória e elimina candidatos antigos da mesma região.
        if len(self._contagem) > 500:
            self._contagem.clear()
            self._contagem[chave] = 1
        return self._contagem[chave] >= self.necessarias

    def limpar_zona(self, zona: str):
        for chave in list(self._contagem):
            if chave[0] == str(zona):
                self._contagem.pop(chave, None)
