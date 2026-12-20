import errno
import logging
import platform
import sys
import threading
import time
from pathlib import Path
import numpy as np

logger = logging.getLogger("camera")


class BaseCameraBackend:
    backend_name = "base"
    pixel_format = "rgb24"

    def read_frame(self) -> np.ndarray:
        raise NotImplementedError

    def read_rgb(self) -> np.ndarray:
        """Backwards-compatible alias for read_frame()."""
        return self.read_frame()

    def close(self) -> None:
        pass


class DummyCameraBackend(BaseCameraBackend):
    """Synthetic animated RGB test-pattern camera (pure NumPy, no hardware required)."""

    backend_name = "dummy"
    pixel_format = "rgb24"

    def __init__(self, width: int = 1280, height: int = 720, fps: int = 30, grayscale: bool = False):
        self.width = width
        self.height = height
        self.fps = max(1, fps)
        self.grayscale = grayscale
        self._frame_count = 0

    def read_frame(self) -> np.ndarray:
        frame = np.empty((self.height, self.width, 3), dtype=np.uint8)
        frame[:, :] = (24, 28, 36)

        # Subtle grid lines
        frame[::60, :, :] = (36, 42, 54)
        frame[:, ::80, :] = (36, 42, 54)

        # Center crosshair
        cy, cx = self.height // 2, self.width // 2
        frame[max(0, cy - 1) : cy + 2, max(0, cx - 24) : cx + 25] = (100, 116, 139)
        frame[max(0, cy - 24) : cy + 25, max(0, cx - 1) : cx + 2] = (100, 116, 139)

        # Moving liveness bar near bottom
        bar_w = min(100, max(16, self.width // 10))
        x = (self._frame_count * 8) % max(1, self.width - bar_w)
        y0 = max(0, self.height - 24)
        y1 = max(y0 + 1, self.height - 8)
        bar_color = (200, 200, 200) if self.grayscale else (56, 189, 248)
        frame[y0:y1, x : x + bar_w] = bar_color

        self._frame_count += 1
        return frame


class PiCameraBackend(BaseCameraBackend):
    """Raspberry Pi CSI camera backend outputting native YUV420 directly from ISP."""

    backend_name = "picamera2"
    pixel_format = "yuv420p"

    def __init__(self, width: int = 1280, height: int = 720, fps: int = 30, grayscale: bool = False):
        try:
            from picamera2 import Picamera2
        except ModuleNotFoundError:
            # Allow isolated venvs (without --system-site-packages) to still
            # import Debian/Raspberry Pi OS's apt-installed picamera2 & libcamera.
            dist_packages = "/usr/lib/python3/dist-packages"
            if Path(dist_packages).is_dir() and dist_packages not in sys.path:
                sys.path.append(dist_packages)
            from picamera2 import Picamera2

        self.camera = Picamera2()
        config = self.camera.create_video_configuration(
            main={"size": (width, height), "format": "YUV420"}
        )
        self.camera.configure(config)

        controls = {"FrameRate": fps}
        if grayscale:
            controls["Saturation"] = 0.0
        try:
            self.camera.set_controls(controls)
        except Exception as exc:
            logger.debug("Could not apply PiCamera2 controls %s: %s", controls, exc)

        self.camera.start()

    def read_frame(self) -> np.ndarray:
        frame = self.camera.capture_array()
        if frame is None:
            raise RuntimeError("Failed to read frame from PiCamera2")
        return frame

    def close(self) -> None:
        try:
            self.camera.stop()
        except Exception:
            logger.exception("Error stopping PiCamera2")


class AVCameraBackend(BaseCameraBackend):
    """Cross-platform webcam capture via PyAV/FFmpeg outputting YUV420 directly."""

    backend_name = "av"
    pixel_format = "yuv420p"

    def __init__(
        self,
        device: int = 0,
        width: int = 1280,
        height: int = 720,
        fps: int = 30,
        grayscale: bool = False,
    ):
        import av

        self.grayscale = grayscale
        system = platform.system()
        if system == "Darwin":
            fmt = "avfoundation"
            source = f"{device}:none"
            candidates = [
                {"framerate": str(fps), "video_size": f"{width}x{height}"},
                {"framerate": "30", "video_size": "1280x720"},
                {"framerate": "30"},
            ]
        elif system == "Linux":
            fmt = "v4l2"
            source = f"/dev/video{device}"
            candidates = [
                {"framerate": str(fps), "video_size": f"{width}x{height}"},
                {"framerate": str(fps)},
                {},
            ]
        elif system == "Windows":
            fmt = "dshow"
            source = f"video={device}"
            candidates = [
                {"framerate": str(fps), "video_size": f"{width}x{height}"},
                {},
            ]
        else:
            raise RuntimeError(f"Unsupported OS for PyAV camera capture: {system}")

        last_exc = None
        self.container = None
        for options in candidates:
            try:
                self.container = av.open(source, format=fmt, options=options)
                break
            except Exception as exc:
                last_exc = exc
                logger.debug("PyAV open failed (%s %s %s): %s", fmt, source, options, exc)

        if self.container is None:
            raise RuntimeError(f"PyAV camera did not open ({fmt} {source}): {last_exc}") from last_exc

        self._av = av
        self._stream = self.container.streams.video[0]

    def read_frame(self, timeout: float = 2.0) -> np.ndarray:
        if self.container is None:
            raise RuntimeError("PyAV camera is closed")

        deadline = time.monotonic() + timeout
        while True:
            try:
                frame = next(self.container.decode(self._stream))
                arr = frame.to_ndarray(format="yuv420p")
                if getattr(self, "grayscale", False):
                    # Neutralize U/V chroma planes (bottom 1/3 of planar YUV420)
                    y_rows = (arr.shape[0] * 2) // 3
                    arr[y_rows:] = 128
                return arr
            except Exception as exc:
                is_eagain = isinstance(exc, BlockingIOError) or (
                    isinstance(exc, self._av.FFmpegError)
                    and getattr(exc, "errno", None) == errno.EAGAIN
                )
                if is_eagain and time.monotonic() < deadline:
                    time.sleep(0.01)
                    continue
                raise

    def close(self) -> None:
        if self.container is not None:
            try:
                self.container.close()
            except Exception:
                logger.exception("Error closing PyAV camera")
            self.container = None


class Camera:
    """Thread-safe zero-copy background frame grabber shared across WebRTC viewers."""

    def __init__(self, backend: BaseCameraBackend, fps: int = 30):
        self._backend = backend
        self.backend_name = backend.backend_name
        self.pixel_format = backend.pixel_format
        self.target_fps = max(1, fps)
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._latest_frame: np.ndarray | None = None
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        try:
            self._latest_frame = self._backend.read_frame()
        except Exception:
            logger.exception("Initial camera capture failed")

        self._thread = threading.Thread(
            target=self._capture_loop,
            name="camera-capture",
            daemon=True,
        )
        self._thread.start()

    def _capture_loop(self) -> None:
        interval = 1.0 / self.target_fps
        while not self._stop_event.is_set():
            started = time.monotonic()
            try:
                frame = self._backend.read_frame()
                with self._lock:
                    self._latest_frame = frame
            except Exception:
                logger.exception("Camera frame capture error")
                self._stop_event.wait(0.25)
                continue

            elapsed = time.monotonic() - started
            remaining = interval - elapsed
            if remaining > 0:
                self._stop_event.wait(remaining)

    def read(self) -> np.ndarray:
        """Return latest frame without copying (callers must treat frame as read-only)."""
        with self._lock:
            frame = self._latest_frame
        if frame is not None:
            return frame
        return self._backend.read_frame()

    def close(self) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        self._backend.close()


def create_camera(
    backend: str = "auto",
    device: int = 0,
    width: int = 1280,
    height: int = 720,
    fps: int = 30,
    grayscale: bool = False,
) -> Camera:
    mode = (backend or "auto").lower()
    if mode == "opencv":
        logger.info("Camera backend 'opencv' has been replaced by 'av'; using PyAV backend")
        mode = "av"

    if mode == "dummy":
        cam = Camera(
            DummyCameraBackend(width=width, height=height, fps=fps, grayscale=grayscale),
            fps=fps,
        )
        cam.start()
        return cam

    if mode == "picamera2":
        cam = Camera(
            PiCameraBackend(width=width, height=height, fps=fps, grayscale=grayscale),
            fps=fps,
        )
        cam.start()
        return cam

    if mode == "av":
        cam = Camera(
            AVCameraBackend(
                device=device, width=width, height=height, fps=fps, grayscale=grayscale
            ),
            fps=fps,
        )
        cam.start()
        return cam

    if mode != "auto":
        raise ValueError(f"Unknown camera backend: {backend}")

    # Auto mode: prefer PiCamera2 on Linux, then PyAV webcam, then graceful Dummy fallback
    if platform.system() == "Linux":
        try:
            cam = Camera(
                PiCameraBackend(width=width, height=height, fps=fps, grayscale=grayscale),
                fps=fps,
            )
            cam.start()
            logger.info("Initialized PiCamera2 backend (YUV420, grayscale=%s)", grayscale)
            return cam
        except Exception as exc:
            logger.info("PiCamera2 unavailable (%s); trying PyAV", exc)

    try:
        cam = Camera(
            AVCameraBackend(
                device=device, width=width, height=height, fps=fps, grayscale=grayscale
            ),
            fps=fps,
        )
        cam.start()
        logger.info("Initialized PyAV camera backend (device=%d, YUV420)", device)
        return cam
    except Exception as exc:
        logger.warning("No physical camera available (%s); falling back to dummy camera", exc)
        cam = Camera(
            DummyCameraBackend(width=width, height=height, fps=fps, grayscale=grayscale),
            fps=fps,
        )
        cam.start()
        return cam
