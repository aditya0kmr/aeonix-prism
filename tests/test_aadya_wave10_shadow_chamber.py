"""
AADYA PRIME Wave 10 Comprehensive Test Suite
Validates SHADOW-CHAMBER NOEMA-VOLATILE v2.0 Ephemeral Candor Password-Gated Sandbox
(REQ-AADYA-8.7-01, REQ-AADYA-8.7-02, REQ-AADYA-8.7-03, REQ-AADYA-8.7-04).
"""

import collections
import hashlib
import json
import os
import sqlite3
import tempfile
import time
import unittest

from core.aadya import AadyaCrownZero, FinancialActionType, FinancialQuarantineViolationError
from core.aadya_shadow_chamber import (
    AadyaShadowChamberEngine,
    CandorAnalysisType,
    ShadowSessionStatus,
)
from core.db import init_database, query_db


class TestAadyaWave10ShadowChamber(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "aadya_w10_test.db")
        init_database(self.db_path)
        self.aadya = AadyaCrownZero(db_path=self.db_path)
        self.chamber = self.aadya.shadow_chamber
        self.valid_passphrase = "MasterSessionPassphrase2026!"
        self.valid_root_password = "OperatorMasterRootPassword2026!"

    def tearDown(self):
        # Ensure memory wiped on exit
        if self.chamber:
            self.chamber.purge_chamber(reason="TEARDOWN_PURGE")
        self.temp_dir.cleanup()

    # -------------------------------------------------------------------------
    # 1. RAM-only database creation (:memory:)
    # -------------------------------------------------------------------------
    def test_01_ram_only_database_creation(self):
        res = self.aadya.create_shadow_session(self.valid_passphrase)
        self.assertEqual(res["status"], ShadowSessionStatus.ACTIVE.value)
        self.assertTrue(res["ram_only"])
        self.assertIsNotNone(self.chamber._mem_conn)
        self.assertIsInstance(self.chamber._mem_conn, sqlite3.Connection)

    # -------------------------------------------------------------------------
    # 2. RAM ring-buffer creation
    # -------------------------------------------------------------------------
    def test_02_ram_ring_buffer_creation(self):
        self.assertIsInstance(self.chamber._ram_ring_buffer, collections.deque)
        self.assertEqual(self.chamber._ram_ring_buffer.maxlen, 1000)
        self.aadya.create_shadow_session(self.valid_passphrase)
        self.assertGreater(len(self.chamber._ram_ring_buffer), 0)
        self.assertEqual(self.chamber._ram_ring_buffer[0]["event"], "SESSION_OPENED")

    # -------------------------------------------------------------------------
    # 3. No flash persistence
    # -------------------------------------------------------------------------
    def test_03_no_flash_persistence(self):
        self.aadya.create_shadow_session(self.valid_passphrase)
        self.aadya.write_volatile_record("ANALYSIS", {"confidential_finding": "Zero-day risk"})
        self.aadya.generate_candor_critique("Autonomous Fleet Router")

        # Query disk database: must have 0 shadow tables or records
        rows = query_db(
            "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'volatile_%'",
            db_path=self.db_path,
        )
        self.assertEqual(len(rows), 0, "No volatile tables must exist on disk database")

    # -------------------------------------------------------------------------
    # 4. No FTS5 persistence
    # -------------------------------------------------------------------------
    def test_04_no_fts5_persistence(self):
        self.aadya.create_shadow_session(self.valid_passphrase)
        self.aadya.write_volatile_record("SENSITIVE_TOPIC", {"body": "Secret payload in memory"})

        # Check that no FTS5 tables contain volatile data and no volatile tables exist on disk
        fts_rows = query_db(
            "SELECT name FROM sqlite_master WHERE type='table' AND (sql LIKE '%fts5%' OR sql LIKE '%fts4%')",
            db_path=self.db_path,
        )
        self.assertEqual(len(fts_rows), 0)

        v_rows = query_db("SELECT name FROM sqlite_master WHERE name LIKE 'volatile_%'", db_path=self.db_path)
        self.assertEqual(len(v_rows), 0)

    # -------------------------------------------------------------------------
    # 5. No BLACK BOX persistence
    # -------------------------------------------------------------------------
    def test_05_no_black_box_persistence(self):
        self.aadya.create_shadow_session(self.valid_passphrase)
        self.aadya.write_volatile_record("INTERNAL_STEP", {"step": 1, "thought": "Pure volatile thought"})

        # Query black box receipts on disk
        rows = query_db("SELECT * FROM aadya_black_box_receipts", db_path=self.db_path)
        for r in rows:
            self.assertNotIn("Pure volatile thought", json.dumps(dict(r)))

    # -------------------------------------------------------------------------
    # 6. No RECOVERY VAULT persistence
    # -------------------------------------------------------------------------
    def test_06_no_recovery_vault_persistence(self):
        self.aadya.create_shadow_session(self.valid_passphrase)
        self.aadya.generate_candor_critique("Recovery Vault Protocol")

        # Verify that no recovery vault snapshots or volatile shadow data are created on disk
        rows = query_db(
            "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%recovery_vault%'",
            db_path=self.db_path,
        )
        self.assertEqual(len(rows), 0)

    # -------------------------------------------------------------------------
    # 7. Explicit passphrase trigger
    # -------------------------------------------------------------------------
    def test_07_explicit_passphrase_trigger(self):
        # Valid passphrase opens session
        res = self.aadya.create_shadow_session(self.valid_passphrase)
        self.assertEqual(res["status"], "ACTIVE")

        # Weak or empty passphrase rejected
        with self.assertRaises(ValueError):
            self.aadya.create_shadow_session("short")

        with self.assertRaises(ValueError):
            self.aadya.create_shadow_session("")

    # -------------------------------------------------------------------------
    # 8. Scheduled window trigger
    # -------------------------------------------------------------------------
    def test_08_scheduled_window_trigger(self):
        now = time.time()
        # Active window [now - 60, now + 3600]
        res = self.aadya.start_scheduled_shadow_window(
            window_id="sched_win_01",
            start_time=now - 60,
            end_time=now + 3600,
            passphrase=self.valid_passphrase,
        )
        self.assertEqual(res["status"], "ACTIVE")

        # Outside window rejected
        with self.assertRaises(ValueError):
            self.aadya.start_scheduled_shadow_window(
                window_id="sched_win_future",
                start_time=now + 1000,
                end_time=now + 2000,
                passphrase=self.valid_passphrase,
            )

    # -------------------------------------------------------------------------
    # 9. Session creation
    # -------------------------------------------------------------------------
    def test_09_session_creation(self):
        res = self.aadya.create_shadow_session(self.valid_passphrase, ttl_seconds=900.0)
        self.assertIn("session_id", res)
        self.assertEqual(res["status"], "ACTIVE")
        self.assertEqual(res["ttl_seconds"], 900.0)
        self.assertTrue(res["flash_writes_prohibited"])

        status = self.aadya.get_shadow_session_status()
        self.assertTrue(status["active"])
        self.assertEqual(status["session_id"], res["session_id"])

    # -------------------------------------------------------------------------
    # 10. Session TTL expiry
    # -------------------------------------------------------------------------
    def test_10_session_ttl_expiry(self):
        # Create session with tiny TTL (0.1s)
        self.aadya.create_shadow_session(self.valid_passphrase, ttl_seconds=0.1)
        time.sleep(0.15)

        # Checking status or TTL should detect expiration and purge
        is_expired = self.chamber.check_ttl_expiration()
        self.assertTrue(is_expired)

        status = self.aadya.get_shadow_session_status()
        self.assertEqual(status["status"], ShadowSessionStatus.EXPIRED.value)
        self.assertFalse(status["active"])

    # -------------------------------------------------------------------------
    # 11. Instant purge command
    # -------------------------------------------------------------------------
    def test_11_instant_purge_command(self):
        self.aadya.create_shadow_session(self.valid_passphrase)
        self.aadya.write_volatile_record("DATA", {"item": "confidential"})

        purge_res = self.aadya.purge_shadow_chamber(reason="MANUAL_PURGE_TEST")
        self.assertEqual(purge_res["status"], ShadowSessionStatus.PURGED.value)
        self.assertTrue(purge_res["memory_destruction_confirmed"])

        # Verification check
        verif = self.aadya.verify_memory_destruction()
        self.assertTrue(verif["memory_destroyed"])

    # -------------------------------------------------------------------------
    # 12. Screen-lock purge
    # -------------------------------------------------------------------------
    def test_12_screen_lock_purge(self):
        self.aadya.create_shadow_session(self.valid_passphrase)
        purge_res = self.aadya.trigger_shadow_screen_lock_purge()
        self.assertEqual(purge_res["status"], "PURGED")
        self.assertEqual(purge_res["reason"], "SCREEN_LOCK_SECURITY_TRIGGER")
        self.assertTrue(self.chamber.verify_memory_destruction()["memory_destroyed"])

    # -------------------------------------------------------------------------
    # 13. Exit purge
    # -------------------------------------------------------------------------
    def test_13_exit_purge(self):
        self.aadya.create_shadow_session(self.valid_passphrase)
        purge_res = self.aadya.exit_shadow_chamber()
        self.assertEqual(purge_res["status"], "PURGED")
        self.assertEqual(purge_res["reason"], "OPERATOR_EXIT_COMMAND")
        self.assertIsNone(self.chamber._active_session)

    # -------------------------------------------------------------------------
    # 14. Candor analysis generation
    # -------------------------------------------------------------------------
    def test_14_candor_analysis_generation(self):
        self.aadya.create_shadow_session(self.valid_passphrase)
        critique = self.aadya.generate_candor_critique("Distributed Task Scheduler")
        self.assertEqual(critique["mode"], "CANDOR_ZERO")
        self.assertTrue(critique["conversational_padding_stripped"])
        self.assertIn("VULNERABILITY", critique["critique"])
        self.assertIn("FAILURE MODE", critique["critique"])

    # -------------------------------------------------------------------------
    # 15. Plan stress-testing
    # -------------------------------------------------------------------------
    def test_15_plan_stress_testing(self):
        plan_spec = {
            "name": "Single Point Database Migration",
            "steps": [
                {"title": "Unify SQLite schemas", "critical": True},
                {"title": "Fetch remote models", "external_dependency": True},
            ],
        }
        res = self.aadya.stress_test_plan(plan_spec)
        self.assertEqual(res["plan_name"], "Single Point Database Migration")
        self.assertIn("single_points_of_failure", res)
        self.assertIn("dependency_bottlenecks", res)
        self.assertTrue(res["padding_free"])

    # -------------------------------------------------------------------------
    # 16. Red-team vulnerability critique
    # -------------------------------------------------------------------------
    def test_16_red_team_vulnerability_critique(self):
        res = self.aadya.critique_vulnerabilities("FastAPI Gateway Layer")
        self.assertEqual(res["target_system"], "FastAPI Gateway Layer")
        self.assertGreater(len(res["vulnerabilities"]), 0)
        self.assertGreaterEqual(res["risk_score"], 8.0)

    # -------------------------------------------------------------------------
    # 17. No conversational padding
    # -------------------------------------------------------------------------
    def test_17_no_conversational_padding(self):
        fluffy_text = "I think, perhaps, please note: your database has no indexes. Hope this helps!"
        clean_text = self.chamber.strip_conversational_padding(fluffy_text)
        self.assertNotIn("I think", clean_text)
        self.assertNotIn("perhaps", clean_text)
        self.assertNotIn("Hope this helps", clean_text)
        self.assertIn("your database has no indexes", clean_text)

    # -------------------------------------------------------------------------
    # 18. OVERLORD integration contract
    # -------------------------------------------------------------------------
    def test_18_overlord_integration_contract(self):
        res = self.aadya.dispatch_overlord_directive(
            directive="SYNCHRONIZE_SPECIALIST_FLEET",
            payload={"fleet_target": "AZ_002_TO_AZ_109"},
        )
        self.assertEqual(res["toolchain"], "OVERLORD_AZ_109")
        self.assertEqual(res["status"], "DISPATCHED")

    # -------------------------------------------------------------------------
    # 19. CODEACT-X integration contract
    # -------------------------------------------------------------------------
    def test_19_codeact_integration_contract(self):
        res = self.aadya.dispatch_codeact_execution("x = 42 * 2; print(x)")
        self.assertEqual(res["toolchain"], "CODEACT_X_AZ_103")
        self.assertEqual(res["status"], "EVALUATED_IN_MEMORY")
        self.assertTrue(res["ram_only"])

    # -------------------------------------------------------------------------
    # 20. GENESIS-FORGE integration contract
    # -------------------------------------------------------------------------
    def test_20_genesis_forge_integration_contract(self):
        res = self.aadya.dispatch_genesis_forge_synthesis({"module": "ephemeral_optimizer"})
        self.assertEqual(res["toolchain"], "GENESIS_FORGE_AZ_090")
        self.assertFalse(res["flash_persisted"])

    # -------------------------------------------------------------------------
    # 21. OSINT-ARMORY integration contract
    # -------------------------------------------------------------------------
    def test_21_osint_armory_integration_contract(self):
        res = self.aadya.dispatch_osint_armory_query("github.com/aditya0kmr")
        self.assertEqual(res["toolchain"], "OSINT_ARMORY_AZ_105")
        self.assertEqual(res["status"], "PASSIVE_QUERY_EXECUTED")

    # -------------------------------------------------------------------------
    # 22. Financial quarantine
    # -------------------------------------------------------------------------
    def test_22_financial_quarantine(self):
        self.aadya.create_shadow_session(self.valid_passphrase)

        # Financial actions in write_volatile_record must raise
        with self.assertRaises(FinancialQuarantineViolationError):
            self.aadya.write_volatile_record("BUY_CREDITS", {"action": "purchase subscription"})

        # Financial critique target must raise
        with self.assertRaises(FinancialQuarantineViolationError):
            self.aadya.generate_candor_critique("execute bank transfer via UPI")

        # Financial toolchain directive must raise
        with self.assertRaises(FinancialQuarantineViolationError):
            self.aadya.dispatch_overlord_directive("TRANSFER_FUNDS", {"amount": 100})

    # -------------------------------------------------------------------------
    # 23. Password gate enforcement
    # -------------------------------------------------------------------------
    def test_23_password_gate_enforcement(self):
        staged = self.aadya.stage_chamber_action(
            action_type="REWIRE_AGENT_TOPOLOGY",
            details={"source": "AZ-002", "target": "AZ-056"},
        )
        self.assertEqual(staged["status"], "PENDING_PASSWORD_VERIFICATION")
        self.assertTrue(staged["requires_poco_password"])
        nonce = staged["nonce"]

        # Invalid password must raise PermissionError
        with self.assertRaises(PermissionError):
            self.aadya.execute_staged_chamber_action(
                staged_id=staged["staged_id"],
                operator_password="wrong_short_pw",
                nonce=nonce,
            )

        # Nonce mismatch must raise ValueError
        with self.assertRaises(ValueError):
            self.aadya.execute_staged_chamber_action(
                staged_id=staged["staged_id"],
                operator_password=self.valid_root_password,
                nonce="invalid_nonce_hex",
            )

        # Valid password and nonce executes
        exec_res = self.aadya.execute_staged_chamber_action(
            staged_id=staged["staged_id"],
            operator_password=self.valid_root_password,
            nonce=nonce,
        )
        self.assertEqual(exec_res["status"], "EXECUTED")
        self.assertTrue(exec_res["password_verified"])

    # -------------------------------------------------------------------------
    # 24. Memory destruction verification
    # -------------------------------------------------------------------------
    def test_24_memory_destruction_verification(self):
        self.aadya.create_shadow_session(self.valid_passphrase)
        self.aadya.write_volatile_record("TEMP", {"a": 1})
        self.aadya.purge_shadow_chamber()

        verif = self.aadya.verify_memory_destruction()
        self.assertTrue(verif["memory_destroyed"])
        self.assertTrue(verif["mem_conn_null"])
        self.assertTrue(verif["ring_buffer_empty"])
        self.assertTrue(verif["staged_actions_empty"])
        self.assertTrue(verif["active_session_null"])
        self.assertEqual(verif["flash_writes_count"], 0)

    # -------------------------------------------------------------------------
    # 25. Digest-bound audit event
    # -------------------------------------------------------------------------
    def test_25_digest_bound_audit_event(self):
        res = self.aadya.create_shadow_session(self.valid_passphrase)
        session_id = res["session_id"]
        self.aadya.purge_shadow_chamber()

        rows = query_db(
            "SELECT * FROM audit_log WHERE target = ? ORDER BY timestamp DESC LIMIT 1",
            (session_id,),
            db_path=self.db_path,
        )
        self.assertEqual(len(rows), 1)
        details = json.loads(rows[0]["details_json"])
        self.assertIn("provenance_digest", details)
        self.assertTrue(details["ram_wiped"])

    # -------------------------------------------------------------------------
    # 26. TV-safe payload validation
    # -------------------------------------------------------------------------
    def test_26_tv_safe_payload_validation(self):
        tv_payload = self.aadya.export_shadow_tv_safe_summary()
        self.assertEqual(tv_payload["surface"], "PRISM_AURORA_FIRETV_COMMAND_DECK")
        self.assertTrue(tv_payload["ambient_safe"])
        self.assertFalse(tv_payload["has_financial_data"])
        self.assertFalse(tv_payload["has_confidential_reasoning"])

    # -------------------------------------------------------------------------
    # 27. Initialization failure
    # -------------------------------------------------------------------------
    def test_27_initialization_failure(self):
        bad_core = AadyaCrownZero(db_path="/proc/non_existent_unwriteable_dir/aadya.db")
        self.assertEqual(bad_core.shadow_chamber_initialization_status, "INITIALIZATION_FAILED")

    # -------------------------------------------------------------------------
    # 28. Degraded-state handling
    # -------------------------------------------------------------------------
    def test_28_degraded_state_handling(self):
        bad_core = AadyaCrownZero(db_path="/proc/non_existent_unwriteable_dir/aadya.db")
        with self.assertRaises(RuntimeError):
            bad_core.create_shadow_session(self.valid_passphrase)

        with self.assertRaises(RuntimeError):
            bad_core.generate_candor_critique("target")

    # -------------------------------------------------------------------------
    # 29. Backward compatibility with Waves 1–9
    # -------------------------------------------------------------------------
    def test_29_backward_compatibility_with_waves_1_9(self):
        # Wave 1-9 sub-engines initialized
        self.assertEqual(self.aadya.memory_tiers_initialization_status, "INITIALIZED")
        self.assertEqual(self.aadya.future_radar_v2_initialization_status, "INITIALIZED")
        self.assertEqual(self.aadya.focus_shield_initialization_status, "INITIALIZED")
        self.assertEqual(self.aadya.decision_shadowing_initialization_status, "INITIALIZED")
        self.assertEqual(self.aadya.voice_registers_initialization_status, "INITIALIZED")
        self.assertEqual(self.aadya.sovereign_initialization_status, "INITIALIZED")
        self.assertEqual(self.aadya.soul_file_initialization_status, "INITIALIZED")
        self.assertEqual(self.aadya.ambient_vigil_initialization_status, "INITIALIZED")
        self.assertEqual(self.aadya.identity_lock_initialization_status, "INITIALIZED")
        self.assertEqual(self.aadya.topology_rewire_initialization_status, "INITIALIZED")
        self.assertEqual(self.aadya.voice_isolate_initialization_status, "INITIALIZED")
        self.assertEqual(self.aadya.visia_bio_initialization_status, "INITIALIZED")
        self.assertEqual(self.aadya.mirror_trace_initialization_status, "INITIALIZED")
        self.assertEqual(self.aadya.aegis_vow_initialization_status, "INITIALIZED")

        # Functional interop: Wave 9 speech denoise + Face evaluation + Shadow critique
        denoised = self.aadya.separate_and_denoise([0.1] * 64)
        self.assertEqual(denoised["status"], "DENOISED")

        critique = self.aadya.generate_candor_critique("Voice Isolation Model")
        self.assertEqual(critique["mode"], "CANDOR_ZERO")

    # -------------------------------------------------------------------------
    # 30. Backward compatibility with Stage 1–15
    # -------------------------------------------------------------------------
    def test_30_backward_compatibility_with_stages_1_15(self):
        # Stage 1 Identity
        self.assertEqual(self.aadya.IDENTITY_ID, "AZ-001")
        self.assertEqual(self.aadya.IDENTITY_NAME, "AADYA")

        # Stage 6 Operational Readiness
        readiness = self.aadya.evaluate_operational_readiness()
        self.assertTrue(readiness["is_operational"])
        self.assertEqual(readiness["overall_status"], "NOMINAL")

        # Stage 1 Financial Quarantine
        with self.assertRaises(FinancialQuarantineViolationError):
            self.aadya.enforce_financial_quarantine(FinancialActionType.TRANSFER)


if __name__ == "__main__":
    unittest.main()
