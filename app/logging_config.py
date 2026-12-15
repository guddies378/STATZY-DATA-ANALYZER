import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = PROJECT_ROOT / "logs"
LOG_FILE = LOG_DIR / "statzy.log"

MAX_LOG_SIZE = 5 * 1024 * 1024
BACKUP_COUNT = 5


def configure_logging(service_name="app"):
    """Configure centralized application logging."""

    configured_level = os.getenv(
        "STATZY_LOG_LEVEL",
        "INFO"
    ).upper()

    log_level = getattr(
        logging,
        configured_level,
        logging.INFO
    )

    if not isinstance(log_level, int):
        log_level = logging.INFO

    LOG_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    if service_name == "app":
        log_file = LOG_FILE
        logger_name = "statzy"
    else:
        log_file = LOG_DIR / f"statzy-{service_name}.log"
        logger_name = f"statzy.{service_name}"

    logger = logging.getLogger(logger_name)
    logger.setLevel(log_level)
    logger.propagate = False

    if not logger.handlers:
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | "
            "%(name)s | %(message)s"
        )

        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=MAX_LOG_SIZE,
            backupCount=BACKUP_COUNT,
            encoding="utf-8"
        )

        console_handler = logging.StreamHandler()

        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)

        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

    return logger
