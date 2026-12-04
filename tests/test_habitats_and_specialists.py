import os
import tempfile
import unittest

os.environ["AEONIX_TEST_MODE"] = "1"


class TestHabitatsAndSpecialists(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        os.environ["AEONIX_SECRETS_DIR"] = self._tmpdir.name

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_pilot_habitat_and_specialist_endpoints(self):
        from starlette.testclient import TestClient
        from core.auth import ROLE_LAVENDER_CLIENT, issue_device_token
        from core.server import app

        tok = issue_device_token("redmi_lavender", ROLE_LAVENDER_CLIENT)
        headers = {"Authorization": f"Bearer {tok}"}
        client = TestClient(app)

        for aid in ("AZ-001", "AZ-005", "AZ-006", "AZ-023"):
            r = client.get(f"/api/mesh/habitat/{aid}", headers=headers)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.json()["agent_id"], aid)

        self.assertEqual(client.get("/api/mesh/habitat/AZ-999", headers=headers).status_code, 404)

        r_an = client.get("/api/mesh/analyst/evidence", headers=headers)
        self.assertEqual(r_an.status_code, 200)
        self.assertIn("status", r_an.json())

        r_ar = client.get("/api/mesh/archivist/search?q=test", headers=headers)
        self.assertEqual(r_ar.status_code, 200)
        self.assertIn("status", r_ar.json())

        r_fg = client.get("/api/mesh/forge/status", headers=headers)
        self.assertEqual(r_fg.status_code, 200)
        self.assertEqual(r_fg.json()["status"], "AVAILABLE")
        self.assertNotEqual(r_fg.json()["branch"], "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
