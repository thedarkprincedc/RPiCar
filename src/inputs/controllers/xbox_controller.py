import logging
import time
import hid

from inputs.controller_exceptions import ControllerDisconnected
from inputs.controller_state import ControllerState
from inputs.controllers.base_controller import BaseController
from inputs.transports import get_bus_type_name

logger = logging.getLogger("xbox_controller")

MICROSOFT_VENDOR_ID = 0x045E


class XboxController(BaseController):
    def __init__(self, device_info: dict):
        super().__init__()
        self.device_info = device_info
        self.device = None
        self.transport = get_bus_type_name(device_info.get("bus_type", 0))
        self.transports = {
            "BLUETOOTH": {
                "parser": self.parse_bluetooth,
                "report_size": 64,
            },
            "USB": {
                "parser": self.parse_usb,
                "report_size": 64,
            },
        }
        config = self.transports.get(self.transport.upper(), self.transports["USB"])
        self.parser = config["parser"]
        self.report_size = config["report_size"]

    @classmethod
    def scan(cls) -> list["XboxController"]:
        controllers = []
        for device_info in hid.enumerate():
            product = (device_info.get("product_string") or "").upper()
            vendor_id = device_info.get("vendor_id")
            if "XBOX" in product or (
                vendor_id == MICROSOFT_VENDOR_ID and "CONTROLLER" in product
            ):
                controllers.append(cls(device_info))
        return controllers

    def connect(self) -> bool:
        try:
            self.device = hid.device()
            self.device.open_path(self.device_info["path"])
            self.connected = True
            self._state = ControllerState(connected=True, timestamp=time.monotonic())
            return True
        except Exception as exc:
            logger.error("Xbox connection failed: %s", exc)
            self.disconnect()
            return False

    def disconnect(self) -> None:
        if self.device:
            try:
                self.device.close()
            except Exception as exc:
                logger.warning("Error closing Xbox controller: %s", exc)
        self.device = None
        self.connected = False
        self._state = ControllerState(connected=False, timestamp=0.0)

    def update(self) -> ControllerState:
        if not self.device:
            raise ControllerDisconnected("Xbox device is not open")
        try:
            data = self.device.read(self.report_size, 50)
        except Exception as exc:
            raise ControllerDisconnected("Xbox controller disconnected") from exc

        if data:
            self._state = self.parser(data)
        else:
            self._state.timestamp = time.monotonic()

        return self._state

    def parse_bluetooth(self, data: list[int] | bytes) -> ControllerState:
        return self.parse(data)

    def parse_usb(self, data: list[int] | bytes) -> ControllerState:
        return self.parse(data)

    def parse(self, data: list[int] | bytes) -> ControllerState:
        now = time.monotonic()
        if len(data) < 18:
            return ControllerState(connected=True, timestamp=now)

        raw_bytes = bytes(data)
        lx_raw = int.from_bytes(raw_bytes[10:12], byteorder="little", signed=True)
        ly_raw = int.from_bytes(raw_bytes[12:14], byteorder="little", signed=True)
        rx_raw = int.from_bytes(raw_bytes[14:16], byteorder="little", signed=True)
        ry_raw = int.from_bytes(raw_bytes[16:18], byteorder="little", signed=True)
        buttons_byte = raw_bytes[2]

        return ControllerState(
            lx=self.apply_deadzone_int16(lx_raw),
            ly=self.apply_deadzone_int16(ly_raw),
            rx=self.apply_deadzone_int16(rx_raw),
            ry=self.apply_deadzone_int16(ry_raw),
            a=bool(buttons_byte & (1 << 4)),
            b=bool(buttons_byte & (1 << 5)),
            x=bool(buttons_byte & (1 << 6)),
            y=bool(buttons_byte & (1 << 7)),
            connected=True,
            timestamp=now,
        )
