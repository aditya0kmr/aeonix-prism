"""
Tests for AADYA PRIME Wave 4: Decision Shadowing & Opportunity Synthesis.
Strict source: Agents-That-Are-Important-1.pdf, Section 8.1, Upgrade Pillar 4.

Covers all 26 required test cases:
1. Academic research decision intake
2. Forensic case decision intake
3. Software workflow decision intake
4. Schedule commitment intake
5. Active project cross-link creation
6. Research topic cross-link creation
7. Forensic case cross-link creation
8. Software workflow cross-link creation
9. Future Radar deadline cross-link creation
10. Future Radar micro-target cross-link creation
11. Schedule collision detection
12. Fatigue-induced mistake risk detection
13. Suspicious-link flagging
14. HISTORIAN precedent integration
15. Risk register generation
16. Alternative interpretation generation
17. Confidence scoring
18. Evidence reference integrity
19. Digest-bound audit event
20. TV-safe output validation
21. Financial quarantine
22. Atomic transaction rollback
23. Initialization failure
24. Degraded-state handling
25. Backward compatibility with Waves 1–3
26. Backward compatibility with Stage 1–15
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
from core.aadya_decision_shadowing import (
    AadyaDecisionShadowing,
    CrossLinkTargetType,
    DecisionDomain,
    RiskCategory,
    RiskSeverity,
)
from core.db import init_database, query_db


class TestAadyaWave4DecisionShadowing(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_vault_wave4.db")
        init_database(self.db_path)
        self.aadya = AadyaCrownZero(db_path=self.db_path)
        self.engine = self.aadya.decision_shadowing
        self.assertIsNotNone(self.engine)

    def tearDown(self):
        self.temp_dir.cleanup()

    # 1. Academic research decision intake
    def test_01_academic_research_decision_intake(self):
        dec = self.aadya.shadow_decision(
            domain=DecisionDomain.ACADEMIC,
            title="Literature Review Architecture",
            decision_summary="Compare transformer vs state-space architectures across 40 papers",
            context_data={"chapter": "Chapter 2", "field": "Cognitive AI"}
        )
        self.assertEqual(dec["domain"], "ACADEMIC")
        self.assertIn("dec_", dec["id"])
        self.assertEqual(dec["status"], "SHADOWED")
        self.assertEqual(len(dec["sha256_digest"]), 64)

    # 2. Forensic case decision intake
    def test_02_forensic_case_decision_intake(self):
        dec = self.aadya.shadow_decision(
            domain=DecisionDomain.FORENSIC,
            title="Evidence Custody Handoff",
            decision_summary="Relocate gateway packet capture artifact to sovereign vault",
            context_data={"evidence_id": "ev_pcap_882", "sha256": "abc12345"}
        )
        self.assertEqual(dec["domain"], "FORENSIC")
        self.assertIn("ev_pcap_882", json.dumps(dec["context"]))

    # 3. Software workflow decision intake
    def test_03_software_workflow_decision_intake(self):
        dec = self.aadya.shadow_decision(
            domain=DecisionDomain.SOFTWARE,
            title="Core Routing Refactor",
            decision_summary="Migrate HTTP dispatch routes to asynchronous Starlette event loop",
            context_data={"branch": "feature/async-routes", "files_impacted": 8}
        )
        self.assertEqual(dec["domain"], "SOFTWARE")
        self.assertEqual(dec["title"], "Core Routing Refactor")

    # 4. Schedule commitment intake
    def test_04_schedule_commitment_intake(self):
        now = time.time()
        dec = self.aadya.shadow_decision(
            domain=DecisionDomain.SCHEDULE,
            title="Deep Work Window: Kernel Optimization",
            decision_summary="Lock 180 minute focus block for Termux memory profiling",
            proposed_epoch=now + 3600.0,
            estimated_duration_minutes=180.0
        )
        self.assertEqual(dec["domain"], "SCHEDULE")
        self.assertEqual(dec["estimated_duration_minutes"], 180.0)

    # 5. Active project cross-link creation
    def test_05_active_project_cross_link_creation(self):
        dec = self.aadya.shadow_decision(
            domain=DecisionDomain.SOFTWARE,
            title="Telemetry Protocol Upgrade",
            decision_summary="Upgrade telemetry wire format to Protobuf"
        )
        link = self.aadya.create_decision_cross_link(
            decision_id=dec["id"],
            target_type=CrossLinkTargetType.PROJECT,
            target_id="proj_aeonix_core",
            relationship="IMPACTS"
        )
        self.assertEqual(link["target_type"], "PROJECT")
        self.assertEqual(link["relationship"], "IMPACTS")
        self.assertTrue(link["is_resolved"])

    # 6. Research topic cross-link creation
    def test_06_research_topic_cross_link_creation(self):
        dec = self.aadya.shadow_decision(
            domain=DecisionDomain.ACADEMIC,
            title="Attention Decay Modeling",
            decision_summary="Formulate exponential decay curve for memory consolidation"
        )
        link = self.aadya.create_decision_cross_link(
            decision_id=dec["id"],
            target_type=CrossLinkTargetType.RESEARCH_TOPIC,
            target_id="topic_memory_consolidation",
            relationship="REFINES"
        )
        self.assertEqual(link["target_type"], "RESEARCH_TOPIC")
        self.assertEqual(link["target_id"], "topic_memory_consolidation")

    # 7. Forensic case cross-link creation
    def test_07_forensic_case_cross_link_creation(self):
        dec = self.aadya.shadow_decision(
            domain=DecisionDomain.FORENSIC,
            title="Artifact Timeline Reconstruction",
            decision_summary="Reconstruct event timeline from journal logs"
        )
        link = self.aadya.create_decision_cross_link(
            decision_id=dec["id"],
            target_type=CrossLinkTargetType.FORENSIC_CASE,
            target_id="case_intrusion_2026_01",
            relationship="DEPENDS_ON"
        )
        self.assertEqual(link["target_type"], "FORENSIC_CASE")
        self.assertIn("xlink_", link["link_id"])

    # 8. Software workflow cross-link creation
    def test_08_software_workflow_cross_link_creation(self):
        dec = self.aadya.shadow_decision(
            domain=DecisionDomain.SOFTWARE,
            title="CI Regression Gate",
            decision_summary="Enforce zero-skip rule in pre-push hook"
        )
        link = self.aadya.create_decision_cross_link(
            decision_id=dec["id"],
            target_type=CrossLinkTargetType.SOFTWARE_WORKFLOW,
            target_id="wf_ci_verification",
            relationship="PRECEDES"
        )
        self.assertEqual(link["target_type"], "SOFTWARE_WORKFLOW")

    # 9. Future Radar deadline cross-link creation
    def test_09_future_radar_deadline_cross_link_creation(self):
        dl = self.aadya.ingest_deadline(
            title="Dissertation Chapter 3 Draft",
            category="DISSERTATION_CHAPTER",
            target_epoch=time.time() + (30 * 86400)
        )
        dec = self.aadya.shadow_decision(
            domain=DecisionDomain.ACADEMIC,
            title="Methodology Review Strategy",
            decision_summary="Finalize experimental setup section"
        )
        link = self.aadya.create_decision_cross_link(
            decision_id=dec["id"],
            target_type=CrossLinkTargetType.RADAR_DEADLINE,
            target_id=dl["id"],
            relationship="IMPACTS"
        )
        self.assertEqual(link["target_type"], "RADAR_DEADLINE")
        self.assertTrue(link["is_resolved"])

    # 10. Future Radar micro-target cross-link creation
    def test_10_future_radar_micro_target_cross_link_creation(self):
        dl = self.aadya.ingest_deadline(
            title="Project Milestone Alpha",
            category="PROJECT_DEADLINE",
            target_epoch=time.time() + (7 * 86400)
        )
        rev = self.aadya.generate_reverse_plan(dl["id"])
        target_id = rev["targets"][0]["id"]

        dec = self.aadya.shadow_decision(
            domain=DecisionDomain.SOFTWARE,
            title="Micro-target Implementation Choice",
            decision_summary="Choose SQLite over JSON flat file"
        )
        link = self.aadya.create_decision_cross_link(
            decision_id=dec["id"],
            target_type=CrossLinkTargetType.RADAR_TARGET,
            target_id=target_id,
            relationship="RELATES_TO"
        )
        self.assertEqual(link["target_type"], "RADAR_TARGET")
        self.assertTrue(link["is_resolved"])

    # 11. Schedule collision detection
    def test_11_schedule_collision_detection(self):
        # Create a deadline with micro-targets
        dl = self.aadya.ingest_deadline(
            title="Compiler Exam",
            category="EXAM_SCHEDULE",
            target_epoch=time.time() + (2 * 86400)
        )
        self.aadya.generate_reverse_plan(dl["id"])

        # Propose a decision scheduled right on the target day
        now = time.time()
        dec = self.aadya.shadow_decision(
            domain=DecisionDomain.SCHEDULE,
            title="Urgent Hackathon Sprint",
            decision_summary="All-day codeathon with team",
            proposed_epoch=now + 86400,
            estimated_duration_minutes=360.0
        )
        premortem = self.aadya.run_premortem(dec["id"])
        self.assertTrue(len(premortem["schedule_collisions"]) >= 1)
        collision_categories = [r["category"] for r in premortem["risk_register"]]
        self.assertIn(RiskCategory.SCHEDULE_COLLISION.value, collision_categories)

    # 12. Fatigue-induced mistake risk detection
    def test_12_fatigue_induced_mistake_risk_detection(self):
        dec = self.aadya.shadow_decision(
            domain=DecisionDomain.SOFTWARE,
            title="Production Database Migration",
            decision_summary="Run irreversible table schema migration scripts"
        )
        # Simulate running pre-mortem at 03:00 AM after 110m session
        premortem = self.aadya.run_premortem(
            dec["id"],
            runtime_context={"local_hour": 3, "session_duration_minutes": 110.0}
        )
        self.assertTrue(len(premortem["fatigue_risks"]) >= 1)
        categories = [r["category"] for r in premortem["risk_register"]]
        self.assertIn(RiskCategory.FATIGUE_INDUCED_MISTAKE.value, categories)
        self.assertIn("DEFER", premortem["recommended_action"])

    # 13. Suspicious-link flagging
    def test_13_suspicious_link_flagging(self):
        dec = self.aadya.shadow_decision(
            domain=DecisionDomain.SOFTWARE,
            title="External Webhook Integration",
            decision_summary="Send telemetry logs to http://192.168.1.150/relay and https://webhook.site/test",
            context_data={"url": "http://ngrok.io/tunnel"}
        )
        premortem = self.aadya.run_premortem(dec["id"])
        self.assertTrue(len(premortem["suspicious_links"]) >= 1)
        categories = [r["category"] for r in premortem["risk_register"]]
        self.assertIn(RiskCategory.SUSPICIOUS_LINK.value, categories)
        self.assertEqual(premortem["recommended_action"], "HALT_AND_QUARANTINE")

    # 14. HISTORIAN precedent integration
    def test_14_historian_precedent_integration(self):
        # Decisions with keywords like 'refactor' or 'evidence' match real HISTORIAN precedents
        dec = self.aadya.shadow_decision(
            domain=DecisionDomain.SOFTWARE,
            title="Major Codebase Refactor",
            decision_summary="Perform deep architectural refactor across core modules"
        )
        premortem = self.aadya.run_premortem(
            dec["id"],
            runtime_context={"local_hour": 3}
        )
        self.assertTrue(len(premortem["precedents"]) >= 1)
        keys = [p["precedent_key"] for p in premortem["precedents"]]
        self.assertIn("prec_software_midnight_commit", keys)

    # 15. Risk register generation
    def test_15_risk_register_generation(self):
        dec = self.aadya.shadow_decision(
            domain=DecisionDomain.SOFTWARE,
            title="Unverified Fast Deploy",
            decision_summary="Deploy directly without running test suite",
            context_data={"webhook": "http://webhook.site/abc"}
        )
        premortem = self.aadya.run_premortem(
            dec["id"],
            runtime_context={"local_hour": 2, "session_duration_minutes": 100.0}
        )
        rr = premortem["risk_register"]
        self.assertTrue(len(rr) >= 2)
        for r in rr:
            self.assertIn("risk_id", r)
            self.assertIn("severity", r)
            self.assertIn("description", r)
            self.assertIn("mitigation", r)

    # 16. Alternative interpretation generation
    def test_16_alternative_interpretation_generation(self):
        dec = self.aadya.shadow_decision(
            domain=DecisionDomain.ACADEMIC,
            title="Dissertation Chapter Submission",
            decision_summary="Submit full 80-page draft in one push"
        )
        premortem = self.aadya.run_premortem(dec["id"])
        alts = premortem["alternative_interpretations"]
        self.assertTrue(len(alts) >= 1)
        self.assertIsInstance(alts[0], str)

    # 17. Confidence scoring
    def test_17_confidence_scoring(self):
        # Clean benign decision: high confidence
        dec = self.aadya.shadow_decision(
            domain=DecisionDomain.ACADEMIC,
            title="Morning Note Review",
            decision_summary="Read consolidated summary notes for 20 minutes"
        )
        premortem = self.aadya.run_premortem(
            dec["id"],
            runtime_context={"local_hour": 10, "session_duration_minutes": 15.0}
        )
        self.assertGreaterEqual(premortem["confidence"], 0.8)
        self.assertLessEqual(premortem["uncertainty_score"], 0.2)
        self.assertEqual(round(premortem["confidence"] + premortem["uncertainty_score"], 2), 1.0)

    # 18. Evidence reference integrity
    def test_18_evidence_reference_integrity(self):
        dec = self.aadya.shadow_decision(
            domain=DecisionDomain.FORENSIC,
            title="Evidence Vault Sync",
            decision_summary="Sync forensic packet capture artifacts to archival tape"
        )
        premortem = self.aadya.run_premortem(dec["id"])
        for p in premortem["precedents"]:
            self.assertTrue(p["confidence"] > 0)
            self.assertIn("hist_", p["precedent_id"])
            self.assertTrue(len(p["provenance_mitigation"]) > 0)

    # 19. Digest-bound audit event
    def test_19_digest_bound_audit_event(self):
        dec = self.aadya.shadow_decision(
            domain=DecisionDomain.SOFTWARE,
            title="Provenance Audit Trial",
            decision_summary="Ensure every pre-mortem finding logs a SHA-256 bound audit event"
        )
        premortem = self.aadya.run_premortem(dec["id"])
        self.assertEqual(len(premortem["sha256_digest"]), 64)

        audit_rows = query_db(
            "SELECT action, target, details_json FROM audit_log WHERE target = ?",
            (premortem["analysis_id"],),
            db_path=self.db_path
        )
        self.assertTrue(len(audit_rows) >= 1)
        details = json.loads(audit_rows[0][2])
        self.assertEqual(details["sha256_digest"], premortem["sha256_digest"])

    # 20. TV-safe output validation
    def test_20_tv_safe_output_validation(self):
        dec = self.aadya.shadow_decision(
            domain=DecisionDomain.SOFTWARE,
            title="Internal Kernel Build",
            decision_summary="Compile custom Linux kernel headers"
        )
        premortem = self.aadya.run_premortem(dec["id"])
        tv_payload = self.aadya.sanitize_decision_shadowing_for_tv_export(premortem)
        self.assertTrue(tv_payload["tv_safe"])
        self.assertIn("confidence", tv_payload)
        self.assertIn("recommended_action", tv_payload)

    # 21. Financial quarantine
    def test_21_financial_quarantine(self):
        with self.assertRaises(ValueError) as ctx:
            self.aadya.shadow_decision(
                domain=DecisionDomain.SOFTWARE,
                title="Purchase Cloud Credits",
                decision_summary="Execute payment for API token refill",
                context_data={"amount": 500}
            )
        self.assertIn("FINANCIAL_QUARANTINE_TRIGGERED", str(ctx.exception))

    # 22. Atomic transaction rollback
    def test_22_atomic_transaction_rollback(self):
        # Attempting to cross-link to a non-existent decision must raise ValueError and not leave dangling records
        with self.assertRaises(ValueError):
            self.aadya.create_decision_cross_link(
                decision_id="non_existent_decision_id",
                target_type=CrossLinkTargetType.PROJECT,
                target_id="proj_xyz"
            )
        links = query_db(
            "SELECT COUNT(*) FROM aadya_decision_cross_links WHERE decision_id = 'non_existent_decision_id'",
            db_path=self.db_path
        )
        self.assertEqual(links[0][0], 0)

    # 23. Initialization failure
    def test_23_initialization_failure(self):
        bad_engine = AadyaDecisionShadowing(db_path="/proc/illegal_shadow_path")
        self.assertFalse(bad_engine.is_initialized)
        self.assertEqual(bad_engine.initialization_status, "INITIALIZATION_FAILED")
        with self.assertRaises(RuntimeError):
            bad_engine.shadow_decision(
                domain="SOFTWARE",
                title="Fail Test",
                decision_summary="Will not record"
            )

    # 24. Degraded-state handling
    def test_24_degraded_state_handling(self):
        self.engine.set_historian_connection(False)
        status = self.engine.get_historian_integration_status()
        self.assertEqual(status["status"], "DEGRADED")
        self.assertFalse(status["synced"])
        self.assertIn("error", status)

        # Pre-mortem should reject execution in degraded state rather than give false confidence
        dec = self.aadya.shadow_decision(
            domain=DecisionDomain.SOFTWARE,
            title="Degraded State Check",
            decision_summary="Testing fail-closed invariant"
        )
        with self.assertRaises(RuntimeError) as ctx:
            self.aadya.run_premortem(dec["id"])
        self.assertIn("HISTORIAN AZ-029 integration is unavailable", str(ctx.exception))

    # 25. Backward compatibility with Waves 1–3
    def test_25_backward_compatibility_with_waves_1_3(self):
        # Wave 1 memory
        mem = self.aadya.write_ephemeral("wave4_test", {"tier": "ephemeral"}, ttl_seconds=60)
        self.assertEqual(mem["tier"], "EPHEMERAL")

        # Wave 2 future radar
        dl = self.aadya.ingest_deadline(
            title="Wave 4 Milestone",
            category="PROJECT_DEADLINE",
            target_epoch=time.time() + 86400 * 10
        )
        self.assertIsNotNone(dl["id"])

        # Wave 3 focus shield
        sess = self.aadya.start_focus_session(focus_type="EXPLICIT_FOCUS")
        self.assertTrue(sess["is_active"])

    # 26. Backward compatibility with Stage 1–15
    def test_26_backward_compatibility_with_stage_1_15(self):
        # Stage 1 identity
        self.assertEqual(self.aadya.IDENTITY_ID, "AZ-001")
        self.assertEqual(self.aadya.RANK, "CROWN-0")

        # Stage 1 financial quarantine
        with self.assertRaises(FinancialQuarantineViolationError):
            self.aadya.enforce_financial_quarantine(FinancialActionType.PAYMENT, {"amount": 50})

        # Stage 1 staging check
        staged = self.aadya.stage_privileged_change("config_tier", {"mode": "strict"})
        self.assertEqual(staged["status"], "staged")


if __name__ == "__main__":
    unittest.main()
