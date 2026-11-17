"""
Test Suite for AADYA PRIME Wave 1 — Three-Tier Memory & Overnight Dreaming
Governing Canon: Agents-That-Are-Important-1.pdf, Section 8.1 (Upgrade Pillar 1), Section 8.2

Verifies:
1. Ephemeral session context expiry & explicit clear
2. Active working memory lifecycle & status transitions
3. Consolidated core identity persistence & durability
4. Duplicate note merge with chained provenance preservation
5. Expired reminder & ephemeral pruning
6. Cognitive fatigue pattern detection from empirical telemetry
7. Idempotent overnight consolidation execution
8. SHA-256 digest-bound consolidation report
9. Atomic SQLite transaction rollback on failure
10. Audit log integrity & mutation tracking
11. Absolute financial quarantine on memory operations
12. TV privacy quarantine (Lane-L local isolation & TV_SAFE boundaries)
13. Initialization failure handling & degraded state flags
14. Degraded-state guard enforcement (RuntimeError on degraded calls)
15. Backward compatibility with Stage 1–15 APIs and contracts
16. Global NEXUS isolation (no auto-leak of private memory)
"""

import hashlib
import json
import os
import sqlite3
import tempfile
import time
import unittest
from unittest.mock import patch

from core.aadya import (
    AadyaCrownZero,
    FinancialActionType,
    FinancialQuarantineViolationError
)
from core.aadya_consolidation import AadyaConsolidationEngine
from core.aadya_memory_tiers import (
    AadyaMemoryTiersEngine,
    MemoryStatus,
    MemoryTier
)
from core.db import get_connection, init_database, query_db, verify_audit_chain


