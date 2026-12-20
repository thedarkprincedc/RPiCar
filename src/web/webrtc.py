from aiortc import VideoStreamTrack
from av import VideoFrame

from web.camera import Camera


class CameraTrack(VideoStreamTrack):
    """WebRTC video track streaming zero-copy frames directly in the camera's pixel format."""

    def __init__(self, camera: Camera, state=None, lock=None):
        super().__init__()
        self.camera = camera
        self.state = state
        self.lock = lock

    async def recv(self):
        pts, time_base = await self.next_timestamp()
        frame = self.camera.read()

        video = VideoFrame.from_ndarray(frame, format=self.camera.pixel_format)
        video.pts = pts
        video.time_base = time_base
        return video
