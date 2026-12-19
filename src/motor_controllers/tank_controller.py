from motor_controllers.base_motor_controller import BaseMotorController


class MotorTankController(BaseMotorController):
    """Dual-stick tank drive (left stick Y = left track, right stick Y = right track)."""

    def process_controller_input(self, controller):
        left = -self._get(controller, "ly")   # up on stick is negative
        right = -self._get(controller, "ry")  # up on stick is negative

        self.left = self.clamp(self.apply_deadzone(left))
        self.right = self.clamp(self.apply_deadzone(right))

        return {
            "left": self.left,
            "right": self.right,
        }
