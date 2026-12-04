import asyncio
import os
import sys
import tempfile
import unittest
import httpx

os.environ["AEONIX_TEST_MODE"] = "1"

EXOCORTEX_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "exocortex-gcp"))
if EXOCORTEX_DIR not in sys.path:
    sys.path.insert(0, EXOCORTEX_DIR)


class TestExocortexBridge(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        os.environ["AEONIX_SECRETS_DIR"] = self._tmpdir.name
        self._old_env = dict(os.environ)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self._old_env)
        self._tmpdir.cleanup()

    def test_live_loopback_offload_privacy_hmac_cancel_and_finance_lock(self):
        import exocortex_daemon
        from starlette.testclient import TestClient
        from core.exocortex_bridge import get_exocortex_status, offload_to_exocortex

        os.environ["AEONIX_ENABLE_EXOCORTEX"] = "1"
        os.environ["EXOCORTEX_URL"] = "http://exocortex.local"
        os.environ["EXOCORTEX_BEARER_TOKEN"] = "exo-secret-tok"
        os.environ["EXOCORTEX_HMAC_SECRET"] = "exo-hmac-key"

        transport = httpx.ASGITransport(app=exocortex_daemon.app)

        # 1. Health check
        st = asyncio.run(get_exocortex_status(transport=transport))
        self.assertEqual(st["status"], "ONLINE")

        # 2. PRIVACY GATE redacts PII before reaching exocortex_daemon
        res = asyncio.run(
            offload_to_exocortex(
                agent="ORACLE",
                prompt="Research 192.168.1.99 and aadi@example.com",
                privacy_scope="PUBLIC_SAFE",
                risk_tier="R1",
                job_id="job-1",
                transport=transport,
            )
        )
        self.assertTrue(res["success"])
        self.assertTrue(res["redacted"])
        self.assertNotIn("192.168.1.99", res["job"]["result"])
        self.assertNotIn("aadi@example.com", res["job"]["result"])

        # 3. Status + Cancel directly on daemon (with HMAC)
        import hashlib, hmac as _hmac, json as _json
        empty_sig = _hmac.new(b"exo-hmac-key", b"", hashlib.sha256).hexdigest()
        exo_client = TestClient(exocortex_daemon.app)
        r_get = exo_client.get(
            "/jobs/job-1",
            headers={"Authorization": "Bearer exo-secret-tok", "X-Aeonix-Signature": empty_sig},
        )
        self.assertEqual(r_get.status_code, 200)
        r_can = exo_client.post(
            "/jobs/job-1/cancel",
            headers={"Authorization": "Bearer exo-secret-tok", "X-Aeonix-Signature": empty_sig},
        )
        self.assertEqual(r_can.status_code, 200)
        self.assertEqual(r_can.json()["state"], "CANCELLED")

        # 4. Daemon-level FINANCE-LOCK blocks UPI even if called directly
        fin_body = _json.dumps({"agent": "ORACLE", "prompt": "pay 500 via test@upi"}).encode("utf-8")
        fin_sig = _hmac.new(b"exo-hmac-key", fin_body, hashlib.sha256).hexdigest()
        r_fin = exo_client.post(
            "/jobs/submit",
            headers={"Authorization": "Bearer exo-secret-tok", "X-Aeonix-Signature": fin_sig},
            content=fin_body,
        )
        self.assertEqual(r_fin.status_code, 403)
        self.assertEqual(r_fin.json()["state"], "BLOCKED")

        # 5. PRIVATE / SHADOW-CHAMBER hard-blocked on POCO before egress
        for scope in ("PRIVATE", "BIOMETRIC", "FORENSIC_LOCAL", "SHADOW-CHAMBER"):
            q = asyncio.run(offload_to_exocortex("ORACLE", "secret", privacy_scope=scope, transport=transport))
            self.assertEqual(q["status"], "QUARANTINED_LOCAL_ONLY")

        # 6. R4/R5 barred from offload
        r4 = asyncio.run(offload_to_exocortex("ORACLE", "config change", risk_tier="R4", transport=transport))
        self.assertEqual(r4["status"], "FORBIDDEN")

    def test_idle_watchdog_and_offline_degradation_and_mesh_endpoints(self):
        import exocortex_daemon
        from starlette.testclient import TestClient
        from core.auth import ROLE_LAVENDER_CLIENT, issue_device_token
        from core.server import app

        # Idle watchdog dry-run
        called = []
        ws = exocortex_daemon.ExocortexWorkerState(idle_minutes=15.0, shutdown_hook=lambda: called.append(True))
        self.assertFalse(ws.check_idle(now=ws.last_activity_ts + 60.0))
        self.assertTrue(ws.check_idle(now=ws.last_activity_ts + 901.0))
        self.assertEqual(called, [True])

        # Honest EXOCORTEX_OFFLINE when unconfigured via POCO MESH endpoints
        os.environ.pop("AEONIX_ENABLE_EXOCORTEX", None)
        os.environ.pop("EXOCORTEX_URL", None)
        tok = issue_device_token("redmi_lavender", ROLE_LAVENDER_CLIENT)
        headers = {"Authorization": f"Bearer {tok}"}
        client = TestClient(app)

        r_st = client.get("/api/mesh/exocortex/status", headers=headers)
        self.assertEqual(r_st.status_code, 200)
        self.assertEqual(r_st.json()["status"], "EXOCORTEX_OFFLINE")

        r_off = client.post(
            "/api/mesh/exocortex/offload",
            headers=headers,
            json={"agent": "ORACLE", "prompt": "Check latest papers"},
        )
        self.assertEqual(r_off.status_code, 200)
        self.assertEqual(r_off.json()["status"], "EXOCORTEX_OFFLINE")


if __name__ == "__main__":
    unittest.main()
