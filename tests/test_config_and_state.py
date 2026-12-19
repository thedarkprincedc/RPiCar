import unittest
from pathlib import Path

import tests  # noqa: F401 - ensures src/ is on sys.path

from config import AppConfig
from inputs.controller_state import ControllerState
from state import State
from telemetry_state import TelemetryState


class TestConfigAndState(unittest.TestCase):
    def test_config_paths_and_types(self):
        self.assertIsInstance(AppConfig.RPI_TEMPLATE_DIR, Path)
        self.assertIsInstance(AppConfig.RPI_STATIC_DIR, Path)
        self.assertIsInstance(AppConfig.RPI_LOG_MAX_BYTES, int)
        self.assertTrue((AppConfig.RPI_TEMPLATE_DIR / "camera.html").exists())

    def test_telemetry_state_to_dict(self):
        t = TelemetryState(
            timestamp=123.4,
            battery_percent=82.5,
            battery_voltage=11.9,
            controller_connected=True,
            controller_type="DualSenseController",
            active_source="gamepad",
            drive_mode="MotorController",
            left_motor=0.5556,
            right_motor=-0.25,
            speed_percent=55.56,
            cpu_temperature=48.2,
            imu={"roll": 1.2},
        )
        d = t.to_dict()
        self.assertEqual(d["battery_percent"], 82.5)
        self.assertEqual(d["left_motor"], 0.556)
        self.assertEqual(d["speed_percent"], 55.6)
        self.assertEqual(d["imu"], {"roll": 1.2})

    def test_input_priority_gamepad_over_web(self):
        state = State()
        now = 100.0
        web_ctrl = ControllerState(lx=0.5, ly=-0.5, connected=True, timestamp=now)
        gp_ctrl = ControllerState(lx=-0.2, ly=-1.0, connected=True, timestamp=now)

        state.set_web_input(web_ctrl)
        active, source = state.get_active_input(now=now, timeout=0.5)
        self.assertEqual(source, "web")
        self.assertEqual(active.lx, 0.5)

        state.set_gamepad_input(gp_ctrl, controller_type="DualSenseController")
        active, source = state.get_active_input(now=now, timeout=0.5)
        self.assertEqual(source, "gamepad")
        self.assertEqual(active.ly, -1.0)
        self.assertEqual(state.controller_type, "DualSenseController")

        # Clearing gamepad falls back to fresh web input
        state.set_gamepad_input(None)
        active, source = state.get_active_input(now=now, timeout=0.5)
        self.assertEqual(source, "web")
        self.assertFalse(state.controller_connected)

    def test_input_timeout_failsafe(self):
        state = State()
        stale_ctrl = ControllerState(lx=0.0, ly=-1.0, connected=True, timestamp=10.0)
        state.set_web_input(stale_ctrl)

        active, source = state.get_active_input(now=10.6, timeout=0.5)
        self.assertIsNone(active)
        self.assertEqual(source, "none")


if __name__ == "__main__":
    unittest.main()
