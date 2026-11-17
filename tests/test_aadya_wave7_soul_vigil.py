"""
AADYA PRIME Wave 7 Comprehensive Test Suite
Validates Living Soul File & Deep Subtext Cognition (REQ-AADYA-8.4-01)
and Continuous Ambient Vigil & Fire TV Pre-Staging (REQ-AADYA-8.4-02).
"""

import json
import os
import shutil
import tempfile
import time
import unittest

from core.aadya import AadyaCrownZero, FinancialQuarantineViolationError
from core.aadya_soul_file import AadyaSoulFileEngine, SoulCategory
from core.aadya_ambient_vigil import AadyaAmbientVigilEngine, PowerState, VigilMode
from core.db import init_database, query_db


class TestAadyaWave7SoulVigil(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.test_dir, "aadya_w7_test.db")
        init_database(self.db_path)
        self.soul_path = os.path.join(self.test_dir, "aadya_soul.md")
        self.aadya = AadyaCrownZero(db_path=self.db_path)
        # Point soul file path to test dir
        self.aadya.soul_file.soul_file_path = self.soul_path

    def tearDown(self):
        try:
            shutil.rmtree(self.test_dir)
        except Exception:
            pass

    # 1. Soul-file creation
    def test_01_soul_file_creation(self):
        profile = self.aadya.get_soul_profile()
        self.assertIn("version", profile)
        self.assertIn("categories", profile)
        cats = profile["categories"]
        self.assertIn("COMMUNICATION_STYLE", cats)
        self.assertIn("UNSPOKEN_PREFERENCES", cats)
        self.assertIn("ACADEMIC_MILESTONES", cats)
        self.assertIn("PROJECT_GOALS", cats)
        self.assertIn("HARDWARE_HABITS", cats)

    # 2. Soul-file encryption contract
    def test_02_soul_file_encryption_contract(self):
        res = self.aadya.write_encrypted_soul_file()
        self.assertEqual(res["status"], "WRITTEN")
        self.assertTrue(os.path.exists(self.soul_path))

        with open(self.soul_path, "r", encoding="utf-8") as f:
            encrypted_data = f.read()

        # Must have authenticated envelope prefix
        self.assertTrue(encrypted_data.startswith("ENC:v1:"))
        # Decrypt round-trip
        decrypted_markdown = self.aadya.read_encrypted_soul_file()
        self.assertIn("# AADYA PRIME Living Soul File", decrypted_markdown)
        self.assertIn("Communication Style", decrypted_markdown)

    # 3. Communication-style capture
    def test_03_communication_style_capture(self):
        custom_style = {
            "tone": "hyper_rigorous",
            "verbosity": "minimalist_bullets",
            "format_preference": "code_first",
            "code_presentation": "runnable_exact_minimal_diff",
            "praise_preference": "zero_fluff",
            "language": "en-US",
        }
        res = self.aadya.update_soul_category(
            category=SoulCategory.COMMUNICATION_STYLE,
            data=custom_style,
            reason="User prefers hyper-rigorous style",
        )
        self.assertEqual(res["status"], "UPDATED")
        profile = self.aadya.get_soul_profile()
        updated = profile["categories"]["COMMUNICATION_STYLE"]["data"]
        self.assertEqual(updated["tone"], "hyper_rigorous")
        self.assertEqual(updated["verbosity"], "minimalist_bullets")

    # 4. Unspoken-preference capture
    def test_04_unspoken_preference_capture(self):
        pref = {
            "quiet_hours_start": "00:00",
            "quiet_hours_end": "08:00",
            "ui_theme": "dark_high_contrast",
            "default_git_branch": "feature/p1-2-piper-voice-loop",
            "auto_format": True,
            "notification_policy": "strict_suppress_during_deep_study",
        }
        res = self.aadya.update_soul_category(SoulCategory.UNSPOKEN_PREFERENCES, pref)
        self.assertEqual(res["status"], "UPDATED")
        profile = self.aadya.get_soul_profile()
        self.assertEqual(profile["categories"]["UNSPOKEN_PREFERENCES"]["data"]["ui_theme"], "dark_high_contrast")

    # 5. Academic-milestone capture
    def test_05_academic_milestone_capture(self):
        acad = {
            "degree": "Ph.D. AI Systems",
            "dissertation_topic": "Edge Multi-Agent Sovereign Observatories",
            "current_target_epoch": 1790000000.0,
            "chapters_completed": ["Chapter 1", "Chapter 2"],
            "active_chapter": "Chapter 3: Edge Multi-Agent DAG Orchestration",
            "upcoming_deadlines": [
                {"title": "Chapter 3 Complete Draft", "target_epoch": 1775000000.0, "status": "IN_PROGRESS"}
            ],
        }
        res = self.aadya.update_soul_category(SoulCategory.ACADEMIC_MILESTONES, acad)
        self.assertEqual(res["status"], "UPDATED")
        profile = self.aadya.get_soul_profile()
        self.assertEqual(profile["categories"]["ACADEMIC_MILESTONES"]["data"]["active_chapter"], "Chapter 3: Edge Multi-Agent DAG Orchestration")

    # 6. Project-goal capture
    def test_06_project_goal_capture(self):
        proj = {
            "primary_project": "PRISM AURORA",
            "active_workstream": "Wave 7 Implementation",
            "key_invariants": ["Airgap", "Zero Finance"],
            "active_repository": "https://github.com/aditya0kmr/aeonix-prism",
        }
        res = self.aadya.update_soul_category(SoulCategory.PROJECT_GOALS, proj)
        self.assertEqual(res["status"], "UPDATED")
        profile = self.aadya.get_soul_profile()
        self.assertEqual(profile["categories"]["PROJECT_GOALS"]["data"]["active_workstream"], "Wave 7 Implementation")

    # 7. Hardware-habit capture
    def test_07_hardware_habit_capture(self):
        hard = {
            "primary_node": "POCO F5",
            "terminal_environment": "Termux 0.118.1",
            "living_room_node": "Fire TV 4K Max 2nd Gen",
            "thermal_limit_celsius": 42.0,
            "charging_habits": "80% battery cap",
        }
        res = self.aadya.update_soul_category(SoulCategory.HARDWARE_HABITS, hard)
        self.assertEqual(res["status"], "UPDATED")
        profile = self.aadya.get_soul_profile()
        self.assertEqual(profile["categories"]["HARDWARE_HABITS"]["data"]["thermal_limit_celsius"], 42.0)

    # 8. Shorthand resolution
    def test_08_shorthand_resolution(self):
        res = self.aadya.resolve_subtext("Check w6 status on pr and sync with tv")
        resolved = res["resolved_prompt"]
        self.assertIn("Wave 6 Sovereign Staging Protocol", resolved)
        self.assertIn("pull request branch feature/p1-2-piper-voice-loop", resolved)
        self.assertIn("Fire TV Living Observatory Command Deck", resolved)

    # 9. Pronoun resolution
    def test_09_pronoun_resolution(self):
        # Ingest a recent failed command
        self.aadya.ingest_termux_log("python3 -m unittest tests/test_aadya_wave6_sovereign.py", exit_code=1)
        res = self.aadya.resolve_subtext("Fix it and rerun it")
        resolved = res["resolved_prompt"]
        self.assertIn("recent command `python3 -m unittest tests/test_aadya_wave6_sovereign.py`", resolved)
        self.assertIn("pronoun_target", res["resolved_entities"])

    # 10. Subtext resolution (urgency and fatigue detection)
    def test_10_subtext_resolution(self):
        res = self.aadya.resolve_subtext("I am feeling exhausted, is this blocking asap?")
        ctx = res["subtext_context"]
        self.assertTrue(ctx["fatigue_indicated"])
        self.assertEqual(ctx["urgency_level"], "HIGH")

    # 11. Termux-log integration
    def test_11_termux_log_integration(self):
        res = self.aadya.ingest_termux_log("git status", output_snippet="On branch feature", exit_code=0, tags=["git", "repo"])
        self.assertEqual(res["status"], "LOGGED")
        logs = self.aadya.get_recent_termux_logs(limit=5)
        self.assertTrue(len(logs) >= 1)
        self.assertEqual(logs[0]["command"], "git status")
        self.assertIn("git", logs[0]["tags"])

    # 12. Active-project integration
    def test_12_active_project_integration(self):
        # Resolving "deploy it" should reference active workstream
        res = self.aadya.resolve_subtext("Please deploy it")
        self.assertIn("AADYA PRIME AZ-001 Crown-0 Autonomous Implementation", res["resolved_prompt"])

    # 13. Episodic-memory integration
    def test_13_episodic_memory_integration(self):
        # Multiple resolutions should be stored in NOEMA subtext tables
        self.aadya.resolve_subtext("Test prompt one")
        self.aadya.resolve_subtext("Test prompt two")
        rows = query_db("SELECT COUNT(*) as cnt FROM aadya_subtext_resolutions", db_path=self.db_path)
        self.assertTrue(rows[0]["cnt"] >= 2)

    # 14. Vigil scheduling
    def test_14_vigil_scheduling(self):
        sched = self.aadya.get_vigil_schedule()
        self.assertEqual(sched["status"], "CONNECTED")
        self.assertIn(sched["mode"], [VigilMode.DAYTIME_ACTIVE.value, VigilMode.NIGHT_SLEEP.value, VigilMode.BATTERY_THROTTLED.value])
        self.assertGreater(sched["interval_seconds"], 0)
        self.assertGreater(sched["next_scheduled_cycle_epoch"], sched["last_cycle_epoch"])

    # 15. Battery-safe behavior
    def test_15_battery_safe_behavior(self):
        # Simulate critical battery (< 20%) not charging
        self.aadya.set_simulated_power_state(battery_level=12.0, is_charging=False)
        power = self.aadya.get_power_awareness_status()
        self.assertTrue(power["is_throttled"])
        self.assertEqual(power["power_state"], PowerState.BATTERY_CRITICAL.value)

        # Ambient vigil cycle should throttle and skip heavy operations
        res = self.aadya.run_vigil_cycle(force=False)
        self.assertEqual(res["status"], "THROTTLED")

        # Restoring power removes throttling
        self.aadya.set_simulated_power_state(battery_level=85.0, is_charging=True)
        power2 = self.aadya.get_power_awareness_status()
        self.assertFalse(power2["is_throttled"])

    # 16. Research-topic monitoring
    def test_16_research_topic_monitoring(self):
        res = self.aadya.monitor_research_topics()
        self.assertEqual(res["status"], "MONITORED")
        self.assertGreaterEqual(res["topics_count"], 3)
        self.assertTrue(any("Edge AI" in f["topic_name"] for f in res["findings"]))

    # 17. Deadline monitoring
    def test_17_deadline_monitoring(self):
        # Ingest a deadline in future radar
        self.aadya.ingest_deadline(
            category="PROJECT_DEADLINE",
            title="Wave 7 Vigil Verification",
            target_epoch=time.time() + 3600 * 24,
        )
        dls = self.aadya.monitor_active_deadlines()
        self.assertEqual(dls["status"], "MONITORED")
        self.assertGreaterEqual(dls["deadlines_count"], 1)

    # 18. Security-posture monitoring
    def test_18_security_posture_monitoring(self):
        sec = self.aadya.monitor_security_posture()
        self.assertEqual(sec["status"], "AUDITED")
        self.assertIn(sec["posture"], ["SECURE", "WARNING"])
        self.assertEqual(sec["quarantine_status"], "ABSOLUTE_FINANCIAL_QUARANTINE_ENFORCED")

    # 19. Pre-staged briefing generation
    def test_19_prestaged_briefing_generation(self):
        briefing = self.aadya.pre_stage_briefing()
        self.assertTrue(briefing["briefing_id"].startswith("brf_"))
        self.assertTrue(briefing["tv_safe"])
        self.assertIsNotNone(briefing["sha256_digest"])

    # 20. Fire TV Command Deck payload preparation
    def test_20_firetv_command_deck_payload_preparation(self):
        deck = self.aadya.prepare_firetv_deck_payload()
        self.assertEqual(deck["surface"], "PRISM_AURORA_FIRETV_COMMAND_DECK")
        self.assertTrue(deck["ambient_safe"])
        self.assertFalse(deck["has_financial_data"])
        card_types = [c["card_type"] for c in deck["cards"]]
        self.assertIn("RESEARCH_DISCOVERIES", card_types)
        self.assertIn("DEADLINE_RADAR", card_types)
        self.assertIn("SECURITY_SHIELD", card_types)
        self.assertIn("WORKFLOW_NEXT_STEP", card_types)

    # 21. Digest-bound audit event
    def test_21_digest_bound_audit_event(self):
        cycle = self.aadya.run_vigil_cycle(force=True)
        self.assertEqual(cycle["status"], "COMPLETED")
        self.assertIn("provenance_digest", cycle)
        # Verify in audit log
        audits = query_db(
            "SELECT action, details_json FROM audit_log WHERE action = 'AMBIENT_VIGIL_CYCLE_COMPLETED'",
            db_path=self.db_path,
        )
        self.assertTrue(len(audits) >= 1)
        details = json.loads(audits[0]["details_json"])
        self.assertEqual(details["provenance_digest"], cycle["provenance_digest"])

    # 22. TV-safe payload validation (operator directed to POCO F5)
    def test_22_tv_safe_payload_validation(self):
        deck = self.aadya.prepare_firetv_deck_payload()
        workflow_card = next(c for c in deck["cards"] if c["card_type"] == "WORKFLOW_NEXT_STEP")
        self.assertTrue(workflow_card["direct_operator_to_poco"])
        self.assertFalse(workflow_card["operator_action_required_on_tv"])
        self.assertFalse(workflow_card["approval_required"])

    # 23. Financial quarantine
    def test_23_financial_quarantine(self):
        with self.assertRaises(FinancialQuarantineViolationError):
            self.aadya.update_soul_category(
                SoulCategory.PROJECT_GOALS,
                {"project": "Crypto arbitrage bot with automated stripe withdrawal"},
            )
        with self.assertRaises(FinancialQuarantineViolationError):
            self.aadya.resolve_subtext("Transfer funds to checkout stripe payment")

        with self.assertRaises(FinancialQuarantineViolationError):
            self.aadya.add_research_topic("Automated crypto trading bot buy signals")

    # 24. Atomic transaction rollback
    def test_24_atomic_transaction_rollback(self):
        initial_profile = self.aadya.get_soul_profile()
        initial_style = initial_profile["categories"]["COMMUNICATION_STYLE"]["data"]["tone"]

        # Attempt an invalid update (e.g. non-dictionary)
        with self.assertRaises(ValueError):
            self.aadya.update_soul_category(SoulCategory.COMMUNICATION_STYLE, "not_a_dict")

        # Tone must remain unchanged
        post_profile = self.aadya.get_soul_profile()
        self.assertEqual(post_profile["categories"]["COMMUNICATION_STYLE"]["data"]["tone"], initial_style)

    # 25. Initialization failure
    def test_25_initialization_failure(self):
        engine = AadyaSoulFileEngine(db_path="/proc/illegal_path")
        self.assertFalse(engine.is_initialized)
        self.assertEqual(engine.initialization_status, "INITIALIZATION_FAILED")
        self.assertIsNotNone(engine.initialization_error)

    # 26. Degraded-state handling
    def test_26_degraded_state_handling(self):
        # Disconnect VOLT and check degraded state
        self.aadya.ambient_vigil._volt_connected = False
        p_status = self.aadya.get_power_awareness_status()
        self.assertEqual(p_status["status"], "DEGRADED")
        self.assertFalse(p_status["connected"])

        # Disconnect ORACLE and check degraded state
        self.aadya.ambient_vigil._oracle_connected = False
        r_status = self.aadya.monitor_research_topics()
        self.assertEqual(r_status["status"], "DEGRADED")

        # Disconnect CASSANDRA and check degraded state
        self.aadya.ambient_vigil._cassandra_connected = False
        c_status = self.aadya.monitor_active_deadlines()
        self.assertEqual(c_status["status"], "DEGRADED")

        # Disconnect GUARDIAN and check degraded state
        self.aadya.ambient_vigil._guardian_connected = False
        g_status = self.aadya.monitor_security_posture()
        self.assertEqual(g_status["status"], "DEGRADED")

    # 27. Backward compatibility with Waves 1–6
    def test_27_backward_compatibility_with_waves_1_6(self):
        # Wave 1 memory
        mem = self.aadya.write_ephemeral("w7_check", {"tier": "ephemeral"}, ttl_seconds=60)
        self.assertEqual(mem["tier"], "EPHEMERAL")
        # Wave 2 radar
        dl = self.aadya.ingest_deadline(category="PROJECT_DEADLINE", title="W7 Radar", target_epoch=time.time() + 86400)
        self.assertIsNotNone(dl["id"])
        # Wave 3 focus shield
        sess = self.aadya.start_focus_session("EXPLICIT_FOCUS")
        self.assertTrue(sess["is_active"])
        # Wave 4 decision shadowing
        dec = self.aadya.shadow_decision("SOFTWARE", "W7 Shadow", "Testing compatibility")
        self.assertEqual(dec["status"], "SHADOWED")
        # Wave 5 voice registers
        sel = self.aadya.select_voice_register({"task_type": "coding"})
        self.assertEqual(sel["selected_register"], "CODING_TROUBLESHOOTING")
        # Wave 6 sovereign staging
        tx = self.aadya.stage_sovereign_transaction("sys", "REGISTRY_CHANGE", proposed_content="a=1")
        self.assertEqual(tx["status"], "PENDING")

    # 28. Backward compatibility with Stage 1–15
    def test_28_backward_compatibility_with_stage_1_15(self):
        self.assertEqual(self.aadya.IDENTITY_ID, "AZ-001")
        self.assertEqual(self.aadya.RANK, "CROWN-0")
        self.assertEqual(self.aadya.initialization_status, "INITIALIZED")
        self.assertEqual(self.aadya.soul_file_initialization_status, "INITIALIZED")
        self.assertEqual(self.aadya.ambient_vigil_initialization_status, "INITIALIZED")


if __name__ == "__main__":
    unittest.main()
