"""日志模块"""
import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler

LOG_DIR = Path(__file__).resolve().parent.parent / "data"
LOG_DIR.mkdir(parents=True, exist_ok=True)

_formatter = logging.Formatter(
    "%(asctime)s | %(levelname)-5s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)


def get_logger(name: str, level: int = logging.INFO) -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    logger.setLevel(level)

    sh = logging.StreamHandler(sys.stderr)
    sh.setFormatter(_formatter)
    logger.addHandler(sh)

    fh = RotatingFileHandler(LOG_DIR / "toutiao.log", maxBytes=5*1024*1024, backupCount=3)
    fh.setFormatter(_formatter)
    logger.addHandler(fh)

    return logger
