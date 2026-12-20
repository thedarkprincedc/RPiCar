import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from config import AppConfig

LOG_FORMAT = (
    "%(asctime)s | "
    "%(levelname)-8s | "
    "%(threadName)-20s | "
    "%(name)-24s | "
    "%(message)s"
)
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def setup_logging(
    console_level=logging.INFO,
    log_to_file=False,
    log_to_console=True,
    log_file=None,
):
    logger = logging.getLogger()
    logger.setLevel(logging.DEBUG)

    formatter = logging.Formatter(fmt=LOG_FORMAT, datefmt=DATE_FORMAT)

    if logger.handlers:
        for handler in logger.handlers:
            handler.setLevel(console_level)
        return logger

    if log_to_console:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(console_level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    if log_to_file:
        target_path = Path(log_file) if log_file is not None else Path(AppConfig.RPI_LOG_PATH)
        target_path.parent.mkdir(parents=True, exist_ok=True)

        file_handler = RotatingFileHandler(
            filename=str(target_path),
            maxBytes=int(AppConfig.RPI_LOG_MAX_BYTES),
            backupCount=int(AppConfig.RPI_LOG_BACKUP_COUNT),
            encoding="utf-8",
        )
        file_handler.setLevel(console_level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


def setup_named_logger(name, log_file, level=logging.DEBUG):
    logger = logging.getLogger(name)
    logger.setLevel(level)
    logger.propagate = False

    if logger.handlers:
        return logger

    target_path = Path(log_file)
    target_path.parent.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(fmt=LOG_FORMAT, datefmt=DATE_FORMAT)

    handler = RotatingFileHandler(
        filename=str(target_path),
        maxBytes=int(AppConfig.RPI_LOG_MAX_BYTES),
        backupCount=int(AppConfig.RPI_LOG_BACKUP_COUNT),
        encoding="utf-8",
    )
    handler.setLevel(level)
    handler.setFormatter(formatter)

    logger.addHandler(handler)
    return logger
