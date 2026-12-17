import logging
from logging.handlers import RotatingFileHandler

from configuracoes.config import pasta_dados


def configurar_logs() -> logging.Logger:
    log = logging.getLogger("toram")
    if not log.handlers:
        log.setLevel(logging.INFO)
        h = RotatingFileHandler(pasta_dados() / "toram_ptbr.log", maxBytes=1_000_000,
                                backupCount=3, encoding="utf-8")
        h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        log.addHandler(h)
    return log
