import json
import logging
import time
import serial

from interfaces.base_serial_driver import BaseSerialDriver

logger = logging.getLogger("serial_driver")


class SerialDriver(BaseSerialDriver):
    def __init__(self, port: str = "/dev/serial0", baudrate: int = 115200):
        self.port = port
        self.baudrate = baudrate
        self.serial = serial.Serial(port, baudrate, timeout=0.05)

    def write(self, data: bytes) -> None:
        if not self.serial or not self.serial.is_open:
            return
        self.serial.write(data)
        logger.debug("TX: %s", data.decode("utf-8", errors="replace").strip())

    def close(self) -> None:
        if self.serial and self.serial.is_open:
            self.serial.close()

    def read_json(self, timeout: float = 0.2) -> dict | None:
        """Read a newline-delimited JSON object from serial within `timeout` seconds."""
        if not self.serial or not self.serial.is_open:
            logger.warning("Serial connection is not open")
            return None

        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            raw = self.serial.readline()
            if not raw:
                continue

            text = raw.decode("utf-8", errors="replace").strip()
            if not text:
                continue

            # Find JSON object boundaries in case of leading/trailing noise
            start = text.find("{")
            end = text.rfind("}")
            if start == -1 or end == -1 or end < start:
                continue

            try:
                parsed = json.loads(text[start : end + 1])
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                logger.debug("Ignoring malformed serial JSON: %s", text)

        return None
