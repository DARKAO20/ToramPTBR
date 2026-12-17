import sys
from types import ModuleType, SimpleNamespace
import pytest
from traducao.provedores import ErroTraducao, OpusMTLocal

def test_opus_rejeita_par_nao_suportado():
    with pytest.raises(ErroTraducao, match="somente para inglês"):
        OpusMTLocal().traduzir("Hello", "ja", "pt-BR")

def test_opus_informa_dependencias_ausentes(monkeypatch):
    import builtins
    original = builtins.__import__
    def sem_transformers(name, *args, **kwargs):
        if name == "transformers":
            raise ImportError("simulado")
        return original(name, *args, **kwargs)
    monkeypatch.setattr(builtins, "__import__", sem_transformers)
    with pytest.raises(ErroTraducao, match="requirements-opus"):
        OpusMTLocal().traduzir("Hello", "en", "pt-BR")

def test_opus_traduz_com_modelo_simulado(monkeypatch):
    class FakeBatch(dict):
        def to(self, device): return self
    class FakeTokenizer:
        def __call__(self, text, **kwargs):
            assert text.startswith(">>pob<< ")
            return FakeBatch(input_ids=[1])
        def decode(self, output, **kwargs): return "Olá, aventureiro!"
    class FakeModel:
        def to(self, device): return self
        def eval(self): return self
        def generate(self, **kwargs): return [[1, 2]]
    class FakeTorch(ModuleType):
        float16 = "f16"; float32 = "f32"
        def cuda(self): return SimpleNamespace(is_available=lambda: False)
        def inference_mode(self):
            from contextlib import nullcontext
            return nullcontext()
    torch = FakeTorch("torch")
    torch.cuda = SimpleNamespace(is_available=lambda: False)
    transformers = ModuleType("transformers")
    transformers.AutoTokenizer = SimpleNamespace(from_pretrained=lambda *a, **k: FakeTokenizer())
    transformers.AutoModelForSeq2SeqLM = SimpleNamespace(from_pretrained=lambda *a, **k: FakeModel())
    monkeypatch.setitem(sys.modules, "torch", torch)
    monkeypatch.setitem(sys.modules, "transformers", transformers)
    assert OpusMTLocal().traduzir("Hello, adventurer!", "en", "pt-BR") == "Olá, aventureiro!"
