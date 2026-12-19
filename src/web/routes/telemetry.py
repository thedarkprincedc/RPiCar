import asyncio
import json
import logging
from aiohttp import WSMsgType, web

from web.app_keys import CONFIG_KEY, LOCK_KEY, STATE_KEY, TELEMETRY_CLIENTS_KEY

logger = logging.getLogger("web.telemetry")
routes = web.RouteTableDef()


@routes.get("/ws/telemetry")
async def telemetry_websocket(request):
    ws = web.WebSocketResponse(heartbeat=15.0)
    await ws.prepare(request)

    clients = request.app[TELEMETRY_CLIENTS_KEY]
    clients.add(ws)
    logger.info("Telemetry WebSocket connected (%d clients)", len(clients))

    try:
        with request.app[LOCK_KEY]:
            initial = request.app[STATE_KEY].snapshot_telemetry()
        await ws.send_str(json.dumps(initial))

        async for msg in ws:
            if msg.type == WSMsgType.ERROR:
                logger.error("Telemetry WebSocket error: %s", ws.exception())
    finally:
        clients.discard(ws)
        logger.info("Telemetry WebSocket disconnected (%d clients)", len(clients))

    return ws


async def telemetry_broadcaster(app: web.Application) -> None:
    """Periodically broadcast TelemetryState snapshots to connected WebSocket clients."""
    interval = app[CONFIG_KEY].RPI_THREAD_TELEMETRY_REFRESH_RATE
    state = app[STATE_KEY]
    lock = app[LOCK_KEY]
    clients = app[TELEMETRY_CLIENTS_KEY]

    try:
        while True:
            if clients:
                with lock:
                    payload = json.dumps(state.snapshot_telemetry())

                for ws in list(clients):
                    if ws.closed:
                        clients.discard(ws)
                        continue
                    try:
                        await ws.send_str(payload)
                    except Exception:
                        logger.debug("Removing unreachable telemetry client")
                        clients.discard(ws)

            await asyncio.sleep(interval)
    except asyncio.CancelledError:
        logger.debug("Telemetry broadcaster cancelled")
        raise
