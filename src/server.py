import asyncio
import logging
import threading
from pathlib import Path
from aiohttp import WSCloseCode, web

from config import AppConfig
from state import State
from web.app_keys import (
    CAMERA_KEY,
    CONFIG_KEY,
    CONTROL_CLIENTS_KEY,
    LOCK_KEY,
    PCS_KEY,
    STATE_KEY,
    STOP_EVENT_KEY,
    TELEMETRY_CLIENTS_KEY,
)
from web.routes.camera import routes as camera_routes
from web.routes.controls import routes as control_routes
from web.routes.telemetry import routes as telemetry_routes, telemetry_broadcaster

logger = logging.getLogger("server")


def create_app(
    state: State | None = None,
    lock: threading.Lock | None = None,
    stop_event: threading.Event | None = None,
    camera=None,
    config=AppConfig,
    on_start_workers=None,
    on_stop_workers=None,
) -> web.Application:
    """Create the aiohttp web application wired to shared RPiCar state."""
    app = web.Application()
    app[CONFIG_KEY] = config
    app[STATE_KEY] = (
        state if state is not None else State(drive_mode=config.RPI_MOTOR_CONTROLLER_TYPE)
    )
    app[LOCK_KEY] = lock if lock is not None else threading.Lock()
    app[STOP_EVENT_KEY] = stop_event if stop_event is not None else threading.Event()
    app[CAMERA_KEY] = camera
    app[PCS_KEY] = set()
    app[CONTROL_CLIENTS_KEY] = set()
    app[TELEMETRY_CLIENTS_KEY] = set()

    static_dir = Path(config.RPI_STATIC_DIR)
    if static_dir.exists():
        app.router.add_static("/static/", static_dir)
    app.add_routes(camera_routes)
    app.add_routes(control_routes)
    app.add_routes(telemetry_routes)

    runtime: dict[str, asyncio.Task | None] = {"telemetry_task": None}

    async def _on_shutdown(application: web.Application):
        """Close active WebSockets and WebRTC peers BEFORE aiohttp waits on open requests."""
        logger.info("Shutting down active WebSocket and WebRTC connections...")

        task = runtime["telemetry_task"]
        if task is not None and not task.done():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
            runtime["telemetry_task"] = None

        close_coros = []
        for key in (CONTROL_CLIENTS_KEY, TELEMETRY_CLIENTS_KEY):
            for ws in list(application[key]):
                if not ws.closed:
                    close_coros.append(
                        ws.close(code=WSCloseCode.GOING_AWAY, message=b"Server shutdown")
                    )
        if close_coros:
            await asyncio.gather(*close_coros, return_exceptions=True)

        pcs = list(application[PCS_KEY])
        if pcs:
            await asyncio.gather(*(pc.close() for pc in pcs), return_exceptions=True)
            application[PCS_KEY].clear()

    async def lifecycle_ctx(application: web.Application):
        runtime["telemetry_task"] = asyncio.create_task(
            telemetry_broadcaster(application),
            name="telemetry-broadcaster",
        )
        if on_start_workers is not None:
            on_start_workers(application)

        try:
            yield
        finally:
            logger.info("Cleaning up web server resources...")
            application[STOP_EVENT_KEY].set()

            task = runtime["telemetry_task"]
            if task is not None and not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
                runtime["telemetry_task"] = None

            cam = application[CAMERA_KEY]
            if cam is not None:
                try:
                    cam.close()
                except Exception:
                    logger.exception("Error closing camera")

            if on_stop_workers is not None:
                on_stop_workers(application)

    app.on_shutdown.append(_on_shutdown)
    app.cleanup_ctx.append(lifecycle_ctx)
    return app


def main():
    from main import main as unified_main

    unified_main()


if __name__ == "__main__":
    main()
