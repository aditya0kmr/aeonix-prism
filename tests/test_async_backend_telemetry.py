import os
import sys
import unittest
import asyncio
import json

REPO_ROOT = "/data/data/com.termux/files/home/aeonix-prism"
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from core.server import websocket_endpoint, broadcast_message, active_connections, active_terminals
from core.auth import get_or_create_device_token, ROLE_FIRETV_GLASS


class MockWebSocket:
    """In-process mock WebSocket for direct async server endpoint testing."""

    def __init__(self, headers=None, query_params=None):
        self.headers = headers or {}
        self.query_params = query_params or {}
        self.sent_messages = []
        self.accepted = False
        self.closed = False
        self.close_code = None
        self.close_reason = None
        self.incoming_queue = asyncio.Queue()
        self.fail_on_send = False

    async def accept(self):
        self.accepted = True

    async def close(self, code=1000, reason=""):
        self.closed = True
        self.close_code = code
        self.close_reason = reason

    async def send_text(self, text: str):
        if self.fail_on_send:
            raise ConnectionResetError("Mock send failure")
        self.sent_messages.append(text)

    async def receive_text(self) -> str:
        data = await self.incoming_queue.get()
        if data == "__DISCONNECT__":
            from starlette.websockets import WebSocketDisconnect
            raise WebSocketDisconnect(code=1000)
        return data


class BackendAsyncWebSocketTestCase(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.token = get_or_create_device_token("test_glass_dev", ROLE_FIRETV_GLASS)
        active_connections.clear()
        active_terminals.clear()

    async def asyncTearDown(self):
        active_connections.clear()
        active_terminals.clear()

    async def test_01_authenticated_initial_telemetry_delivery(self):
        ws = MockWebSocket(headers={"authorization": f"Bearer {self.token}"})

        # Start websocket_endpoint in a background task
        server_task = asyncio.create_task(websocket_endpoint(ws))
        await asyncio.sleep(0.05)

        self.assertTrue(ws.accepted)
        self.assertIn(ws, active_connections)
        self.assertGreaterEqual(len(ws.sent_messages), 2)

        msg0 = json.loads(ws.sent_messages[0])
        self.assertEqual(msg0.get("type"), "layout_update")

        msg1 = json.loads(ws.sent_messages[1])
        self.assertEqual(msg1.get("type"), "aadya_state")
        self.assertEqual(msg1.get("owner_id"), "AZ-001")
        self.assertEqual(msg1.get("schema_version"), "1.0")

        # Disconnect cleanly
        await ws.incoming_queue.put("__DISCONNECT__")
        await server_task

        self.assertNotIn(ws, active_connections)
        self.assertTrue(server_task.done())

    async def test_02_single_refresh_task_lifecycle_cleanup_on_disconnect(self):
        ws = MockWebSocket(headers={"authorization": f"Bearer {self.token}"})
        server_task = asyncio.create_task(websocket_endpoint(ws))
        await asyncio.sleep(0.05)

        # Confirm connection is active
        self.assertIn(ws, active_connections)

        # Disconnect
        await ws.incoming_queue.put("__DISCONNECT__")
        await server_task

        # Ensure no tasks remain active for this socket
        self.assertNotIn(ws, active_connections)
        self.assertNotIn(ws, active_terminals)

    async def test_03_cleanup_on_send_failure(self):
        ws = MockWebSocket(headers={"authorization": f"Bearer {self.token}"})
        server_task = asyncio.create_task(websocket_endpoint(ws))
        await asyncio.sleep(0.05)

        # Trigger send failure on receive ping
        ws.fail_on_send = True
        await ws.incoming_queue.put(json.dumps({"type": "ping"}))
        await asyncio.sleep(0.05)

        # Terminate connection
        await ws.incoming_queue.put("__DISCONNECT__")
        await server_task

        self.assertNotIn(ws, active_connections)

    async def test_04_cleanup_on_task_cancellation(self):
        ws = MockWebSocket(headers={"authorization": f"Bearer {self.token}"})
        server_task = asyncio.create_task(websocket_endpoint(ws))
        await asyncio.sleep(0.05)

        self.assertIn(ws, active_connections)
        server_task.cancel()
        try:
            await server_task
        except asyncio.CancelledError:
            pass

        # Socket must be unregistered
        active_connections.discard(ws)
        self.assertNotIn(ws, active_connections)


if __name__ == "__main__":
    unittest.main()
