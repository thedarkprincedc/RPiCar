import threading
import time
import unittest

import tests  # noqa: F401

from inputs.controller_state import ControllerState
from interfaces.dummy_serial_driver import DummySerialDriver
from interfaces.serial_display import SerialDisplay
from interfaces.serial_driver_factory import SerialDriverFactory
from interfaces.serial_motor import SerialMotor
from interfaces.serial_telemetry import SerialTelemetry
from main import serial_thread
from state import State


class TestSerialInterfaces(unittest.TestCase):
    def test_serial_driver_factory_dummy_override(self):
        driver = SerialDriverFactory.create(driver_type="dummy")
        self.assertIsInstance(driver, DummySerialDriver)

    def test_serial_motor_clamps_and_stops(self):
        driver = DummySerialDriver()
        motor = SerialMotor()

        left, right = motor.write_motor(2.5, -3.1, driver)
        self.assertEqual((left, right), (1.0, -1.0))
        self.assertEqual(driver.commands[-1], {"T": 1, "L": 1.0, "R": -1.0})

        motor.stop(driver)
        self.assertEqual(driver.commands[-1], {"T": 1, "L": 0.0, "R": 0.0})

    def test_serial_display_latest_frame_wins_and_dedupes(self):
        driver = DummySerialDriver()
        display = SerialDisplay()

        display.update(["old1", "old2"])
        display.update(["new1", "new2"])
        self.assertTrue(display.process(driver))
        self.assertEqual(len(driver.commands), 2)
        self.assertEqual(driver.commands[0]["Text"], "new1")

        # Duplicate frame does not rewrite
        display.update(["new1", "new2"])
        self.assertFalse(display.process(driver))
        self.assertEqual(len(driver.commands), 2)

    def test_serial_telemetry_and_battery_estimate(self):
        driver = DummySerialDriver()
        tel = SerialTelemetry()

        ina = tel.ina219_info(driver)
        self.assertIsInstance(ina, dict)
        self.assertIn("v", ina)

        imu = tel.imu_info(driver)
        self.assertIsInstance(imu, dict)
        self.assertIn("r", imu)

        self.assertEqual(tel.estimate_battery_percent(12.6), 100.0)
        self.assertEqual(tel.estimate_battery_percent(9.0), 0.0)
        self.assertEqual(tel.estimate_battery_percent(10.8), 50.0)
        self.assertIsNone(tel.estimate_battery_percent(None))

    def test_serial_thread_drives_then_failsafes_on_timeout_and_shutdown(self):
        state = State()
        lock = threading.Lock()
        stop_event = threading.Event()
        driver = DummySerialDriver()

        with lock:
            state.set_web_input(
                ControllerState(lx=0.0, ly=-1.0, connected=True, timestamp=time.monotonic())
            )

        t = threading.Thread(
            target=serial_thread,
            kwargs={
                "state": state,
                "lock": lock,
                "stop_event": stop_event,
                "serial_driver": driver,
                "refresh_rate": 0.01,
                "input_timeout": 0.08,
            },
            daemon=True,
        )
        t.start()

        # Wait briefly so motor command is written
        time.sleep(0.05)
        with lock:
            self.assertEqual(state.motors["left"], 1.0)
            self.assertEqual(state.motors["right"], 1.0)
            self.assertEqual(state.telemetry.active_source, "web")
            self.assertIsNotNone(state.telemetry.battery_voltage)

        # Wait past input_timeout -> failsafe must zero motors automatically
        time.sleep(0.12)
        with lock:
            self.assertEqual(state.motors["left"], 0.0)
            self.assertEqual(state.motors["right"], 0.0)
            self.assertEqual(state.telemetry.active_source, "none")

        stop_event.set()
        t.join(timeout=2.0)
        self.assertFalse(t.is_alive())
        self.assertTrue(driver.closed)
        motor_cmds = [c for c in driver.commands if c.get("T") == 1]
        self.assertEqual(motor_cmds[-1], {"T": 1, "L": 0.0, "R": 0.0})


if __name__ == "__main__":
    unittest.main()
