import unittest
from unittest.mock import patch

import tests  # noqa: F401

from inputs.controller_state import ControllerState
from inputs.controllers.dualsense_controller import DualSenseController
from inputs.controllers.dualshock_controller import DualShockController
from inputs.controllers.xbox_controller import XboxController


class TestControllers(unittest.TestCase):
    def test_dualshock_scan_does_not_hijack_dualsense(self):
        fake_devices = [
            {
                "vendor_id": 0x054C,
                "product_id": 0x0CE6,  # DualSense
                "product_string": "DualSense Wireless Controller",
                "bus_type": 1,
                "path": b"/dev/hid0",
            },
            {
                "vendor_id": 0x054C,
                "product_id": 0x09CC,  # DualShock 4 v2
                "product_string": "Wireless Controller",
                "bus_type": 2,
                "path": b"/dev/hid1",
            },
        ]

        with patch("hid.enumerate", return_value=fake_devices):
            ds4_found = DualShockController.scan()
            ds5_found = DualSenseController.scan()

        self.assertEqual(len(ds4_found), 1)
        self.assertEqual(ds4_found[0].device_info["product_id"], 0x09CC)
        self.assertEqual(len(ds5_found), 1)
        self.assertEqual(ds5_found[0].device_info["product_id"], 0x0CE6)

    def test_dualsense_bluetooth_extended_parses_distinct_rx_ry(self):
        ctrl = DualSenseController({"bus_type": 2, "path": b"/dev/hid0"})
        report = [0] * 78
        report[0] = 0x31
        report[2] = 128  # lx neutral
        report[3] = 0    # ly full up (-1.0)
        report[4] = 255  # rx full right (+1.0)
        report[5] = 0    # ry full up (-1.0)
        report[6] = 128  # l2 ~0.5
        report[7] = 255  # r2 1.0
        report[9] = 0x20  # Cross (a)

        state = ctrl.parse_bluetooth(report)
        self.assertIsInstance(state, ControllerState)
        self.assertEqual(state.lx, 0.0)
        self.assertAlmostEqual(state.ly, -1.0, places=2)
        self.assertAlmostEqual(state.rx, 1.0, places=2)
        self.assertAlmostEqual(state.ry, -1.0, places=2)
        self.assertAlmostEqual(state.r2, 1.0, places=2)
        self.assertTrue(state.a)

    def test_dualsense_usb_parse(self):
        ctrl = DualSenseController({"bus_type": 1, "path": b"/dev/hid0"})
        report = [0] * 64
        report[0] = 0x01
        report[1] = 255  # lx right
        report[2] = 128  # ly neutral
        report[3] = 128  # rx neutral
        report[4] = 255  # ry down
        report[5] = 0    # l2
        report[6] = 255  # r2
        report[8] = 0x40  # Circle (b)

        state = ctrl.parse_usb(report)
        self.assertAlmostEqual(state.lx, 1.0, places=2)
        self.assertEqual(state.ly, 0.0)
        self.assertAlmostEqual(state.ry, 1.0, places=2)
        self.assertEqual(state.r2, 1.0)
        self.assertTrue(state.b)

    def test_dualshock_usb_normalizes_triggers(self):
        ctrl = DualShockController({"bus_type": 1, "path": b"/dev/hid1"})
        report = [0] * 64
        report[1] = 128
        report[2] = 0
        report[3] = 128
        report[4] = 128
        report[8] = 255
        report[9] = 128

        state = ctrl.parse_usb(report)
        self.assertAlmostEqual(state.ly, -1.0, places=2)
        self.assertEqual(state.l2, 1.0)
        self.assertAlmostEqual(state.r2, 128 / 255.0, places=2)

    def test_xbox_bluetooth_transport_and_normalization(self):
        # bus_type=2 returns "Bluetooth"; previously crashed on case mismatch
        ctrl = XboxController({"bus_type": 2, "path": b"/dev/hid2"})
        self.assertFalse(ctrl.is_connected())

        raw = bytearray(64)
        raw[2] = 1 << 4  # A button
        raw[10:12] = (32767).to_bytes(2, "little", signed=True)   # lx = +1.0
        raw[12:14] = (-32768).to_bytes(2, "little", signed=True)  # ly = -1.0
        raw[14:16] = (0).to_bytes(2, "little", signed=True)
        raw[16:18] = (0).to_bytes(2, "little", signed=True)

        state = ctrl.parse_bluetooth(raw)
        self.assertIsInstance(state, ControllerState)
        self.assertAlmostEqual(state.lx, 1.0, places=2)
        self.assertAlmostEqual(state.ly, -1.0, places=2)
        self.assertTrue(state.a)


if __name__ == "__main__":
    unittest.main()
