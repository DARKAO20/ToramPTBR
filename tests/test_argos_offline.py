from types import SimpleNamespace
import pytest
from traducao.provedores import ArgosLocal, ErroTraducao


def test_argos_informa_dependencia_ausente(monkeypatch):
    import builtins
    original = builtins.__import__
    def sem_argos(name, *args, **kwargs):
        if name.startswith("argostranslate"):
            raise ImportError("simulado")
        return original(name, *args, **kwargs)
    monkeypatch.setattr(builtins, "__import__", sem_argos)
    with pytest.raises(ErroTraducao, match="não instalado"):
        ArgosLocal().traduzir("Hello", "en", "pt-BR")
