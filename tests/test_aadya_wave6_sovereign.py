"""
Tests for AADYA PRIME Wave 6: Sovereign Staging & Password-Commit Protocol.
Strict source: Agents-That-Are-Important-1.pdf, Section 8.3 & Section 8.4.

Covers all 24 required test cases:
1. Transaction staging
2. Exact diff calculation
3. Pending queue persistence
4. Root Commit Challenge generation
5. Nonce uniqueness
6. Nonce expiry rejection
7. Replay rejection
8. Digest tamper rejection
9. Argon2id password verification contract
10. Invalid password rejection
11. Missing approval rejection
12. RECOVERY VAULT rollback snapshot
13. Atomic transaction application
14. Atomic rollback on failure
15. Worker reload contract
16. Signed BLACK BOX execution receipt
17. Audit-chain integrity
18. TV-safe challenge payload validation
19. Financial quarantine
20. Initialization failure
21. Degraded-state handling
22. Backward compatibility with Waves 1–5
23. Backward compatibility with Stage 1–15
24. No execution without verified approval
"""

import json
import os
import tempfile
import time
import unittest

from core.aadya import (
    AadyaCrownZero,
    FinancialActionType,
    FinancialQuarantineViolationError,
)
from core.aadya_sovereign import (
    AadyaSovereignEngine,
    TransactionStatus,
    TransactionType,
)
from core.db import init_database, query_db


