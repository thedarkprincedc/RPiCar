import errno
import unittest
from types import SimpleNamespace
import numpy as np

import tests  # noqa: F401

from web.camera import AVCameraBackend, DummyCameraBackend


class _FakeAVError(Exception):
    def __init__(self, err):
        super().__init__("Resource temporarily unavailable")
        self.errno = err


class _FakeFrame:
    def to_ndarray(self, format="rgb24"):
        return np.zeros((48, 64, 3), dtype=np.uint8)


class _FlakyContainer:
    """Simulates avfoundation returning EAGAIN twice before yielding a frame."""

    def __init__(self):
        self.calls = 0

    def decode(self, stream):
        self.calls += 1
        if self.calls == 1:
            raise BlockingIOError(errno.EAGAIN, "Resource temporarily unavailable")
        if self.calls == 2:
            raise _FakeAVError(errno.EAGAIN)
        yield _FakeFrame()

    def close(self):
        pass


class TestCamera(unittest.TestCase):
    def test_dummy_camera_returns_rgb_ndarray(self):
        cam = DummyCameraBackend(width=160, height=120, fps=15)
        frame = cam.read_rgb()
        self.assertEqual(frame.shape, (120, 160, 3))
        self.assertEqual(frame.dtype, np.uint8)

    def test_av_camera_retries_on_eagain(self):
        backend = AVCameraBackend.__new__(AVCameraBackend)
        backend.container = _FlakyContainer()
        backend._stream = object()
        backend._av = SimpleNamespace(FFmpegError=_FakeAVError)

        frame = backend.read_rgb(timeout=1.0)
        self.assertEqual(frame.shape, (48, 64, 3))
        self.assertEqual(backend.container.calls, 3)


if __name__ == "__main__":
    unittest.main()
