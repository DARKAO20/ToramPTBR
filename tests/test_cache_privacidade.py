from traducao.tradutor import Tradutor
from traducao.glossario import Glossario

class BancoFake:
    def __init__(self): self.cache = {}; self.correcoes = {}
    def buscar_correcao(self, texto, categoria): return None
    def buscar_entidade(self, texto): return None
    def buscar(self, chave): return self.cache.get(chave)
    def guardar(self, chave, valor): self.cache[chave] = valor

class ProvedorFake:
    def __init__(self, nome, valor): self.nome, self.valor, self.pedidos = nome, valor, 0
    def traduzir(self, texto, origem, destino): self.pedidos += 1; return self.valor

def test_cache_compartilhado_entre_provedores():
    banco = BancoFake(); a = ProvedorFake("Google", "Olá")
    r1 = Tradutor(a, banco, Glossario()).traduzir("Hello", "diálogos")
    b = ProvedorFake("MyMemory", "Oi")
    r2 = Tradutor(b, banco, Glossario()).traduzir("Hello", "diálogos")
    assert r1.traduzido and r2.traduzido
    assert r2.traducao == "Olá" and b.pedidos == 0

def test_chat_nao_e_enviado_para_provedor_por_padrao():
    banco = BancoFake(); prov = ProvedorFake("Google", "Não deveria")
    t = Tradutor(prov, banco, Glossario(), nao_enviar_chat_externo=True)
    r = t.traduzir("Player: hello", "chat")
    assert not r.traduzido and prov.pedidos == 0
    assert "chat protegido" in r.aviso

def test_chat_pode_ser_traduzido_quando_privacidade_desativada():
    banco = BancoFake(); prov = ProvedorFake("Google", "olá")
    t = Tradutor(prov, banco, Glossario(), nao_enviar_chat_externo=False)
    r = t.traduzir("Player: hello", "chat")
    assert r.traduzido and r.traducao == "Player: olá"
