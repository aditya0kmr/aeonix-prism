import tempfile
import unittest
from pathlib import Path

from starlette.testclient import TestClient

from aeonix.core.auth import ROLE_LAVENDER_CLIENT, issue_device_token
from core.aadya_embodiment import (
    apply_neuro_decay,
    clear_call_history,
    evaluate_due_communications,
    evolve_personality_trait,
    get_personality_state,
    handle_call_action,
    list_call_history,
    list_scheduled_comms,
    load_embodiment_state,
    reset_personality_traits,
    rollback_personality_trait,
    schedule_communication,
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

            gp = client.get("/api/mesh/aadya/personality", headers=h)
            self.assertEqual(gp.status_code, 200)
            self.assertIn("curiosity", gp.json()["traits"])

            pp = client.post(
                "/api/mesh/aadya/personality",
                headers=h,
                json={"trait": "curiosity", "delta": 2.0, "reason": "Asked deep architecture questions"},
            )
            self.assertEqual(pp.status_code, 200)
            self.assertTrue(pp.json()["ok"])

    def test_19_var_neurochemistry_decay_and_personality_evolution(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "p1.db"
            st = load_embodiment_state(db)
            self.assertEqual(len(st["neurochem_100"]), 19)

            # Raise dopamine via call start, then verify decay moves it back toward baseline (58.0)
            r = handle_call_action("start", "Decay test", db_path=db)
            elevated = r["state"]["neurochem_100"]["dopamine_sim"]
            self.assertGreater(elevated, 58.0)
            decayed = apply_neuro_decay(dt_sec=1800.0, db_path=db)["neurochem_100"]["dopamine_sim"]
            self.assertLess(decayed, elevated)
            self.assertGreater(decayed, 58.0)

            # Personality evolution requires reason and clamps delta to +/-5
            bad = evolve_personality_trait("curiosity", 3.0, "", db_path=db)
            self.assertFalse(bad["ok"])

            ev = evolve_personality_trait("curiosity", 25.0, "User praised technical depth", db_path=db)
            self.assertTrue(ev["ok"])
            self.assertEqual(ev["new_val"], min(100.0, ev["old_val"] + 5.0))

            rb = rollback_personality_trait(ev["history_id"], db_path=db)
            self.assertTrue(rb["ok"])
            self.assertEqual(get_personality_state(db_path=db)["traits"]["curiosity"], ev["old_val"])

            rst = reset_personality_traits(db_path=db)
            self.assertTrue(rst["ok"])
            self.assertEqual(rst["traits"]["curiosity"], 78.0)

    def test_phase2_sensitive_modes_sliders_and_session_expiry(self):
        import json, sqlite3, time
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "p2.db"
            # AADYA cannot self-enable ROMANTIC or AFFECTION mode
            s_blk = update_embodiment_state({"personality_mode": "ROMANTIC"}, actor="aadya", db_path=db)
            self.assertEqual(s_blk["personality_mode"], "EVERYDAY")

            # User enables AFFECTION with 15m timer and intensity controls
            s_aff = update_embodiment_state(
                {
                    "personality_mode": "AFFECTION",
                    "mode_controls": {"affection_intensity": 75, "romantic_interest": 40, "session_duration_min": 15},
                },
                actor="user",
                db_path=db,
            )
            self.assertEqual(s_aff["personality_mode"], "AFFECTION")
            self.assertEqual(s_aff["mood_label"], "AFFECTIONATE")
            self.assertEqual(s_aff["mode_controls"]["affection_intensity"], 75)
            self.assertGreater(s_aff["mode_controls"]["session_expires_at"], time.time())

            # Simulate expired session timestamp -> load_embodiment_state auto-resets to EVERYDAY
            conn = sqlite3.connect(str(db))
            row = json.loads(conn.execute("SELECT state_json FROM aadya_embodiment_state WHERE id = 1").fetchone()[0])
            row["mode_controls"]["session_expires_at"] = time.time() - 5.0
            conn.execute("UPDATE aadya_embodiment_state SET state_json = ? WHERE id = 1", (json.dumps(row),))
            conn.commit()
            conn.close()

            s_exp = load_embodiment_state(db)
            self.assertEqual(s_exp["personality_mode"], "EVERYDAY")
            self.assertFalse(s_exp["intimate_mode_enabled"])

    def test_phase4_body_presets_and_phase5_scheduled_comms(self):
        import time
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "p45.db"
            st = update_embodiment_state(
                {"body_preset": "athletic", "hair_style": "Sleek Updo", "face_identity_lock": True},
                actor="user",
                db_path=db,
            )
            self.assertEqual(st["appearance"]["body_preset"], "athletic")
            self.assertEqual(st["appearance"]["hair_style"], "Sleek Updo")
            self.assertTrue(st["appearance"]["face_identity_lock"])

            # Phase 5: schedule proactive message & call, evaluate during daytime
            m1 = schedule_communication("MESSAGE", "Morning project check-in", delay_sec=0, db_path=db)
            c1 = schedule_communication("CALL", "Evening summary call", delay_sec=0, db_path=db)
            self.assertTrue(m1["ok"] and c1["ok"])
            self.assertEqual(len(list_scheduled_comms(db_path=db)), 2)

            # Call blocked because aadya_can_initiate is False; message allowed at 14:00
            ev1 = evaluate_due_communications(now_ts=time.time() + 1, now_hour=14, db_path=db)
            self.assertEqual(ev1["processed"], 2)
            statuses = {d["kind"]: d["status"] for d in ev1["dispatched"]}
            self.assertEqual(statuses["MESSAGE"], "DISPATCHED")
            self.assertEqual(statuses["CALL"], "BLOCKED")

    def test_routines_and_sha256_backup(self):
        import time
        from aeonix.core.aadya_embodiment import (
            create_aadya_backup,
            create_routine,
            delete_routine,
            evaluate_due_routines,
            list_aadya_backups,
            list_routines,
            toggle_routine,
        )

        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "rt.db"
            bdir = Path(tmp) / "backups"
            r = create_routine("Morning sync", kind="BRIEFING", interval_minutes=1, db_path=db)
            self.assertTrue(r["ok"])
            self.assertEqual(len(list_routines(db_path=db)), 1)

            # Evaluate due routine at future timestamp -> enqueues proactive MESSAGE
            ev = evaluate_due_routines(now_ts=time.time() + 120.0, db_path=db)
            self.assertEqual(ev["triggered"], 1)
            self.assertTrue(any("[BRIEFING] Morning sync" in m["message"] for m in list_scheduled_comms(db_path=db)))

            # Toggle & backup
            self.assertTrue(toggle_routine(r["id"], False, db_path=db)["ok"])
            bk = create_aadya_backup(db_path=db, backup_dir=bdir)
            self.assertTrue(bk["ok"])
            self.assertEqual(len(bk["sha256"]), 64)
            listed = list_aadya_backups(backup_dir=bdir)
            self.assertEqual(len(listed), 1)
            self.assertEqual(listed[0]["sha256"], bk["sha256"])

            self.assertTrue(delete_routine(r["id"], db_path=db)["ok"])
            self.assertEqual(len(list_routines(db_path=db)), 0)

    def test_memory_store_recall_and_living_context(self):
        from aeonix.core.aadya_embodiment import (
            enrich_prompt_with_living_context,
            recall_user_memories,
            store_user_memory,
        )

        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "mem.db"
            s1 = store_user_memory("Aditya prefers warm amber lighting at night", db_path=db)
            self.assertTrue(s1["ok"])
            recalled = recall_user_memories("amber lighting", db_path=db)
            self.assertEqual(len(recalled), 1)
            prompt = enrich_prompt_with_living_context("Adjust the lights", db_path=db)
            self.assertIn("[AADYA CONTEXT:", prompt)
            self.assertIn("warm amber lighting", prompt)
            restricted = enrich_prompt_with_living_context("Adjust the lights", privacy_scope="RESTRICTED", db_path=db)
            self.assertNotIn("warm amber lighting", restricted)

    def test_restore_aadya_backup_verifies_sha256_and_safety(self):
        from aeonix.core.aadya_embodiment import create_aadya_backup, restore_aadya_backup

        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "res.db"
            bdir = Path(tmp) / "backups"
            update_embodiment_state({"personality_mode": "ROMANTIC", "outfit": "Minimal Evening Charcoal"}, actor="user", db_path=db)
            bk = create_aadya_backup(db_path=db, backup_dir=bdir)
            self.assertTrue(bk["ok"])

            # Mutate state after backup
            update_embodiment_state({"outfit": "Basalt Tailored Blazer"}, actor="user", db_path=db)

            # Wrong checksum must fail closed
            bad = restore_aadya_backup(bk["filename"], expected_sha256="0" * 64, db_path=db, backup_dir=bdir)
            self.assertFalse(bad["ok"])

            # Valid checksum restores outfit while forcing EVERYDAY non-intimate safety
            good = restore_aadya_backup(bk["filename"], expected_sha256=bk["sha256"], db_path=db, backup_dir=bdir)
            self.assertTrue(good["ok"])
            st = load_embodiment_state(db)
            self.assertEqual(st["wardrobe"]["current_outfit"], "Minimal Evening Charcoal")
            self.assertEqual(st["personality_mode"], "EVERYDAY")
            self.assertFalse(st["intimate_mode_enabled"])

    def test_fts5_stemmed_recall_and_post_call_summary(self):
        from aeonix.core.aadya_embodiment import recall_user_memories, store_user_memory

        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "fts.db"
            store_user_memory("Building Filament shaders for Lavender", db_path=db)
            # Stemmed/prefix FTS5 query ("shader") should match "shaders"
            hits = recall_user_memories("shader", db_path=db)
            self.assertTrue(any("Filament shaders" in h["content"] for h in hits))

            # Ending a call logs a call_summary memory
            handle_call_action("start", "Architecture review", db_path=db)
            handle_call_action("end", db_path=db)
            call_hits = recall_user_memories("Architecture review", db_path=db)
            self.assertTrue(any(h["category"] == "call_summary" for h in call_hits))


if __name__ == "__main__":
    unittest.main()
