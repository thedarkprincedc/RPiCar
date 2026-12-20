from dataclasses import dataclass


@dataclass
class ControllerState:
    """Normalized, controller-agnostic input state."""

    # Analog sticks (-1.0 to 1.0; up is negative, right is positive)
    lx: float = 0.0
    ly: float = 0.0
    rx: float = 0.0
    ry: float = 0.0

    # Analog triggers (0.0 to 1.0)
    l2: float = 0.0
    r2: float = 0.0

    # D-pad
    dpad_up: bool = False
    dpad_down: bool = False
    dpad_left: bool = False
    dpad_right: bool = False

    # Face buttons (normalized: a=Cross/A, b=Circle/B, x=Square/X, y=Triangle/Y)
    a: bool = False
    b: bool = False
    x: bool = False
    y: bool = False

    # Shoulder, stick clicks, and menu buttons
    l1: bool = False
    r1: bool = False
    l3: bool = False
    r3: bool = False
    options: bool = False
    share: bool = False
    home: bool = False

    # Metadata
    connected: bool = False
    timestamp: float = 0.0
