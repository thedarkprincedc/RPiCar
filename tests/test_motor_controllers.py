import unittest

import tests  # noqa: F401

from inputs.controller_state import ControllerState
from motor_controllers.motor_controller_factory import MotorControllerFactory


class TestMotorControllers(unittest.TestCase):
    def test_arcade_motor_controller(self):
        mc = MotorControllerFactory.create("MotorController")
        # Push left stick forward (ly=-1.0)
        out = mc.process_controller_input(ControllerState(lx=0.0, ly=-1.0))
        self.assertEqual(out, {"left": 1.0, "right": 1.0})

        # Spin right in place (lx=+1.0)
        out = mc.process_controller_input(ControllerState(lx=1.0, ly=0.0))
        self.assertEqual(out, {"left": 1.0, "right": -1.0})

        # Deadzone suppresses tiny noise
        out = mc.process_controller_input(ControllerState(lx=0.02, ly=-0.02))
        self.assertEqual(out, {"left": 0.0, "right": 0.0})

    def test_car_controller_forward_and_reverse(self):
        mc = MotorControllerFactory.create("MotorCarController")
        # Full forward (r2=1.0)
        out = mc.process_controller_input(ControllerState(r2=1.0, l2=0.0, lx=0.0))
        self.assertEqual(out, {"left": 1.0, "right": 1.0})

        # Full reverse (l2=1.0) must drive negative, not positive
        out = mc.process_controller_input(ControllerState(r2=0.0, l2=1.0, lx=0.0))
        self.assertEqual(out, {"left": -1.0, "right": -1.0})

        # Forward + right turn clamped cleanly
        out = mc.process_controller_input(ControllerState(r2=0.8, l2=0.0, lx=0.5))
        self.assertEqual(out["left"], 1.0)
        self.assertAlmostEqual(out["right"], 0.3, places=3)

    def test_rc_controller(self):
        mc = MotorControllerFactory.create("RCController")
        out = mc.process_controller_input(ControllerState(ry=-0.8, lx=0.2))
        self.assertAlmostEqual(out["left"], 1.0, places=3)
        self.assertAlmostEqual(out["right"], 0.6, places=3)

    def test_tank_controller_inverts_y_and_applies_deadzone(self):
        mc = MotorControllerFactory.create("TankController")
        out = mc.process_controller_input(ControllerState(ly=-1.0, ry=0.5))
        self.assertEqual(out, {"left": 1.0, "right": -0.5})

        out = mc.process_controller_input(ControllerState(ly=0.02, ry=-0.02))
        self.assertEqual(out, {"left": 0.0, "right": 0.0})

    def test_factory_unknown_type_raises(self):
        with self.assertRaises(ValueError):
            MotorControllerFactory.create("NonExistentMode")


if __name__ == "__main__":
    unittest.main()
