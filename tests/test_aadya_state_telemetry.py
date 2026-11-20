import os
import sys
import unittest
import tempfile
import sqlite3

# Ensure repo root is on sys.path
REPO_ROOT = "/data/data/com.termux/files/home/aeonix-prism"
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from core.aadya_surface import (
    build_aadya_state_telemetry,
    get_truthful_voice_stt_status,
    PrivacyViolationError,
    _assert_aadya_state_safety
)
from core.db import DB_PATH


class AadyaStateTelemetryTestCase(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.test_db = os.path.join(self.temp_dir.name, "test_vault.db")

        # Create minimal sqlite tables for testing
        conn = sqlite3.connect(self.test_db)
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE audit_log (
                id INTEGER PRIMARY KEY,
                previous_hash TEXT,
                current_hash TEXT
            );
        """)
        cur.execute("""
            CREATE TABLE sentinel_requests (
                id TEXT PRIMARY KEY,
                action_digest TEXT,
                status TEXT
            );
        """)
        cur.execute("""
            CREATE TABLE aadya_escalations (
                id TEXT PRIMARY KEY,
                action_digest TEXT,
                status TEXT
            );
        """)
        cur.execute("""
            CREATE TABLE aadya_missions (
                id TEXT PRIMARY KEY,
                status TEXT
            );
        """)
        cur.execute("""
            CREATE TABLE missions (
                id TEXT PRIMARY KEY,
                status TEXT
            );
        """)
        conn.commit()
        conn.close()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_01_genuine_status_serialization_nominal(self):
        # Insert valid chaining audit rows
        conn = sqlite3.connect(self.test_db)
        cur = conn.cursor()
        cur.execute("INSERT INTO audit_log (id, previous_hash, current_hash) VALUES (1, 'GENESIS', 'hash1')")
        cur.execute("INSERT INTO audit_log (id, previous_hash, current_hash) VALUES (2, 'hash1', 'hash2')")
        conn.commit()
        conn.close()

        telemetry = build_aadya_state_telemetry(db_path=self.test_db)
        self.assertEqual(telemetry["type"], "aadya_state")
        self.assertEqual(telemetry["schema_version"], "1.0")
        self.assertEqual(telemetry["owner_id"], "AZ-001")
        self.assertEqual(telemetry["operational_state"], "NOMINAL")
        # Under conservative Glass policy, approval counts are omitted
        self.assertNotIn("pending_approvals", telemetry)
        self.assertNotIn("pending_approvals_sources", telemetry)
        self.assertEqual(telemetry["active_missions"], 0)
        self.assertEqual(telemetry["audit_verification"]["status"], "RECENT_SAMPLE_VERIFIED_10")
        self.assertEqual(telemetry["audit_verification"]["latest_audit_id"], 2)
        self.assertTrue(telemetry["tv_safe"])

    def test_02_query_failure_versus_zero_counts(self):
        # With zero rows in tables
        telemetry = build_aadya_state_telemetry(db_path=self.test_db)
        self.assertEqual(telemetry["active_missions"], 0)

        # Test with missing/invalid database file -> must be UNAVAILABLE, never zero
        bad_db = os.path.join(self.temp_dir.name, "nonexistent.db")
        telemetry_bad = build_aadya_state_telemetry(db_path=bad_db)
        self.assertEqual(telemetry_bad["active_missions"], "UNAVAILABLE")
        self.assertEqual(telemetry_bad["operational_state"], "DEGRADED")
        self.assertTrue(len(telemetry_bad["degraded_reasons"]) > 0)

    def test_03_audit_chain_tamper_detection(self):
        # Insert broken hash chain
        conn = sqlite3.connect(self.test_db)
        cur = conn.cursor()
        cur.execute("INSERT INTO audit_log (id, previous_hash, current_hash) VALUES (1, 'GENESIS', 'hash1')")
        cur.execute("INSERT INTO audit_log (id, previous_hash, current_hash) VALUES (2, 'TAMPERED_PREV', 'hash2')")
        conn.commit()
        conn.close()

        telemetry = build_aadya_state_telemetry(db_path=self.test_db)
        self.assertEqual(telemetry["audit_verification"]["status"], "SAMPLE_HASH_MISMATCH")
        self.assertEqual(telemetry["operational_state"], "DEGRADED")
        self.assertIn("Audit Verification Sample Failed", telemetry["degraded_reasons"])

    def test_04_conservative_glass_privacy_policy(self):
        # Verify conservative Glass policy omits escalation cards and approval fields
        telemetry = build_aadya_state_telemetry(db_path=self.test_db)
        self.assertTrue(telemetry["tv_safe"])
        self.assertNotIn("pending_approvals", telemetry)
        self.assertNotIn("pending_approvals_sources", telemetry)
        for card in telemetry.get("cards", []):
            self.assertNotEqual(card.get("card_type"), "poco_escalation")

    def test_05_privacy_quarantine_enforcement(self):
        # Forbidden keys or paths must trigger PrivacyViolationError
        leaky_payload = {
            "type": "aadya_state",
            "owner_id": "AZ-001",
            "secret": "top_secret_token",
            "tv_safe": True
        }
        with self.assertRaises(PrivacyViolationError):
            _assert_aadya_state_safety(leaky_payload)

        path_leaky_payload = {
            "type": "aadya_state",
            "owner_id": "AZ-001",
            "info": "/data/data/com.termux/files/vault.key",
            "tv_safe": True
        }
        with self.assertRaises(PrivacyViolationError):
            _assert_aadya_state_safety(path_leaky_payload)

    def test_06_truthful_voice_stt_status(self):
        status = get_truthful_voice_stt_status()
        self.assertIn("stt_status", status)
        self.assertIn("runtime_state", status)
        self.assertEqual(status["runtime_state"], "STANDBY_NOT_ACTIVE")
        self.assertNotEqual(status["stt_status"], "READY (100% OFFLINE)")
        # Must be renamed to ASSETS_PRESENT_RUNTIME_UNVERIFIED when assets are present
        if status.get("bin_installed") and status.get("model_files_present"):
            self.assertEqual(status["stt_status"], "ASSETS_PRESENT_RUNTIME_UNVERIFIED")

    def test_07_runtime_database_path_selection(self):
        # Database selection must resolve to an aeonix vault SQLite database
        from core.db import DB_PATH, PROD_DB_PATH
        self.assertTrue(PROD_DB_PATH.endswith("aeonix_vault.db"))
        self.assertTrue(DB_PATH.endswith(".db"))
        telemetry = build_aadya_state_telemetry(db_path=self.test_db)
        self.assertIsNotNone(telemetry)
        self.assertEqual(telemetry["owner_id"], "AZ-001")


if __name__ == "__main__":
    unittest.main()
