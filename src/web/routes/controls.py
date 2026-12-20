import json
import logging
import time
from aiohttp import WSMsgType, web

from inputs.controller_state import ControllerState
from web.app_keys import CONTROL_CLIENTS_KEY, LOCK_KEY, STATE_KEY

logger = logging.getLogger("web.controls")
routes = web.RouteTableDef()

COMMAND_VECTORS = {
    "forward": (0.0, -1.0),
    "backward": (0.0, 1.0),
    "left": (-1.0, 0.0),
    "right": (1.0, 0.0),
    "stop": (0.0, 0.0),
}


def parse_web_control_message(data: dict) -> ControllerState | None:
    """Convert an incoming browser control payload into a ControllerState.

    Returns None when the message requests a stop (clears web_input).
    """
    if not isinstance(data, dict):
        return None

    now = time.monotonic()

    command = data.get("command")
    if isinstance(command, str):
        cmd = command.lower().strip()
        if cmd == "stop":
            return None
        if cmd in COMMAND_VECTORS:
            lx, ly = COMMAND_VECTORS[cmd]
            return ControllerState(
                lx=lx,
                ly=ly,
                r2=max(0.0, -ly),
                l2=max(0.0, ly),
                ry=ly,
                connected=True,
                timestamp=now,
            )

    if "lx" in data or "ly" in data:
        lx = max(-1.0, min(1.0, float(data.get("lx", 0.0))))
        ly = max(-1.0, min(1.0, float(data.get("ly", 0.0))))
    elif "x" in data or "y" in data:
        lx = max(-1.0, min(1.0, float(data.get("x", 0.0))))
        ly = max(-1.0, min(1.0, -float(data.get("y", 0.0))))
    else:
        return None

    if lx == 0.0 and ly == 0.0:
        return None

    return ControllerState(
        lx=lx,
        ly=ly,
        ry=ly,
        r2=max(0.0, -ly),
        l2=max(0.0, ly),
        connected=True,
        timestamp=now,
    )


@routes.get("/ws/control")
async def control_websocket(request):
    ws = web.WebSocketResponse(heartbeat=15.0)
    await ws.prepare(request)

    clients = request.app[CONTROL_CLIENTS_KEY]
    clients.add(ws)
    logger.info("Control WebSocket connected (%d clients)", len(clients))

    state = request.app[STATE_KEY]
    lock = request.app[LOCK_KEY]

    try:
        async for msg in ws:
            if msg.type == WSMsgType.TEXT:
                try:
                    data = json.loads(msg.data)
                except json.JSONDecodeError:
                    logger.warning("Ignoring invalid control JSON: %s", msg.data)
                    continue

                if data.get("type") == "ping":
                    await ws.send_str(json.dumps({"type": "pong"}))
                    continue

                ctrl_state = parse_web_control_message(data)
                with lock:
                    state.set_web_input(ctrl_state)

            elif msg.type == WSMsgType.ERROR:
                logger.error("Control WebSocket error: %s", ws.exception())
    finally:
        clients.discard(ws)
        with lock:
            state.set_web_input(None)
        logger.info("Control WebSocket disconnected (%d clients)", len(clients))

    return ws
