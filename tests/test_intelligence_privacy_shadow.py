import asyncio
import os
import tempfile
import unittest
import httpx

os.environ["AEONIX_TEST_MODE"] = "1"


class TestIntelligencePrivacyShadow(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        os.environ["AEONIX_SECRETS_DIR"] = self._tmpdir.name

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_resilient_router_429_cooldown_and_local_fallback(self):
        from core.router import _PROVIDER_COOLDOWNS, reset_router_cooldowns, resilient_route_async

        reset_router_cooldowns()
        calls = []

        def handler(request: httpx.Request) -> httpx.Response:
            calls.append(request.url.host)
            if "groq" in request.url.host:
                return httpx.Response(429, json={"error": "rate_limit"})
            if "cerebras" in request.url.host:
                raise httpx.ReadTimeout("timeout")
            if "googleapis" in request.url.host:
                return httpx.Response(200, json={"choices": [{"message": {"content": "Gemini OK"}}]})
            return httpx.Response(500)

        transport = httpx.MockTransport(handler)
        old_env = dict(os.environ)
        try:
            os.environ["AEONIX_ENABLE_CLOUD_FALLBACK"] = "1"
            os.environ["GROQ_API_KEY"] = "gsk_test_1234567890"
            os.environ["CEREBRAS_API_KEY"] = "csk_test_1234567890"
            os.environ["GEMINI_API_KEY"] = "AIzaTestKey1234567890"

            res = asyncio.run(resilient_route_async("Explain Lavender architecture", transport=transport))
            self.assertEqual(res["route_used"], "cloud_gemini")
            self.assertEqual(res["reply"], "Gemini OK")
            self.assertIn("groq", _PROVIDER_COOLDOWNS)
            self.assertIn("cerebras", _PROVIDER_COOLDOWNS)

            # Force gemini into cooldown too -> must fall back locally (NOVA or deterministic)
            _PROVIDER_COOLDOWNS["gemini"] = 9999999999.0
            res_fb = asyncio.run(resilient_route_async("Explain Lavender architecture", transport=transport))
            self.assertIn(res_fb["route_used"], ("local_nova_qwen", "local_deterministic_fallback"))

            # When NOVA is unavailable, deterministic fallback is explicitly tagged
            from unittest.mock import patch
            with patch("core.router.llama_runner.generate", return_value=None):
                res_det = asyncio.run(resilient_route_async("Explain Lavender architecture", transport=transport))
                self.assertEqual(res_det["route_used"], "local_deterministic_fallback")
        finally:
            os.environ.clear()
            os.environ.update(old_env)
            reset_router_cooldowns()

    def test_privacy_gate_redaction_and_quarantine_scopes(self):
        from core.privacy_gate import scrub_for_egress

        raw = "Call 9876543210 or aadi@example.com from 192.168.1.42 with Bearer abcdef1234567890 and PAN ABCDE1234F"
        pub = scrub_for_egress(raw, privacy_scope="PUBLIC_SAFE")
        self.assertTrue(pub["allowed_cloud"])
        self.assertTrue(pub["redacted"])
        self.assertNotIn("9876543210", pub["redacted_text"])
        self.assertNotIn("aadi@example.com", pub["redacted_text"])
        self.assertNotIn("192.168.1.42", pub["redacted_text"])
        self.assertNotIn("abcdef1234567890", pub["redacted_text"])
        self.assertNotIn("ABCDE1234F", pub["redacted_text"])

        for scope in ("PRIVATE", "BIOMETRIC", "FORENSIC_LOCAL", "SHADOW-CHAMBER"):
            q = scrub_for_egress("hello world", privacy_scope=scope)
            self.assertFalse(q["allowed_cloud"], f"{scope} must be barred from cloud")

    def test_shadow_chamber_memory_ttl_purge_and_finance_lock(self):
        from core.aadya import FinancialQuarantineViolationError
        from core.aadya_shadow_chamber import AadyaShadowChamberEngine

        eng = AadyaShadowChamberEngine(db_path=os.path.join(self._tmpdir.name, "unused.db"))
        sess = eng.create_session("shadow-passphrase-2026", ttl_seconds=60)
        self.assertTrue(sess["session_id"])

        rec = eng.write_volatile_record("NOTE", {"text": "private reflection"})
        self.assertTrue(rec["record_id"])
        self.assertEqual(len(eng.read_volatile_records()), 1)

        with self.assertRaises(FinancialQuarantineViolationError):
            eng.write_volatile_record("UPI_NOTE", {"text": "pay via upi://pay?pa=test@upi"})

        purged = eng.purge_chamber()
        self.assertEqual(purged["status"], "PURGED")
        self.assertIsNone(eng._mem_conn)

    def test_aadya_soul_md_tamper_detection(self):
        from core.aadya_soul_file import verify_soul_markdown

        ok = verify_soul_markdown()
        self.assertTrue(ok["verified"], ok)

        tampered = os.path.join(self._tmpdir.name, "tampered_soul.md")
        with open(tampered, "w", encoding="utf-8") as f:
            f.write("# TAMPERED CONSTITUTION\n")
        hash_file = os.path.join(os.path.dirname(ok["path"]), "aadya_soul.sha256")
        bad = verify_soul_markdown(soul_path=tampered, hash_path=hash_file)
        self.assertFalse(bad["verified"])
        self.assertEqual(bad["warning"], "SOUL_FILE_TAMPER_DETECTED")

    def test_mesh_command_finance_lock_and_router_health_endpoints(self):
        from starlette.testclient import TestClient
        from core.auth import ROLE_LAVENDER_CLIENT, issue_device_token
        from core.server import app

        tok = issue_device_token("redmi_lavender", ROLE_LAVENDER_CLIENT)
        headers = {"Authorization": f"Bearer {tok}"}
        client = TestClient(app)

        # Router health never leaks keys and verifies soul_file
        rh = client.get("/api/mesh/router/health", headers=headers)
        self.assertEqual(rh.status_code, 200)
        body = rh.json()
        self.assertTrue(body["soul_file"]["verified"])
        self.assertIn("groq", body["providers"])

        # FINANCE-LOCK blocks UPI command
        r_blk = client.post(
            "/api/mesh/command",
            headers=headers,
            json={"command_id": "fin-1", "action": "send 500 via test@upi", "agent_id": "AZ-001"},
        )
        self.assertEqual(r_blk.status_code, 403)
        self.assertEqual(r_blk.json()["event"]["state"], "BLOCKED")

        # Natural-language prompt routes cleanly to local NOVA or deterministic fallback offline
        r_nl = client.post(
            "/api/mesh/command",
            headers=headers,
            json={"command_id": "nl-1", "action": "Summarize my workspace goals", "agent_id": "AZ-001"},
        )
        self.assertEqual(r_nl.status_code, 200)
        self.assertEqual(r_nl.json()["event"]["state"], "COMPLETED")
        self.assertIn(r_nl.json()["event"]["payload"]["route_used"], ("local_nova_qwen", "local_deterministic_fallback"))


if __name__ == "__main__":
    unittest.main()
