import asyncio
import logging
from pathlib import Path

from aiohttp import web
from aiortc import RTCPeerConnection, RTCSessionDescription
from aiortc.rtcrtpsender import RTCRtpSender

from motor_controllers.motor_controller_factory import MotorControllerFactory
from web.app_keys import CAMERA_KEY, CONFIG_KEY, LOCK_KEY, PCS_KEY, STATE_KEY
from web.webrtc import CameraTrack

logger = logging.getLogger("web.camera")
routes = web.RouteTableDef()


@routes.get("/")
async def index(request):
    template_path = Path(request.app[CONFIG_KEY].RPI_TEMPLATE_DIR) / "camera.html"
    return web.FileResponse(template_path)


@routes.get("/status")
async def status(request):
    state = request.app[STATE_KEY]
    lock = request.app[LOCK_KEY]
    camera = request.app[CAMERA_KEY]

    with lock:
        telemetry = state.snapshot_telemetry()

    return web.json_response(
        {
            "status": "running",
            "app": request.app[CONFIG_KEY].RPI_APP_NAME,
            "version": request.app[CONFIG_KEY].RPI_VERSION,
            "camera_backend": camera.backend_name if camera else None,
            "available_drive_modes": MotorControllerFactory.available_types(),
            "telemetry": telemetry,
        }
    )


@routes.post("/api/drive-mode")
async def set_drive_mode(request):
    try:
        payload = await request.json()
    except Exception:
        return web.json_response({"error": "Invalid JSON body"}, status=400)

    mode = payload.get("mode")
    if mode not in MotorControllerFactory.available_types():
        return web.json_response(
            {
                "error": f"Unknown drive mode: {mode}",
                "available": MotorControllerFactory.available_types(),
            },
            status=400,
        )

    with request.app[LOCK_KEY]:
        request.app[STATE_KEY].drive_mode = mode
        request.app[STATE_KEY].telemetry.drive_mode = mode

    logger.info("Drive mode changed to %s", mode)
    return web.json_response({"drive_mode": mode})


@routes.post("/offer")
async def offer(request):
    camera = request.app[CAMERA_KEY]
    if camera is None:
        return web.json_response({"error": "Camera is disabled"}, status=503)

    data = await request.json()
    pcs = request.app[PCS_KEY]

    pc = RTCPeerConnection()
    pcs.add(pc)

    @pc.on("connectionstatechange")
    async def on_connectionstatechange():
        logger.debug("WebRTC connection state: %s", pc.connectionState)
        if pc.connectionState in {"failed", "closed", "disconnected"}:
            pcs.discard(pc)
            await pc.close()

    await pc.setRemoteDescription(
        RTCSessionDescription(
            sdp=data["sdp"],
            type=data["type"],
        )
    )

    pc.addTrack(
        CameraTrack(
            camera=camera,
            state=request.app[STATE_KEY],
            lock=request.app[LOCK_KEY],
        )
    )

    transceivers = pc.getTransceivers()
    if transceivers:
        capabilities = RTCRtpSender.getCapabilities("video")
        if capabilities:
            h264 = [
                codec
                for codec in capabilities.codecs
                if codec.mimeType == "video/H264"
            ]
            if h264:
                transceivers[0].setCodecPreferences(h264)

    answer = await pc.createAnswer()
    await pc.setLocalDescription(answer)

    gather_deadline = asyncio.get_running_loop().time() + 5.0
    while (
        pc.iceGatheringState != "complete"
        and asyncio.get_running_loop().time() < gather_deadline
    ):
        await asyncio.sleep(0.05)

    return web.json_response(
        {
            "sdp": pc.localDescription.sdp,
            "type": pc.localDescription.type,
        }
    )
