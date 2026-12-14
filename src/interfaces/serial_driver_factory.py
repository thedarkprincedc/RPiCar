from interfaces.serial_driver import SerialDriver
from interfaces.dummy_serial_driver import DummySerialDriver
import platform

class SerialDriverFactory:
    @staticmethod
    def create(
        port: str = "/dev/serial0", 
        baudrate: int = 115200
    ):   
        drivers = {
            "real": SerialDriver,
            "dummy": DummySerialDriver,
        }

        driver_type = (
            "real" if platform.system() == "Linux"
            else "dummy"
        )

        try:
            driver = drivers[driver_type]
        except KeyError:
            raise ValueError(
                f"Unknown serial driver type: {driver_type}"
            )

        return driver(port=port, baudrate=baudrate)
    