import json
import threading
import unittest
from aiohttp.test_utils import AioHTTPTestCase

import tests  # noqa: F401

from server import create_app
from state import State
from web.camera import create_camera


class TestWebServer(AioHTTPTestCase):
    async def get_application(self):
        self.state = State()
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.camera = create_camera(backend="dummy", width=320, height=240, fps=10)
        return create_app(
            state=self.state,
            lock=self.lock,
            stop_event=self.stop_event,
            camera=self.camera,
        )

    async def test_index_and_status(self):
        resp = await self.client.get("/")
        self.assertEqual(resp.status, 200)
        body = await resp.text()
        self.assertIn("RPiCar", body)

        status_resp = await self.client.get("/status")
        self.assertEqual(status_resp.status, 200)
        data = await status_resp.json()
        self.assertEqual(data["status"], "running")
        self.assertEqual(data["camera_backend"], "dummy")
        self.assertIn("MotorController", data["available_drive_modes"])

    async def test_switch_drive_mode_endpoint(self):
        resp = await self.client.post("/api/drive-mode", json={"mode": "TankController"})
        self.assertEqual(resp.status, 200)
        self.assertEqual(self.state.drive_mode, "TankController")

        bad = await self.client.post("/api/drive-mode", json={"mode": "Invalid"})
        self.assertEqual(bad.status, 400)

    async def test_control_websocket_updates_and_clears_state(self):
        async with self.client.ws_connect("/ws/control") as ws:
            await ws.send_str(json.dumps({"type": "control", "command": "forward"}))
            # Send ping to ensure server processed prior message
            await ws.send_str(json.dumps({"type": "ping"}))
            pong = await ws.receive_json()
            self.assertEqual(pong["type"], "pong")

            with self.lock:
                self.assertIsNotNone(self.state.web_input)
                self.assertEqual(self.state.web_input.ly, -1.0)

            await ws.send_str(json.dumps({"type": "control", "command": "stop"}))
            await ws.send_str(json.dumps({"type": "ping"}))
            await ws.receive_json()
            with self.lock:
                self.assertIsNone(self.state.web_input)

            # Set non-zero input then disconnect -> must clear web_input
            await ws.send_str(json.dumps({"type": "control", "x": 1.0, "y": 0.0}))
            await ws.send_str(json.dumps({"type": "ping"}))
            await ws.receive_json()
            with self.lock:
                self.assertIsNotNone(self.state.web_input)
                self.assertEqual(self.state.web_input.lx, 1.0)

        # Give cleanup a tick after WS close
        resp = await self.client.get("/status")
        self.assertEqual(resp.status, 200)
        with self.lock:
            self.assertIsNone(self.state.web_input)

    async def test_telemetry_websocket_streams_live_state(self):
        with self.lock:
            self.state.telemetry.battery_voltage = 12.1
            self.state.telemetry.battery_percent = 86.1

        async with self.client.ws_connect("/ws/telemetry") as ws:
            msg = await ws.receive_json()
            self.assertEqual(msg["battery_voltage"], 12.1)
            self.assertEqual(msg["battery_percent"], 86.1)


if __name__ == "__main__":
    unittest.main()
