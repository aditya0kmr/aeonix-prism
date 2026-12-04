import os
import tempfile
import unittest

os.environ["AEONIX_TEST_MODE"] = "1"


class TestHabitatsWave2AndSpectra(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        os.environ["AEONIX_SECRETS_DIR"] = self._tmpdir.name
        self.m3u = os.path.join(self._tmpdir.name, "test_channels.m3u")
        with open(self.m3u, "w", encoding="utf-8") as f:
            f.write("#EXTM3U\n")
            f.write("#EXTINF:-1,NASA TV Public\nhttps://example.org/nasa.m3u8\n")
            f.write("#EXTINF:-1,DW News English\nhttps://example.org/dw.m3u8\n")
        os.environ["AEONIX_M3U_PATH"] = self.m3u

    def tearDown(self):
        os.environ.pop("AEONIX_M3U_PATH", None)
        self._tmpdir.cleanup()

    def test_wave2_habitats_and_spectra_fast_path(self):
        from starlette.testclient import TestClient
        from core.auth import ROLE_LAVENDER_CLIENT, issue_device_token
        from core.server import app

        tok = issue_device_token("redmi_lavender", ROLE_LAVENDER_CLIENT)
        headers = {"Authorization": f"Bearer {tok}"}
        client = TestClient(app)

        for aid in ("AZ-056", "AZ-037", "AZ-015"):
            r = client.get(f"/api/mesh/habitat/{aid}", headers=headers)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.json()["agent_id"], aid)

        r_sen = client.get("/api/mesh/sentinel/chamber", headers=headers)
        self.assertEqual(r_sen.status_code, 200)
        self.assertEqual(r_sen.json()["finance_lock"], "ACTIVE")

        r_nav = client.get("/api/mesh/navigator/missions", headers=headers)
        self.assertEqual(r_nav.status_code, 200)
        self.assertIn("missions", r_nav.json())

        r_chr = client.get("/api/mesh/chronos/timeline", headers=headers)
        self.assertEqual(r_chr.status_code, 200)
        self.assertIn("latest_backup", r_chr.json())

        # SPECTRA channels + search + fast-path play
        r_ch = client.get("/api/mesh/spectra/channels?q=NASA", headers=headers)
        self.assertEqual(r_ch.status_code, 200)
        self.assertEqual(r_ch.json()["channels"][0]["name"], "NASA TV Public")

        r_sr = client.post("/api/mesh/spectra/search", headers=headers, json={"query": "DW News"})
        self.assertEqual(r_sr.status_code, 200)
        self.assertEqual(r_sr.json()["channels"][0]["url"], "https://example.org/dw.m3u8")

        r_play = client.post(
            "/api/mesh/command",
            headers=headers,
            json={"command_id": "play-1", "action": "play nasa", "agent_id": "AZ-060"},
        )
        self.assertEqual(r_play.status_code, 200)
        p = r_play.json()["event"]["payload"]
        self.assertEqual(p["route_used"], "spectra_fast_path")
        self.assertEqual(p["stream_url"], "https://example.org/nasa.m3u8")


if __name__ == "__main__":
    unittest.main()
