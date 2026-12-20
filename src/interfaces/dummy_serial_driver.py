import json
import logging

from interfaces.base_serial_driver import BaseSerialDriver

logger = logging.getLogger("dummy_serial_driver")


class DummySerialDriver(BaseSerialDriver):
    """In-memory simulated serial driver for off-Pi development and testing."""

    def __init__(self, port: str | None = "dummy", baudrate: int = 115200):
        self.port = port or "dummy"
        self.baudrate = baudrate
        self.last_command: bytes | None = None
        self.last_command_type: int | None = None
        self.closed: bool = False
        self.commands: list[dict] = []

    def write(self, data: bytes) -> None:
        if self.closed:
            return

        if data != self.last_command:
            logger.debug("DUMMY TX: %s", data.decode("utf-8", errors="replace").strip())
        self.last_command = data

        try:
            payload = json.loads(data.decode("utf-8").strip())
            if isinstance(payload, dict):
                self.last_command_type = payload.get("T")
                self.commands.append(payload)
        except Exception:
            pass

    def close(self) -> None:
        self.closed = True

    def read_json(self, timeout: float = 0.2) -> dict | None:
        if self.closed:
            return None

        if self.last_command_type == 130:
            # Simulated Waveshare INA219 chassis feedback
            return {"T": 1001, "v": 11.7, "i": 0.42, "temp": 34.0, "L": 0.0, "R": 0.0}
        if self.last_command_type == 126:
            # Simulated Waveshare IMU feedback
            return {
                "T": 1002,
                "r": 0.0,
                "p": 0.0,
                "y": 0.0,
                "ax": 0.0,
                "ay": 0.0,
                "az": 9.81,
                "temp": 34.0,
            }
        return {"status": "ok"}
