import logging
import time
import hid

from inputs.controller_exceptions import ControllerDisconnected
from inputs.controller_state import ControllerState
from inputs.controllers.base_controller import BaseController
from inputs.transports import get_bus_type_name

logger = logging.getLogger("dualshock_controller")

SONY_VENDOR_ID = 0x054C
DUALSHOCK4_PIDS = {0x05C4, 0x09CC}  # DS4 v1 & v2


class DualShockController(BaseController):
    def __init__(self, device_info: dict):
        super().__init__(dead_zone=10, center=128)
        self.device_info = device_info
        self.device = None
        self.transport = get_bus_type_name(device_info.get("bus_type", 0))
        self.transports = {
            "BLUETOOTH": {
                "parser": self.parse_bluetooth,
                "report_size": 78,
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
    def scan(cls) -> list["DualShockController"]:
        controllers = []
        for device_info in hid.enumerate():
            vendor_id = device_info.get("vendor_id")
            product_id = device_info.get("product_id")
            if vendor_id == SONY_VENDOR_ID and product_id in DUALSHOCK4_PIDS:
                controllers.append(cls(device_info))
        return controllers

    def connect(self) -> bool:
        try:
            self.device = hid.device()
            logger.debug(
                "Connecting DualShock: serial_number=%s, vid=%s, pid=%s",
                self.device_info.get("serial_number"),
                self.device_info.get("vendor_id"),
                self.device_info.get("product_id"),
            )
            self.device.open_path(self.device_info["path"])
            self.connected = True
            self._state = ControllerState(connected=True, timestamp=time.monotonic())
            return True
        except Exception as exc:
            logger.error("DualShock connection failed: %s", exc)
            self.disconnect()
            return False

    def disconnect(self) -> None:
        if self.device:
            try:
                self.device.close()
            except Exception as exc:
                logger.warning("Error closing DualShock: %s", exc)
        self.device = None
        self.connected = False
        self._state = ControllerState(connected=False, timestamp=0.0)

    def update(self) -> ControllerState:
        if not self.device:
            raise ControllerDisconnected("DualShock device is not open")
        try:
            data = self.device.read(self.report_size, 50)
        except Exception as exc:
            raise ControllerDisconnected("DualShock disconnected") from exc

        if data:
            self._state = self.parser(data)
        else:
            self._state.timestamp = time.monotonic()

        return self._state

    def _parse_standard(self, data: list[int] | bytes, offset: int = 0) -> ControllerState:
        now = time.monotonic()
        if len(data) < offset + 10:
            return ControllerState(connected=True, timestamp=now)

        b0 = data[offset + 5]
        b1 = data[offset + 6]
        b2 = data[offset + 7]
        dpad = b0 & 0x0F

        return ControllerState(
            lx=self.apply_deadzone_uint8(data[offset + 1]),
            ly=self.apply_deadzone_uint8(data[offset + 2]),
            rx=self.apply_deadzone_uint8(data[offset + 3]),
            ry=self.apply_deadzone_uint8(data[offset + 4]),
            l2=round(data[offset + 8] / 255.0, 3),
            r2=round(data[offset + 9] / 255.0, 3),
            dpad_up=dpad in (0, 1, 7),
            dpad_right=dpad in (1, 2, 3),
            dpad_down=dpad in (3, 4, 5),
            dpad_left=dpad in (5, 6, 7),
            x=bool(b0 & 0x10),  # Square
            a=bool(b0 & 0x20),  # Cross
            b=bool(b0 & 0x40),  # Circle
            y=bool(b0 & 0x80),  # Triangle
            l1=bool(b1 & 0x01),
            r1=bool(b1 & 0x02),
            share=bool(b1 & 0x10),
            options=bool(b1 & 0x20),
            l3=bool(b1 & 0x40),
            r3=bool(b1 & 0x80),
            home=bool(b2 & 0x01),
            connected=True,
            timestamp=now,
        )

    def parse_bluetooth(self, data: list[int] | bytes) -> ControllerState:
        # DS4 BT extended report 0x11 has a 2-byte header shift relative to 0x01
        offset = 2 if (data and data[0] == 0x11) else 0
        return self._parse_standard(data, offset=offset)

    def parse_usb(self, data: list[int] | bytes) -> ControllerState:
        return self._parse_standard(data, offset=0)
