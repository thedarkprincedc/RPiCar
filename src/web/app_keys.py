from typing import Any
from aiohttp import web

CONFIG_KEY: web.AppKey[Any] = web.AppKey("config", Any)
STATE_KEY: web.AppKey[Any] = web.AppKey("state", Any)
LOCK_KEY: web.AppKey[Any] = web.AppKey("lock", Any)
STOP_EVENT_KEY: web.AppKey[Any] = web.AppKey("stop_event", Any)
CAMERA_KEY: web.AppKey[Any] = web.AppKey("camera", Any)
PCS_KEY: web.AppKey[set] = web.AppKey("pcs", set)
CONTROL_CLIENTS_KEY: web.AppKey[set] = web.AppKey("control_clients", set)
TELEMETRY_CLIENTS_KEY: web.AppKey[set] = web.AppKey("telemetry_clients", set)
