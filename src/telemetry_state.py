from dataclasses import dataclass, field


@dataclass
class TelemetryState:
    timestamp: float = 0.0

    battery_percent: float | None = None
    battery_voltage: float | None = None
    battery_current: float | None = None

    controller_connected: bool = False
    controller_type: str | None = None
    active_source: str = "none"
    drive_mode: str = "MotorController"

    left_motor: float = 0.0
    right_motor: float = 0.0
    speed_percent: float = 0.0

    cpu_temperature: float | None = None
    imu: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp,
            "battery_percent": self.battery_percent,
            "battery_voltage": self.battery_voltage,
            "battery_current": self.battery_current,
            "controller_connected": self.controller_connected,
            "controller_type": self.controller_type,
            "active_source": self.active_source,
            "drive_mode": self.drive_mode,
            "left_motor": round(self.left_motor, 3),
            "right_motor": round(self.right_motor, 3),
            "speed_percent": round(self.speed_percent, 1),
            "cpu_temperature": self.cpu_temperature,
            "imu": dict(self.imu),
        }