class TestAadyaWave1MemoryAndConsolidation(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        init_database()

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.test_db = os.path.join(self.tmp_dir.name, "test_vault.db")
        init_database(self.test_db)
        self.aadya = AadyaCrownZero(db_path=self.test_db)

    def tearDown(self):
        self.tmp_dir.cleanup()

    # -------------------------------------------------------------------------
    # 1. EPHEMERAL SESSION CONTEXT & EXPIRY
    # -------------------------------------------------------------------------
    def test_ephemeral_expiry_lifecycle(self):
        """Validates that ephemeral session context expires when TTL lapses."""
        # Short TTL of 0.25 seconds
        item = self.aadya.write_ephemeral(
            title="Current Debug Window",
            content={"focus_file": "core/aadya.py", "active_line": 150},
            ttl_seconds=0.25,
            provenance_tag="[Source: Termux Active Window]"
        )
        self.assertEqual(item["tier"], MemoryTier.EPHEMERAL.value)
        self.assertEqual(item["status"], "ACTIVE")

        # Before expiry: accessible
        retrieved = self.aadya.get_ephemeral(item["id"])
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved["content"]["focus_file"], "core/aadya.py")

        # Wait for TTL expiry
        time.sleep(0.35)

        # After expiry: returns None when asking for active, and is marked EXPIRED
        expired_retrieved = self.aadya.get_ephemeral(item["id"], include_expired=False)
        self.assertIsNone(expired_retrieved)

        expired_record = self.aadya.get_ephemeral(item["id"], include_expired=True)
        self.assertIsNotNone(expired_record)
        self.assertEqual(expired_record["status"], MemoryStatus.EXPIRED.value)

    # -------------------------------------------------------------------------
    # 2. EPHEMERAL EXPLICIT CLEAR
    # -------------------------------------------------------------------------
    def test_ephemeral_explicit_clear(self):
        """Validates that clear_ephemeral clears all active ephemeral context."""
        self.aadya.write_ephemeral("Turn 1", {"query": "show me my schedule"}, ttl_seconds=3600.0)
        self.aadya.write_ephemeral("Turn 2", {"query": "inspect repo branch"}, ttl_seconds=3600.0)

        cleared_count = self.aadya.clear_ephemeral("[Action: User Explicit Reset]")
        self.assertEqual(cleared_count, 2)

        # Check status
        status = self.aadya.get_memory_tiers_status()
        self.assertEqual(status["breakdown"]["EPHEMERAL"]["ACTIVE"], 0)
        self.assertEqual(status["breakdown"]["EPHEMERAL"]["EXPIRED"], 2)

    # -------------------------------------------------------------------------
    # 3. ACTIVE WORKING MEMORY LIFECYCLE
    # -------------------------------------------------------------------------
    def test_active_working_memory_lifecycle(self):
        """Validates active sprint creation, listing, and state transition."""
        sprint = self.aadya.write_active_working(
            title="Distributed Systems Exam Prep",
            category="academic_sprint",
            content={"target_chapters": [1, 2, 3], "target_date": "2026-11-20"},
            provenance_tag="[Goal: Academic Sprint Semester 5]"
        )
        self.assertEqual(sprint["status"], "ACTIVE")
        self.assertEqual(sprint["tier"], MemoryTier.ACTIVE_WORKING.value)

        # List active
        active_list = self.aadya.list_active_working(category="academic_sprint")
        self.assertEqual(len(active_list), 1)
        self.assertEqual(active_list[0]["id"], sprint["id"])

        # Transition to COMPLETED
        transitioned = self.aadya.transition_active_working(
            sprint["id"],
            new_status="COMPLETED",
            reason="All 3 chapters revised and self-tested."
        )
        self.assertEqual(transitioned["status"], "COMPLETED")

        # Active list should now be empty (include_completed=False)
        self.assertEqual(len(self.aadya.list_active_working(category="academic_sprint")), 0)

        # But include_completed=True shows it
        all_sprints = self.aadya.memory_tiers.list_active_working(category="academic_sprint", include_completed=True)
        self.assertEqual(len(all_sprints), 1)
        self.assertEqual(all_sprints[0]["status"], "COMPLETED")

    # -------------------------------------------------------------------------
    # 4. CONSOLIDATED CORE IDENTITY PERSISTENCE
    # -------------------------------------------------------------------------
    def test_consolidated_identity_persistence(self):
        """Validates that long-term goals and stable preferences persist durably."""
        identity_node = self.aadya.write_consolidated_identity(
            title="MTech Cybersecurity Sovereign Mastery",
            category="durable_priority",
            content={
                "domain": "Computer Science & Forensics",
                "core_objective": "Zero-dependency sovereign computing autonomy",
                "milestones": ["Thesis defense", "Living observatory runtime"]
            },
            provenance_tag="[Core: Life Strategy 2026]"
        )
        self.assertEqual(identity_node["tier"], MemoryTier.CONSOLIDATED_IDENTITY.value)
        self.assertEqual(identity_node["status"], "ACTIVE")

        # Query back
        priorities = self.aadya.list_consolidated_identity(category="durable_priority")
        self.assertEqual(len(priorities), 1)
        self.assertEqual(priorities[0]["title"], "MTech Cybersecurity Sovereign Mastery")
        self.assertIn("Life Strategy", priorities[0]["provenance_tag"])

    # -------------------------------------------------------------------------
    # 5. OVERNIGHT DUPLICATE NOTE MERGE (PROVENANCE PRESERVATION)
    # -------------------------------------------------------------------------
    def test_overnight_duplicate_notes_merge_provenance_preservation(self):
        """
        Validates that overnight consolidation merges duplicate notes without provenance loss:
        - Primary note retains merged content.
        - Provenance tags are chained.
        - Duplicate note is archived with mutation tracking.
        """
        node1 = self.aadya.write_active_working(
            title="Thesis Topic: Neural Mesh Forensics",
            category="investigation",
            content={"outline": "Chapter 1 Introduction", "sources": ["IEEE_2026"]},
            provenance_tag="[Source: Note App Turn A]"
        )
        node2 = self.aadya.write_active_working(
            title="Thesis Topic: Neural Mesh Forensics",
            category="investigation",
            content={"outline": "Chapter 1 Introduction", "additional_notes": "Focus on Termux constraints"},
            provenance_tag="[Source: Voice Note Transcript B]"
        )

        # Run overnight consolidation
        report = self.aadya.execute_overnight_consolidation()
        self.assertGreaterEqual(report["merged_count"], 1)

        # Verify secondary node is ARCHIVED
        secondaries = query_db("""
            SELECT status FROM aadya_memory_tiers WHERE id = ?;
        """, (node2["id"],), db_path=self.test_db)
        self.assertEqual(secondaries[0]["status"], "ARCHIVED")

        # Verify primary node has chained provenance
        primaries = query_db("""
            SELECT provenance_tag, content_json FROM aadya_memory_tiers WHERE id = ?;
        """, (node1["id"],), db_path=self.test_db)
        primary_row = primaries[0]
        self.assertIn("Note App Turn A", primary_row["provenance_tag"])
        self.assertIn("Voice Note Transcript B", primary_row["provenance_tag"])

        # Content merged cleanly
        merged_content = json.loads(primary_row["content_json"])
        self.assertIn("sources", merged_content)
        self.assertIn("additional_notes", merged_content)

    # -------------------------------------------------------------------------
    # 6. OVERNIGHT PRUNES EXPIRED RECORDS
    # -------------------------------------------------------------------------
    def test_overnight_prunes_expired_reminders_and_ephemeral(self):
        """Validates that overnight consolidation prunes expired ephemeral and temporary records."""
        # Create an expired ephemeral item
        now = time.time()
        self.aadya.write_ephemeral("Temporary Session Snippet", {"snippet": "grep pattern"}, ttl_seconds=0.01)
        time.sleep(0.05)

        report = self.aadya.execute_overnight_consolidation()
        self.assertGreaterEqual(report["pruned_count"], 1)

        # Verify status is EXPIRED in DB
        rows = query_db("""
            SELECT status FROM aadya_memory_tiers WHERE title = 'Temporary Session Snippet';
        """, db_path=self.test_db)
        self.assertEqual(rows[0]["status"], "EXPIRED")

    # -------------------------------------------------------------------------
    # 7. COGNITIVE FATIGUE PATTERN DETECTION
    # -------------------------------------------------------------------------
    def test_detect_cognitive_fatigue_patterns(self):
        """Validates empirical detection of late-night and marathon fatigue patterns."""
        # Record 3 late-night sessions
        self.aadya.record_cognitive_observation(
            session_id="termux_sess_01",
            continuous_minutes=120.0,
            late_night_hours=True,
            command_count=85,
            fatigue_score=0.65,
            provenance_tag="[Telemetry: Termux Session 01]"
        )
        self.aadya.record_cognitive_observation(
            session_id="termux_sess_02",
            continuous_minutes=210.0,  # > 180 min marathon
            late_night_hours=True,
            command_count=140,
            fatigue_score=0.82,  # > 0.70 high fatigue
            provenance_tag="[Telemetry: Termux Session 02]"
        )
        self.aadya.record_cognitive_observation(
            session_id="termux_sess_03",
            continuous_minutes=195.0,  # > 180 min marathon
            late_night_hours=True,
            command_count=110,
            fatigue_score=0.75,
            provenance_tag="[Telemetry: Termux Session 03]"
        )

        patterns = self.aadya.detect_cognitive_fatigue_patterns(lookback_days=7)
        self.assertTrue(len(patterns) >= 2)

        pattern_types = [p["pattern_type"] for p in patterns]
        self.assertIn("CONTINUOUS_MARATHON_STRAIN", pattern_types)
        self.assertIn("LATE_NIGHT_FATIGUE_CLUSTER", pattern_types)
        self.assertIn("ELEVATED_COGNITIVE_LOAD", pattern_types)

    # -------------------------------------------------------------------------
    # 8. IDEMPOTENT CONSOLIDATION
    # -------------------------------------------------------------------------
    def test_idempotent_consolidation(self):
        """Validates that running consolidation repeatedly yields stable idempotent state."""
        self.aadya.write_active_working("Duplicate Task A", "task", {"step": 1})
        self.aadya.write_active_working("Duplicate Task A", "task", {"step": 2})

        # Run 1
        rep1 = self.aadya.execute_overnight_consolidation()
        self.assertEqual(rep1["merged_count"], 1)

        # Run 2 immediately without new inputs
        rep2 = self.aadya.execute_overnight_consolidation()
        self.assertEqual(rep2["merged_count"], 0)
        self.assertEqual(rep2["pruned_count"], 0)

        # Active tasks count remains 1
        active_tasks = self.aadya.list_active_working(category="task")
        self.assertEqual(len(active_tasks), 1)

    # -------------------------------------------------------------------------
    # 9. DIGEST-BOUND CONSOLIDATION REPORT
    # -------------------------------------------------------------------------
    def test_digest_bound_consolidation_report(self):
        """Validates that consolidation produces a SHA-256 bound report with NIGHT_FORGE signature."""
        rep = self.aadya.execute_overnight_consolidation()
        self.assertIn("report_digest", rep)
        self.assertIn("provenance_signature", rep)
        self.assertEqual(len(rep["report_digest"]), 64)
        self.assertTrue(rep["provenance_signature"].startswith("[NIGHT_FORGE:AZ-040:AZ-001:"))

        # Check persisted report
        latest = self.aadya.get_latest_consolidation_report()
        self.assertIsNotNone(latest)
        self.assertEqual(latest["report_digest"], rep["report_digest"])

    # -------------------------------------------------------------------------
    # 10. ATOMIC TRANSACTION ROLLBACK ON FAILURE
    # -------------------------------------------------------------------------
    def test_atomic_transaction_rollback_on_failure(self):
        """Validates that an error inside the consolidation pass cleanly rolls back the SQLite transaction."""
        self.aadya.write_active_working("Safe Task", "task", {"info": "must remain active"})

        # Mock prune_expired_records to raise an error mid-transaction
        with patch.object(
            self.aadya.consolidation,
            "prune_expired_records",
            side_effect=sqlite3.OperationalError("Simulated disk I/O failure")
        ):
            with self.assertRaises(sqlite3.OperationalError):
                self.aadya.execute_overnight_consolidation()

        # State should be completely rolled back; Safe Task still active
        tasks = self.aadya.list_active_working(category="task")
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["title"], "Safe Task")

        # No partial report created in database
        reports = query_db("SELECT COUNT(*) as cnt FROM aadya_consolidation_reports;", db_path=self.test_db)
        self.assertEqual(reports[0]["cnt"], 0)

    # -------------------------------------------------------------------------
    # 11. AUDIT INTEGRITY & MUTATION PROVENANCE
    # -------------------------------------------------------------------------
    def test_audit_integrity_across_mutations(self):
        """Validates that every memory write and mutation writes audit log and mutation records."""
        node = self.aadya.write_active_working(
            title="Investigate WireGuard Mesh",
            category="investigation",
            content={"protocol": "mTLS"},
            provenance_tag="[Source: Architecture Plan]"
        )

        # Verify mutation row exists
        mutations = query_db("""
            SELECT * FROM aadya_memory_tier_mutations WHERE memory_id = ?;
        """, (node["id"],), db_path=self.test_db)
        self.assertEqual(len(mutations), 1)
        self.assertEqual(mutations[0]["mutation_type"], "CREATE")
        self.assertEqual(mutations[0]["new_digest"], node["digest"])

        # Verify system audit event
        audit_events = query_db("""
            SELECT * FROM audit_log WHERE target = ?;
        """, (node["id"],), db_path=self.test_db)
        self.assertTrue(len(audit_events) >= 1)
        self.assertEqual(audit_events[0]["action"], "ACTIVE_WORKING_MEMORY_CREATED")

        # Verify cryptographic audit chain integrity
        self.assertTrue(verify_audit_chain(self.test_db))

    # -------------------------------------------------------------------------
    # 12. FINANCIAL QUARANTINE ENFORCEMENT
    # -------------------------------------------------------------------------
    def test_financial_quarantine_enforcement_in_memory_writes(self):
        """Validates that any memory payload containing financial actions is blocked."""
        forbidden_titles = [
            ("Subscription to cloud compute", {"cost": 25.0}),
            ("Payment for domain", {"provider": "namecheap"}),
            ("Crypto transfer", {"amount": 0.5}),
            ("Buy API credits", {"credits": 5000})
        ]

        for title, content in forbidden_titles:
            with self.subTest(title=title):
                with self.assertRaises(FinancialQuarantineViolationError):
                    self.aadya.write_ephemeral(title, content)
                with self.assertRaises(FinancialQuarantineViolationError):
                    self.aadya.write_active_working(title, "task", content)
                with self.assertRaises(FinancialQuarantineViolationError):
                    self.aadya.write_consolidated_identity(title, "goal", content)

    # -------------------------------------------------------------------------
    # 13. TV PRIVACY QUARANTINE (LANE-L LOCAL ISOLATION)
    # -------------------------------------------------------------------------
    def test_tv_privacy_quarantine_enforcement(self):
        """Validates that private memories are sanitized before TV export."""
        # Private identity node (is_tv_safe=False by default)
        private_node = self.aadya.write_consolidated_identity(
            title="Private Personal Journal",
            category="sensitive_notes",
            content={"private_notes": "Doctor appointment details", "personal_thought": "secret"},
            is_tv_safe=False
        )

        sanitized = self.aadya.sanitize_memory_tiers_for_tv_export(private_node)
        self.assertEqual(sanitized["tv_presentation"], "RESTRICTED_TV_SAFE_LABEL_ONLY")
        self.assertNotIn("Doctor appointment details", str(sanitized))

        # TV-safe node with filtered fields
        safe_node = self.aadya.write_active_working(
            title="Public Study Milestone",
            category="milestone",
            content={"public_summary": "Reading chapter 4", "private_notes": "must not show on TV"},
            is_tv_safe=True
        )
        safe_sanitized = self.aadya.sanitize_memory_tiers_for_tv_export(safe_node)
        self.assertEqual(safe_sanitized["tv_presentation"], "TV_SAFE")
        self.assertEqual(safe_sanitized["content"]["public_summary"], "Reading chapter 4")
        self.assertNotIn("private_notes", safe_sanitized["content"])

    # -------------------------------------------------------------------------
    # 14. INITIALIZATION FAILURE & DEGRADED STATE
    # -------------------------------------------------------------------------
    def test_initialization_failure_handling(self):
        """Validates that initialization against an invalid path enters degraded state cleanly."""
        corrupt_aadya = AadyaCrownZero(db_path="/proc/illegal_path/vault.db")
        self.assertFalse(corrupt_aadya.is_initialized)
        self.assertEqual(corrupt_aadya.initialization_status, "INITIALIZATION_FAILED")
        self.assertEqual(corrupt_aadya.memory_tiers_initialization_status, "INITIALIZATION_FAILED")
        self.assertEqual(corrupt_aadya.consolidation_initialization_status, "INITIALIZATION_FAILED")

    # -------------------------------------------------------------------------
    # 15. DEGRADED STATE OPERATIONAL PROTECTION
    # -------------------------------------------------------------------------
    def test_degraded_state_operation_protection(self):
        """Validates that operations fail closed with RuntimeError when engine is degraded."""
        corrupt_aadya = AadyaCrownZero(db_path="/proc/illegal_path/vault.db")
        with self.assertRaises(RuntimeError):
            corrupt_aadya.write_ephemeral("Test", {"k": "v"})
        with self.assertRaises(RuntimeError):
            corrupt_aadya.execute_overnight_consolidation()

    # -------------------------------------------------------------------------
    # 16. BACKWARD COMPATIBILITY WITH STAGE 1–15
    # -------------------------------------------------------------------------
    def test_backward_compatibility_stage1_to_15(self):
        """Validates that existing Stage 1–15 properties and methods remain intact."""
        self.assertEqual(self.aadya.IDENTITY_ID, "AZ-001")
        self.assertEqual(self.aadya.IDENTITY_NAME, "AADYA")
        self.assertEqual(self.aadya.RANK, "CROWN-0")

        # Financial quarantine enum check
        with self.assertRaises(FinancialQuarantineViolationError):
            self.aadya.enforce_financial_quarantine(FinancialActionType.PAYMENT, {"amount": 100})

        # Stage 1 staging check
        staged = self.aadya.stage_privileged_change("agent_registry", {"action": "noop"})
        self.assertEqual(staged["status"], "staged")
        self.assertIn("staged_id", staged)

    # -------------------------------------------------------------------------
    # 17. GLOBAL NEXUS ISOLATION
    # -------------------------------------------------------------------------
    def test_no_private_memory_enters_global_nexus_automatically(self):
        """Validates that newly written memory tiers default to is_global_nexus=0."""
        node = self.aadya.write_consolidated_identity("Core Value", "values", {"integrity": "absolute"})
        rows = query_db("SELECT is_global_nexus FROM aadya_memory_tiers WHERE id = ?;", (node["id"],), db_path=self.test_db)
        self.assertEqual(rows[0]["is_global_nexus"], 0)


if __name__ == "__main__":
    unittest.main()
