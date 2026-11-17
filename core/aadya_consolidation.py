"""
AADYA PRIME Overnight Consolidation & Cognitive Fatigue Engine
Governing Canon: Agents-That-Are-Important-1.pdf, Section 8.1 (Upgrade Pillar 1), Section 8.2

Executes during overnight charging windows (coordinating with NIGHT FORGE AZ-040):
1. Merges duplicate notes and fragmented thoughts without loss of provenance.
2. Prunes expired reminders, stale context, and timed-out ephemeral session records.
3. Detects recurring cognitive-fatigue patterns from recorded local telemetry observations.
4. Produces SHA-256 digest-bound consolidation reports with full audit receipts.
5. Uses atomic SQLite transactions with automatic rollback on error.
6. Guarantees idempotency: repeatable execution on identical data produces stable state.
7. Enforces strict local Lane-L privacy and financial quarantine.
"""

import hashlib
import json
import sqlite3
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple

from core.db import get_connection, log_audit_event, query_db


class AadyaConsolidationEngine:
    """
    Overnight Dreaming and Consolidation Subsystem for AADYA AZ-001 Crown-0.
    Executes offline maintenance passes that merge duplicates, prune expired records,
    detect cognitive fatigue, and bind all changes to a cryptographic report digest.
    """

    FATIGUE_SCORE_HIGH_THRESHOLD = 0.70
    CONTINUOUS_SESSION_LIMIT_MINUTES = 180.0

    def __init__(
        self,
        db_path: Optional[str] = None,
        aadya_core: Optional[Any] = None,
        memory_tiers_engine: Optional[Any] = None
    ):
        self.db_path = db_path
        self.aadya_core = aadya_core
        self.memory_tiers = memory_tiers_engine
        self.is_initialized = False
        self.initialization_status = "PENDING_INITIALIZATION"
        self.initialization_error = None
        self._ensure_tables()

    def _ensure_tables(self) -> None:
        """
        Creates dedicated tables for overnight consolidation reports and cognitive telemetry observations.
        """
        try:
            conn = get_connection(self.db_path)
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS aadya_consolidation_reports (
                    id TEXT PRIMARY KEY,
                    window_start REAL NOT NULL,
                    window_end REAL NOT NULL,
                    merged_count INTEGER NOT NULL DEFAULT 0,
                    pruned_count INTEGER NOT NULL DEFAULT 0,
                    fatigue_patterns_json TEXT NOT NULL DEFAULT '[]',
                    report_digest TEXT NOT NULL,
                    provenance_signature TEXT NOT NULL,
                    is_dry_run INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'COMPLETED',
                    created_at REAL NOT NULL
                );
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS aadya_cognitive_observations (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    continuous_minutes REAL NOT NULL,
                    late_night_hours INTEGER NOT NULL DEFAULT 0,
                    command_count INTEGER NOT NULL DEFAULT 0,
                    fatigue_score REAL NOT NULL DEFAULT 0.0,
                    provenance_tag TEXT NOT NULL,
                    observation_timestamp REAL NOT NULL
                );
            """)
            conn.commit()
            conn.close()

            self.is_initialized = True
            self.initialization_status = "INITIALIZED"
            self.initialization_error = None
        except Exception as e:
            self.is_initialized = False
            self.initialization_status = "INITIALIZATION_FAILED"
            self.initialization_error = str(e)
            try:
                log_audit_event(
                    actor="AZ-001_AADYA",
                    action="CONSOLIDATION_DATABASE_INITIALIZATION_FAILED",
                    target="aadya_consolidation_tables",
                    result="DEGRADED",
                    details={"error": str(e)},
                    db_path=self.db_path
                )
            except Exception:
                pass
            raise

    def _check_health(self) -> None:
        if not self.is_initialized:
            raise RuntimeError(f"AadyaConsolidationEngine is degraded: {self.initialization_error}")

    def record_cognitive_observation(
        self,
        session_id: str,
        continuous_minutes: float,
        late_night_hours: bool,
        command_count: int,
        fatigue_score: float = 0.0,
        provenance_tag: str = "[Telemetry: Session Monitor]"
    ) -> Dict[str, Any]:
        """
        Records an empirical observation of user session activity to detect cognitive fatigue.
        Zero fabricated data: must reflect measured local screen/session telemetry.
        """
        self._check_health()
        now = time.time()
        obs_id = f"obs_{uuid.uuid4().hex[:12]}"

        conn = get_connection(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO aadya_cognitive_observations (
                id, session_id, continuous_minutes, late_night_hours, command_count,
                fatigue_score, provenance_tag, observation_timestamp
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
        """, (
            obs_id, session_id, continuous_minutes, 1 if late_night_hours else 0,
            command_count, fatigue_score, provenance_tag, now
        ))
        conn.commit()
        conn.close()

        log_audit_event(
            actor="AZ-001_AADYA",
            action="COGNITIVE_OBSERVATION_RECORDED",
            target=obs_id,
            result="SUCCESS",
            details={
                "session_id": session_id,
                "continuous_minutes": continuous_minutes,
                "late_night": late_night_hours,
                "fatigue_score": fatigue_score
            },
            db_path=self.db_path
        )

        return {
            "id": obs_id,
            "session_id": session_id,
            "continuous_minutes": continuous_minutes,
            "late_night_hours": late_night_hours,
            "command_count": command_count,
            "fatigue_score": fatigue_score,
            "observation_timestamp": now
        }

    def detect_cognitive_fatigue_patterns(self, lookback_days: int = 7) -> List[Dict[str, Any]]:
        """
        Analyzes recorded cognitive telemetry over the lookback window.
        Detects:
        1. Late-night coding marathon clusters.
        2. Continuous sessions exceeding fatigue threshold (> 180 minutes).
        3. Recurrent elevated fatigue scores.
        """
        self._check_health()
        now = time.time()
        start_threshold = now - (lookback_days * 86400.0)

        rows = query_db("""
            SELECT * FROM aadya_cognitive_observations
            WHERE observation_timestamp >= ?
            ORDER BY observation_timestamp ASC;
        """, (start_threshold,), db_path=self.db_path)

        if not rows:
            return []

        patterns: List[Dict[str, Any]] = []

        # 1. Check for marathon sessions
        marathon_sessions = [r for r in rows if r["continuous_minutes"] >= self.CONTINUOUS_SESSION_LIMIT_MINUTES]
        if marathon_sessions:
            patterns.append({
                "pattern_type": "CONTINUOUS_MARATHON_STRAIN",
                "severity": "HIGH",
                "description": f"Detected {len(marathon_sessions)} sessions exceeding {self.CONTINUOUS_SESSION_LIMIT_MINUTES} min continuous work limit.",
                "evidence_count": len(marathon_sessions),
                "sample_session": marathon_sessions[-1]["session_id"],
                "max_duration_minutes": max(r["continuous_minutes"] for r in marathon_sessions)
            })

        # 2. Check for late-night session clustering
        late_night_sessions = [r for r in rows if bool(r["late_night_hours"])]
        if len(late_night_sessions) >= 2:
            patterns.append({
                "pattern_type": "LATE_NIGHT_FATIGUE_CLUSTER",
                "severity": "MEDIUM" if len(late_night_sessions) == 2 else "HIGH",
                "description": f"Identified {len(late_night_sessions)} late-night sessions during the last {lookback_days} days.",
                "evidence_count": len(late_night_sessions),
                "latest_late_night": late_night_sessions[-1]["observation_timestamp"]
            })

        # 3. Check for high fatigue score frequency
        high_fatigue_sessions = [r for r in rows if r["fatigue_score"] >= self.FATIGUE_SCORE_HIGH_THRESHOLD]
        if high_fatigue_sessions:
            patterns.append({
                "pattern_type": "ELEVATED_COGNITIVE_LOAD",
                "severity": "HIGH",
                "description": f"Recorded {len(high_fatigue_sessions)} sessions with fatigue score >= {self.FATIGUE_SCORE_HIGH_THRESHOLD}.",
                "evidence_count": len(high_fatigue_sessions),
                "peak_fatigue_score": max(r["fatigue_score"] for r in high_fatigue_sessions)
            })

        return patterns

    def merge_duplicate_notes(
        self,
        cursor: sqlite3.Cursor,
        dry_run: bool = False
    ) -> Tuple[int, List[Dict[str, Any]]]:
        """
        Scans ACTIVE_WORKING and CONSOLIDATED_IDENTITY tiers for duplicate notes.
        Merges duplicates into the primary (earliest created) record:
        - Chains provenance tags without loss of prior citations.
        - Merges unique content keys.
        - Archives duplicate secondary nodes with full mutation lineage.
        """
        cursor.execute("""
            SELECT id, tier, category, title, content_json, provenance_tag, payload_digest, created_at
            FROM aadya_memory_tiers
            WHERE status = 'ACTIVE' AND tier IN ('ACTIVE_WORKING', 'CONSOLIDATED_IDENTITY')
            ORDER BY created_at ASC;
        """)
        rows = cursor.fetchall()

        # Group by (tier, lower_case_title)
        grouped: Dict[Tuple[str, str], List[sqlite3.Row]] = {}
        for r in rows:
            key = (r["tier"], r["title"].strip().lower())
            grouped.setdefault(key, []).append(r)

        merged_count = 0
        merge_log: List[Dict[str, Any]] = []
        now = time.time()

        for (tier, norm_title), group in grouped.items():
            if len(group) <= 1:
                continue

            primary = group[0]
            secondaries = group[1:]

            primary_content = json.loads(primary["content_json"])
            chained_provenance = primary["provenance_tag"]

            for sec in secondaries:
                merged_count += 1
                sec_content = json.loads(sec["content_json"])
                sec_tag = sec["provenance_tag"]

                # Chain provenance tag if distinct
                if sec_tag not in chained_provenance:
                    chained_provenance = f"{chained_provenance} | [MergedFrom {sec['id']}: {sec_tag}]"

                # Merge unique content fields
                if isinstance(primary_content, dict) and isinstance(sec_content, dict):
                    for k, v in sec_content.items():
                        if k not in primary_content:
                            primary_content[k] = v
                        elif primary_content[k] != v:
                            # Keep both in a consolidated list or record alternative
                            if isinstance(primary_content[k], list):
                                if v not in primary_content[k]:
                                    primary_content[k].append(v)
                            else:
                                primary_content[k] = [primary_content[k], v]

                if not dry_run:
                    # Archive secondary duplicate
                    cursor.execute("""
                        UPDATE aadya_memory_tiers
                        SET status = 'ARCHIVED', updated_at = ?
                        WHERE id = ?;
                    """, (now, sec["id"]))

                    # Log mutation on secondary
                    mut_id = f"mut_mrg_sec_{uuid.uuid4().hex[:12]}"
                    cursor.execute("""
                        INSERT INTO aadya_memory_tier_mutations (
                            id, memory_id, mutation_type, actor, prior_digest, new_digest,
                            provenance_tag, details_json, timestamp
                        ) VALUES (?, ?, 'MERGE', 'AZ-001_AADYA', ?, 'MERGED_INTO_PRIMARY', ?, ?, ?);
                    """, (
                        mut_id, sec["id"], sec["payload_digest"],
                        f"[MergedInto: {primary['id']}]",
                        json.dumps({"merged_into_id": primary["id"], "primary_title": primary["title"]}), now
                    ))

            # Update primary node with consolidated content and chained provenance
            new_digest = hashlib.sha256(json.dumps(primary_content, sort_keys=True).encode("utf-8")).hexdigest()
            if not dry_run:
                cursor.execute("""
                    UPDATE aadya_memory_tiers
                    SET content_json = ?, provenance_tag = ?, payload_digest = ?, updated_at = ?
                    WHERE id = ?;
                """, (
                    json.dumps(primary_content, sort_keys=True),
                    chained_provenance,
                    new_digest,
                    now,
                    primary["id"]
                ))

                # Log mutation on primary
                mut_id = f"mut_mrg_pri_{uuid.uuid4().hex[:12]}"
                cursor.execute("""
                    INSERT INTO aadya_memory_tier_mutations (
                        id, memory_id, mutation_type, actor, prior_digest, new_digest,
                        provenance_tag, details_json, timestamp
                    ) VALUES (?, ?, 'MERGE', 'AZ-001_AADYA', ?, ?, ?, ?, ?);
                """, (
                    mut_id, primary["id"], primary["payload_digest"], new_digest,
                    chained_provenance,
                    json.dumps({"secondaries_merged": [s["id"] for s in secondaries]}), now
                ))

            merge_log.append({
                "primary_id": primary["id"],
                "tier": tier,
                "title": primary["title"],
                "merged_nodes": [s["id"] for s in secondaries],
                "new_digest": new_digest
            })

        return merged_count, merge_log

    def prune_expired_records(
        self,
        cursor: sqlite3.Cursor,
        dry_run: bool = False
    ) -> int:
        """
        Prunes expired ephemeral records and completed temporary reminders.
        """
        now = time.time()
        cursor.execute("""
            SELECT id, payload_digest, provenance_tag, tier FROM aadya_memory_tiers
            WHERE tier = 'EPHEMERAL' AND (
                status = 'EXPIRED' OR (expires_at IS NOT NULL AND expires_at < ?)
            );
        """, (now,))
        expired_rows = cursor.fetchall()

        pruned_count = len(expired_rows)
        if not dry_run and pruned_count > 0:
            cursor.execute("""
                UPDATE aadya_memory_tiers
                SET status = 'EXPIRED', updated_at = ?
                WHERE tier = 'EPHEMERAL' AND (
                    status != 'EXPIRED' AND expires_at IS NOT NULL AND expires_at < ?
                );
            """, (now, now))

            for r in expired_rows:
                mut_id = f"mut_prn_{uuid.uuid4().hex[:12]}"
                cursor.execute("""
                    INSERT INTO aadya_memory_tier_mutations (
                        id, memory_id, mutation_type, actor, prior_digest, new_digest,
                        provenance_tag, details_json, timestamp
                    ) VALUES (?, ?, 'PRUNE', 'AZ-001_AADYA', ?, 'EXPIRED_PRUNED', ?, ?, ?);
                """, (
                    mut_id, r["id"], r["payload_digest"],
                    "[Action: Overnight Prune]",
                    json.dumps({"reason": "TTL expiration during overnight consolidation"}), now
                ))

        return pruned_count

    def execute_overnight_consolidation(
        self,
        dry_run: bool = False,
        window_start: Optional[float] = None,
        window_end: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Executes the overnight dreaming and consolidation pass.
        Guaranteed:
        - Atomic SQLite transaction: commits all or rolls back cleanly on any failure.
        - Idempotent: safe to run multiple times without duplicating or corrupting state.
        - Digest-bound report: binds all merges, prunes, and fatigue findings to SHA-256.
        """
        self._check_health()
        now = time.time()
        w_start = window_start or (now - 86400.0)
        w_end = window_end or now

        # Detect fatigue patterns from observations
        fatigue_patterns = self.detect_cognitive_fatigue_patterns(lookback_days=7)

        conn = get_connection(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # Atomic transaction boundary
        cursor.execute("BEGIN IMMEDIATE;")
        try:
            # 1. Merge duplicate notes
            merged_count, merge_log = self.merge_duplicate_notes(cursor=cursor, dry_run=dry_run)

            # 2. Prune expired reminders and ephemeral records
            pruned_count = self.prune_expired_records(cursor=cursor, dry_run=dry_run)

            # 3. Build digest-bound report
            report_id = f"cnsl_{uuid.uuid4().hex[:12]}"
            report_data = {
                "report_id": report_id,
                "window_start": w_start,
                "window_end": w_end,
                "merged_count": merged_count,
                "pruned_count": pruned_count,
                "fatigue_patterns": fatigue_patterns,
                "merge_log": merge_log,
                "is_dry_run": dry_run,
                "timestamp": now
            }
            canonical_repr = json.dumps(report_data, sort_keys=True)
            report_digest = hashlib.sha256(canonical_repr.encode("utf-8")).hexdigest()
            provenance_signature = f"[NIGHT_FORGE:AZ-040:AZ-001:{report_digest[:16]}]"

            if not dry_run:
                cursor.execute("""
                    INSERT INTO aadya_consolidation_reports (
                        id, window_start, window_end, merged_count, pruned_count,
                        fatigue_patterns_json, report_digest, provenance_signature,
                        is_dry_run, status, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, 'COMPLETED', ?);
                """, (
                    report_id, w_start, w_end, merged_count, pruned_count,
                    json.dumps(fatigue_patterns, sort_keys=True),
                    report_digest, provenance_signature, now
                ))

            cursor.execute("COMMIT;")
        except Exception as e:
            cursor.execute("ROLLBACK;")
            conn.close()
            log_audit_event(
                actor="AZ-001_AADYA",
                action="OVERNIGHT_CONSOLIDATION_FAILED",
                target="consolidation_pass",
                result="ROLLBACK",
                details={"error": str(e)},
                db_path=self.db_path
            )
            raise e
        finally:
            conn.close()

        log_audit_event(
            actor="AZ-001_AADYA",
            action="OVERNIGHT_CONSOLIDATION_COMPLETED" if not dry_run else "OVERNIGHT_CONSOLIDATION_SIMULATED",
            target=report_id,
            result="SUCCESS",
            details={
                "merged_count": merged_count,
                "pruned_count": pruned_count,
                "fatigue_patterns_count": len(fatigue_patterns),
                "report_digest": report_digest,
                "dry_run": dry_run
            },
            db_path=self.db_path
        )

        return {
            "report_id": report_id,
            "window_start": w_start,
            "window_end": w_end,
            "merged_count": merged_count,
            "pruned_count": pruned_count,
            "fatigue_patterns": fatigue_patterns,
            "merge_log": merge_log,
            "report_digest": report_digest,
            "provenance_signature": provenance_signature,
            "is_dry_run": dry_run,
            "status": "COMPLETED",
            "created_at": now
        }

    def get_latest_consolidation_report(self) -> Optional[Dict[str, Any]]:
        self._check_health()
        rows = query_db("""
            SELECT * FROM aadya_consolidation_reports
            ORDER BY created_at DESC LIMIT 1;
        """, db_path=self.db_path)

        if not rows:
            return None

        r = rows[0]
        return {
            "report_id": r["id"],
            "window_start": r["window_start"],
            "window_end": r["window_end"],
            "merged_count": r["merged_count"],
            "pruned_count": r["pruned_count"],
            "fatigue_patterns": json.loads(r["fatigue_patterns_json"]),
            "report_digest": r["report_digest"],
            "provenance_signature": r["provenance_signature"],
            "is_dry_run": bool(r["is_dry_run"]),
            "status": r["status"],
            "created_at": r["created_at"]
        }
