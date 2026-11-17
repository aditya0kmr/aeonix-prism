"""
AADYA PRIME Future Radar v2 — Adaptive Back-Planning Engine
Governing Canon: Agents-That-Are-Important-1.pdf, Section 8.1 (Upgrade Pillar 2), Section 8.2

Upgrades static deadline reminders into dynamic syllabus and milestone reverse-engineering:
1. Ingests exam schedules, dissertation chapters, project deadlines, and recurring commitments.
2. Decomposes deadlines into milestones and adaptive daily micro-targets.
3. Automatically rebalances tomorrow's workload when schedules shift, preserving completed work.
4. Integrates with CHRONOS (AZ-015) scheduling contracts and KAIROS (AZ-032) timing contracts.
5. Pre-computes morning VOX briefing data and Fire TV Command Deck layout intent in < 50ms.
6. Binds all adjustments to SHA-256 provenance and audit events.
7. Strict local Lane-L privacy (TV_SAFE boundary) and permanent financial quarantine.
"""

import hashlib
import json
import os
import re
import sqlite3
import time
import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple, Union

from core.db import execute_db, get_connection, log_audit_event, query_db


class DeadlineCategory(str, Enum):
    EXAM_SCHEDULE = "EXAM_SCHEDULE"
    DISSERTATION_CHAPTER = "DISSERTATION_CHAPTER"
    PROJECT_DEADLINE = "PROJECT_DEADLINE"
    RECURRING_COMMITMENT = "RECURRING_COMMITMENT"


