import tempfile
import unittest
from pathlib import Path

from starlette.testclient import TestClient

from aeonix.core.auth import ROLE_LAVENDER_CLIENT, issue_device_token
from core.aadya_embodiment import (
    clear_call_history,
    handle_call_action,
    list_call_history,
    load_embodiment_state,
    update_embodiment_state,
)
from core.server import app


class TestAadyaEmbodimentAndCalling(unittest.TestCase):
    def test_embodiment_defaults_safety_and_reset(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "emb.db"
            st = load_embodiment_state(db)
            self.assertEqual(st["personality_mode"], "EVERYDAY")
            self.assertFalse(st["intimate_mode_enabled"])

            # AADYA cannot self-enable intimate mode
            st2 = update_embodiment_state({"intimate_mode_enabled": True}, actor="aadya", db_path=db)
            self.assertFalse(st2["intimate_mode_enabled"])

            # User can update outfit, environment, mode, and reset to everyday
            st3 = update_embodiment_state(
                {
                    "personality_mode": "WORK_FOCUS",
                    "outfit": "Crisp Studio Coat",
                    "environment": "Deep Focus Study",
                    "intimate_mode_enabled": True,
                },
                actor="user",
                db_path=db,
            )
            self.assertEqual(st3["mood_label"], "FOCUSED")
            self.assertEqual(st3["wardrobe"]["current_outfit"], "Crisp Studio Coat")
            self.assertEqual(st3["environment"]["current_environment"], "Deep Focus Study")
            self.assertTrue(st3["intimate_mode_enabled"])

            st_reset = update_embodiment_state({"reset_to_everyday": True}, actor="user", db_path=db)
            self.assertEqual(st_reset["personality_mode"], "EVERYDAY")
            self.assertFalse(st_reset["intimate_mode_enabled"])
            self.assertEqual(st_reset["wardrobe"]["current_outfit"], "Basalt Tailored Blazer")

    def test_calling_lifecycle_and_quiet_mode_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "call.db"
            # Proactive call blocked by default
            r_blk = handle_call_action("trigger_proactive", "Update", db_path=db)
            self.assertFalse(r_blk["ok"])

            # Enable proactive calls (outside quiet hours, e.g. 14:00)
            update_embodiment_state({"calling_prefs": {"aadya_can_initiate": True, "max_daily_proactive": 2}}, actor="user", db_path=db)

            # Quiet hours (23:00) must block proactive calls
            r_qh = handle_call_action("trigger_proactive", "Late check-in", now_hour=23, db_path=db)
            self.assertFalse(r_qh["ok"])
            self.assertIn("Quiet Hours", r_qh["error"])

            # Daytime (14:00) succeeds
            r_ring = handle_call_action("trigger_proactive", "Project check-in", now_hour=14, db_path=db)
            self.assertTrue(r_ring["ok"])
            self.assertEqual(r_ring["call"]["status"], "RINGING")

            # Rejecting call logs history and enforces cooldown
            r_rej = handle_call_action("reject", "Busy", db_path=db)
            self.assertTrue(r_rej["ok"])
            r_cool = handle_call_action("trigger_proactive", "Retry", now_hour=14, db_path=db)
            self.assertFalse(r_cool["ok"])
            self.assertIn("cooldown", r_cool["error"].lower())

            # Quiet mode overrides proactive calls
            update_embodiment_state({"calling_prefs": {"quiet_mode": True}}, actor="user", db_path=db)
            r_quiet = handle_call_action("trigger_proactive", "Check-in", now_hour=14, db_path=db)
            self.assertFalse(r_quiet["ok"])

            # User-initiated call lifecycle: start -> mute -> unmute -> end -> call history
            r1 = handle_call_action("start", "Talk to AADYA", db_path=db)
            self.assertTrue(r1["ok"])
            self.assertEqual(r1["call"]["status"], "IN_CALL")
            r2 = handle_call_action("mute", db_path=db)
            self.assertEqual(r2["call"]["status"], "MUTED")
            r3 = handle_call_action("unmute", db_path=db)
            self.assertEqual(r3["call"]["status"], "IN_CALL")
            r4 = handle_call_action("end", db_path=db)
            self.assertEqual(r4["call"]["status"], "IDLE")

            hist = list_call_history(db_path=db)
            self.assertEqual(len(hist), 2)
            self.assertEqual(hist[0]["outcome"], "COMPLETED")
            self.assertEqual(hist[1]["outcome"], "REJECTED")
            self.assertEqual(clear_call_history(db_path=db), 2)
            self.assertEqual(len(list_call_history(db_path=db)), 0)

    def test_lavender_embodiment_and_call_endpoints(self):
        tok = issue_device_token("lavender_emb_test", ROLE_LAVENDER_CLIENT, ttl_seconds=60)
        h = {"Authorization": f"Bearer {tok}"}
        with TestClient(app) as client:
            g = client.get("/api/mesh/aadya/embodiment", headers=h)
            self.assertEqual(g.status_code, 200)
            self.assertIn("wardrobe", g.json())

            p = client.post(
                "/api/mesh/aadya/embodiment",
                headers=h,
                json={"outfit": "Warm Slate Lounge", "environment": "Studio Daylight"},
            )
            self.assertEqual(p.status_code, 200)
            self.assertEqual(p.json()["wardrobe"]["current_outfit"], "Warm Slate Lounge")

            c1 = client.post("/api/mesh/aadya/call", headers=h, json={"action": "start", "reason": "Test call"})
            self.assertEqual(c1.status_code, 200)
            self.assertEqual(c1.json()["call"]["status"], "IN_CALL")

            c2 = client.post("/api/mesh/aadya/call", headers=h, json={"action": "end"})
            self.assertEqual(c2.status_code, 200)
            self.assertEqual(c2.json()["call"]["status"], "IDLE")


if __name__ == "__main__":
    unittest.main()
