from motor_controllers.base_motor_controller import BaseMotorController


class MotorRCController(BaseMotorController):
    """Dual-stick RC drive (right stick Y = throttle, left stick X = steering)."""

    def process_controller_input(self, controller):
        forward = -self._get(controller, "ry")  # up on stick is negative
        turn = self._get(controller, "lx")

        forward = self.apply_deadzone(forward)
        turn = self.apply_deadzone(turn)

        self.left = self.clamp(forward + turn)
        self.right = self.clamp(forward - turn)

        return {
            "left": self.left,
            "right": self.right,
        }
