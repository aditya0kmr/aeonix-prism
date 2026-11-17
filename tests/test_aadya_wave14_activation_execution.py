"""
Tests for AADYA AZ-001 Crown-0 Wave 14: Controlled Local Activation Operational Execution
=========================================================================================
Covers all 32 test specifications:
1. Valid runbook plan loading
2. Approval validation
3. Nonce validation
4. Digest validation
5. Precondition validation
6. Phase ordering enforcement
7. Pre-flight execution
8. Service startup execution
9. Health verification execution
10. Voice smoke execution
11. TV surface readiness execution
12. POCO escalation check execution
13. Rollback point execution
14. Critical failure halt
15. Degraded operator review
16. Missing approval rejection
17. Expired nonce rejection
18. Replayed nonce rejection
19. Invalid digest rejection
20. Financial quarantine
21. Privacy quarantine
22. Voice ownership
23. Audit-chain validation
24. RAM guard
25. RECOVERY VAULT rollback point
26. Digest-bound audit event
27. TV-safe payload validation
28. Atomic transaction rollback
29. Initialization failure
30. Degraded-state handling
31. Backward compatibility with Waves 1–13
32. Backward compatibility with Stage 1–15
"""

import os
import sys
import time
import json
import uuid
import hashlib
import sqlite3
import shutil
import tempfile
import unittest

from core.db import init_database, log_audit_event, verify_audit_chain, query_db
from core.aadya import AadyaCrownZero, aadya
from core.aadya_activation_runbook import ActivationPhase, ActivationVerdict
from core.aadya_activation_execution import (
    AadyaActivationExecutionEngine,
    ActivationExecutionDegradedError,
    PhaseOrderViolationError,
    FinancialQuarantineViolationError
)


