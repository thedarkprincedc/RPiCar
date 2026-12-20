import os
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

SRC_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SRC_DIR.parent


def _resolve_version(package_name: str) -> str:
    for candidate in (package_name, package_name.lower()):
        try:
            return version(candidate)
        except PackageNotFoundError:
            continue
    return "0.1.0-dev"


def _resolve_web_dir(env_var: str, subdir: str) -> Path:
    raw = os.getenv(env_var)
    if raw:
        path = Path(raw)
        return path if path.is_absolute() else (PROJECT_ROOT / path).resolve()

    pkg_dir = SRC_DIR / "web" / subdir
    if pkg_dir.exists():
        return pkg_dir

    cwd_dir = Path.cwd() / "src" / "web" / subdir
    if cwd_dir.exists():
        return cwd_dir

    return pkg_dir


class AppConfig:
    """Central hub for all RPiCar project configurations."""

    # General app settings
    RPI_HOST = os.getenv("RPI_WEB_HOST", "0.0.0.0")
    RPI_PORT = int(os.getenv("RPI_PORT", os.getenv("PORT", 5000)))
    RPI_APP_NAME = os.getenv("RPI_APP_NAME", "RPiCar")
    RPI_VERSION = _resolve_version(RPI_APP_NAME)
    DEBUG = os.getenv("DEBUG", "false").lower() == "true"
    RPI_WEB_ENABLED = os.getenv("RPI_WEB_ENABLED", "true").lower() == "true"

    # Directories
    RPI_TEMPLATE_DIR = _resolve_web_dir("RPI_TEMPLATE_DIR", "templates")
    RPI_STATIC_DIR = _resolve_web_dir("RPI_STATIC_DIR", "static")

    # Logging
    _raw_log_path = os.getenv("RPI_LOG_PATH")
    RPI_LOG_PATH = (
        Path(_raw_log_path)
        if _raw_log_path
        else (Path.cwd() / "logs" / "rpicar.log")
    )
    RPI_LOG_MAX_BYTES = int(os.getenv("RPI_LOG_MAX_BYTES", 25_000_000))
    RPI_LOG_BACKUP_COUNT = int(os.getenv("RPI_LOG_BACKUP_COUNT", 3))

    # Threading & loop timing
    RPI_THREAD_JOIN_TIMEOUT = float(os.getenv("RPI_THREAD_JOIN_TIMEOUT", 5.0))
    RPI_THREAD_CONTROLLER_DISCOVERY_RATE = float(
        os.getenv("RPI_CONTROLLER_DISCOVERY_RATE", 1.5)
    )
    RPI_THREAD_CONTROLLER_INPUT_RATE = float(
        os.getenv("RPI_CONTROLLER_INPUT_RATE", 0.02)
    )
    RPI_THREAD_SERIAL_REFRESH_RATE = float(
        os.getenv("RPI_SERIAL_REFRESH_RATE", 0.02)
    )
    RPI_THREAD_TELEMETRY_REFRESH_RATE = float(
        os.getenv("RPI_TELEMETRY_REFRESH_RATE", 0.1)
    )
    RPI_INPUT_TIMEOUT = float(os.getenv("RPI_INPUT_TIMEOUT", 0.5))

    # Serial hardware
    RPI_SERIAL_DRIVER = os.getenv("RPI_SERIAL_DRIVER", "auto").lower()
    RPI_SERIAL_DRIVER_PORT = os.getenv("RPI_SERIAL_DRIVER_PORT", "/dev/serial0")
    RPI_SERIAL_DRIVER_BAUDRATE = int(os.getenv("RPI_SERIAL_DRIVER_BAUDRATE", 115200))

    # Motor controller
    RPI_MOTOR_CONTROLLER_TYPE = os.getenv("RPI_MOTOR_CONTROLLER_TYPE", "MotorController")

    # Camera
    RPI_CAMERA_BACKEND = os.getenv("RPI_CAMERA_BACKEND", "auto").lower()
    RPI_CAMERA_DEVICE = int(os.getenv("RPI_CAMERA_DEVICE", 0))
    RPI_CAMERA_WIDTH = int(os.getenv("RPI_CAMERA_WIDTH", 1280))
    RPI_CAMERA_HEIGHT = int(os.getenv("RPI_CAMERA_HEIGHT", 720))
    RPI_CAMERA_FPS = int(os.getenv("RPI_CAMERA_FPS", 30))
    RPI_CAMERA_GRAYSCALE = os.getenv("RPI_CAMERA_GRAYSCALE", "false").lower() == "true"
