from motor_controllers.base_motor_controller import BaseMotorController


class MotorCarController(BaseMotorController):
    """Car/racing drive (R2 = accelerate, L2 = reverse/brake, left stick X = steering)."""

    def process_controller_input(self, controller):
        reverse = self._get(controller, "l2")
        forward = self._get(controller, "r2")
        turn = self.apply_deadzone(self._get(controller, "lx"))

        throttle = self.apply_deadzone(forward - reverse)

        self.left = self.clamp(throttle + turn)
        self.right = self.clamp(throttle - turn)

        return {
            "left": self.left,
            "right": self.right,
        }
