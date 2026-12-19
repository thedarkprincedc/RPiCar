import logging
import time
import hid

from inputs.controller_exceptions import ControllerDisconnected
from inputs.controller_state import ControllerState
from inputs.controllers.base_controller import BaseController
from inputs.transports import get_bus_type_name

logger = logging.getLogger("dualsense_controller")

SONY_VENDOR_ID = 0x054C
DUALSENSE_PIDS = {0x0CE6, 0x0DF2}  # DualSense & DualSense Edge


class DualSenseController(BaseController):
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
    def scan(cls) -> list["DualSenseController"]:
        controllers = []
        for device_info in hid.enumerate():
            vendor_id = device_info.get("vendor_id")
            product_id = device_info.get("product_id")
            product = device_info.get("product_string") or ""
            if (
                (vendor_id == SONY_VENDOR_ID and product_id in DUALSENSE_PIDS)
                or "DualSense" in product
            ):
                controllers.append(cls(device_info))
        return controllers

    def connect(self) -> bool:
        try:
            self.device = hid.device()
            logger.debug("Connecting DualSense: %s", self.device_info)
            self.device.open_path(self.device_info["path"])
            self.connected = True
            self._state = ControllerState(connected=True, timestamp=time.monotonic())
            return True
        except Exception as exc:
            logger.error("DualSense connection failed: %s", exc)
            self.disconnect()
            return False

    def disconnect(self) -> None:
        if self.device:
            try:
                self.device.close()
            except Exception as exc:
                logger.warning("Error closing DualSense: %s", exc)
        self.device = None
        self.connected = False
        self._state = ControllerState(connected=False, timestamp=0.0)

    def update(self) -> ControllerState:
        if not self.device:
            raise ControllerDisconnected("DualSense device is not open")
        try:
            data = self.device.read(self.report_size, 50)
        except Exception as exc:
            raise ControllerDisconnected("DualSense disconnected") from exc

        if data:
            self._state = self.parser(data)
        else:
            # No new HID event within timeout_ms; keep connection alive
            self._state.timestamp = time.monotonic()

        return self._state

    def parse_bluetooth(self, data: list[int] | bytes) -> ControllerState:
        now = time.monotonic()
        if len(data) < 10:
            return ControllerState(connected=True, timestamp=now)

        # DualSense BT extended report (0x31) shifts payload by +1 compared to USB;
        # short HID report (0x01) places sticks at bytes 1..4 and buttons at 5..7.
        if data[0] == 0x31 and len(data) >= 12:
            lx = self.apply_deadzone_uint8(data[2])
            ly = self.apply_deadzone_uint8(data[3])
            rx = self.apply_deadzone_uint8(data[4])
            ry = self.apply_deadzone_uint8(data[5])
            l2_raw = data[6]
            r2_raw = data[7]
            b0 = data[9]
            b1 = data[10]
            b2 = data[11]
        else:
            lx = self.apply_deadzone_uint8(data[1])
            ly = self.apply_deadzone_uint8(data[2])
            rx = self.apply_deadzone_uint8(data[3])
            ry = self.apply_deadzone_uint8(data[4])
            b0 = data[5]
            b1 = data[6]
            b2 = data[7]
            l2_raw = data[8]
            r2_raw = data[9]

        dpad = b0 & 0x0F
        return ControllerState(
            lx=lx,
            ly=ly,
            rx=rx,
            ry=ry,
            l2=round(l2_raw / 255.0, 3),
            r2=round(r2_raw / 255.0, 3),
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

    def parse_usb(self, data: list[int] | bytes) -> ControllerState:
        now = time.monotonic()
        if len(data) < 11:
            return ControllerState(connected=True, timestamp=now)

        dpad = data[8] & 0x0F
        return ControllerState(
            lx=self.apply_deadzone_uint8(data[1]),
            ly=self.apply_deadzone_uint8(data[2]),
            rx=self.apply_deadzone_uint8(data[3]),
            ry=self.apply_deadzone_uint8(data[4]),
            l2=round(data[5] / 255.0, 3),
            r2=round(data[6] / 255.0, 3),
            dpad_up=dpad in (0, 1, 7),
            dpad_right=dpad in (1, 2, 3),
            dpad_down=dpad in (3, 4, 5),
            dpad_left=dpad in (5, 6, 7),
            x=bool(data[8] & 0x10),  # Square
            a=bool(data[8] & 0x20),  # Cross
            b=bool(data[8] & 0x40),  # Circle
            y=bool(data[8] & 0x80),  # Triangle
            l1=bool(data[9] & 0x01),
            r1=bool(data[9] & 0x02),
            share=bool(data[9] & 0x10),
            options=bool(data[9] & 0x20),
            l3=bool(data[9] & 0x40),
            r3=bool(data[9] & 0x80),
            home=bool(data[10] & 0x01),
            connected=True,
            timestamp=now,
        )
