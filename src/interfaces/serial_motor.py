import json


class SerialMotor:
    def write_motor(self, left: float, right: float, serial_driver) -> tuple[float, float]:
        left_clamped = round(max(-1.0, min(1.0, float(left))), 3)
        right_clamped = round(max(-1.0, min(1.0, float(right))), 3)

        message = {
            "T": 1,
            "L": left_clamped,
            "R": right_clamped,
        }
        data = (json.dumps(message) + "\n").encode("utf-8")
        serial_driver.write(data)
        return left_clamped, right_clamped

    def stop(self, serial_driver) -> tuple[float, float]:
        return self.write_motor(0.0, 0.0, serial_driver)
