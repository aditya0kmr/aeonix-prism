import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import httpx
import websockets

os.environ["AEONIX_TEST_MODE"] = "1"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class TestPreOtgE2E(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmpdir = tempfile.TemporaryDirectory()
        os.environ["AEONIX_SECRETS_DIR"] = cls._tmpdir.name
        cls.port = _free_port()
        env = dict(os.environ)
        env["AEONIX_PORT"] = str(cls.port)
        env["AEONIX_TEST_MODE"] = "1"
        env["AEONIX_SECRETS_DIR"] = cls._tmpdir.name

        cls.proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "core.server:app", "--host", "127.0.0.1", "--port", str(cls.port), "--log-level", "warning"],
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        deadline = time.time() + 20.0
        ready = False
        while time.time() < deadline:
            try:
                with socket.create_connection(("127.0.0.1", cls.port), timeout=0.3):
                    ready = True
                    break
            except OSError:
                time.sleep(0.2)
        if not ready:
            cls.proc.terminate()
            raise RuntimeError(f"Uvicorn failed to bind 127.0.0.1:{cls.port}")

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()
        try:
            cls.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            cls.proc.kill()
        cls._tmpdir.cleanup()

    def test_live_uvicorn_loopback_e2e(self):
        import asyncio
        import json
        import argon2
        from core.aadya_sovereign import AadyaSovereignEngine
        from core.auth import ROLE_LAVENDER_CLIENT, issue_device_token
        from core.ram_guard import check_ram_guard

        base = f"http://127.0.0.1:{self.port}"
        ws_base = f"ws://127.0.0.1:{self.port}"
        lav_tok = issue_device_token("redmi_lavender", ROLE_LAVENDER_CLIENT)
        headers = {"Authorization": f"Bearer {lav_tok}"}

        # 1. Unauthenticated rejected + Bearer accepted
        self.assertEqual(httpx.get(f"{base}/api/mesh/state", timeout=5.0).status_code, 401)
        r_state = httpx.get(f"{base}/api/mesh/state", headers=headers, timeout=5.0)
        self.assertEqual(r_state.status_code, 200)

        # 2. All 4 pilot habitats + specialist endpoints
        for aid in ("AZ-001", "AZ-005", "AZ-006", "AZ-023"):
            self.assertEqual(httpx.get(f"{base}/api/mesh/habitat/{aid}", headers=headers, timeout=5.0).status_code, 200)
        self.assertEqual(httpx.get(f"{base}/api/mesh/analyst/evidence", headers=headers, timeout=5.0).status_code, 200)
        self.assertEqual(httpx.get(f"{base}/api/mesh/archivist/search?q=test", headers=headers, timeout=5.0).status_code, 200)
        self.assertEqual(httpx.get(f"{base}/api/mesh/forge/status", headers=headers, timeout=5.0).status_code, 200)

        # 3. Lavender R4 403 denial + POCO Argon2id fail-closed
        self.assertEqual(
            httpx.post(
                f"{base}/api/sentinel/resolve",
                headers=headers,
                json={"request_id": "req-e2e", "approved": True},
                timeout=5.0,
            ).status_code,
            403,
        )
        eng = AadyaSovereignEngine(db_path=os.path.join(self._tmpdir.name, "e2e.db"))
        pwd = "poco-sovereign-e2e-passphrase-2026"
        h = argon2.PasswordHasher().hash(pwd)
        self.assertTrue(eng.verify_password_contract(pwd, stored_hash=h))
        self.assertFalse(eng.verify_password_contract(pwd, stored_hash=None))

        # 4. Live WS ?token= 4401 rejection + live R0-R3 command transitions
        async def _ws_flow():
            with self.assertRaises(Exception):
                async with websockets.connect(f"{ws_base}/ws/mesh?token={lav_tok}"):
                    pass
            async with websockets.connect(
                f"{ws_base}/ws/mesh",
                additional_headers={"Authorization": f"Bearer {lav_tok}"},
            ) as ws:
                initial = json.loads(await asyncio.wait_for(ws.recv(), timeout=3.0))
                self.assertEqual(initial["type"], "mesh_event")

                cmd_resp = httpx.post(
                    f"{base}/api/mesh/command",
                    headers=headers,
                    json={"command_id": "e2e-cmd-1", "action": "status briefing", "agent_id": "AZ-001"},
                    timeout=5.0,
                )
                self.assertEqual(cmd_resp.status_code, 200)
                seen_states = []
                for _ in range(4):
                    evt = json.loads(await asyncio.wait_for(ws.recv(), timeout=3.0))
                    seen_states.append(evt["state"])
                self.assertEqual(seen_states, ["QUEUED", "RUNNING", "VERIFYING", "COMPLETED"])

        asyncio.run(_ws_flow())

        # 5. Live RAM & process ceiling check (<500 MB RSS, <16 children)
        ram = check_ram_guard()
        self.assertTrue(ram["rss_limit_ok"], f"RSS too high: {ram['rss_mb']} MB")
        self.assertTrue(ram["process_limit_ok"], f"Too many children: {ram['child_processes']}")


if __name__ == "__main__":
    unittest.main()