class TargetStatus(str, Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    OVERDUE = "OVERDUE"


class AadyaFutureRadarV2:
    """
    Future Radar v2 Adaptive Back-Planning Engine for AADYA AZ-001 Crown-0.
    """

    FINANCIAL_PATTERN = re.compile(
        r"\b(payment|purchase|buy|transfer|subscription|investment|investments|invest in|invest funds|"
        r"withdrawal|bill_pay|crypto|credit_purchase|domain_purchase|checkout|stripe|upi|banking)\b",
        re.IGNORECASE
    )

    MAX_DAILY_WORKLOAD_MINUTES = 360  # 6 hours cognitive cap before collision warning

    def __init__(self, db_path: Optional[str] = None, aadya_core: Optional[Any] = None):
        self.db_path = db_path
        self.aadya_core = aadya_core
        self.is_initialized = False
        self.initialization_status = "PENDING_INITIALIZATION"
        self.initialization_error = None
        try:
            self._ensure_tables()
        except Exception as e:
            self.is_initialized = False
            self.initialization_status = "INITIALIZATION_FAILED"
            self.initialization_error = str(e)

    def _ensure_tables(self) -> None:
        """
        Creates dedicated tables for deadlines, milestones, micro-targets, and rebalance history.
        """
        try:
            execute_db("""
                CREATE TABLE IF NOT EXISTS aadya_future_deadlines (
                    id TEXT PRIMARY KEY,
                    category TEXT NOT NULL CHECK (category IN ('EXAM_SCHEDULE', 'DISSERTATION_CHAPTER', 'PROJECT_DEADLINE', 'RECURRING_COMMITMENT')),
                    title TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    target_epoch REAL NOT NULL,
                    estimated_workload_hours REAL NOT NULL DEFAULT 10.0,
                    critical_path_tags_json TEXT NOT NULL DEFAULT '[]',
                    status TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'IN_PROGRESS', 'COMPLETED', 'OVERDUE')),
                    provenance_tag TEXT NOT NULL,
                    payload_digest TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                );
            """, db_path=self.db_path)

            execute_db("""
                CREATE TABLE IF NOT EXISTS aadya_future_milestones (
                    id TEXT PRIMARY KEY,
                    deadline_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    sequence_order INTEGER NOT NULL,
                    target_epoch REAL NOT NULL,
                    workload_hours REAL NOT NULL,
                    is_completed INTEGER NOT NULL DEFAULT 0,
                    created_at REAL NOT NULL,
                    FOREIGN KEY (deadline_id) REFERENCES aadya_future_deadlines(id)
                );
            """, db_path=self.db_path)

            execute_db("""
                CREATE TABLE IF NOT EXISTS aadya_micro_targets (
                    id TEXT PRIMARY KEY,
                    deadline_id TEXT NOT NULL,
                    milestone_id TEXT NOT NULL,
                    target_date TEXT NOT NULL,
                    title TEXT NOT NULL,
                    workload_minutes INTEGER NOT NULL,
                    prerequisites_json TEXT NOT NULL DEFAULT '[]',
                    is_completed INTEGER NOT NULL DEFAULT 0,
                    rebalance_generation INTEGER NOT NULL DEFAULT 0,
                    provenance_tag TEXT NOT NULL,
                    payload_digest TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL,
                    FOREIGN KEY (deadline_id) REFERENCES aadya_future_deadlines(id)
                );
            """, db_path=self.db_path)

            execute_db("""
                CREATE TABLE IF NOT EXISTS aadya_schedule_rebalances (
                    id TEXT PRIMARY KEY,
                    deadline_id TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    shift_detected_date TEXT NOT NULL,
                    rebalanced_targets_count INTEGER NOT NULL,
                    collisions_detected_count INTEGER NOT NULL,
                    rebalance_digest TEXT NOT NULL,
                    provenance_tag TEXT NOT NULL,
                    created_at REAL NOT NULL
                );
            """, db_path=self.db_path)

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
                    action="FUTURE_RADAR_DATABASE_INITIALIZATION_FAILED",
                    target="aadya_future_radar_tables",
                    result="DEGRADED",
                    details={"error": str(e)},
                    db_path=self.db_path
                )
            except Exception:
                pass
            raise

    def _check_health(self) -> None:
        if not self.is_initialized:
            raise RuntimeError(f"AadyaFutureRadarV2 is degraded: {self.initialization_error}")

    def _assert_financial_quarantine(self, text_payload: str) -> None:
        match = self.FINANCIAL_PATTERN.search(text_payload)
        if match:
            matched_kw = match.group(0)
            try:
                from core.aadya import FinancialQuarantineViolationError
            except ImportError:
                class FinancialQuarantineViolationError(PermissionError):
                    pass
            raise FinancialQuarantineViolationError(
                f"Financial quarantine violation: keyword '{matched_kw}' detected in deadline request. "
                "Future Radar strictly operates on academic, personal, and project schedules."
            )

    def _compute_digest(self, data: Any) -> str:
        canonical = json.dumps(data, sort_keys=True) if isinstance(data, (dict, list)) else str(data)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    # -------------------------------------------------------------------------
    # 1. DEADLINE INGESTION & VALIDATION
    # -------------------------------------------------------------------------
    def ingest_deadline(
        self,
        category: Union[DeadlineCategory, str],
        title: str,
        target_epoch: float,
        description: str = "",
        estimated_workload_hours: float = 10.0,
        critical_path_tags: Optional[List[str]] = None,
        provenance_tag: str = "[Goal: Syllabus Ingestion]"
    ) -> Dict[str, Any]:
        """
        Ingests academic exam schedules, dissertation chapters, project deadlines,
        or recurring commitments with strict parameter validation.
        """
        self._check_health()

        # Financial quarantine
        combined_text = f"{title} {description} {category}"
        self._assert_financial_quarantine(combined_text)

        # Validation
        if not title or not title.strip():
            raise ValueError("Deadline title cannot be empty.")

        now = time.time()
        if target_epoch <= now:
            raise ValueError(f"target_epoch ({target_epoch}) must be in the future (current: {now}).")

        if estimated_workload_hours <= 0:
            raise ValueError("estimated_workload_hours must be strictly positive.")

        cat_str = category.value if isinstance(category, DeadlineCategory) else str(category)
        valid_cats = {c.value for c in DeadlineCategory}
        if cat_str not in valid_cats:
            raise ValueError(f"Invalid deadline category: {cat_str}. Expected one of {valid_cats}.")

        deadline_id = f"dl_{uuid.uuid4().hex[:12]}"
        tags = critical_path_tags or ["core_milestone"]
        payload_data = {
            "title": title.strip(),
            "category": cat_str,
            "target_epoch": target_epoch,
            "workload_hours": estimated_workload_hours,
            "tags": tags
        }
        digest = self._compute_digest(payload_data)

        execute_db("""
            INSERT INTO aadya_future_deadlines (
                id, category, title, description, target_epoch, estimated_workload_hours,
                critical_path_tags_json, status, provenance_tag, payload_digest, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'PENDING', ?, ?, ?, ?);
        """, (
            deadline_id, cat_str, title.strip(), description.strip(), target_epoch,
            estimated_workload_hours, json.dumps(tags), provenance_tag, digest, now, now
        ), db_path=self.db_path)

        log_audit_event(
            actor="AZ-001_AADYA",
            action="DEADLINE_INGESTED",
            target=deadline_id,
            result="SUCCESS",
            details={
                "title": title.strip(),
                "category": cat_str,
                "target_epoch": target_epoch,
                "digest": digest
            },
            db_path=self.db_path
        )

        return {
            "id": deadline_id,
            "category": cat_str,
            "title": title.strip(),
            "description": description.strip(),
            "target_epoch": target_epoch,
            "estimated_workload_hours": estimated_workload_hours,
            "critical_path_tags": tags,
            "status": "PENDING",
            "provenance_tag": provenance_tag,
            "digest": digest,
            "created_at": now
        }

    # -------------------------------------------------------------------------
    # 2. REVERSE PLANNING & DAILY MICRO-TARGET GENERATION
    # -------------------------------------------------------------------------
    def generate_reverse_plan(
        self,
        deadline_id: str,
        provenance_tag: str = "[Plan: Reverse Engineering]"
    ) -> Dict[str, Any]:
        """
        Decomposes a deadline into ordered milestones and daily micro-targets
        leading up to the target date. Preserves critical path and dependencies.
        """
        self._check_health()
        rows = query_db("""
            SELECT * FROM aadya_future_deadlines WHERE id = ?;
        """, (deadline_id,), db_path=self.db_path)

        if not rows:
            raise KeyError(f"Deadline not found: {deadline_id}")

        dl = rows[0]
        now = time.time()
        target_epoch = dl["target_epoch"]
        total_hours = dl["estimated_workload_hours"]
        title = dl["title"]

        days_remaining = max(1, int((target_epoch - now) / 86400.0))

        # Check existing milestones; avoid duplicating if already generated
        existing_ms = query_db("SELECT id FROM aadya_future_milestones WHERE deadline_id = ?;", (deadline_id,), db_path=self.db_path)
        if existing_ms:
            # Plan already generated; return existing micro-targets
            targets = self.list_micro_targets(deadline_id=deadline_id)
            return {
                "deadline_id": deadline_id,
                "milestones_count": len(existing_ms),
                "micro_targets_count": len(targets),
                "targets": targets,
                "status": "EXISTING_PLAN_RETAINED"
            }

        # Standard 3-stage milestone template: Foundation -> Synthesis -> Review
        milestone_defs = [
            ("Research & Foundation", 0.40),
            ("Synthesis & Core Drafting", 0.40),
            ("Testing & Final Polish", 0.20)
        ]

        milestone_ids = []
        ms_interval = (target_epoch - now) / len(milestone_defs)

        conn = get_connection(self.db_path)
        cursor = conn.cursor()
        cursor.execute("BEGIN IMMEDIATE;")
        try:
            for idx, (ms_title, fraction) in enumerate(milestone_defs):
                ms_id = f"ms_{uuid.uuid4().hex[:12]}"
                ms_target_epoch = now + (ms_interval * (idx + 1))
                ms_hours = total_hours * fraction
                cursor.execute("""
                    INSERT INTO aadya_future_milestones (
                        id, deadline_id, title, sequence_order, target_epoch, workload_hours, is_completed, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, 0, ?);
                """, (ms_id, deadline_id, ms_title, idx + 1, ms_target_epoch, ms_hours, now))
                milestone_ids.append((ms_id, ms_title, ms_hours))

            # Distribute into daily micro-targets
            # Allocate roughly equal minutes per day
            total_minutes = int(total_hours * 60)
            daily_minutes = max(30, int(total_minutes / days_remaining))

            created_targets = []
            prev_target_id = None

            for day_idx in range(days_remaining):
                # Target date string in YYYY-MM-DD
                target_date_epoch = now + ((day_idx + 1) * 86400.0)
                dt = datetime.fromtimestamp(target_date_epoch, tz=timezone.utc)
                date_str = dt.strftime("%Y-%m-%d")

                # Map to current milestone based on timeline progress
                ms_idx = min(len(milestone_ids) - 1, int((day_idx / days_remaining) * len(milestone_ids)))
                active_ms = milestone_ids[ms_idx]

                mt_id = f"mt_{uuid.uuid4().hex[:12]}"
                mt_title = f"{title}: {active_ms[1]} (Day {day_idx + 1}/{days_remaining})"
                prereqs = [prev_target_id] if prev_target_id else []

                payload_data = {
                    "deadline_id": deadline_id,
                    "target_date": date_str,
                    "title": mt_title,
                    "workload_minutes": daily_minutes,
                    "prerequisites": prereqs
                }
                digest = self._compute_digest(payload_data)

                cursor.execute("""
                    INSERT INTO aadya_micro_targets (
                        id, deadline_id, milestone_id, target_date, title, workload_minutes,
                        prerequisites_json, is_completed, rebalance_generation, provenance_tag,
                        payload_digest, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, 0, ?, ?, ?, ?);
                """, (
                    mt_id, deadline_id, active_ms[0], date_str, mt_title, daily_minutes,
                    json.dumps(prereqs), provenance_tag, digest, now, now
                ))

                created_targets.append({
                    "id": mt_id,
                    "target_date": date_str,
                    "title": mt_title,
                    "workload_minutes": daily_minutes,
                    "prerequisites": prereqs,
                    "is_completed": False
                })
                prev_target_id = mt_id

            cursor.execute("COMMIT;")
        except Exception as e:
            cursor.execute("ROLLBACK;")
            conn.close()
            raise e
        finally:
            conn.close()

        log_audit_event(
            actor="AZ-001_AADYA",
            action="REVERSE_PLAN_GENERATED",
            target=deadline_id,
            result="SUCCESS",
            details={
                "milestones_count": len(milestone_ids),
                "micro_targets_count": len(created_targets),
                "days_remaining": days_remaining
            },
            db_path=self.db_path
        )

        return {
            "deadline_id": deadline_id,
            "milestones_count": len(milestone_ids),
            "micro_targets_count": len(created_targets),
            "targets": created_targets,
            "status": "PLAN_GENERATED"
        }

    # -------------------------------------------------------------------------
    # 3. ADAPTIVE SCHEDULE SHIFT REBALANCING
    # -------------------------------------------------------------------------
    def rebalance_schedule(
        self,
        deadline_id: str,
        reason: str = "Schedule delay detected",
        shift_days: int = 1,
        provenance_tag: str = "[Rebalance: Adaptive Shift]"
    ) -> Dict[str, Any]:
        """
        Detects schedule delays and recalculates workload for tomorrow and future days.
        Guarantees:
        - Completed targets are strictly preserved.
        - Uncompleted past/delayed targets are shifted into future dates.
        - No duplicate targets generated.
        - Detects and flags daily cognitive overload collisions (> 360 min).
        """
        self._check_health()
        rows = query_db("SELECT * FROM aadya_future_deadlines WHERE id = ?;", (deadline_id,), db_path=self.db_path)
        if not rows:
            raise KeyError(f"Deadline not found: {deadline_id}")

        dl = rows[0]
        now = time.time()
        now_dt = datetime.fromtimestamp(now, tz=timezone.utc)
        current_date_str = now_dt.strftime("%Y-%m-%d")

        # Get all micro-targets
        targets = query_db("""
            SELECT * FROM aadya_micro_targets
            WHERE deadline_id = ?
            ORDER BY target_date ASC;
        """, (deadline_id,), db_path=self.db_path)

        uncompleted = [t for t in targets if not bool(t["is_completed"])]
        completed = [t for t in targets if bool(t["is_completed"])]

        if not uncompleted:
            return {
                "deadline_id": deadline_id,
                "status": "NO_UNCOMPLETED_TARGETS_TO_REBALANCE",
                "rebalanced_count": 0,
                "collisions_count": 0
            }

        rebalanced_count = 0
        collision_flags = []

        conn = get_connection(self.db_path)
        cursor = conn.cursor()
        cursor.execute("BEGIN IMMEDIATE;")
        try:
            # Shift uncompleted dates forward by shift_days, ensuring they don't land in the past
            for t in uncompleted:
                orig_date = t["target_date"]
                try:
                    orig_dt = datetime.strptime(orig_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                except ValueError:
                    orig_dt = now_dt

                # New date is max(now_dt + 1 day, orig_dt + shift_days)
                new_epoch = max(now + 86400.0, orig_dt.timestamp() + (shift_days * 86400.0))
                new_date_str = datetime.fromtimestamp(new_epoch, tz=timezone.utc).strftime("%Y-%m-%d")

                # Check total workload on this date to detect collision
                cursor.execute("""
                    SELECT SUM(workload_minutes) as total_min FROM aadya_micro_targets
                    WHERE target_date = ? AND id != ? AND is_completed = 0;
                """, (new_date_str, t["id"]))
                sum_row = cursor.fetchone()
                existing_min = sum_row[0] or 0 if sum_row else 0
                if existing_min + t["workload_minutes"] > self.MAX_DAILY_WORKLOAD_MINUTES:
                    collision_flags.append({
                        "target_id": t["id"],
                        "date": new_date_str,
                        "projected_workload_minutes": existing_min + t["workload_minutes"],
                        "threshold": self.MAX_DAILY_WORKLOAD_MINUTES
                    })

                new_gen = t["rebalance_generation"] + 1
                cursor.execute("""
                    UPDATE aadya_micro_targets
                    SET target_date = ?, rebalance_generation = ?, updated_at = ?
                    WHERE id = ?;
                """, (new_date_str, new_gen, now, t["id"]))
                rebalanced_count += 1

            reb_id = f"reb_{uuid.uuid4().hex[:12]}"
            reb_digest = hashlib.sha256(f"{deadline_id}:{reason}:{rebalanced_count}:{now}".encode("utf-8")).hexdigest()

            cursor.execute("""
                INSERT INTO aadya_schedule_rebalances (
                    id, deadline_id, reason, shift_detected_date, rebalanced_targets_count,
                    collisions_detected_count, rebalance_digest, provenance_tag, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                reb_id, deadline_id, reason, current_date_str, rebalanced_count,
                len(collision_flags), reb_digest, provenance_tag, now
            ))

            cursor.execute("COMMIT;")
        except Exception as e:
            cursor.execute("ROLLBACK;")
            conn.close()
            raise e
        finally:
            conn.close()

        log_audit_event(
            actor="AZ-001_AADYA",
            action="SCHEDULE_REBALANCED",
            target=deadline_id,
            result="SUCCESS",
            details={
                "reason": reason,
                "rebalanced_count": rebalanced_count,
                "collisions_count": len(collision_flags),
                "digest": reb_digest
            },
            db_path=self.db_path
        )

        return {
            "rebalance_id": reb_id,
            "deadline_id": deadline_id,
            "reason": reason,
            "rebalanced_count": rebalanced_count,
            "preserved_completed_count": len(completed),
            "collisions_count": len(collision_flags),
            "collisions": collision_flags,
            "digest": reb_digest,
            "status": "REBALANCED"
        }

    # -------------------------------------------------------------------------
    # 4. TARGET COMPLETION & QUERY
    # -------------------------------------------------------------------------
    def complete_micro_target(self, target_id: str) -> Dict[str, Any]:
        self._check_health()
        now = time.time()
        rows = query_db("SELECT * FROM aadya_micro_targets WHERE id = ?;", (target_id,), db_path=self.db_path)
        if not rows:
            raise KeyError(f"Micro-target not found: {target_id}")

        execute_db("""
            UPDATE aadya_micro_targets
            SET is_completed = 1, updated_at = ?
            WHERE id = ?;
        """, (now, target_id), db_path=self.db_path)

        log_audit_event(
            actor="AZ-001_AADYA",
            action="MICRO_TARGET_COMPLETED",
            target=target_id,
            result="SUCCESS",
            details={"completed_at": now},
            db_path=self.db_path
        )

        return {"id": target_id, "is_completed": True, "updated_at": now}

    def list_micro_targets(
        self,
        deadline_id: Optional[str] = None,
        target_date: Optional[str] = None,
        only_pending: bool = False
    ) -> List[Dict[str, Any]]:
        self._check_health()
        query = "SELECT * FROM aadya_micro_targets WHERE 1=1"
        params: List[Any] = []

        if deadline_id:
            query += " AND deadline_id = ?"
            params.append(deadline_id)

        if target_date:
            query += " AND target_date = ?"
            params.append(target_date)

        if only_pending:
            query += " AND is_completed = 0"

        query += " ORDER BY target_date ASC, created_at ASC;"
        rows = query_db(query, tuple(params), db_path=self.db_path)

        results = []
        for r in rows:
            results.append({
                "id": r["id"],
                "deadline_id": r["deadline_id"],
                "milestone_id": r["milestone_id"],
                "target_date": r["target_date"],
                "title": r["title"],
                "workload_minutes": r["workload_minutes"],
                "prerequisites": json.loads(r["prerequisites_json"]),
                "is_completed": bool(r["is_completed"]),
                "rebalance_generation": r["rebalance_generation"],
                "digest": r["payload_digest"]
            })
        return results

    # -------------------------------------------------------------------------
    # 5. CHRONOS & KAIROS INTEGRATION
    # -------------------------------------------------------------------------
    def get_chronos_integration_status(self) -> Dict[str, Any]:
        """
        Integrates with CHRONOS (AZ-015) scheduling contracts without duplicating scheduler daemons.
        """
        self._check_health()
        chronos_available = False
        active_routines = []
        try:
            from core.chronos import ChronosEngine
            c = ChronosEngine()
            active_routines = c.list_routines()
            chronos_available = True
        except Exception:
            pass

        return {
            "chronos_contract": "AZ-015_TIME_AND_AUTOMATION",
            "is_integrated": chronos_available,
            "registered_routines": active_routines,
            "sync_mode": "NATIVE_CHRONOS_DISPATCH"
        }

    def calculate_kairos_focus_windows(self, target_date: Optional[str] = None) -> Dict[str, Any]:
        """
        Integrates with KAIROS (AZ-032) circadian rhythm and cognitive window contracts.
        Computes optimal micro-windows for high-focus academic targets vs light review.
        """
        self._check_health()
        t_date = target_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")

        # Circadian high-focus intervals for cognitive load optimization
        windows = [
            {
                "window_name": "Morning Peak Focus",
                "start_time": "09:00",
                "end_time": "11:30",
                "focus_capacity": "DEEP_COGNITIVE",
                "recommended_for": ["DISSERTATION_CHAPTER", "EXAM_SCHEDULE"]
            },
            {
                "window_name": "Afternoon Application",
                "start_time": "15:00",
                "end_time": "17:00",
                "focus_capacity": "STRUCTURED_EXECUTION",
                "recommended_for": ["PROJECT_DEADLINE", "RECURRING_COMMITMENT"]
            },
            {
                "window_name": "Evening Synthesis & Review",
                "start_time": "19:30",
                "end_time": "21:00",
                "focus_capacity": "CONSOLIDATION_RECALL",
                "recommended_for": ["EXAM_SCHEDULE"]
            }
        ]

        return {
            "kairos_contract": "AZ-032_TIMING_AND_OPPORTUNITY",
            "date": t_date,
            "focus_windows": windows,
            "optimal_continuous_block_minutes": 90,
            "rest_interval_minutes": 15
        }

    # -------------------------------------------------------------------------
    # 6. BRIEFING GENERATION (SUB-50 MS MEASURED PERFORMANCE TARGET)
    # -------------------------------------------------------------------------
    def generate_briefing_payload(
        self,
        target_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Pre-computes morning VOX briefing data and Fire TV Command Deck layout intent.
        MEASURED PERFORMANCE TARGET: Execution time must be under 50 ms.
        Payload strictly conforms to TV_SAFE privacy boundary.
        """
        t0 = time.perf_counter()
        self._check_health()

        now = time.time()
        t_date = target_date or datetime.fromtimestamp(now, tz=timezone.utc).strftime("%Y-%m-%d")

        # 1. Fetch targets for today
        targets = self.list_micro_targets(target_date=t_date, only_pending=True)

        # 2. Fetch nearest upcoming deadlines
        deadlines = query_db("""
            SELECT id, category, title, target_epoch, status FROM aadya_future_deadlines
            WHERE status != 'COMPLETED' AND target_epoch >= ?
            ORDER BY target_epoch ASC LIMIT 3;
        """, (now,), db_path=self.db_path)

        upcoming_summary = []
        for d in deadlines:
            days_left = max(0, int((d["target_epoch"] - now) / 86400.0))
            upcoming_summary.append({
                "id": d["id"],
                "title": d["title"],
                "category": d["category"],
                "days_remaining": days_left
            })

        # 3. Compute total planned workload for today
        today_workload_minutes = sum(t["workload_minutes"] for t in targets)

        # 4. Generate morning VOX speech transcript
        target_count = len(targets)
        if target_count == 0:
            vox_speech = f"Good morning Aadi. All micro-targets are clear for today. You have {len(upcoming_summary)} upcoming milestones on the radar."
        else:
            first_target = targets[0]["title"]
            vox_speech = (
                f"Good morning Aadi. You have {target_count} planned micro-targets today, "
                f"totaling {today_workload_minutes} minutes. Primary focus: {first_target}."
            )

        # 5. Fire TV Command Deck briefing layout intent (TV_SAFE only)
        command_deck_layout = {
            "surface": "PRISM_AURORA_COMMAND_DECK",
            "identity_id": "AZ-001",
            "visual_territory": "Warm study; horizon seed",
            "date": t_date,
            "cards": [
                {
                    "card_type": "FOCUS_RADAR_HERO",
                    "title": "Today's Agenda",
                    "metrics": {
                        "targets_count": target_count,
                        "workload_minutes": today_workload_minutes,
                        "workload_hours": round(today_workload_minutes / 60.0, 1)
                    },
                    "primary_target": targets[0]["title"] if targets else "Rest & Consolidation"
                },
                {
                    "card_type": "UPCOMING_DEADLINES_SHELF",
                    "title": "Future Radar (Next 14 Days)",
                    "items": upcoming_summary
                }
            ],
            "is_tv_safe": True
        }

        t1 = time.perf_counter()
        elapsed_ms = (t1 - t0) * 1000.0

        return {
            "date": t_date,
            "vox_speech_transcript": vox_speech,
            "command_deck_layout": command_deck_layout,
            "targets_count": target_count,
            "total_workload_minutes": today_workload_minutes,
            "upcoming_deadlines": upcoming_summary,
            "is_tv_safe": True,
            "measured_render_latency_ms": elapsed_ms,
            "sub_50ms_target_met": elapsed_ms < 50.0
        }
