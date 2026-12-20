import copy
import time
from inputs.controller_state import ControllerState
from telemetry_state import TelemetryState


class State:
    """Shared application state accessed under a threading.Lock."""

    def __init__(self, drive_mode: str = "MotorController"):
        # Input sources (ControllerState | None)
        self.gamepad_input: ControllerState | None = None
        self.web_input: ControllerState | None = None
        self.controller_connected: bool = False
        self.controller_type: str | None = None
        self.active_source: str = "none"

        # Drive mode
        self.drive_mode: str = drive_mode

        # Motor output state
        self.motors: dict[str, float] = {
            "left": 0.0,
            "right": 0.0,
        }

        # Telemetry snapshot
        self.telemetry: TelemetryState = TelemetryState(drive_mode=drive_mode)

        # Backwards-compatible alias for any callers inspecting inputs list
        self.inputs: list[ControllerState | None] = [None]

    def set_gamepad_input(
        self,
        ctrl: ControllerState | None,
        controller_type: str | None = None,
    ) -> None:
        self.gamepad_input = ctrl
        self.inputs = [ctrl]
        if ctrl is not None:
            self.controller_connected = True
            if controller_type is not None:
                self.controller_type = controller_type
        else:
            self.controller_connected = False
            self.controller_type = None

    def set_web_input(self, ctrl: ControllerState | None) -> None:
        self.web_input = ctrl

    def get_active_input(
        self,
        now: float | None = None,
        timeout: float = 0.5,
    ) -> tuple[ControllerState | None, str]:
        """Return (active_input, source_name) applying gamepad priority and staleness timeout.

        Gamepad takes priority over web input when connected and fresh.
        Returns (None, "none") if no input is fresh within `timeout` seconds.
        """
        if now is None:
            now = time.monotonic()

        if (
            self.controller_connected
            and self.gamepad_input is not None
            and (now - self.gamepad_input.timestamp) <= timeout
        ):
            self.active_source = "gamepad"
            return copy.copy(self.gamepad_input), "gamepad"

        if (
            self.web_input is not None
            and (now - self.web_input.timestamp) <= timeout
        ):
            self.active_source = "web"
            return copy.copy(self.web_input), "web"

        self.active_source = "none"
        return None, "none"

    def snapshot_telemetry(self) -> dict:
        return self.telemetry.to_dict()
