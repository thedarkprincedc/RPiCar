from abc import ABC, abstractmethod
import copy
from inputs.controller_state import ControllerState


class BaseController(ABC):
    """Abstract base class for all physical input controllers."""

    def __init__(self, dead_zone: int = 10, center: int = 128):
        self._state: ControllerState = ControllerState()
        self.connected: bool = False
        self.dead_zone: int = dead_zone
        self.center: int = center

    @abstractmethod
    def connect(self) -> bool:
        pass

    @abstractmethod
    def disconnect(self) -> None:
        pass

    @abstractmethod
    def update(self) -> ControllerState | None:
        pass

    def is_connected(self) -> bool:
        return self.connected

    def get_state(self) -> ControllerState:
        return copy.copy(self._state)

    def apply_deadzone_uint8(self, value: int) -> float:
        """Normalize a 0..255 axis centered near 128 to -1.0..1.0 with deadzone."""
        diff = value - self.center
        if abs(diff) < self.dead_zone:
            return 0.0

        if diff > 0:
            normalized = (diff - self.dead_zone) / (127 - self.dead_zone)
        else:
            normalized = (diff + self.dead_zone) / (128 - self.dead_zone)

        return max(-1.0, min(1.0, normalized))

    @staticmethod
    def apply_deadzone_int16(value: int, dead_zone: int = 4096) -> float:
        """Normalize a signed 16-bit axis (-32768..32767) to -1.0..1.0 with deadzone."""
        if abs(value) < dead_zone:
            return 0.0

        if value > 0:
            normalized = (value - dead_zone) / (32767 - dead_zone)
        else:
            normalized = (value + dead_zone) / (32768 - dead_zone)

        return max(-1.0, min(1.0, normalized))
