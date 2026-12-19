from abc import ABC, abstractmethod
from typing import Any


class BaseMotorController(ABC):
    """Abstract base class for drive-mode motor mixers."""

    def __init__(self, deadzone: float = 0.05):
        self.left: float = 0.0
        self.right: float = 0.0
        self.deadzone: float = deadzone

    @staticmethod
    def _get(controller: Any, attr: str, default: float = 0.0) -> float:
        if isinstance(controller, dict):
            return float(controller.get(attr, default))
        return float(getattr(controller, attr, default))

    def apply_deadzone(self, value: float, deadzone: float | None = None) -> float:
        threshold = self.deadzone if deadzone is None else deadzone
        if abs(value) < threshold:
            return 0.0
        return value

    @staticmethod
    def clamp(value: float, low: float = -1.0, high: float = 1.0) -> float:
        return max(low, min(high, value))

    @abstractmethod
    def process_controller_input(self, controller: Any) -> dict[str, float]:
        pass