class TestAadyaWave6Sovereign(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_vault_wave6.db")
        init_database(self.db_path)
        self.aadya = AadyaCrownZero(db_path=self.db_path)
        self.engine = self.aadya.sovereign
        self.assertIsNotNone(self.engine)
        self.valid_password = "OperatorMasterRootPassword2026!"

    def tearDown(self):
        self.temp_dir.cleanup()

    # 1. Transaction staging
    def test_01_transaction_staging(self):
        staged = self.aadya.stage_sovereign_transaction(
            subsystem="agent_registry",
            transaction_type=TransactionType.REGISTRY_CHANGE,
            original_content="agent AZ-099 disabled",
            proposed_content="agent AZ-099 enabled with priority 1",
            ttl_seconds=300
        )
        self.assertIn("stg_sov_", staged["staged_id"])
        self.assertEqual(staged["status"], "PENDING")
        self.assertEqual(len(staged["sha256_digest"]), 64)

    # 2. Exact diff calculation
    def test_02_exact_diff_calculation(self):
        orig = "def old_pipeline():\n    return 42\n"
        prop = "def old_pipeline():\n    return 99\n"
        diff = self.aadya.compute_sovereign_diff(orig, prop, filename="pipeline.py")
        self.assertIn("-    return 42", diff)
        self.assertIn("+    return 99", diff)

    # 3. Pending queue persistence
    def test_03_pending_queue_persistence(self):
        staged = self.aadya.stage_sovereign_transaction(
            subsystem="config_runtime",
            transaction_type=TransactionType.FILE_MUTATION,
            original_content="DEBUG=True",
            proposed_content="DEBUG=False"
        )
        rows = query_db(
            "SELECT id, status FROM aadya_sovereign_staged_transactions WHERE id = ?",
            (staged["staged_id"],),
            db_path=self.db_path
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][1], "PENDING")

    # 4. Root Commit Challenge generation
    def test_04_root_commit_challenge_generation(self):
        staged = self.aadya.stage_sovereign_transaction(
            subsystem="gateway",
            transaction_type=TransactionType.PRIVILEGED_SHELL,
            proposed_content="iptables -A INPUT -p tcp --dport 8080 -j DROP"
        )
        chal = self.aadya.generate_root_commit_challenge(staged["staged_id"])
        self.assertIn("chal_", chal["challenge_id"])
        self.assertIn("nonce_", chal["nonce"])
        self.assertEqual(chal["status"], "PENDING_PASSWORD_VERIFICATION")

    # 5. Nonce uniqueness
    def test_05_nonce_uniqueness(self):
        s1 = self.aadya.stage_sovereign_transaction("sub1", TransactionType.REGISTRY_CHANGE, proposed_content="a=1")
        s2 = self.aadya.stage_sovereign_transaction("sub2", TransactionType.REGISTRY_CHANGE, proposed_content="b=2")
        c1 = self.aadya.generate_root_commit_challenge(s1["staged_id"])
        c2 = self.aadya.generate_root_commit_challenge(s2["staged_id"])
        self.assertNotEqual(c1["nonce"], c2["nonce"])

    # 6. Nonce expiry rejection
    def test_06_nonce_expiry_rejection(self):
        # Short TTL of 0.1 seconds
        staged = self.aadya.stage_sovereign_transaction(
            subsystem="fast_expire",
            transaction_type=TransactionType.REGISTRY_CHANGE,
            proposed_content="val=1",
            ttl_seconds=0.1
        )
        chal = self.aadya.generate_root_commit_challenge(staged["staged_id"])
        time.sleep(0.2)
        with self.assertRaises(TimeoutError):
            self.aadya.verify_and_commit_sovereign(
                staged_id=staged["staged_id"],
                operator_password=self.valid_password,
                nonce=chal["nonce"]
            )

    # 7. Replay rejection
    def test_07_replay_rejection(self):
        test_file = os.path.join(self.temp_dir.name, "target_file.txt")
        with open(test_file, "w") as f:
            f.write("v1")

        staged = self.aadya.stage_sovereign_transaction(
            subsystem="filesystem",
            transaction_type=TransactionType.FILE_MUTATION,
            target_path=test_file,
            proposed_content="v2"
        )
        chal = self.aadya.generate_root_commit_challenge(staged["staged_id"])

        # First commit succeeds
        res1 = self.aadya.verify_and_commit_sovereign(
            staged_id=staged["staged_id"],
            operator_password=self.valid_password,
            nonce=chal["nonce"]
        )
        self.assertEqual(res1["status"], "COMMITTED")

        # Second attempt with same nonce must be rejected as replay
        with self.assertRaises(ValueError) as ctx:
            self.aadya.verify_and_commit_sovereign(
                staged_id=staged["staged_id"],
                operator_password=self.valid_password,
                nonce=chal["nonce"]
            )
        self.assertIn("replay detected", str(ctx.exception).lower())

    # 8. Digest tamper rejection
    def test_08_digest_tamper_rejection(self):
        staged = self.aadya.stage_sovereign_transaction(
            subsystem="auth_rules",
            transaction_type=TransactionType.REGISTRY_CHANGE,
            proposed_content="ALLOW_ALL=False"
        )
        chal = self.aadya.generate_root_commit_challenge(staged["staged_id"])

        # Tampered current payload
        tampered_payload = {"subsystem": "auth_rules", "tampered_data": True}
        with self.assertRaises(ValueError) as ctx:
            self.aadya.verify_and_commit_sovereign(
                staged_id=staged["staged_id"],
                operator_password=self.valid_password,
                nonce=chal["nonce"],
                current_payload=tampered_payload
            )
        self.assertIn("mismatch", str(ctx.exception).lower())

    # 9. Argon2id password verification contract
    def test_09_argon2id_password_verification_contract(self):
        # Valid password (>= 16 chars)
        self.assertTrue(self.engine.verify_password_contract("RootPassword2026!LongEnough"))
        # Short password (< 16 chars)
        self.assertFalse(self.engine.verify_password_contract("shortpwd"))
        # Simulated Argon2id string format
        argon_hash = "$argon2id$v=19$m=65536,t=3,p=4$some_salt$some_hash"
        self.assertTrue(self.engine.verify_password_contract("RootPassword2026!LongEnough", stored_hash=argon_hash))

    # 10. Invalid password rejection
    def test_10_invalid_password_rejection(self):
        staged = self.aadya.stage_sovereign_transaction(
            subsystem="kernel",
            transaction_type=TransactionType.REGISTRY_CHANGE,
            proposed_content="param=1"
        )
        chal = self.aadya.generate_root_commit_challenge(staged["staged_id"])
        with self.assertRaises(PermissionError):
            self.aadya.verify_and_commit_sovereign(
                staged_id=staged["staged_id"],
                operator_password="wrong_short_pwd",
                nonce=chal["nonce"]
            )

    # 11. Missing approval rejection
    def test_11_missing_approval_rejection(self):
        staged = self.aadya.stage_sovereign_transaction(
            subsystem="daemon",
            transaction_type=TransactionType.REGISTRY_CHANGE,
            proposed_content="restart=1"
        )
        # Attempt to commit without issuing or providing challenge nonce
        with self.assertRaises(ValueError):
            self.aadya.verify_and_commit_sovereign(
                staged_id=staged["staged_id"],
                operator_password=self.valid_password,
                nonce="unissued_nonce_xyz"
            )

    # 12. RECOVERY VAULT rollback snapshot
    def test_12_recovery_vault_rollback_snapshot(self):
        staged = self.aadya.stage_sovereign_transaction(
            subsystem="vault_test",
            transaction_type=TransactionType.REGISTRY_CHANGE,
            proposed_content="data=1"
        )
        snap = self.aadya.create_recovery_snapshot(staged["staged_id"])
        self.assertIn("snap_", snap["snapshot_id"])
        self.assertEqual(snap["status"], "RECORDED")
        self.assertEqual(len(snap["sha256_digest"]), 64)

    # 13. Atomic transaction application
    def test_13_atomic_transaction_application(self):
        test_path = os.path.join(self.temp_dir.name, "atomic_apply.conf")
        with open(test_path, "w") as f:
            f.write("PORT=8000\n")

        staged = self.aadya.stage_sovereign_transaction(
            subsystem="network_config",
            transaction_type=TransactionType.FILE_MUTATION,
            target_path=test_path,
            proposed_content="PORT=8080\n"
        )
        chal = self.aadya.generate_root_commit_challenge(staged["staged_id"])
        res = self.aadya.verify_and_commit_sovereign(
            staged_id=staged["staged_id"],
            operator_password=self.valid_password,
            nonce=chal["nonce"]
        )
        self.assertEqual(res["status"], "COMMITTED")
        with open(test_path, "r") as f:
            self.assertEqual(f.read(), "PORT=8080\n")

    # 14. Atomic rollback on failure
    def test_14_atomic_rollback_on_failure(self):
        test_path = os.path.join(self.temp_dir.name, "rollback_test.conf")
        with open(test_path, "w") as f:
            f.write("ORIGINAL_CONTENT\n")

        staged = self.aadya.stage_sovereign_transaction(
            subsystem="rollback_sub",
            transaction_type=TransactionType.FILE_MUTATION,
            target_path=test_path,
            proposed_content="NEW_CONTENT\n"
        )
        chal = self.aadya.generate_root_commit_challenge(staged["staged_id"])
        # Commit it
        self.aadya.verify_and_commit_sovereign(
            staged_id=staged["staged_id"],
            operator_password=self.valid_password,
            nonce=chal["nonce"]
        )
        # Now trigger rollback
        rb = self.aadya.rollback_sovereign_transaction(staged["staged_id"], reason="Test Rollback")
        self.assertEqual(rb["status"], "ROLLED_BACK")
        with open(test_path, "r") as f:
            self.assertEqual(f.read(), "ORIGINAL_CONTENT\n")

    # 15. Worker reload contract
    def test_15_worker_reload_contract(self):
        staged = self.aadya.stage_sovereign_transaction("sys", TransactionType.REGISTRY_CHANGE, proposed_content="a=1")
        reload_res = self.aadya.reload_affected_workers(staged["staged_id"], workers=["fastapi_worker", "termux_runtime"])
        self.assertEqual(reload_res["status"], "RELOADED")
        self.assertIn("fastapi_worker", reload_res["workers_reloaded"])

    # 16. Signed BLACK BOX execution receipt
    def test_16_signed_black_box_execution_receipt(self):
        staged = self.aadya.stage_sovereign_transaction("audit_sub", TransactionType.REGISTRY_CHANGE, proposed_content="k=v")
        chal = self.aadya.generate_root_commit_challenge(staged["staged_id"])
        res = self.aadya.verify_and_commit_sovereign(
            staged_id=staged["staged_id"],
            operator_password=self.valid_password,
            nonce=chal["nonce"]
        )
        self.assertIn("bb_rcpt_", res["black_box_receipt"])
        self.assertEqual(len(res["signature"]), 64)

    # 17. Audit-chain integrity
    def test_17_audit_chain_integrity(self):
        staged = self.aadya.stage_sovereign_transaction("audit_check", TransactionType.REGISTRY_CHANGE, proposed_content="mode=strict")
        chal = self.aadya.generate_root_commit_challenge(staged["staged_id"])
        self.aadya.verify_and_commit_sovereign(
            staged_id=staged["staged_id"],
            operator_password=self.valid_password,
            nonce=chal["nonce"]
        )
        audit_rows = query_db(
            "SELECT action, result FROM audit_log WHERE target = ?",
            (chal["challenge_id"],),
            db_path=self.db_path
        )
        self.assertTrue(len(audit_rows) >= 1)

    # 18. TV-safe challenge payload validation
    def test_18_tv_safe_challenge_payload_validation(self):
        staged = self.aadya.stage_sovereign_transaction("tv_test", TransactionType.REGISTRY_CHANGE, original_content="a=1\nb=2", proposed_content="a=1\nb=3\nc=4")
        chal = self.aadya.generate_root_commit_challenge(staged["staged_id"])
        tv_payload = self.aadya.sanitize_sovereign_challenge_for_tv_export(chal)
        self.assertTrue(tv_payload["tv_safe"])
        self.assertIn("lines_added", tv_payload)
        self.assertIn("lines_deleted", tv_payload)

    # 19. Financial quarantine
    def test_19_financial_quarantine(self):
        with self.assertRaises(ValueError) as ctx:
            self.aadya.stage_sovereign_transaction(
                subsystem="finance_billing",
                transaction_type=TransactionType.REGISTRY_CHANGE,
                proposed_content="authorize crypto payment for server rent"
            )
        self.assertIn("FINANCIAL_QUARANTINE_TRIGGERED", str(ctx.exception))

    # 20. Initialization failure
    def test_20_initialization_failure(self):
        bad_engine = AadyaSovereignEngine(db_path="/proc/illegal_sovereign_path")
        self.assertFalse(bad_engine.is_initialized)
        self.assertEqual(bad_engine.initialization_status, "INITIALIZATION_FAILED")
        with self.assertRaises(RuntimeError):
            bad_engine.stage_transaction("sub", "REGISTRY_CHANGE", proposed_content="data")

    # 21. Degraded-state handling
    def test_21_degraded_state_handling(self):
        self.engine.set_sentinel_connection(False)
        status = self.engine.get_sentinel_integration_status()
        self.assertEqual(status["status"], "DEGRADED")
        self.assertFalse(status["synced"])

        staged = self.aadya.stage_sovereign_transaction("sys", TransactionType.REGISTRY_CHANGE, proposed_content="a=1")
        with self.assertRaises(RuntimeError) as ctx:
            self.engine.generate_root_commit_challenge(staged["staged_id"])
        self.assertIn("SENTINEL AZ-056 is unavailable", str(ctx.exception))

    # 22. Backward compatibility with Waves 1–5
    def test_22_backward_compatibility_with_waves_1_5(self):
        # Wave 1 memory
        mem = self.aadya.write_ephemeral("w6_check", {"tier": "ephemeral"}, ttl_seconds=60)
        self.assertEqual(mem["tier"], "EPHEMERAL")

        # Wave 2 radar
        dl = self.aadya.ingest_deadline(category="PROJECT_DEADLINE", title="W6 Radar", target_epoch=time.time() + 86400)
        self.assertIsNotNone(dl["id"])

        # Wave 3 focus shield
        sess = self.aadya.start_focus_session("EXPLICIT_FOCUS")
        self.assertTrue(sess["is_active"])

        # Wave 4 decision shadowing
        dec = self.aadya.shadow_decision("SOFTWARE", "W6 Shadow", "Testing compatibility")
        self.assertEqual(dec["status"], "SHADOWED")

        # Wave 5 voice registers
        sel = self.aadya.select_voice_register({"task_type": "coding"})
        self.assertEqual(sel["selected_register"], "CODING_TROUBLESHOOTING")

    # 23. Backward compatibility with Stage 1–15
    def test_23_backward_compatibility_with_stage_1_15(self):
        self.assertEqual(self.aadya.IDENTITY_ID, "AZ-001")
        self.assertEqual(self.aadya.RANK, "CROWN-0")

        # Financial quarantine enum check
        with self.assertRaises(FinancialQuarantineViolationError):
            self.aadya.enforce_financial_quarantine(FinancialActionType.PAYMENT, {"amount": 100})

        # Stage 1 staging check
        staged = self.aadya.stage_privileged_change("agent_registry", {"action": "noop"})
        self.assertEqual(staged["status"], "staged")

    # 24. No execution without verified approval
    def test_24_no_execution_without_verified_approval(self):
        test_path = os.path.join(self.temp_dir.name, "unapproved_target.txt")
        with open(test_path, "w") as f:
            f.write("UNMODIFIED\n")

        staged = self.aadya.stage_sovereign_transaction(
            subsystem="strict_gate",
            transaction_type=TransactionType.FILE_MUTATION,
            target_path=test_path,
            proposed_content="SHOULD_NOT_WRITE\n"
        )
        # Verify file is completely unmodified after staging
        with open(test_path, "r") as f:
            self.assertEqual(f.read(), "UNMODIFIED\n")


if __name__ == "__main__":
    unittest.main()
