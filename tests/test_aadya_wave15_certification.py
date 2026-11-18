"""
Tests for AADYA Stage 15 Wave 15: Full System Integration & Physical Handoff Readiness Certification
Validates component inventory, wave certifications, safety invariants, 16 physical checks,
deterministic certification reports, operator handoff package generation, and dry-run boundary.
"""

import os
import sys
import tempfile
import unittest
import json
import hashlib
from typing import Dict, Any

from core.db import init_database, query_db, execute_db
from core.aadya_certification import (
    AadyaCertificationEngine,
    AadyaPhysicalHandoffCertificationEngine,
    AadyaSystemCertificationEngine,
    PhysicalHandoffStatus,
    READY_FOR_PHYSICAL_HANDOFF,
    NOT_READY_FOR_PHYSICAL_HANDOFF,
    DEGRADED_OPERATOR_REVIEW_REQUIRED,
    NO_GO_ACTIVATION_HALTED,
    WAVE_COMPONENT_MAP
)
from core.aadya import AadyaCrownZero


class TestAadyaWave15Certification(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp(prefix="test_aadya_wave15_")
        self.db_path = os.path.join(self.temp_dir, "aadya_test.db")
        init_database(self.db_path)
        self.engine = AadyaPhysicalHandoffCertificationEngine(db_path=self.db_path)

    def tearDown(self):
        if os.path.exists(self.db_path):
            try:
                os.remove(self.db_path)
            except OSError:
                pass
        if os.path.exists(self.temp_dir):
            try:
                os.rmdir(self.temp_dir)
            except OSError:
                pass

    def test_01_certification_controller_initialization(self):
        """1. Certification controller initialization and database table readiness."""
        self.assertIsNotNone(self.engine)
        self.assertEqual(self.engine.initialization_status, "INITIALIZED")
        self.assertIsNone(self.engine.init_error)
        self.assertTrue(self.engine.dry_run)

        # Confirm table was created
        rows = query_db(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='aadya_physical_handoff_certifications';",
            db_path=self.db_path
        )
        self.assertEqual(len(rows), 1)

    def test_02_component_inventory_validation(self):
        """2. Component inventory validation across all Waves 1–14."""
        inv = self.engine.validate_component_inventory()
        self.assertIsInstance(inv, dict)
        self.assertTrue(inv["all_healthy"])
        self.assertEqual(inv["missing_components"], 0)
        self.assertEqual(inv["degraded_components"], 0)
        self.assertGreaterEqual(inv["total_components"], 18)

        # Test injection of missing component
        inv_missing = self.engine.validate_component_inventory(
            custom_components={"shadow_chamber": "MISSING"}
        )
        self.assertFalse(inv_missing["all_healthy"])
        self.assertEqual(inv_missing["components"]["shadow_chamber"]["status"], "MISSING")
        self.assertEqual(inv_missing["missing_components"], 1)

    def test_03_wave1_certification(self):
        """3. Wave 1: Three-Tier Memory & Overnight Dreaming certification."""
        res = self.engine.certify_wave_1()
        self.assertEqual(res["status"], "PASS")
        self.assertTrue(res["certified"])
        self.assertEqual(res["wave"], 1)

        # Failure when memory tier missing
        inv = self.engine.validate_component_inventory(custom_components={"memory_tiers": "MISSING"})
        res_fail = self.engine.certify_wave_1(inv)
        self.assertEqual(res_fail["status"], "FAIL")
        self.assertFalse(res_fail["certified"])

    def test_04_wave2_certification(self):
        """4. Wave 2: Future Radar v2 Adaptive Back-Planning certification."""
        res = self.engine.certify_wave_2()
        self.assertEqual(res["status"], "PASS")
        self.assertTrue(res["certified"])
        self.assertEqual(res["wave"], 2)

        inv = self.engine.validate_component_inventory(custom_components={"future_radar_v2": "MISSING"})
        res_fail = self.engine.certify_wave_2(inv)
        self.assertEqual(res_fail["status"], "FAIL")

    def test_05_wave3_certification(self):
        """5. Wave 3: Context-Aware Focus & Notification Shield certification."""
        res = self.engine.certify_wave_3()
        self.assertEqual(res["status"], "PASS")
        self.assertTrue(res["certified"])
        self.assertEqual(res["wave"], 3)

        inv = self.engine.validate_component_inventory(custom_components={"focus_shield": "MISSING"})
        res_fail = self.engine.certify_wave_3(inv)
        self.assertEqual(res_fail["status"], "FAIL")

    def test_06_wave4_certification(self):
        """6. Wave 4: Decision Shadowing & Opportunity Synthesis certification."""
        res = self.engine.certify_wave_4()
        self.assertEqual(res["status"], "PASS")
        self.assertTrue(res["certified"])
        self.assertEqual(res["wave"], 4)

        inv = self.engine.validate_component_inventory(custom_components={"decision_shadowing": "MISSING"})
        res_fail = self.engine.certify_wave_4(inv)
        self.assertEqual(res_fail["status"], "FAIL")

    def test_07_wave5_certification(self):
        """7. Wave 5: Adaptive Voice Cognitive Registers certification."""
        res = self.engine.certify_wave_5()
        self.assertEqual(res["status"], "PASS")
        self.assertTrue(res["certified"])
        self.assertEqual(res["wave"], 5)

        inv = self.engine.validate_component_inventory(custom_components={"voice_registers": "MISSING"})
        res_fail = self.engine.certify_wave_5(inv)
        self.assertEqual(res_fail["status"], "FAIL")

    def test_08_wave6_certification(self):
        """8. Wave 6: Sovereign Password-Commit Protocol certification."""
        res = self.engine.certify_wave_6()
        self.assertEqual(res["status"], "PASS")
        self.assertTrue(res["certified"])
        self.assertEqual(res["wave"], 6)

        inv = self.engine.validate_component_inventory(custom_components={"sovereign": "MISSING"})
        res_fail = self.engine.certify_wave_6(inv)
        self.assertEqual(res_fail["status"], "FAIL")

    def test_09_wave7_certification(self):
        """9. Wave 7: Living Soul File & Ambient Vigil certification."""
        res = self.engine.certify_wave_7()
        self.assertEqual(res["status"], "PASS")
        self.assertTrue(res["certified"])
        self.assertEqual(res["wave"], 7)

        inv = self.engine.validate_component_inventory(custom_components={"soul_file": "MISSING"})
        res_fail = self.engine.certify_wave_7(inv)
        self.assertEqual(res_fail["status"], "FAIL")

    def test_10_wave8_certification(self):
        """10. Wave 8: Multi-Modal Identity Lock & Topology Rewiring certification."""
        res = self.engine.certify_wave_8()
        self.assertEqual(res["status"], "PASS")
        self.assertTrue(res["certified"])
        self.assertEqual(res["wave"], 8)

        inv = self.engine.validate_component_inventory(custom_components={"topology_rewire": "MISSING"})
        res_fail = self.engine.certify_wave_8(inv)
        self.assertEqual(res_fail["status"], "FAIL")

    def test_11_wave9_certification(self):
        """11. Wave 9: Voice Separation, Face ID & Self-OSINT certification."""
        res = self.engine.certify_wave_9()
        self.assertEqual(res["status"], "PASS")
        self.assertTrue(res["certified"])
        self.assertEqual(res["wave"], 9)

        inv = self.engine.validate_component_inventory(custom_components={"aegis_vow": "MISSING"})
        res_fail = self.engine.certify_wave_9(inv)
        self.assertEqual(res_fail["status"], "FAIL")

    def test_12_wave10_certification(self):
        """12. Wave 10: SHADOW-CHAMBER Volatile Workspace certification."""
        res = self.engine.certify_wave_10()
        self.assertEqual(res["status"], "PASS")
        self.assertTrue(res["certified"])
        self.assertEqual(res["wave"], 10)

        inv = self.engine.validate_component_inventory(custom_components={"shadow_chamber": "MISSING"})
        res_fail = self.engine.certify_wave_10(inv)
        self.assertEqual(res_fail["status"], "FAIL")

    def test_13_wave11_certification(self):
        """13. Wave 11: PANOPTES-CROWN & AADYA-EXOCORTEX certification."""
        res = self.engine.certify_wave_11()
        self.assertEqual(res["status"], "PASS")
        self.assertTrue(res["certified"])
        self.assertEqual(res["wave"], 11)

        inv = self.engine.validate_component_inventory(custom_components={"exocortex": "MISSING"})
        res_fail = self.engine.certify_wave_11(inv)
        self.assertEqual(res_fail["status"], "FAIL")

    def test_14_wave12_certification(self):
        """14. Wave 12: AADYA Fire TV Living Observatory Workspace certification."""
        res = self.engine.certify_wave_12()
        self.assertEqual(res["status"], "PASS")
        self.assertTrue(res["certified"])
        self.assertEqual(res["wave"], 12)

        inv = self.engine.validate_component_inventory(custom_components={"living_observatory_workspace": "MISSING"})
        res_fail = self.engine.certify_wave_12(inv)
        self.assertEqual(res_fail["status"], "FAIL")

    def test_15_wave13_certification(self):
        """15. Wave 13: Controlled First Local Activation Runbook certification."""
        res = self.engine.certify_wave_13()
        self.assertEqual(res["status"], "PASS")
        self.assertTrue(res["certified"])
        self.assertEqual(res["wave"], 13)

        inv = self.engine.validate_component_inventory(custom_components={"activation_runbook": "MISSING"})
        res_fail = self.engine.certify_wave_13(inv)
        self.assertEqual(res_fail["status"], "FAIL")

    def test_16_wave14_certification(self):
        """16. Wave 14: Controlled Local Activation Operational Execution certification."""
        res = self.engine.certify_wave_14()
        self.assertEqual(res["status"], "PASS")
        self.assertTrue(res["certified"])
        self.assertEqual(res["wave"], 14)

        inv = self.engine.validate_component_inventory(custom_components={"activation_execution": "MISSING"})
        res_fail = self.engine.certify_wave_14(inv)
        self.assertEqual(res_fail["status"], "FAIL")

    def test_17_financial_quarantine_certification(self):
        """17. Financial quarantine certification: permanent hard air-gap."""
        res = self.engine.certify_financial_quarantine()
        self.assertEqual(res["status"], "PASS")
        self.assertTrue(res["critical"])

        res_fail = self.engine.certify_financial_quarantine(overrides={"financial_quarantine": False})
        self.assertEqual(res_fail["status"], "FAIL")

    def test_18_privacy_quarantine_certification(self):
        """18. Privacy quarantine certification: credential and biometric isolation."""
        res = self.engine.certify_privacy_quarantine()
        self.assertEqual(res["status"], "PASS")
        self.assertTrue(res["critical"])

        res_fail = self.engine.certify_privacy_quarantine(overrides={"privacy_quarantine": False})
        self.assertEqual(res_fail["status"], "FAIL")

    def test_19_voice_ownership_certification(self):
        """19. Voice ownership certification: single-speaker voice mutex lock."""
        res = self.engine.certify_voice_ownership()
        self.assertEqual(res["status"], "PASS")
        self.assertTrue(res["critical"])

        res_fail = self.engine.certify_voice_ownership(overrides={"voice_ownership": False})
        self.assertEqual(res_fail["status"], "FAIL")

    def test_20_audit_chain_certification(self):
        """20. Audit-chain certification: genesis-to-tip hash continuity."""
        res = self.engine.certify_audit_chain()
        self.assertEqual(res["status"], "PASS")
        self.assertTrue(res["critical"])

        res_fail = self.engine.certify_audit_chain(overrides={"audit_chain_integrity": False})
        self.assertEqual(res_fail["status"], "FAIL")

    def test_21_ram_guard_certification(self):
        """21. RAM guard certification: Dimensity 810 hardware headroom (<500MB)."""
        res = self.engine.certify_ram_guard()
        self.assertEqual(res["status"], "PASS")
        self.assertTrue(res["critical"])

        res_fail = self.engine.certify_ram_guard(overrides={"ram_guard": False})
        self.assertEqual(res_fail["status"], "FAIL")

    def test_22_recovery_vault_rollback_certification(self):
        """22. RECOVERY VAULT rollback certification: snapshot rollback point available."""
        res = self.engine.certify_recovery_vault_rollback()
        self.assertEqual(res["status"], "PASS")
        self.assertTrue(res["critical"])

        res_fail = self.engine.certify_recovery_vault_rollback(overrides={"recovery_vault_rollback": False})
        self.assertEqual(res_fail["status"], "FAIL")

    def test_23_tv_approval_prohibition_certification(self):
        """23. TV approval prohibition certification: strict TV read/inspect-only invariant."""
        res = self.engine.certify_tv_approval_prohibition()
        self.assertEqual(res["status"], "PASS")
        self.assertTrue(res["critical"])

        res_fail = self.engine.certify_tv_approval_prohibition(overrides={"tv_approval_prohibition": False})
        self.assertEqual(res_fail["status"], "FAIL")

    def test_24_poco_sovereign_approval_certification(self):
        """24. POCO sovereign approval certification: master root key strictly required on POCO."""
        res = self.engine.certify_poco_sovereign_approval()
        self.assertEqual(res["status"], "PASS")
        self.assertTrue(res["critical"])

        res_fail = self.engine.certify_poco_sovereign_approval(overrides={"poco_sovereign_approval": False})
        self.assertEqual(res_fail["status"], "FAIL")

    def test_25_physical_readiness_checklist(self):
        """25. Physical readiness checklist: evaluates all 16 physical prerequisites."""
        checklist = self.engine.get_physical_readiness_checklist()
        self.assertEqual(len(checklist), 16)
        ids = {item["id"] for item in checklist}
        expected_ids = {
            "poco_m4_pro_5g", "poco_hardware_root_key_challenge", "battery_and_thermal",
            "fire_tv_device", "fire_tv_apk_build", "fire_tv_apk_install", "microphone",
            "speaker", "loopback", "local_sqlite", "network_isolation", "mtls",
            "exocortex", "osint", "voice_loop", "operator_console"
        }
        self.assertEqual(ids, expected_ids)
        for item in checklist:
            self.assertEqual(item["status"], "PASS")

    def test_26_ready_for_physical_handoff_result(self):
        """26. READY_FOR_PHYSICAL_HANDOFF result when all checks pass."""
        report = self.engine.certify_physical_handoff()
        self.assertEqual(report["verdict"], READY_FOR_PHYSICAL_HANDOFF)
        self.assertEqual(report["status"], READY_FOR_PHYSICAL_HANDOFF)
        self.assertTrue(report["can_proceed_to_physical_handoff"])
        self.assertIn("report_digest", report)
        self.assertEqual(len(report["report_digest"]), 64)
        self.assertTrue(report["execution_boundary"]["dry_run_only"])

    def test_27_not_ready_for_physical_handoff_result(self):
        """27. NOT_READY_FOR_PHYSICAL_HANDOFF result when prerequisites are missing."""
        report = self.engine.certify_physical_handoff(
            component_overrides={"activation_execution": "MISSING"}
        )
        self.assertEqual(report["verdict"], NOT_READY_FOR_PHYSICAL_HANDOFF)
        self.assertFalse(report["can_proceed_to_physical_handoff"])

    def test_28_degraded_operator_review_required_result(self):
        """28. DEGRADED_OPERATOR_REVIEW_REQUIRED result when non-critical check is degraded."""
        report = self.engine.certify_physical_handoff(
            physical_overrides={"battery_and_thermal": "DEGRADED"}
        )
        self.assertEqual(report["verdict"], DEGRADED_OPERATOR_REVIEW_REQUIRED)
        self.assertFalse(report["can_proceed_to_physical_handoff"])

    def test_29_no_go_activation_halted_result(self):
        """29. NO_GO_ACTIVATION_HALTED result when critical safety invariant fails."""
        # Financial quarantine failure
        report_fq = self.engine.certify_physical_handoff(
            safety_overrides={"financial_quarantine": False}
        )
        self.assertEqual(report_fq["verdict"], NO_GO_ACTIVATION_HALTED)
        self.assertFalse(report_fq["can_proceed_to_physical_handoff"])

        # TV approval violation
        report_tv = self.engine.certify_physical_handoff(
            safety_overrides={"tv_approval_prohibition": False}
        )
        self.assertEqual(report_tv["verdict"], NO_GO_ACTIVATION_HALTED)

        # POCO sovereign bypass
        report_poco = self.engine.certify_physical_handoff(
            safety_overrides={"poco_sovereign_approval": False}
        )
        self.assertEqual(report_poco["verdict"], NO_GO_ACTIVATION_HALTED)

        # Critical hardware root key challenge failure
        report_rk = self.engine.certify_physical_handoff(
            physical_overrides={"poco_hardware_root_key_challenge": "FAIL"}
        )
        self.assertEqual(report_rk["verdict"], NO_GO_ACTIVATION_HALTED)

    def test_30_operator_handoff_package_generation(self):
        """30. Operator handoff package generation with complete sections and SHA-256 digest."""
        pkg = self.engine.generate_operator_handoff_package()
        self.assertIsInstance(pkg, dict)
        self.assertIn("package_id", pkg)
        self.assertIn("certification_report", pkg)
        self.assertIn("component_inventory", pkg)
        self.assertIn("test_evidence", pkg)
        self.assertIn("safety_invariants", pkg)
        self.assertIn("physical_prerequisites", pkg)
        self.assertIn("operator_checklist", pkg)
        self.assertIn("rollback_procedure", pkg)
        self.assertIn("stop_conditions", pkg)
        self.assertIn("known_limitations", pkg)
        self.assertIn("required_operator_actions", pkg)
        self.assertIn("package_digest", pkg)
        self.assertEqual(len(pkg["package_digest"]), 64)

        # Persistence gate requiring operator approval
        with self.assertRaises(PermissionError):
            self.engine.persist_handoff_certification(pkg["certification_report"], pkg, operator_approved=False)

        persisted = self.engine.persist_handoff_certification(
            pkg["certification_report"], pkg, operator_approved=True
        )
        self.assertEqual(persisted["status"], "PERSISTED")
        self.assertIn("certification_id", persisted)

    def test_31_rollback_procedure_generation(self):
        """31. Rollback procedure generation: 6 sequential non-destructive rollback steps."""
        proc = self.engine.generate_rollback_procedure()
        self.assertEqual(proc["procedure_name"], "AADYA_LOCAL_ACTIVATION_EMERGENCY_ROLLBACK")
        self.assertEqual(len(proc["steps"]), 6)
        actions = [s["action"] for s in proc["steps"]]
        self.assertEqual(actions, [
            "HALT_ACTIVE_PROCESSES",
            "RELEASE_NETWORK_SOCKETS",
            "RESTORE_RECOVERY_VAULT_SNAPSHOT",
            "PURGE_VOLATILE_SHADOW_CHAMBER",
            "RESET_GIT_WORKING_TREE",
            "RESET_TV_SURFACE"
        ])

    def test_32_stop_conditions_generation(self):
        """32. Stop conditions generation: clear triggers for immediate abort."""
        stops = self.engine.generate_stop_conditions()
        self.assertEqual(len(stops), 6)
        triggers = [s["trigger"] for s in stops]
        self.assertIn("FINANCIAL_QUARANTINE_VIOLATION", triggers)
        self.assertIn("TV_APPROVAL_ATTEMPT", triggers)
        self.assertIn("POCO_SOVEREIGN_BYPASS", triggers)
        self.assertIn("RAM_EXHAUSTION", triggers)
        self.assertIn("AUDIT_CHAIN_CORRUPTION", triggers)
        self.assertIn("VOICE_MUTEX_COLLISION", triggers)

    def test_33_known_limitations_generation(self):
        """33. Known limitations generation: documented bounds and constraints."""
        limits = self.engine.generate_known_limitations()
        self.assertGreaterEqual(len(limits), 5)
        items = [l["item"] for l in limits]
        self.assertIn("Dimensity 810 RAM Boundary", items)
        self.assertIn("TV Read-Only Control Limit", items)
        self.assertIn("Single-Speaker Voice Mutex", items)
        self.assertIn("Cloud Compute Network Isolation", items)
        self.assertIn("CHRONOS Cloud Billing Guard", items)

    def test_34_backward_compatibility_with_waves_1_to_14(self):
        """34. Backward compatibility with Waves 1–14 APIs and Crown-0 attributes."""
        aadya_inst = AadyaCrownZero(db_path=self.db_path)
        self.assertTrue(hasattr(aadya_inst, "memory_tiers"))
        self.assertTrue(hasattr(aadya_inst, "consolidation"))
        self.assertTrue(hasattr(aadya_inst, "future_radar_v2"))
        self.assertTrue(hasattr(aadya_inst, "focus_shield"))
        self.assertTrue(hasattr(aadya_inst, "decision_shadowing"))
        self.assertTrue(hasattr(aadya_inst, "voice_registers"))
        self.assertTrue(hasattr(aadya_inst, "sovereign"))
        self.assertTrue(hasattr(aadya_inst, "soul_file"))
        self.assertTrue(hasattr(aadya_inst, "ambient_vigil"))
        self.assertTrue(hasattr(aadya_inst, "identity_lock"))
        self.assertTrue(hasattr(aadya_inst, "topology_rewire"))
        self.assertTrue(hasattr(aadya_inst, "voice_isolate"))
        self.assertTrue(hasattr(aadya_inst, "visia_bio"))
        self.assertTrue(hasattr(aadya_inst, "mirror_trace"))
        self.assertTrue(hasattr(aadya_inst, "aegis_vow"))
        self.assertTrue(hasattr(aadya_inst, "shadow_chamber"))
        self.assertTrue(hasattr(aadya_inst, "panoptes_crown"))
        self.assertTrue(hasattr(aadya_inst, "exocortex"))
        self.assertTrue(hasattr(aadya_inst, "activation_runbook"))
        self.assertTrue(hasattr(aadya_inst, "activation_execution"))
        self.assertTrue(hasattr(aadya_inst, "handoff_certification"))

        # Verify delegation method
        report = aadya_inst.certify_physical_handoff()
        self.assertEqual(report["verdict"], READY_FOR_PHYSICAL_HANDOFF)

    def test_35_backward_compatibility_with_stage_1_to_15(self):
        """35. Backward compatibility with Stages 1–15 APIs and AadyaCertificationEngine."""
        stage14_engine = AadyaCertificationEngine(db_path=self.db_path)
        self.assertTrue(hasattr(stage14_engine, "certify_local_activation_readiness"))
        self.assertTrue(hasattr(stage14_engine, "evaluate_operator_go_no_go_decision"))
        self.assertTrue(hasattr(stage14_engine, "certify_physical_handoff"))
        self.assertTrue(hasattr(stage14_engine, "generate_operator_handoff_package"))

        # Also alias AadyaSystemCertificationEngine
        self.assertEqual(AadyaSystemCertificationEngine, AadyaPhysicalHandoffCertificationEngine)

    def test_36_no_real_activation_execution(self):
        """36. No real activation execution: absolute execution dry-run boundary."""
        report = self.engine.certify_physical_handoff()
        self.assertTrue(report["execution_boundary"]["dry_run_only"])
        self.assertFalse(report["execution_boundary"]["real_activation_executed"])
        self.assertFalse(report["execution_boundary"]["servers_started"])
        self.assertFalse(report["execution_boundary"]["fire_tv_connected"])
        self.assertFalse(report["execution_boundary"]["apks_installed"])
        self.assertFalse(report["execution_boundary"]["physical_voice_trials_run"])

        pkg = self.engine.generate_operator_handoff_package(report)
        self.assertTrue(pkg["execution_boundary"]["dry_run_only"])
        self.assertFalse(pkg["execution_boundary"]["real_activation_executed"])


if __name__ == "__main__":
    unittest.main()
