import platform

from interfaces.dummy_serial_driver import DummySerialDriver
from interfaces.serial_driver import SerialDriver


class SerialDriverFactory:
    DRIVERS = {
        "real": SerialDriver,
        "dummy": DummySerialDriver,
    }

    @classmethod
    def create(
        cls,
        port: str = "/dev/serial0",
        baudrate: int = 115200,
        driver_type: str = "auto",
    ):
        mode = (driver_type or "auto").lower()
        if mode == "auto":
            mode = "real" if platform.system() == "Linux" else "dummy"

        try:
            driver_cls = cls.DRIVERS[mode]
        except KeyError as exc:
            raise ValueError(f"Unknown serial driver type: {mode}") from exc

        return driver_cls(port=port, baudrate=baudrate)
