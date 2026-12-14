from pathlib import Path
import os
from config import AppConfig
import logging
from logging.handlers import RotatingFileHandler

def setup_logging(
    console_level=logging.INFO,
    log_to_file=False,
    log_to_console=True
):
    logger = logging.getLogger()
    logger.setLevel(logging.DEBUG)

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-7s | %(threadName)-24s | %(name)-25s | %(message)s"
    )

    if logger.handlers:
        return logger
    
    # Always log to console/stdout
    if log_to_console:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(console_level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    # Only log to file when explicitly enabled
    if log_to_file:
        Path(AppConfig.RPI_LOG_PATH).parent.mkdir(parents=True, exist_ok=True)

        file_handler = RotatingFileHandler(
            filename=AppConfig.RPI_LOG_PATH,
            maxBytes=AppConfig.RPI_LOG_MAX_BYTES,
            backupCount=AppConfig.RPI_LOG_BACKUP_COUNT,
            encoding="utf-8"
        )

        # file_handler.setLevel(logging.DEBUG)
        file_handler.setLevel(console_level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger