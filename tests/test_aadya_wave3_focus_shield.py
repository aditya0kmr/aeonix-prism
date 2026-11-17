"""
Tests for AADYA PRIME Wave 3: Context-Aware Focus & Notification Shield.
Strict source: Agents-That-Are-Important-1.pdf, Section 8.1, Upgrade Pillar 3.

Covers all 24 required test cases:
1. Deep-study focus detection
2. Late-night Termux debugging detection
3. Explicit focus-mode activation
4. Explicit focus-mode cancellation
5. Low-priority notification hold
6. Urgent notification surfacing
7. Notification aggregation
8. Notification deduplication
9. Priority scoring
10. Calm batch digest generation
11. Hydration check-in
12. Rest check-in
13. Fatigue check-in
14. NUNTIA integration contract
15. SYMBIOTE integration contract
16. ECHO correction persistence
17. Digest-bound audit event
18. TV-safe payload validation
19. Financial quarantine
20. Atomic transaction rollback
21. Initialization failure
22. Degraded-state handling
23. Backward compatibility with Wave 1 and Wave 2
24. Backward compatibility with Stage 1–15
"""

import hashlib
import json
import os
import sqlite3
import tempfile
import time
import unittest

from core.aadya import AadyaCrownZero
from core.aadya_focus_shield import (
    AadyaFocusShield,
    EchoOverrideAction,
    FocusType,
    ObservationType,
    ShieldPriority,
    ShieldStatus,
)
from core.db import query_db, log_audit_event, verify_audit_chain


