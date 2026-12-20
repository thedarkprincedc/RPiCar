import errno
import unittest
from types import SimpleNamespace
import numpy as np

import tests  # noqa: F401

from web.camera import AVCameraBackend, Camera, DummyCameraBackend


class _FakeAVError(Exception):
    def __init__(self, err):
        super().__init__("Resource temporarily unavailable")
        self.errno = err


class _FakeFrame:
    def to_ndarray(self, format="yuv420p"):
        if format == "yuv420p":
            # Planar YUV420: (height * 3 // 2, width) for 64x48
            arr = np.full((72, 64), 200, dtype=np.uint8)
            return arr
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
        frame = cam.read_frame()
        self.assertEqual(frame.shape, (120, 160, 3))
        self.assertEqual(frame.dtype, np.uint8)
        self.assertEqual(cam.pixel_format, "rgb24")

    def test_camera_zero_copy_read_returns_same_buffer(self):
        backend = DummyCameraBackend(width=64, height=48, fps=10)
        cam = Camera(backend, fps=10)
        buf = backend.read_frame()
        cam._latest_frame = buf
        self.assertIs(cam.read(), buf)
        self.assertEqual(cam.pixel_format, "rgb24")

    def test_av_camera_retries_on_eagain_and_outputs_yuv420(self):
        backend = AVCameraBackend.__new__(AVCameraBackend)
        backend.container = _FlakyContainer()
        backend._stream = object()
        backend._av = SimpleNamespace(FFmpegError=_FakeAVError)
        backend.grayscale = True

        frame = backend.read_frame(timeout=1.0)
        self.assertEqual(backend.pixel_format, "yuv420p")
        self.assertEqual(frame.shape, (72, 64))
        self.assertEqual(backend.container.calls, 3)
        # Luma preserved (200), U/V chroma planes zeroed to neutral 128 for grayscale
        self.assertTrue(np.all(frame[:48] == 200))
        self.assertTrue(np.all(frame[48:] == 128))


if __name__ == "__main__":
    unittest.main()
