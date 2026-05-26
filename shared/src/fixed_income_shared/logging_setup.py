"""Standardized logging setup for all sub-packages.

Usage:
    from fixed_income_shared.logging_setup import setup_logging
    log = setup_logging(__name__)
"""

import logging
import sys
from pathlib import Path


def setup_logging(name: str, level: int = logging.INFO, log_file: str = "") -> logging.Logger:
    """Configure a logger with consistent format and optional file handler."""
    logger = logging.getLogger(name)
    logger.setLevel(level)

    if logger.handlers:
        return logger

    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s",
                            datefmt="%Y-%m-%d %H:%M:%S")

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(fmt)
    logger.addHandler(console)

    if log_file:
        path = Path(log_file)
        path.parent.mkdir(parents=True, exist_ok=True)
        fh = logging.FileHandler(str(path))
        fh.setFormatter(fmt)
        logger.addHandler(fh)

    return logger