class TestAadyaWave3FocusShield(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_vault_wave3.db")
        from core.db import init_database
        init_database(self.db_path)
        self.aadya = AadyaCrownZero(db_path=self.db_path)
        self.shield = self.aadya.focus_shield
        self.assertIsNotNone(self.shield)

    def tearDown(self):
        self.temp_dir.cleanup()

    # 1. Deep-study focus detection
    def test_01_deep_study_focus_detection(self):
        signals = {
            "session_duration_minutes": 45.0,
            "active_window": "research_paper_reader",
            "command_intensity": 1.5,
            "local_hour": 14
        }
        res = self.shield.detect_focus_state(signals)
        self.assertTrue(res["focus_detected"])
        self.assertEqual(res["detected_focus_type"], FocusType.DEEP_STUDY.value)
        self.assertIn("Deep study session detected", res["reason"])

    # 2. Late-night Termux debugging detection
    def test_02_late_night_termux_debugging_detection(self):
        signals = {
            "session_duration_minutes": 20.0,
            "active_window": "Termux: gdb and python",
            "command_intensity": 4.0,
            "local_hour": 2
        }
        res = self.shield.detect_focus_state(signals)
        self.assertTrue(res["focus_detected"])
        self.assertEqual(res["detected_focus_type"], FocusType.LATE_NIGHT_TERMUX.value)
        self.assertIn("Late-night Termux session detected", res["reason"])

    # 3. Explicit focus-mode activation
    def test_03_explicit_focus_mode_activation(self):
        sess = self.shield.start_focus_session(
            focus_type=FocusType.EXPLICIT_FOCUS,
            signal_source="USER_COMMAND",
            metadata={"subject": "Neural Architectures"}
        )
        self.assertIn("session_id", sess)
        self.assertTrue(sess["is_active"])
        self.assertEqual(sess["focus_type"], "EXPLICIT_FOCUS")
        active = self.shield.get_active_focus_session()
        self.assertIsNotNone(active)
        self.assertEqual(active["session_id"], sess["session_id"])

    # 4. Explicit focus-mode cancellation
    def test_04_explicit_focus_mode_cancellation(self):
        sess = self.shield.start_focus_session(focus_type=FocusType.EXPLICIT_FOCUS)
        res = self.shield.end_focus_session(session_id=sess["session_id"])
        self.assertTrue(res["session_ended"])
        self.assertEqual(res["session_id"], sess["session_id"])
        active = self.shield.get_active_focus_session()
        self.assertIsNone(active)

    # 5. Low-priority notification hold
    def test_05_low_priority_notification_hold(self):
        sess = self.shield.start_focus_session(focus_type=FocusType.DEEP_STUDY)
        notif = self.shield.triage_notification(
            source="EmailClient",
            title="Weekly engineering newsletter",
            body="Here are the top stories for this week",
            raw_priority=1
        )
        self.assertEqual(notif["status"], ShieldStatus.HELD.value)
        self.assertEqual(notif["suppressed_in_session_id"], sess["session_id"])
        self.assertIn("Held in focus shield", notif["reason"])

    # 6. Urgent notification surfacing
    def test_06_urgent_notification_surfacing(self):
        # Even during an active focus session, urgent alerts must surface immediately
        self.shield.start_focus_session(focus_type=FocusType.DEEP_STUDY)
        notif = self.shield.triage_notification(
            source="SecurityMonitor",
            title="Emergency: Unauthorized access detected",
            body="Multiple failed SSH authentication attempts on gateway",
            raw_priority=4
        )
        self.assertEqual(notif["status"], ShieldStatus.SURFACED.value)
        self.assertIsNotNone(notif["surfaced_at"])
        self.assertIn("urgent/critical/security invariant", notif["reason"])

    # 7. Notification aggregation
    def test_07_notification_aggregation(self):
        sess = self.shield.start_focus_session(focus_type=FocusType.EXPLICIT_FOCUS)
        self.shield.triage_notification(source="GitHub", title="Issue #42 comment", body="New comment added", raw_priority=1)
        self.shield.triage_notification(source="Slack", title="Channel mention", body="Standup starting", raw_priority=2)
        digest = self.shield.generate_calm_batch_digest(session_id=sess["session_id"])
        self.assertEqual(digest["held_count"], 2)
        self.assertEqual(len(digest["items"]), 2)
        self.assertIn("GitHub", digest["sources_breakdown"])
        self.assertIn("Slack", digest["sources_breakdown"])

    # 8. Notification deduplication
    def test_08_notification_deduplication(self):
        self.shield.start_focus_session(focus_type=FocusType.DEEP_STUDY)
        n1 = self.shield.triage_notification(
            source="BuildBot",
            title="Build completed",
            body="aeonix-prism build #102 passed",
            raw_priority=1
        )
        self.assertFalse(n1["is_deduplicated"])

        # Second identical notification within dedup window
        n2 = self.shield.triage_notification(
            source="BuildBot",
            title="Build completed",
            body="aeonix-prism build #102 passed",
            raw_priority=1
        )
        self.assertTrue(n2["is_deduplicated"])
        self.assertEqual(n2["original_id"], n1["id"])

    # 9. Priority scoring
    def test_09_priority_scoring(self):
        # Security keywords escalate to 4
        p_sec = self.shield.score_notification_priority("NetGuard", "Critical security alert", "Firewall trigger")
        self.assertEqual(p_sec, ShieldPriority.CRITICAL.value)

        # Marketing keywords downgrade to 1
        p_low = self.shield.score_notification_priority("Blog", "Weekly digest", "Top 10 AI frameworks")
        self.assertEqual(p_low, ShieldPriority.LOW.value)

        # Normal fallback
        p_norm = self.shield.score_notification_priority("Friend", "Meeting reminder", "Lunch tomorrow?")
        self.assertEqual(p_norm, ShieldPriority.NORMAL.value)

    # 10. Calm batch digest generation
    def test_10_calm_batch_digest_generation(self):
        sess = self.shield.start_focus_session(focus_type=FocusType.LATE_NIGHT_TERMUX)
        self.shield.triage_notification(source="System", title="Log rotation done", body="Cleaned 50MB", raw_priority=1)
        digest = self.shield.generate_calm_batch_digest(session_id=sess["session_id"])
        self.assertIn("While you were focused", digest["digest_text"])
        self.assertTrue(digest["tv_safe_payload"]["tv_safe"])
        self.assertEqual(digest["tv_safe_payload"]["held_count"], 1)

    # 11. Hydration check-in
    def test_11_hydration_check_in(self):
        res = self.shield.record_fatigue_observation(
            observation_type=ObservationType.HYDRATION,
            metric_name="continuous_session_minutes",
            metric_value=75.0,
            threshold=60.0
        )
        self.assertTrue(res["triggered"])
        self.assertEqual(res["observation_type"], "HYDRATION")
        self.assertIn("Time for a sip of water", res["message"])

    # 12. Rest check-in
    def test_12_rest_check_in(self):
        res = self.shield.record_fatigue_observation(
            observation_type=ObservationType.REST,
            metric_name="deep_focus_minutes",
            metric_value=105.0,
            threshold=90.0
        )
        self.assertTrue(res["triggered"])
        self.assertEqual(res["observation_type"], "REST")
        self.assertIn("5-minute break", res["message"])

    # 13. Fatigue check-in
    def test_13_fatigue_check_in(self):
        checkins = self.shield.check_fatigue_status(
            session_duration_minutes=95.0,
            local_hour=2,
            commands_run=60
        )
        # Should trigger all 3: Hydration (>=60m), Rest (>=90m), Late-night Fatigue (hour 2, duration>=45m)
        self.assertEqual(len(checkins), 3)
        types = [c["observation_type"] for c in checkins]
        self.assertIn("HYDRATION", types)
        self.assertIn("REST", types)
        self.assertIn("FATIGUE_GUARD", types)

    # 14. NUNTIA integration contract
    def test_14_nuntia_integration_contract(self):
        status = self.shield.get_nuntia_integration_status()
        self.assertEqual(status["agent_id"], "AZ-043")
        self.assertEqual(status["role"], "Notification Triage & Dispatch")
        self.assertEqual(status["status"], "CONTRACT_ACTIVE")
        self.assertTrue(status["synced"])

    # 15. SYMBIOTE integration contract
    def test_15_symbiote_integration_contract(self):
        status = self.shield.get_symbiote_integration_status()
        self.assertEqual(status["agent_id"], "AZ-096")
        self.assertEqual(status["role"], "Local Telemetry & Environmental Context")
        self.assertEqual(status["status"], "CONTRACT_ACTIVE")
        self.assertTrue(status["synced"])
        self.assertIn("termux_process", status["telemetry_sources"])

    # 16. ECHO correction persistence
    def test_16_echo_correction_persistence(self):
        corr = self.shield.record_echo_preference_correction(
            rule_type="SOURCE_OVERRIDE",
            target_source="EmergencyContact",
            override_action=EchoOverrideAction.ALWAYS_SURFACE,
            reason="Direct family communication channel"
        )
        self.assertIn("id", corr)
        self.assertEqual(corr["override_action"], "ALWAYS_SURFACE")

        corrections = self.shield.list_echo_preference_corrections(target_source="EmergencyContact")
        self.assertEqual(len(corrections), 1)
        self.assertEqual(corrections[0]["target_source"], "EmergencyContact")

        # Now test that a low priority notification from this source is surfaced
        self.shield.start_focus_session(focus_type=FocusType.DEEP_STUDY)
        notif = self.shield.triage_notification(
            source="EmergencyContact",
            title="Casual hello",
            body="Are you around?",
            raw_priority=1
        )
        self.assertEqual(notif["status"], ShieldStatus.SURFACED.value)
        self.assertIn("ALWAYS_SURFACE", notif["reason"])

    # 17. Digest-bound audit event
    def test_17_digest_bound_audit_event(self):
        notif = self.shield.triage_notification(
            source="TestAudit",
            title="Test notification",
            body="Verifying SHA-256 provenance chain",
            raw_priority=2
        )
        self.assertTrue(len(notif["sha256_digest"]) == 64)
        audit_rows = query_db(
            "SELECT action, target, details_json FROM audit_log WHERE target = ?",
            (notif["id"],),
            db_path=self.db_path
        )
        self.assertTrue(len(audit_rows) >= 1)
        details = json.loads(audit_rows[0][2])
        self.assertEqual(details["sha256_digest"], notif["sha256_digest"])

    # 18. TV-safe payload validation
    def test_18_tv_safe_payload_validation(self):
        sess = self.shield.start_focus_session(focus_type=FocusType.DEEP_STUDY)
        self.shield.triage_notification(source="InternalService", title="Status OK", body="Private telemetry details", raw_priority=1)
        digest = self.shield.generate_calm_batch_digest(session_id=sess["session_id"])
        sanitized = self.shield.sanitize_for_tv_export(digest["tv_safe_payload"])
        self.assertTrue(sanitized["tv_safe"])
        self.assertEqual(sanitized["held_count"], 1)
        # Message body should NOT be present in items_preview
        for item in sanitized["items_preview"]:
            self.assertNotIn("body", item)
            self.assertIn("title", item)
            self.assertIn("source", item)

    # 19. Financial quarantine
    def test_19_financial_quarantine(self):
        with self.assertRaises(ValueError) as ctx:
            self.shield.triage_notification(
                source="Bank",
                title="Credit card payment reminder",
                body="Authorize your monthly payment now",
                raw_priority=3
            )
        self.assertIn("FINANCIAL_QUARANTINE_TRIGGERED", str(ctx.exception))

    # 20. Atomic transaction rollback
    def test_20_atomic_transaction_rollback(self):
        # Calling start_focus_session with invalid data should rollback safely without leaving corrupt state
        with self.assertRaises(ValueError):
            self.shield.start_focus_session(focus_type="INVALID_TYPE")
        active = self.shield.get_active_focus_session()
        self.assertIsNone(active)

    # 21. Initialization failure
    def test_21_initialization_failure(self):
        # Initializing with an illegal unwriteable path must set degraded state, not raise unhandled exception
        bad_shield = AadyaFocusShield(db_path="/proc/illegal_focus_path")
        self.assertFalse(bad_shield.is_initialized)
        self.assertEqual(bad_shield.initialization_status, "INITIALIZATION_FAILED")
        with self.assertRaises(RuntimeError):
            bad_shield.detect_focus_state({"explicit_request": True})

    # 22. Degraded-state handling
    def test_22_degraded_state_handling(self):
        self.shield.set_nuntia_connection(False)
        status = self.shield.get_nuntia_integration_status()
        self.assertEqual(status["status"], "DEGRADED")
        self.assertFalse(status["synced"])
        self.assertIn("error", status)

        self.shield.set_symbiote_connection(False)
        s_status = self.shield.get_symbiote_integration_status()
        self.assertEqual(s_status["status"], "DEGRADED")
        self.assertFalse(s_status["synced"])

    # 23. Backward compatibility with Wave 1 and Wave 2
    def test_23_backward_compatibility_with_wave1_and_wave2(self):
        # Wave 1 memory tiers
        mem = self.aadya.write_ephemeral(
            title="wave3_context",
            content={"msg": "testing compatibility"},
            ttl_seconds=60
        )
        self.assertEqual(mem["tier"], "EPHEMERAL")

        # Wave 2 future radar
        dl = self.aadya.ingest_deadline(
            title="Wave 3 Compatibility Finalization",
            category="PROJECT_DEADLINE",
            target_epoch=time.time() + 86400 * 14
        )
        self.assertEqual(dl["title"], "Wave 3 Compatibility Finalization")

        # Wave 3 focus shield
        f_sess = self.aadya.start_focus_session(focus_type="EXPLICIT_FOCUS")
        self.assertTrue(f_sess["is_active"])

    # 24. Backward compatibility with Stage 1–15
    def test_24_backward_compatibility_with_stage_1_15(self):
        # Stage 1 constants
        self.assertEqual(self.aadya.IDENTITY_ID, "AZ-001")
        self.assertEqual(self.aadya.IDENTITY_NAME, "AADYA")
        self.assertEqual(self.aadya.RANK, "CROWN-0")

        # Stage 1: Financial quarantine
        from core.aadya import FinancialActionType, FinancialQuarantineViolationError
        with self.assertRaises(FinancialQuarantineViolationError):
            self.aadya.enforce_financial_quarantine(FinancialActionType.PAYMENT, {"amount": 100})

        # Stage 1 staging check
        staged = self.aadya.stage_privileged_change("agent_registry", {"action": "noop"})
        self.assertEqual(staged["status"], "staged")
        self.assertIn("staged_id", staged)

        # Stage 2: TV export sanitization
        mock_nodes = [
            {"id": "n1", "title": "Public Habit", "privacy_tier": "TV_SAFE", "content": "Drink water"},
            {"id": "n2", "title": "System Kernel Metrics", "privacy_tier": "OPERATOR_ONLY", "content": "127.0.0.1 debug"}
        ]
        export_res = self.aadya.sanitize_for_tv_export(mock_nodes)
        self.assertEqual(export_res["included_count"], 1)
        self.assertEqual(export_res["excluded_count"], 1)


if __name__ == "__main__":
    unittest.main()