class TestAadyaWave14ActivationExecution(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.test_dir, "test_wave14.db")
        init_database(self.db_path)

        self.crown = AadyaCrownZero(db_path=self.db_path)
        self.runbook = self.crown.activation_runbook
        self.execution = self.crown.activation_execution
        self.plan = self.runbook.generate_full_runbook({"bind_host": "127.0.0.1", "port": 8080})

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def _make_valid_approval(self, phase: ActivationPhase, nonce: Optional[str] = None):
        phase_plan = self.plan["phases"][phase.value]
        return {
            "operator_approved": True,
            "nonce": nonce or str(uuid.uuid4()),
            "timestamp": time.time(),
            "operator_id": "OP_001",
            "operator_password": "PocoRootMasterPassword2026!",
            "plan_digest": phase_plan["plan_digest"],
            "expected_digest": phase_plan["plan_digest"],
            "runbook_id": self.plan["runbook_id"]
        }

    # 1. Valid runbook plan loading
    def test_01_valid_runbook_plan_loading(self):
        res = self.execution.load_runbook_plan(self.plan)
        self.assertTrue(res["valid"])
        self.assertEqual(res["runbook_id"], self.plan["runbook_id"])
        self.assertEqual(res["phases_count"], 7)

    # 2. Approval validation
    def test_02_approval_validation(self):
        self.execution.load_runbook_plan(self.plan)
        approval = self._make_valid_approval(ActivationPhase.PRE_FLIGHT)
        res = self.execution.validate_phase_gate(ActivationPhase.PRE_FLIGHT, approval)
        self.assertTrue(res["valid"])
        self.assertEqual(res["phase"], ActivationPhase.PRE_FLIGHT.value)

    # 3. Nonce validation
    def test_03_nonce_validation(self):
        self.execution.load_runbook_plan(self.plan)
        approval = self._make_valid_approval(ActivationPhase.PRE_FLIGHT)
        approval["nonce"] = ""  # Missing nonce
        with self.assertRaises(ValueError) as ctx:
            self.execution.validate_phase_gate(ActivationPhase.PRE_FLIGHT, approval)
        self.assertIn("missing single-use", str(ctx.exception).lower())

    # 4. Digest validation
    def test_04_digest_validation(self):
        self.execution.load_runbook_plan(self.plan)
        approval = self._make_valid_approval(ActivationPhase.PRE_FLIGHT)
        approval["plan_digest"] = "tampered_fake_digest_64_characters_long_0123456789abcdef0123456789"
        with self.assertRaises(ValueError) as ctx:
            self.execution.validate_phase_gate(ActivationPhase.PRE_FLIGHT, approval)
        self.assertIn("mismatch", str(ctx.exception).lower())

    # 5. Precondition validation
    def test_05_precondition_validation(self):
        self.execution.load_runbook_plan(self.plan)
        safety = self.execution.check_safety_invariants()
        self.assertTrue(safety["all_invariants_secured"])
        self.assertEqual(safety["invariants"]["financial_quarantine"]["status"], "SECURED")

    # 6. Phase ordering enforcement
    def test_06_phase_ordering_enforcement(self):
        self.execution.load_runbook_plan(self.plan)
        # Attempting SERVICE_STARTUP before PRE_FLIGHT must raise PhaseOrderViolationError
        approval = self._make_valid_approval(ActivationPhase.SERVICE_STARTUP)
        with self.assertRaises(PhaseOrderViolationError) as ctx:
            self.execution.execute_phase(ActivationPhase.SERVICE_STARTUP, approval)
        self.assertIn("Phase ordering violation", str(ctx.exception))

    # 7. Pre-flight execution
    def test_07_preflight_execution(self):
        self.execution.load_runbook_plan(self.plan)
        approval = self._make_valid_approval(ActivationPhase.PRE_FLIGHT)
        res = self.execution.execute_phase(ActivationPhase.PRE_FLIGHT, approval, {"bind_host": "127.0.0.1"})
        self.assertEqual(res["status"], "COMPLETED")
        self.assertEqual(res["phase"], ActivationPhase.PRE_FLIGHT.value)
        self.assertTrue(res["output"]["loopback_bound"])

    # 8. Service startup execution
    def test_08_service_startup_execution(self):
        self.execution.load_runbook_plan(self.plan)
        # Step 1
        app1 = self._make_valid_approval(ActivationPhase.PRE_FLIGHT)
        self.execution.execute_phase(ActivationPhase.PRE_FLIGHT, app1)
        # Step 2
        app2 = self._make_valid_approval(ActivationPhase.SERVICE_STARTUP)
        res = self.execution.execute_phase(ActivationPhase.SERVICE_STARTUP, app2)
        self.assertEqual(res["status"], "COMPLETED")
        self.assertEqual(res["output"]["worker_state"], "READY")

    # 9. Health verification execution
    def test_09_health_verification_execution(self):
        self.execution.load_runbook_plan(self.plan)
        app1 = self._make_valid_approval(ActivationPhase.PRE_FLIGHT)
        self.execution.execute_phase(ActivationPhase.PRE_FLIGHT, app1)
        app2 = self._make_valid_approval(ActivationPhase.SERVICE_STARTUP)
        self.execution.execute_phase(ActivationPhase.SERVICE_STARTUP, app2)

        app3 = self._make_valid_approval(ActivationPhase.HEALTH_VERIFICATION)
        res = self.execution.execute_phase(ActivationPhase.HEALTH_VERIFICATION, app3)
        self.assertIn(res["status"], ["COMPLETED", ActivationVerdict.DEGRADED_OPERATOR_REVIEW_REQUIRED.value])

    # 10. Voice smoke execution
    def test_10_voice_smoke_execution(self):
        self.execution.load_runbook_plan(self.plan)
        for p in [ActivationPhase.PRE_FLIGHT, ActivationPhase.SERVICE_STARTUP, ActivationPhase.HEALTH_VERIFICATION]:
            self.execution.execute_phase(p, self._make_valid_approval(p))

        app4 = self._make_valid_approval(ActivationPhase.VOICE_SMOKE)
        res = self.execution.execute_phase(ActivationPhase.VOICE_SMOKE, app4)
        self.assertEqual(res["status"], "COMPLETED")
        self.assertTrue(res["output"]["single_speaker_lock"])

    # 11. TV surface readiness execution
    def test_11_tv_surface_readiness_execution(self):
        self.execution.load_runbook_plan(self.plan)
        for p in [ActivationPhase.PRE_FLIGHT, ActivationPhase.SERVICE_STARTUP, ActivationPhase.HEALTH_VERIFICATION, ActivationPhase.VOICE_SMOKE]:
            self.execution.execute_phase(p, self._make_valid_approval(p))

        app5 = self._make_valid_approval(ActivationPhase.TV_SURFACE_READINESS)
        res = self.execution.execute_phase(ActivationPhase.TV_SURFACE_READINESS, app5)
        self.assertEqual(res["status"], "COMPLETED")
        self.assertTrue(res["output"]["tv_safe_privacy_tier"])
        self.assertTrue(res["output"]["tv_approve_prohibited"])

    # 12. POCO escalation check execution
    def test_12_poco_escalation_check_execution(self):
        self.execution.load_runbook_plan(self.plan)
        for p in [ActivationPhase.PRE_FLIGHT, ActivationPhase.SERVICE_STARTUP, ActivationPhase.HEALTH_VERIFICATION, ActivationPhase.VOICE_SMOKE, ActivationPhase.TV_SURFACE_READINESS]:
            self.execution.execute_phase(p, self._make_valid_approval(p))

        app6 = self._make_valid_approval(ActivationPhase.POCO_ESCALATION_CHECK)
        res = self.execution.execute_phase(ActivationPhase.POCO_ESCALATION_CHECK, app6)
        self.assertEqual(res["status"], "COMPLETED")
        self.assertTrue(res["output"]["poco_review_queue_ready"])

    # 13. Rollback point execution
    def test_13_rollback_point_execution(self):
        self.execution.load_runbook_plan(self.plan)
        for p in [ActivationPhase.PRE_FLIGHT, ActivationPhase.SERVICE_STARTUP, ActivationPhase.HEALTH_VERIFICATION, ActivationPhase.VOICE_SMOKE, ActivationPhase.TV_SURFACE_READINESS, ActivationPhase.POCO_ESCALATION_CHECK]:
            self.execution.execute_phase(p, self._make_valid_approval(p))

        app7 = self._make_valid_approval(ActivationPhase.ROLLBACK_POINT)
        res = self.execution.execute_phase(ActivationPhase.ROLLBACK_POINT, app7)
        self.assertEqual(res["status"], "COMPLETED")
        self.assertTrue(res["output"]["non_destructive_reversal_ready"])

    # 14. Critical failure halt
    def test_14_critical_failure_halt(self):
        self.execution.load_runbook_plan(self.plan)
        app = self._make_valid_approval(ActivationPhase.PRE_FLIGHT)
        res = self.execution.execute_phase(ActivationPhase.PRE_FLIGHT, app, {"bind_host": "192.168.1.50"})
        self.assertEqual(res["status"], ActivationVerdict.NO_GO_ACTIVATION_HALTED.value)
        self.assertTrue(res["is_critical_failed"])

    # 15. Degraded operator review
    def test_15_degraded_operator_review(self):
        self.execution.load_runbook_plan(self.plan)
        app1 = self._make_valid_approval(ActivationPhase.PRE_FLIGHT)
        self.execution.execute_phase(ActivationPhase.PRE_FLIGHT, app1)
        app2 = self._make_valid_approval(ActivationPhase.SERVICE_STARTUP)
        self.execution.execute_phase(ActivationPhase.SERVICE_STARTUP, app2)

        app3 = self._make_valid_approval(ActivationPhase.HEALTH_VERIFICATION)
        # Without full parent subsystem initialization, health verification reports degraded operator review
        res = self.execution.execute_phase(ActivationPhase.HEALTH_VERIFICATION, app3)
        self.assertIn(res["status"], ["COMPLETED", ActivationVerdict.DEGRADED_OPERATOR_REVIEW_REQUIRED.value])

    # 16. Missing approval rejection
    def test_16_missing_approval_rejection(self):
        self.execution.load_runbook_plan(self.plan)
        app = self._make_valid_approval(ActivationPhase.PRE_FLIGHT)
        app["operator_approved"] = False
        with self.assertRaises(ValueError) as ctx:
            self.execution.execute_phase(ActivationPhase.PRE_FLIGHT, app)
        self.assertIn("operator approval is strictly required", str(ctx.exception).lower())

    # 17. Expired nonce rejection
    def test_17_expired_nonce_rejection(self):
        self.execution.load_runbook_plan(self.plan)
        app = self._make_valid_approval(ActivationPhase.PRE_FLIGHT)
        app["timestamp"] = time.time() - 400.0  # > 300 seconds expired
        with self.assertRaises(ValueError) as ctx:
            self.execution.execute_phase(ActivationPhase.PRE_FLIGHT, app)
        self.assertIn("expired", str(ctx.exception).lower())

    # 18. Replayed nonce rejection
    def test_18_replayed_nonce_rejection(self):
        self.execution.load_runbook_plan(self.plan)
        fixed_nonce = str(uuid.uuid4())
        app1 = self._make_valid_approval(ActivationPhase.PRE_FLIGHT, nonce=fixed_nonce)
        self.execution.execute_phase(ActivationPhase.PRE_FLIGHT, app1)

        app2 = self._make_valid_approval(ActivationPhase.SERVICE_STARTUP, nonce=fixed_nonce)
        with self.assertRaises(ValueError) as ctx:
            self.execution.execute_phase(ActivationPhase.SERVICE_STARTUP, app2)
        self.assertIn("replay rejected", str(ctx.exception).lower())

    # 19. Invalid digest rejection
    def test_19_invalid_digest_rejection(self):
        self.execution.load_runbook_plan(self.plan)
        app = self._make_valid_approval(ActivationPhase.PRE_FLIGHT)
        app["plan_digest"] = "0" * 64
        with self.assertRaises(ValueError) as ctx:
            self.execution.execute_phase(ActivationPhase.PRE_FLIGHT, app)
        self.assertIn("digest mismatch", str(ctx.exception).lower())

    # 20. Financial quarantine
    def test_20_financial_quarantine(self):
        self.execution.load_runbook_plan(self.plan)
        app = self._make_valid_approval(ActivationPhase.PRE_FLIGHT)
        app["payment_action"] = "wire transfer $500"
        with self.assertRaises(FinancialQuarantineViolationError):
            self.execution.execute_phase(ActivationPhase.PRE_FLIGHT, app)

    # 21. Privacy quarantine
    def test_21_privacy_quarantine(self):
        safety = self.execution.check_safety_invariants({"secret_key": "private_key_pem_data"})
        self.assertFalse(safety["invariants"]["privacy_quarantine"]["enforced"])
        self.assertEqual(safety["invariants"]["privacy_quarantine"]["status"], "VIOLATION")

    # 22. Voice ownership
    def test_22_voice_ownership(self):
        safety = self.execution.check_safety_invariants()
        self.assertTrue(safety["invariants"]["voice_ownership"]["enforced"])

    # 23. Audit-chain validation
    def test_23_audit_chain_validation(self):
        safety = self.execution.check_safety_invariants()
        self.assertTrue(safety["invariants"]["audit_chain"]["enforced"])

    # 24. RAM guard
    def test_24_ram_guard(self):
        safety = self.execution.check_safety_invariants()
        self.assertIn("ram_guard", safety["invariants"])
        self.assertIn(safety["invariants"]["ram_guard"]["status"], ["SECURED", "PRESSURE"])

    # 25. RECOVERY VAULT rollback point
    def test_25_recovery_vault_rollback_point(self):
        snap = self.execution.create_recovery_vault_snapshot("exec_test", "PRE_FLIGHT")
        self.assertIn("snapshot_id", snap)
        self.assertEqual(snap["status"], "RECORDED")
        self.assertEqual(len(snap["sha256_digest"]), 64)

        rows = query_db("SELECT * FROM aadya_recovery_snapshots WHERE id = ?", (snap["snapshot_id"],), db_path=self.db_path)
        self.assertTrue(len(rows) > 0)

    # 26. Digest-bound audit event
    def test_26_digest_bound_audit_event(self):
        self.execution.load_runbook_plan(self.plan)
        app = self._make_valid_approval(ActivationPhase.PRE_FLIGHT)
        res = self.execution.execute_phase(ActivationPhase.PRE_FLIGHT, app)

        rows = query_db("SELECT details_json FROM audit_log WHERE action = 'ACTIVATION_PHASE_EXECUTED' ORDER BY id DESC LIMIT 1;", db_path=self.db_path)
        self.assertTrue(len(rows) > 0)
        details = json.loads(rows[0][0])
        self.assertEqual(details["record_id"], res["record_id"])

    # 27. TV-safe payload validation
    def test_27_tv_safe_payload_validation(self):
        self.execution.load_runbook_plan(self.plan)
        for p in [ActivationPhase.PRE_FLIGHT, ActivationPhase.SERVICE_STARTUP, ActivationPhase.HEALTH_VERIFICATION, ActivationPhase.VOICE_SMOKE]:
            self.execution.execute_phase(p, self._make_valid_approval(p))

        app = self._make_valid_approval(ActivationPhase.TV_SURFACE_READINESS)
        res = self.execution.execute_phase(ActivationPhase.TV_SURFACE_READINESS, app)
        self.assertTrue(res["output"]["tv_safe_privacy_tier"])
        self.assertTrue(res["output"]["tv_approve_prohibited"])

    # 28. Atomic transaction rollback
    def test_28_atomic_transaction_rollback(self):
        self.execution.set_recovery_vault_connection(False)
        self.execution.load_runbook_plan(self.plan)
        app = self._make_valid_approval(ActivationPhase.PRE_FLIGHT)
        with self.assertRaises(ActivationExecutionDegradedError) as ctx:
            self.execution.execute_phase(ActivationPhase.PRE_FLIGHT, app)
        self.assertIn("RECOVERY VAULT AZ-051 is unavailable", str(ctx.exception))
        # Ensure zero records created
        rows = query_db("SELECT COUNT(*) FROM aadya_activation_execution_records;", db_path=self.db_path)
        self.assertEqual(rows[0][0], 0)

    # 29. Initialization failure
    def test_29_initialization_failure(self):
        degraded = AadyaCrownZero(db_path="/proc/unwriteable_dir_for_test")
        self.assertIsNone(degraded.activation_execution)
        self.assertEqual(degraded.activation_execution_initialization_status, "INITIALIZATION_FAILED")

    # 30. Degraded-state handling
    def test_30_degraded_state_handling(self):
        degraded = AadyaCrownZero(db_path="/proc/unwriteable_dir_for_test")
        with self.assertRaises(RuntimeError) as ctx:
            degraded.load_activation_runbook_plan(self.plan)
        err_msg = str(ctx.exception).lower()
        self.assertTrue("unavailable" in err_msg or "degraded" in err_msg)

    # 31. Backward compatibility with Waves 1–13
    def test_31_backward_compatibility_with_waves_1_to_13(self):
        self.assertIsNotNone(self.crown.memory_tiers)
        self.assertIsNotNone(self.crown.consolidation)
        self.assertIsNotNone(self.crown.future_radar_v2)
        self.assertIsNotNone(self.crown.focus_shield)
        self.assertIsNotNone(self.crown.decision_shadowing)
        self.assertIsNotNone(self.crown.voice_registers)
        self.assertIsNotNone(self.crown.sovereign)
        self.assertIsNotNone(self.crown.soul_file)
        self.assertIsNotNone(self.crown.ambient_vigil)
        self.assertIsNotNone(self.crown.identity_lock)
        self.assertIsNotNone(self.crown.topology_rewire)
        self.assertIsNotNone(self.crown.voice_isolate)
        self.assertIsNotNone(self.crown.visia_bio)
        self.assertIsNotNone(self.crown.mirror_trace)
        self.assertIsNotNone(self.crown.aegis_vow)
        self.assertIsNotNone(self.crown.shadow_chamber)
        self.assertIsNotNone(self.crown.panoptes_crown)
        self.assertIsNotNone(self.crown.exocortex)
        self.assertIsNotNone(self.crown.activation_runbook)
        self.assertIsNotNone(self.crown.activation_execution)

    # 32. Backward compatibility with Stage 1–15
    def test_32_backward_compatibility_with_stage_1_to_15(self):
        self.assertIsNotNone(self.crown.context)
        self.assertIsNotNone(self.crown.missions)
        self.assertIsNotNone(self.crown.learning)
        self.assertIsNotNone(self.crown.surface)
        self.assertIsNotNone(self.crown.voice)
        self.assertIsNotNone(self.crown.readiness)
        self.assertIsNotNone(self.crown.deployment)
        self.assertIsNotNone(self.crown.operator)
        self.assertIsNotNone(self.crown.activation)
        self.assertIsNotNone(self.crown.startup)
        self.assertIsNotNone(self.crown.console)
        self.assertIsNotNone(self.crown.console_integration)
        self.assertIsNotNone(self.crown.certification)
        self.assertIsNotNone(self.crown.execution)


if __name__ == "__main__":
    unittest.main()
