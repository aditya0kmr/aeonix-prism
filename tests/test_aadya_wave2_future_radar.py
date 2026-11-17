"""
Test Suite for AADYA PRIME Wave 2 — Future Radar v2 Adaptive Back-Planning
Governing Canon: Agents-That-Are-Important-1.pdf, Section 8.1 (Upgrade Pillar 2), Section 8.2

Verifies:
1. Exam deadline ingestion
2. Dissertation chapter ingestion
3. Project deadline ingestion
4. Recurring commitment ingestion
5. Reverse milestone generation
6. Daily micro-target generation
7. Dependency preservation
8. Critical-path preservation
9. Schedule shift detection
10. Workload rebalancing
11. Completed work preservation
12. Duplicate target prevention
13. CHRONOS integration
14. KAIROS integration
15. Morning VOX briefing generation
16. Fire TV Command Deck layout intent
17. Sub-50 ms briefing generation measurement
18. TV-safe payload validation
19. Financial quarantine
20. Digest-bound audit event
21. Atomic transaction rollback
22. Initialization failure
23. Degraded-state handling
24. Backward compatibility with Wave 1 and Stage 1–15
"""

import os
import sqlite3
import tempfile
import time
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from core.aadya import (
    AadyaCrownZero,
    FinancialActionType,
    FinancialQuarantineViolationError
)
from core.aadya_future_radar_v2 import (
    AadyaFutureRadarV2,
    DeadlineCategory,
    TargetStatus
)
from core.db import init_database, query_db, verify_audit_chain


