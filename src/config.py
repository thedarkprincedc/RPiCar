import os
from dotenv import load_dotenv
from pathlib import Path
from importlib.metadata import version, PackageNotFoundError

load_dotenv()

class AppConfig:
    """A central hub for all project configurations."""
    RPI_PORT            = os.getenv("RPI_PORT", 5000)
    RPI_APP_NAME        = os.getenv("RPI_APP_NAME", "RPiCar")
    RPI_VERSION         = version(RPI_APP_NAME) or "unknown"
    
    # directories
    RPI_TEMPLATE_DIR    = os.getenv("RPI_TEMPLATE_DIR", "./src/web/templates")
    RPI_STATIC_DIR      = os.getenv("RPI_STATIC_DIR", "./src/web/static")
   
    # logging
    RPI_LOG_PATH         = os.getenv("RPI_LOG_PATH", "./logs/main.log")
    RPI_LOG_MAX_BYTES    = os.getenv("RPI_LOG_MAX_BYTES", 25_000_000)
    RPI_LOG_BACKUP_COUNT = os.getenv("RPI_LOG_BACKUP_COUNT", 3)
    
    # 
    RPI_THREAD_CONTROLLER_DISCOVERY_RATE = os.getenv("RPI_CONTROLLER_DISCOVERY_RATE", 1.5)
    RPI_THREAD_CONTROLLER_INPUT_RATE = os.getenv("RPI_CONTROLLER_INPUT_RATE", 0.02)
    RPI_THREAD_SERIAL_REFRESH_RATE = os.getenv("RPI_SERIAL_REFRESH_RATE", 0.02)
    RPI_THREAD_TELEMETRY_REFRESH_RATE = os.getenv("RPI_TELEMETRY_REFRESH_RATE", 0.04)

    #
    RPI_USB_CONTROLLER_SCAN_SECS = 1.5
    RPI_SERIAL_DRIVER = None
    RPI_MOTOR_CONTROLLER_TYPE = None
    #RPI_SERIAL_TELEMETRY_CHECK_SECS = 1
    #RPI_SERIAL_DISPLAY_WRITE_SECS = 4
    

    DEBUG = os.getenv("DEBUG", "false").lower() == "true"