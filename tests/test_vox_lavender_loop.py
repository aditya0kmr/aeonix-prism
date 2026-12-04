import base64
import os
import tempfile
import unittest
from unittest.mock import patch

os.environ["AEONIX_TEST_MODE"] = "1"


class TestVoxLavenderLoop(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        os.environ["AEONIX_SECRETS_DIR"] = self._tmpdir.name

    def tearDown(self):
        from core.tts import set_mock_tts_synthesizer
        set_mock_tts_synthesizer(None)
        self._tmpdir.cleanup()

    def test_auth_and_413_payload_limit_and_r4_block(self):
        from starlette.testclient import TestClient
        from core.auth import ROLE_LAVENDER_CLIENT, issue_device_token
        from core.server import app

        client = TestClient(app)
        tok = issue_device_token("redmi_lavender", ROLE_LAVENDER_CLIENT)
        headers = {"Authorization": f"Bearer {tok}"}

        # Unauthenticated rejected
        self.assertEqual(client.post("/api/mesh/voice/ptt", content=b"\x00\x01" * 100).status_code, 401)

        # > 480 KB raw PCM rejected with HTTP 413
        oversized = b"\x00" * (480_001)
        r_413 = client.post("/api/mesh/voice/ptt", headers=headers, content=oversized)
        self.assertEqual(r_413.status_code, 413)

        # R4/R5 blocked from Lavender with 403
        r_r4 = client.post(
            "/api/mesh/voice/ptt",
            headers={**headers, "X-Risk-Tier": "R4"},
            content=b"\x00\x01" * 160,
        )
        self.assertEqual(r_r4.status_code, 403)

    def test_stt_router_tts_roundtrip_and_finance_lock_and_honest_degradation(self):
        from starlette.testclient import TestClient
        from core.auth import ROLE_LAVENDER_CLIENT, issue_device_token
        from core.server import app
        from aeonix.core.tts import set_mock_tts_synthesizer

        client = TestClient(app)
        tok = issue_device_token("redmi_lavender", ROLE_LAVENDER_CLIENT)
        headers = {"Authorization": f"Bearer {tok}"}
        pcm = b"\x00\x01" * 1600  # 0.1s 16kHz mono

        # 1. Mocked STT + mocked TTS round-trip
        fake_wav = b"RIFF\x24\x00\x00\x00WAVEfmt " + b"\x00" * 28
        set_mock_tts_synthesizer(lambda text, prof: (True, "", fake_wav, {"engine": "mock"}))
        with patch("aeonix.core.stt.transcribe_pcm", return_value="status briefing"):
            r_ok = client.post(
                "/api/mesh/voice/ptt",
                headers={**headers, "X-Command-Id": "ptt-1"},
                content=pcm,
            )
            self.assertEqual(r_ok.status_code, 200)
            payload = r_ok.json()["event"]["payload"]
            self.assertEqual(payload["stt_status"], "OK")
            self.assertEqual(payload["transcript"], "status briefing")
            self.assertEqual(payload["tts_engine"], "piper_sherpa_onnx")
            self.assertEqual(base64.b64decode(payload["audio_wav_b64"]), fake_wav)

        # 2. Spoken UPI prompt blocked by FINANCE-LOCK
        with patch("aeonix.core.stt.transcribe_pcm", return_value="pay 500 to test@upi"):
            r_blk = client.post("/api/mesh/voice/ptt", headers=headers, content=pcm)
            self.assertEqual(r_blk.status_code, 403)
            self.assertEqual(r_blk.json()["event"]["state"], "BLOCKED")

        # 3. Honest UNAVAILABLE degradation when STT fails/missing
        set_mock_tts_synthesizer(None)
        with patch("aeonix.core.stt.transcribe_pcm", side_effect=FileNotFoundError("whisper missing")):
            r_deg = client.post("/api/mesh/voice/ptt", headers=headers, content=pcm)
            self.assertEqual(r_deg.status_code, 200)
            p_deg = r_deg.json()["event"]["payload"]
            self.assertEqual(p_deg["stt_status"], "UNAVAILABLE")
            self.assertIsNone(p_deg["audio_wav_b64"])


if __name__ == "__main__":
    unittest.main()