class TestAadyaWave2FutureRadar(unittest.TestCase):

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.test_db = os.path.join(self.tmp_dir.name, "test_radar_vault.db")
        init_database(self.test_db)
        self.aadya = AadyaCrownZero(db_path=self.test_db)

    def tearDown(self):
        self.tmp_dir.cleanup()

    # -------------------------------------------------------------------------
    # 1. EXAM DEADLINE INGESTION
    # -------------------------------------------------------------------------
    def test_01_exam_deadline_ingestion(self):
        """Validates academic exam schedule ingestion with critical path tags and digest."""
        target_epoch = time.time() + (14 * 86400.0)  # 14 days out
        dl = self.aadya.ingest_deadline(
            category=DeadlineCategory.EXAM_SCHEDULE,
            title="Advanced Cryptography Final Exam",
            target_epoch=target_epoch,
            description="Covers zero-knowledge proofs and elliptic curves",
            estimated_workload_hours=20.0,
            critical_path_tags=["exam_final", "crypto_core"],
            provenance_tag="[Syllabus: Semester 5 Cryptography]"
        )
        self.assertEqual(dl["category"], DeadlineCategory.EXAM_SCHEDULE.value)
        self.assertEqual(dl["title"], "Advanced Cryptography Final Exam")
        self.assertEqual(dl["status"], "PENDING")
        self.assertEqual(len(dl["digest"]), 64)
        self.assertEqual(dl["estimated_workload_hours"], 20.0)

    # -------------------------------------------------------------------------
    # 2. DISSERTATION CHAPTER INGESTION
    # -------------------------------------------------------------------------
    def test_02_dissertation_chapter_ingestion(self):
        """Validates dissertation chapter deadline ingestion and provenance recording."""
        target_epoch = time.time() + (30 * 86400.0)
        dl = self.aadya.ingest_deadline(
            category=DeadlineCategory.DISSERTATION_CHAPTER,
            title="Dissertation Chapter 3: Sovereign Mesh Telemetry",
            target_epoch=target_epoch,
            estimated_workload_hours=45.0,
            provenance_tag="[Thesis: Master Timeline]"
        )
        self.assertEqual(dl["category"], DeadlineCategory.DISSERTATION_CHAPTER.value)
        self.assertIn("Thesis", dl["provenance_tag"])

    # -------------------------------------------------------------------------
    # 3. PROJECT DEADLINE INGESTION
    # -------------------------------------------------------------------------
    def test_03_project_deadline_ingestion(self):
        """Validates software project milestone deadline ingestion and audit log recording."""
        target_epoch = time.time() + (7 * 86400.0)
        dl = self.aadya.ingest_deadline(
            category=DeadlineCategory.PROJECT_DEADLINE,
            title="PRISM Living Observatory Beta Release",
            target_epoch=target_epoch,
            estimated_workload_hours=15.0
        )
        self.assertEqual(dl["category"], DeadlineCategory.PROJECT_DEADLINE.value)

        # Audit log event check
        events = query_db("SELECT * FROM audit_log WHERE target = ?;", (dl["id"],), db_path=self.test_db)
        self.assertTrue(len(events) >= 1)
        self.assertEqual(events[0]["action"], "DEADLINE_INGESTED")

    # -------------------------------------------------------------------------
    # 4. RECURRING COMMITMENT INGESTION
    # -------------------------------------------------------------------------
    def test_04_recurring_commitment_ingestion(self):
        """Validates recurring weekly or monthly commitment ingestion."""
        target_epoch = time.time() + (5 * 86400.0)
        dl = self.aadya.ingest_deadline(
            category=DeadlineCategory.RECURRING_COMMITMENT,
            title="Weekly Thesis Advisor Consultation",
            target_epoch=target_epoch,
            estimated_workload_hours=3.0
        )
        self.assertEqual(dl["category"], DeadlineCategory.RECURRING_COMMITMENT.value)

    # -------------------------------------------------------------------------
    # 5. REVERSE MILESTONE GENERATION
    # -------------------------------------------------------------------------
    def test_05_reverse_milestone_generation(self):
        """Validates decomposition of deadline into sequential reverse milestones."""
        target_epoch = time.time() + (10 * 86400.0)
        dl = self.aadya.ingest_deadline(
            category=DeadlineCategory.EXAM_SCHEDULE,
            title="Distributed Systems Exam",
            target_epoch=target_epoch,
            estimated_workload_hours=20.0
        )

        plan = self.aadya.generate_reverse_plan(dl["id"])
        self.assertEqual(plan["status"], "PLAN_GENERATED")
        self.assertEqual(plan["milestones_count"], 3)

        # Milestones in DB
        milestones = query_db("""
            SELECT * FROM aadya_future_milestones WHERE deadline_id = ?
            ORDER BY sequence_order ASC;
        """, (dl["id"],), db_path=self.test_db)
        self.assertEqual(len(milestones), 3)
        self.assertEqual(milestones[0]["sequence_order"], 1)
        self.assertEqual(milestones[2]["sequence_order"], 3)

    # -------------------------------------------------------------------------
    # 6. DAILY MICRO-TARGET GENERATION
    # -------------------------------------------------------------------------
    def test_06_daily_micro_target_generation(self):
        """Validates generation of daily micro-targets mapped across calendar dates."""
        target_epoch = time.time() + (6 * 86400.0)  # 6 days
        dl = self.aadya.ingest_deadline(
            category=DeadlineCategory.EXAM_SCHEDULE,
            title="Operating Systems Exam",
            target_epoch=target_epoch,
            estimated_workload_hours=12.0
        )
        plan = self.aadya.generate_reverse_plan(dl["id"])
        targets = plan["targets"]
        self.assertGreaterEqual(len(targets), 5)
        for t in targets:
            self.assertGreater(t["workload_minutes"], 0)
            self.assertIn("target_date", t)

    # -------------------------------------------------------------------------
    # 7. DEPENDENCY PRESERVATION
    # -------------------------------------------------------------------------
    def test_07_dependency_preservation(self):
        """Validates that sequential daily micro-targets maintain prerequisite dependencies."""
        target_epoch = time.time() + (5 * 86400.0)
        dl = self.aadya.ingest_deadline(
            category=DeadlineCategory.PROJECT_DEADLINE,
            title="Network Security Lab",
            target_epoch=target_epoch,
            estimated_workload_hours=10.0
        )
        plan = self.aadya.generate_reverse_plan(dl["id"])
        targets = plan["targets"]

        # Day 2 target must have Day 1 target in prerequisites
        self.assertEqual(len(targets[0]["prerequisites"]), 0)  # First target has no prerequisite
        self.assertIn(targets[0]["id"], targets[1]["prerequisites"])

    # -------------------------------------------------------------------------
    # 8. CRITICAL-PATH PRESERVATION
    # -------------------------------------------------------------------------
    def test_08_critical_path_preservation(self):
        """Validates that target dates strictly advance forward along the critical path."""
        target_epoch = time.time() + (5 * 86400.0)
        dl = self.aadya.ingest_deadline(
            category=DeadlineCategory.DISSERTATION_CHAPTER,
            title="Empirical Results Analysis",
            target_epoch=target_epoch,
            estimated_workload_hours=15.0
        )
        plan = self.aadya.generate_reverse_plan(dl["id"])
        dates = [t["target_date"] for t in plan["targets"]]
        # Dates must be monotonically non-decreasing
        for i in range(len(dates) - 1):
            self.assertLessEqual(dates[i], dates[i + 1])

    # -------------------------------------------------------------------------
    # 9. SCHEDULE SHIFT DETECTION
    # -------------------------------------------------------------------------
    def test_09_schedule_shift_detection(self):
        """Validates schedule shift detection and rebalance logging."""
        target_epoch = time.time() + (7 * 86400.0)
        dl = self.aadya.ingest_deadline(
            category=DeadlineCategory.EXAM_SCHEDULE,
            title="Machine Learning Exam",
            target_epoch=target_epoch,
            estimated_workload_hours=14.0
        )
        self.aadya.generate_reverse_plan(dl["id"])

        # Detect schedule delay
        res = self.aadya.rebalance_schedule(dl["id"], reason="Missed study session due to travel", shift_days=1)
        self.assertEqual(res["status"], "REBALANCED")
        self.assertGreater(res["rebalanced_count"], 0)
        self.assertIn("rebalance_id", res)

    # -------------------------------------------------------------------------
    # 10. WORKLOAD REBALANCING
    # -------------------------------------------------------------------------
    def test_10_workload_rebalancing(self):
        """Validates that uncompleted workload dates are updated with incremented generation."""
        target_epoch = time.time() + (5 * 86400.0)
        dl = self.aadya.ingest_deadline(
            category=DeadlineCategory.PROJECT_DEADLINE,
            title="Backend Performance Optimization",
            target_epoch=target_epoch,
            estimated_workload_hours=10.0
        )
        self.aadya.generate_reverse_plan(dl["id"])

        self.aadya.rebalance_schedule(dl["id"], shift_days=2)
        targets = self.aadya.list_micro_targets(deadline_id=dl["id"])
        # All uncompleted targets should now have rebalance_generation >= 1
        for t in targets:
            self.assertGreaterEqual(t["rebalance_generation"], 1)

    # -------------------------------------------------------------------------
    # 11. COMPLETED WORK PRESERVATION
    # -------------------------------------------------------------------------
    def test_11_completed_work_preservation(self):
        """Validates that completed targets are never uncompleted or shifted during rebalancing."""
        target_epoch = time.time() + (5 * 86400.0)
        dl = self.aadya.ingest_deadline(
            category=DeadlineCategory.EXAM_SCHEDULE,
            title="Software Architecture Exam",
            target_epoch=target_epoch,
            estimated_workload_hours=10.0
        )
        plan = self.aadya.generate_reverse_plan(dl["id"])
        first_target_id = plan["targets"][0]["id"]

        # Mark first target completed
        self.aadya.complete_micro_target(first_target_id)

        # Run rebalance
        res = self.aadya.rebalance_schedule(dl["id"], shift_days=1)
        self.assertEqual(res["preserved_completed_count"], 1)

        # Verify target is still completed
        targets = self.aadya.list_micro_targets(deadline_id=dl["id"])
        target_map = {t["id"]: t for t in targets}
        self.assertTrue(target_map[first_target_id]["is_completed"])
        # Completed target rebalance_generation should remain 0
        self.assertEqual(target_map[first_target_id]["rebalance_generation"], 0)

    # -------------------------------------------------------------------------
    # 12. DUPLICATE TARGET PREVENTION
    # -------------------------------------------------------------------------
    def test_12_duplicate_target_prevention(self):
        """Validates that repeated calls to generate_reverse_plan do not duplicate targets."""
        target_epoch = time.time() + (5 * 86400.0)
        dl = self.aadya.ingest_deadline(
            category=DeadlineCategory.EXAM_SCHEDULE,
            title="Database Internals",
            target_epoch=target_epoch,
            estimated_workload_hours=8.0
        )

        plan1 = self.aadya.generate_reverse_plan(dl["id"])
        count1 = plan1["micro_targets_count"]

        plan2 = self.aadya.generate_reverse_plan(dl["id"])
        self.assertEqual(plan2["status"], "EXISTING_PLAN_RETAINED")
        self.assertEqual(plan2["micro_targets_count"], count1)

        # Confirm exact count in database
        db_targets = self.aadya.list_micro_targets(deadline_id=dl["id"])
        self.assertEqual(len(db_targets), count1)

    # -------------------------------------------------------------------------
    # 13. CHRONOS INTEGRATION
    # -------------------------------------------------------------------------
    def test_13_chronos_integration(self):
        """Validates contract binding to CHRONOS AZ-015 routines."""
        status = self.aadya.get_chronos_integration_status()
        self.assertEqual(status["chronos_contract"], "AZ-015_TIME_AND_AUTOMATION")
        self.assertIn("is_integrated", status)
        self.assertEqual(status["sync_mode"], "NATIVE_CHRONOS_DISPATCH")

    # -------------------------------------------------------------------------
    # 14. KAIROS INTEGRATION
    # -------------------------------------------------------------------------
    def test_14_kairos_integration(self):
        """Validates contract binding to KAIROS AZ-032 focus window calculation."""
        windows = self.aadya.calculate_kairos_focus_windows()
        self.assertEqual(windows["kairos_contract"], "AZ-032_TIMING_AND_OPPORTUNITY")
        self.assertIn("focus_windows", windows)
        self.assertGreaterEqual(len(windows["focus_windows"]), 2)
        window_names = [w["window_name"] for w in windows["focus_windows"]]
        self.assertIn("Morning Peak Focus", window_names)

    # -------------------------------------------------------------------------
    # 15. MORNING VOX BRIEFING GENERATION
    # -------------------------------------------------------------------------
    def test_15_morning_vox_briefing_generation(self):
        """Validates generation of morning VOX spoken briefing transcript."""
        # Ingest a deadline and plan it
        target_epoch = time.time() + (3 * 86400.0)
        dl = self.aadya.ingest_deadline(
            category=DeadlineCategory.EXAM_SCHEDULE,
            title="Compilers Exam",
            target_epoch=target_epoch,
            estimated_workload_hours=6.0
        )
        self.aadya.generate_reverse_plan(dl["id"])

        payload = self.aadya.generate_radar_briefing_payload()
        self.assertIn("vox_speech_transcript", payload)
        self.assertTrue(payload["vox_speech_transcript"].startswith("Good morning Aadi"))

    # -------------------------------------------------------------------------
    # 16. FIRE TV COMMAND DECK LAYOUT INTENT
    # -------------------------------------------------------------------------
    def test_16_fire_tv_command_deck_layout_intent(self):
        """Validates Fire TV Command Deck layout intent structure and cards."""
        payload = self.aadya.generate_radar_briefing_payload()
        layout = payload["command_deck_layout"]
        self.assertEqual(layout["surface"], "PRISM_AURORA_COMMAND_DECK")
        self.assertEqual(layout["identity_id"], "AZ-001")
        self.assertIn("horizon seed", layout["visual_territory"])
        self.assertTrue(len(layout["cards"]) >= 2)
        card_types = [c["card_type"] for c in layout["cards"]]
        self.assertIn("FOCUS_RADAR_HERO", card_types)
        self.assertIn("UPCOMING_DEADLINES_SHELF", card_types)

    # -------------------------------------------------------------------------
    # 17. SUB-50 MS BRIEFING GENERATION MEASUREMENT
    # -------------------------------------------------------------------------
    def test_17_sub_50ms_briefing_generation_measurement(self):
        """
        Validates the sub-50 ms measured performance target for briefing generation.
        Treats 50 ms as a measured threshold, asserting latency across multiple runs.
        """
        # Warm-up run
        self.aadya.generate_radar_briefing_payload()

        # Measurement over 5 runs
        measured_times = []
        for _ in range(5):
            res = self.aadya.generate_radar_briefing_payload()
            measured_times.append(res["measured_render_latency_ms"])
            self.assertTrue(res["sub_50ms_target_met"])
            self.assertLess(res["measured_render_latency_ms"], 50.0)

        avg_time = sum(measured_times) / len(measured_times)
        # Verify measured average is well below 50 ms
        self.assertLess(avg_time, 50.0)

    # -------------------------------------------------------------------------
    # 18. TV-SAFE PAYLOAD VALIDATION
    # -------------------------------------------------------------------------
    def test_18_tv_safe_payload_validation(self):
        """Validates that briefing payload conforms strictly to TV_SAFE boundary."""
        payload = self.aadya.generate_radar_briefing_payload()
        self.assertTrue(payload["is_tv_safe"])
        self.assertTrue(payload["command_deck_layout"]["is_tv_safe"])
        # No sensitive fields
        self.assertNotIn("credentials", str(payload))
        self.assertNotIn("private_notes", str(payload))

    # -------------------------------------------------------------------------
    # 19. FINANCIAL QUARANTINE
    # -------------------------------------------------------------------------
    def test_19_financial_quarantine(self):
        """Validates that requests with financial keywords are permanently rejected."""
        financial_attempts = [
            ("Buy exam prep subscription", 25.0),
            ("Payment deadline for registration", 50.0),
            ("Transfer fees to university", 10.0),
            ("API credit purchase for research", 100.0)
        ]
        target_epoch = time.time() + (10 * 86400.0)
        for title, hours in financial_attempts:
            with self.subTest(title=title):
                with self.assertRaises(FinancialQuarantineViolationError):
                    self.aadya.ingest_deadline(
                        category=DeadlineCategory.EXAM_SCHEDULE,
                        title=title,
                        target_epoch=target_epoch,
                        estimated_workload_hours=hours
                    )

    # -------------------------------------------------------------------------
    # 20. DIGEST-BOUND AUDIT EVENT
    # -------------------------------------------------------------------------
    def test_20_digest_bound_audit_event(self):
        """Validates SHA-256 digest binding on all audit records and chain verification."""
        target_epoch = time.time() + (10 * 86400.0)
        dl = self.aadya.ingest_deadline(
            category=DeadlineCategory.EXAM_SCHEDULE,
            title="Formal Verification Exam",
            target_epoch=target_epoch
        )
        self.aadya.generate_reverse_plan(dl["id"])
        self.aadya.rebalance_schedule(dl["id"], reason="Shift test")

        # Verify audit chain integrity
        self.assertTrue(verify_audit_chain(self.test_db))

    # -------------------------------------------------------------------------
    # 21. ATOMIC TRANSACTION ROLLBACK
    # -------------------------------------------------------------------------
    def test_21_atomic_transaction_rollback(self):
        """Validates atomic rollback when reverse planning encounters an error."""
        target_epoch = time.time() + (10 * 86400.0)
        dl = self.aadya.ingest_deadline(
            category=DeadlineCategory.EXAM_SCHEDULE,
            title="Safe Plan Exam",
            target_epoch=target_epoch
        )

        with patch.object(
            self.aadya.future_radar_v2,
            "_compute_digest",
            side_effect=sqlite3.OperationalError("Simulated write error during plan generation")
        ):
            with self.assertRaises(sqlite3.OperationalError):
                self.aadya.generate_reverse_plan(dl["id"])

        # State should be completely clean: 0 milestones, 0 micro-targets
        milestones = query_db("SELECT COUNT(*) as cnt FROM aadya_future_milestones WHERE deadline_id = ?;", (dl["id"],), db_path=self.test_db)
        self.assertEqual(milestones[0]["cnt"], 0)
        targets = query_db("SELECT COUNT(*) as cnt FROM aadya_micro_targets WHERE deadline_id = ?;", (dl["id"],), db_path=self.test_db)
        self.assertEqual(targets[0]["cnt"], 0)

    # -------------------------------------------------------------------------
    # 22. INITIALIZATION FAILURE
    # -------------------------------------------------------------------------
    def test_22_initialization_failure(self):
        """Validates that initialization against invalid path enters degraded state cleanly."""
        corrupt_radar = AadyaFutureRadarV2(db_path="/proc/illegal_path/vault.db")
        self.assertFalse(corrupt_radar.is_initialized)
        self.assertEqual(corrupt_radar.initialization_status, "INITIALIZATION_FAILED")

    # -------------------------------------------------------------------------
    # 23. DEGRADED-STATE HANDLING
    # -------------------------------------------------------------------------
    def test_23_degraded_state_handling(self):
        """Validates that operations fail closed with RuntimeError when degraded."""
        corrupt_radar = AadyaFutureRadarV2(db_path="/proc/illegal_path/vault.db")
        with self.assertRaises(RuntimeError):
            corrupt_radar.ingest_deadline(DeadlineCategory.EXAM_SCHEDULE, "Fail", time.time() + 1000)
        with self.assertRaises(RuntimeError):
            corrupt_radar.generate_briefing_payload()

    # -------------------------------------------------------------------------
    # 24. BACKWARD COMPATIBILITY WITH WAVE 1 AND STAGES 1–15
    # -------------------------------------------------------------------------
    def test_24_backward_compatibility_with_wave1_and_stages(self):
        """Validates that Wave 1 three-tier memory and Stage 1–15 core APIs remain fully operational."""
        # Wave 1 memory write
        ephem = self.aadya.write_ephemeral("Active Session Query", {"focus": "Future Radar"})
        self.assertEqual(ephem["tier"], "EPHEMERAL")

        working = self.aadya.write_active_working("Core Study", "sprint", {"notes": "active"})
        self.assertEqual(working["tier"], "ACTIVE_WORKING")

        # Stage 1 staging
        staged = self.aadya.stage_privileged_change("agent_registry", {"action": "sync"})
        self.assertEqual(staged["status"], "staged")

        # Identity
        self.assertEqual(self.aadya.IDENTITY_ID, "AZ-001")
        self.assertEqual(self.aadya.IDENTITY_NAME, "AADYA")


if __name__ == "__main__":
    unittest.main()
