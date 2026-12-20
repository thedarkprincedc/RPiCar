import json
import threading


class SerialDisplay:
    """Thread-safe latest-frame-wins OLED display writer for Waveshare Rover."""

    def __init__(self):
        self._lock = threading.Lock()
        self._pending_lines: list[str] | None = None
        self._pending_reset: bool = False
        self._last_sent_lines: list[str] | None = None

    def update(self, lines: list[str]) -> None:
        """Schedule a display update; newer updates overwrite unsent older ones."""
        with self._lock:
            self._pending_lines = list(lines[:4])

    def reset(self) -> None:
        """Schedule a display reset."""
        with self._lock:
            self._pending_reset = True
            self._pending_lines = None

    def process(self, serial_driver) -> bool:
        """Flush the latest pending OLED update or reset on the serial thread."""
        with self._lock:
            do_reset = self._pending_reset
            lines = self._pending_lines
            self._pending_reset = False
            self._pending_lines = None

        if do_reset:
            self._reset(serial_driver)
            self._last_sent_lines = None
            return True

        if lines is not None and lines != self._last_sent_lines:
            self._display(lines, serial_driver)
            self._last_sent_lines = lines
            return True

        return False

    def _write_display(self, line_num: int, text: str, serial_driver) -> None:
        message = {
            "T": 3,
            "lineNum": line_num,
            "Text": str(text)[:21],
        }
        serial_driver.write((json.dumps(message) + "\n").encode("utf-8"))

    def _reset(self, serial_driver) -> None:
        message = {"T": -3}
        serial_driver.write((json.dumps(message) + "\n").encode("utf-8"))

    def _display(self, lines: list[str], serial_driver) -> None:
        for line_num, line in enumerate(lines):
            self._write_display(line_num, line, serial_driver)
