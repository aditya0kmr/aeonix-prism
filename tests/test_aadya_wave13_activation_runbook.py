"""
Tests for AADYA AZ-001 Crown-0 Wave 13: Controlled First Local Activation Runbook
================================================================================
Covers all 24 test specifications:
1. Pre-flight validation
2. Service startup plan
3. Health verification plan
4. Voice smoke plan
5. TV surface readiness plan
6. POCO escalation check plan
7. Rollback point plan
8. Operator approval requirement
9. Digest-bound approval
10. Financial quarantine
11. Privacy quarantine
12. Voice ownership
13. Audit-chain validation
14. RAM guard
15. NO_GO halt behavior
16. Degraded non-critical operator review
17. Missing approval rejection
18. Invalid digest rejection
19. Database failure handling
20. Initialization failure
21. Degraded-state handling
22. Backward compatibility with Waves 1–12
23. Backward compatibility with Stage 1–15
24. No real activation execution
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

from core.db import init_database, log_audit_event, verify_audit_chain
from core.aadya import AadyaCrownZero, aadya
from core.aadya_activation_runbook import (
    AadyaActivationRunbookEngine,
    ActivationPhase,
    ActivationVerdict,
    FinancialQuarantineViolationError,
    ActivationRunbookDegradedError
)


class TestAadyaWave13ActivationRunbook(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.test_dir, "test_wave13.db")
        init_database(self.db_path)

        # Initialize Crown-0 with temporary isolated DB
        self.crown = AadyaCrownZero(db_path=self.db_path)
        self.runbook = self.crown.activation_runbook

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    # 1. Pre-flight validation
    def test_01_preflight_validation(self):
        plan = self.runbook.generate_phase_plan(ActivationPhase.PRE_FLIGHT, {"bind_host": "127.0.0.1", "port": 8080})
        self.assertEqual(plan["phase"], ActivationPhase.PRE_FLIGHT.value)
        self.assertIn(plan["verdict"], [ActivationVerdict.GO.value, ActivationVerdict.DEGRADED_OPERATOR_REVIEW_REQUIRED.value])
        self.assertTrue(any("netstat" in cmd or "meminfo" in cmd for cmd in plan["commands"]))
        self.assertTrue(any("port 8080" in check.lower() for check in plan["checks"]))

    # 2. Service startup plan
    def test_02_service_startup_plan(self):
        plan = self.runbook.generate_phase_plan(ActivationPhase.SERVICE_STARTUP, {"bind_host": "127.0.0.1", "port": 8080})
        self.assertEqual(plan["phase"], ActivationPhase.SERVICE_STARTUP.value)
        self.assertTrue(any("uvicorn" in cmd for cmd in plan["commands"]))
        self.assertTrue(any("curl" in check for check in plan["checks"]))
        self.assertTrue(any("kill" in rb for rb in plan["rollback_instructions"]))

    # 3. Health verification plan
    def test_03_health_verification_plan(self):
        plan = self.runbook.generate_phase_plan(ActivationPhase.HEALTH_VERIFICATION, {"bind_host": "127.0.0.1", "port": 8080})
        self.assertEqual(plan["phase"], ActivationPhase.HEALTH_VERIFICATION.value)
        self.assertTrue(any("/api/v1/health/operator" in cmd for cmd in plan["commands"]))
        self.assertTrue(any("verify_audit_chain" in check for check in plan["checks"]))

    # 4. Voice smoke plan
    def test_04_voice_smoke_plan(self):
        plan = self.runbook.generate_phase_plan(ActivationPhase.VOICE_SMOKE)
        self.assertEqual(plan["phase"], ActivationPhase.VOICE_SMOKE.value)
        self.assertTrue(any("process_voice_command" in cmd for cmd in plan["commands"]))
        self.assertTrue(any("single-speaker lock" in check.lower() for check in plan["checks"]))

    # 5. TV surface readiness plan
    def test_05_tv_surface_readiness_plan(self):
        plan = self.runbook.generate_phase_plan(ActivationPhase.TV_SURFACE_READINESS, {"bind_host": "127.0.0.1", "port": 8080})
        self.assertEqual(plan["phase"], ActivationPhase.TV_SURFACE_READINESS.value)
        self.assertTrue(any("surface" in cmd for cmd in plan["commands"]))
        self.assertTrue(any("tv_safe" in check.lower() or "read-only" in check.lower() for check in plan["checks"]))

    # 6. POCO escalation check plan
    def test_06_poco_escalation_check_plan(self):
        plan = self.runbook.generate_phase_plan(ActivationPhase.POCO_ESCALATION_CHECK)
        self.assertEqual(plan["phase"], ActivationPhase.POCO_ESCALATION_CHECK.value)
        self.assertTrue(any("aadya_escalations" in cmd for cmd in plan["commands"]))
        self.assertTrue(any("poco" in check.lower() for check in plan["checks"]))

    # 7. Rollback point plan
    def test_07_rollback_point_plan(self):
        plan = self.runbook.generate_phase_plan(ActivationPhase.ROLLBACK_POINT)
        self.assertEqual(plan["phase"], ActivationPhase.ROLLBACK_POINT.value)
        self.assertTrue(any("git status" in cmd for cmd in plan["commands"]))
        self.assertTrue(any("git checkout" in cmd for cmd in plan["commands"]))

    # 8. Operator approval requirement
    def test_08_operator_approval_requirement(self):
        plan = self.runbook.generate_phase_plan(ActivationPhase.PRE_FLIGHT)
        approval_record = {
            "operator_approved": False,
            "nonce": str(uuid.uuid4()),
            "timestamp": time.time(),
            "operator_id": "OP_001",
            "operator_password": "valid_root_password",
            "plan_digest": plan["plan_digest"]
        }
        with self.assertRaises(ValueError) as ctx:
            self.runbook.approve_phase(ActivationPhase.PRE_FLIGHT, approval_record)
        self.assertIn("Operator approval is strictly required", str(ctx.exception))

    # 9. Digest-bound approval
    def test_09_digest_bound_approval(self):
        plan = self.runbook.generate_phase_plan(ActivationPhase.SERVICE_STARTUP)
        nonce = str(uuid.uuid4())
        t_now = time.time()

        approval_record = {
            "operator_approved": True,
            "nonce": nonce,
            "timestamp": t_now,
            "operator_id": "OP_001",
            "operator_password": "valid_root_password",
            "plan_digest": plan["plan_digest"],
            "expected_digest": plan["plan_digest"],
            "commands": plan["commands"],
            "checks": plan["checks"]
        }
        res = self.runbook.approve_phase(ActivationPhase.SERVICE_STARTUP, approval_record)
        self.assertTrue(res["approved"])
        self.assertEqual(res["phase"], ActivationPhase.SERVICE_STARTUP.value)
        self.assertEqual(res["plan_digest"], plan["plan_digest"])

    # 10. Financial quarantine
    def test_10_financial_quarantine(self):
        with self.assertRaises(FinancialQuarantineViolationError):
            self.runbook.generate_phase_plan(ActivationPhase.PRE_FLIGHT, {"transfer": "execute $500 wire"})

        with self.assertRaises(FinancialQuarantineViolationError):
            self.runbook.approve_phase(ActivationPhase.PRE_FLIGHT, {
                "operator_approved": True,
                "nonce": str(uuid.uuid4()),
                "timestamp": time.time(),
                "operator_id": "OP_001",
                "operator_password": "pass",
                "payment_info": "send bitcoin"
            })

    # 11. Privacy quarantine
    def test_11_privacy_quarantine(self):
        safety_leak = self.runbook.check_safety_invariants({"exposed_token": "bearer secret_admin_token_12345"})
        self.assertFalse(safety_leak["invariants"]["privacy_quarantine"]["enforced"])
        self.assertEqual(safety_leak["invariants"]["privacy_quarantine"]["status"], "VIOLATION")

        safety_clean = self.runbook.check_safety_invariants({"env": "production_termux_isolated"})
        self.assertTrue(safety_clean["invariants"]["privacy_quarantine"]["enforced"])

    # 12. Voice ownership
    def test_12_voice_ownership(self):
        safety = self.runbook.check_safety_invariants()
        self.assertIn("voice_ownership", safety["invariants"])
        self.assertTrue(safety["invariants"]["voice_ownership"]["enforced"])

    # 13. Audit-chain validation
    def test_13_audit_chain_validation(self):
        safety = self.runbook.check_safety_invariants()
        self.assertTrue(safety["invariants"]["audit_chain"]["enforced"])
        self.assertEqual(safety["invariants"]["audit_chain"]["status"], "SECURED")

    # 14. RAM guard
    def test_14_ram_guard(self):
        safety = self.runbook.check_safety_invariants()
        self.assertIn("ram_guard", safety["invariants"])
        self.assertIn(safety["invariants"]["ram_guard"]["status"], ["SECURED", "PRESSURE"])

    # 15. NO_GO halt behavior
    def test_15_nogo_halt_behavior(self):
        # Non-loopback bind host is a critical pre-flight failure
        res = self.runbook.validate_phase_preconditions(ActivationPhase.PRE_FLIGHT, {"bind_host": "192.168.1.100"})
        self.assertEqual(res["verdict"], ActivationVerdict.NO_GO_ACTIVATION_HALTED.value)
        self.assertTrue(res["critical_failed"])

    # 16. Degraded non-critical operator review
    def test_16_degraded_noncritical_operator_review(self):
        # Health verification when subsystems are not fully nominal is non-critical degraded
        res = self.runbook.validate_phase_preconditions(ActivationPhase.HEALTH_VERIFICATION)
        self.assertIn(res["verdict"], [ActivationVerdict.GO.value, ActivationVerdict.DEGRADED_OPERATOR_REVIEW_REQUIRED.value])
        self.assertFalse(res["critical_failed"])

    # 17. Missing approval rejection
    def test_17_missing_approval_rejection(self):
        plan = self.runbook.generate_phase_plan(ActivationPhase.HEALTH_VERIFICATION)
        with self.assertRaises(ValueError):
            self.runbook.approve_phase(ActivationPhase.HEALTH_VERIFICATION, {
                "nonce": str(uuid.uuid4()),
                "timestamp": time.time(),
                "operator_id": "OP_001",
                "operator_password": "pass",
                "plan_digest": plan["plan_digest"]
                # Missing operator_approved: True
            })

    # 18. Invalid digest rejection
    def test_18_invalid_digest_rejection(self):
        plan = self.runbook.generate_phase_plan(ActivationPhase.VOICE_SMOKE)
        with self.assertRaises(ValueError) as ctx:
            self.runbook.approve_phase(ActivationPhase.VOICE_SMOKE, {
                "operator_approved": True,
                "nonce": str(uuid.uuid4()),
                "timestamp": time.time(),
                "operator_id": "OP_001",
                "operator_password": "pass",
                "plan_digest": "tampered_fake_digest_abc",
                "expected_digest": plan["plan_digest"]
            })
        self.assertIn("Plan digest mismatch", str(ctx.exception))

    # 19. Database failure handling
    def test_19_database_failure_handling(self):
        broken_engine = AadyaActivationRunbookEngine(db_path="/proc/illegal_path/db.sqlite")
        self.assertEqual(broken_engine.initialization_status, "INITIALIZATION_FAILED")
        with self.assertRaises(ActivationRunbookDegradedError):
            broken_engine.generate_phase_plan(ActivationPhase.PRE_FLIGHT)

    # 20. Initialization failure
    def test_20_initialization_failure(self):
        degraded = AadyaCrownZero(db_path="/proc/unwriteable_dir_for_test")
        self.assertIsNone(degraded.activation_runbook)
        self.assertEqual(degraded.activation_runbook_initialization_status, "INITIALIZATION_FAILED")

    # 21. Degraded-state handling
    def test_21_degraded_state_handling(self):
        degraded = AadyaCrownZero(db_path="/proc/unwriteable_dir_for_test")
        with self.assertRaises(RuntimeError) as ctx:
            degraded.generate_activation_runbook()
        err_msg = str(ctx.exception).lower()
        self.assertTrue("unavailable" in err_msg or "degraded" in err_msg)

    # 22. Backward compatibility with Waves 1–12
    def test_22_backward_compatibility_with_waves_1_to_12(self):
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

    # 23. Backward compatibility with Stage 1–15
    def test_23_backward_compatibility_with_stage_1_to_15(self):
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

    # 24. No real activation execution
    def test_24_no_real_activation_execution(self):
        full_runbook = self.crown.generate_activation_runbook({"bind_host": "127.0.0.1", "port": 8080})
        self.assertIn("runbook_id", full_runbook)
        self.assertIn("phases", full_runbook)
        self.assertEqual(len(full_runbook["phases"]), 7)

        boundary = full_runbook["execution_boundary"]
        self.assertFalse(boundary["real_activation_executed"])
        self.assertTrue(boundary["is_dry_run_only"])
        self.assertTrue(boundary["produces_commands_and_checks_only"])
        self.assertFalse(boundary["socket_bound"])
        self.assertEqual(boundary["daemons_spawned"], 0)


if __name__ == "__main__":
    unittest.main()
