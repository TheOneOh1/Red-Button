"""
Application logger for ISCD.
Configures Python logging with file + console handlers.
"""

import os
import logging
from app.config import get_config


def setup_logging() -> logging.Logger:
    """Configure and return the application logger."""
    cfg = get_config()
    log_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        cfg.logging.log_dir,
    )
    os.makedirs(log_dir, exist_ok=True)

    log_path = os.path.join(log_dir, cfg.logging.app_log)

    logger = logging.getLogger("iscd")
    logger.setLevel(logging.INFO)

    # Avoid duplicate handlers on reload
    if logger.handlers:
        return logger

    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-7s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )

    # File handler
    fh = logging.FileHandler(log_path, encoding="utf-8")
    fh.setFormatter(fmt)
    logger.addHandler(fh)

    # Console handler
    ch = logging.StreamHandler()
    ch.setFormatter(fmt)
    logger.addHandler(ch)

    return logger


def get_logger() -> logging.Logger:
    return logging.getLogger("iscd")
