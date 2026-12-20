import json
from pathlib import Path

THERMAL_ZONE_PATH = Path("/sys/class/thermal/thermal_zone0/temp")


class SerialTelemetry:
    """Waveshare Rover serial telemetry commands (INA219 power + IMU)."""

    def ina219_info(self, serial_driver) -> dict | None:
        """Request INA219 chassis feedback (voltage, current, motor speeds)."""
        command = {"T": 130}
        serial_driver.write((json.dumps(command) + "\n").encode("utf-8"))
        return serial_driver.read_json()

    def imu_info(self, serial_driver) -> dict | None:
        """Request IMU sensor data (roll, pitch, yaw, accel, gyro, temp)."""
        command = {"T": 126}
        serial_driver.write((json.dumps(command) + "\n").encode("utf-8"))
        return serial_driver.read_json()

    @staticmethod
    def estimate_battery_percent(
        voltage: float | None,
        min_v: float = 9.0,
        max_v: float = 12.6,
    ) -> float | None:
        """Estimate 3S Li-ion pack percentage (9.0V empty -> 12.6V full)."""
        if voltage is None:
            return None
        pct = ((float(voltage) - min_v) / (max_v - min_v)) * 100.0
        return round(max(0.0, min(100.0, pct)), 1)

    @staticmethod
    def read_cpu_temperature() -> float | None:
        """Read Raspberry Pi CPU temperature in Celsius, or None if unavailable."""
        try:
            raw = THERMAL_ZONE_PATH.read_text(encoding="utf-8").strip()
            return round(int(raw) / 1000.0, 1)
        except Exception:
            return None
