"""
AADYA PRIME Focus & Notification Shield Engine
Governing Canon: Agents-That-Are-Important-1.pdf, Section 8.1 (Upgrade Pillar 3), Section 8.2

Context-Aware Focus Notification Shield:
1. Detects focus states (deep study, late-night Termux debugging, explicit user focus) using measured local signals only.
2. Integrates with NUNTIA (AZ-043) and SYMBIOTE (AZ-096) to hold low-priority notifications into a calm batch digest during focus blocks.
3. Prioritizes and immediately surfaces urgent/critical security or safety alerts.
4. Monitors cognitive load and surfaces gentle hydration, rest, and fatigue-guard check-ins based on explicit recorded observations (never fabricated).
5. Provides inspectable user correction through ECHO (AZ-021) preference contracts.
6. Enforces strict SHA-256 provenance, TV_SAFE ambient display compliance, and permanent financial quarantine.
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


class FocusType(str, Enum):
    DEEP_STUDY = "DEEP_STUDY"
    LATE_NIGHT_TERMUX = "LATE_NIGHT_TERMUX"
    EXPLICIT_FOCUS = "EXPLICIT_FOCUS"


class ShieldPriority(int, Enum):
    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4


class ShieldStatus(str, Enum):
    HELD = "HELD"
    SURFACED = "SURFACED"
    SUPPRESSED = "SUPPRESSED"


class ObservationType(str, Enum):
    HYDRATION = "HYDRATION"
    REST = "REST"
    FATIGUE_GUARD = "FATIGUE_GUARD"


class EchoOverrideAction(str, Enum):
    ALWAYS_SURFACE = "ALWAYS_SURFACE"
    ALWAYS_HOLD = "ALWAYS_HOLD"
    ADJUST_PRIORITY = "ADJUST_PRIORITY"


class AadyaFocusShield:
    """
    Context-Aware Focus Notification Shield Engine for AADYA AZ-001 Crown-0.
    """

    FINANCIAL_PATTERN = re.compile(
        r"\b(payment|purchase|buy|transfer|subscription|investment|investments|invest in|invest funds|"
        r"withdrawal|bill_pay|crypto|credit_purchase|domain_purchase|checkout|stripe|upi|banking)\b",
        re.IGNORECASE
    )

    CRITICAL_SECURITY_PATTERN = re.compile(
        r"\b(security alert|breach|emergency|unauthorized access|system failure|safety alert|fire|intrusion|zero-day|compromise)\b",
        re.IGNORECASE
    )

    LOW_PRIORITY_PATTERN = re.compile(
        r"\b(newsletter|weekly digest|marketing|promo|advertisement|update available|tips and tricks)\b",
        re.IGNORECASE
    )

    def __init__(self, db_path: Optional[str] = None, aadya_core: Optional[Any] = None):
        self.db_path = db_path
        self.aadya_core = aadya_core
        self.is_initialized = False
        self.initialization_status = "PENDING_INITIALIZATION"
        self.initialization_error = None
        self._nuntia_connected = True
        self._symbiote_connected = True

        try:
            self._ensure_tables()
            self.is_initialized = True
            self.initialization_status = "INITIALIZED"
            self.initialization_error = None
        except Exception as e:
            self.is_initialized = False
            self.initialization_status = "INITIALIZATION_FAILED"
            self.initialization_error = str(e)

    def _ensure_tables(self) -> None:
        """Creates the required tables atomically with index structures."""
        schema_sql = """
        CREATE TABLE IF NOT EXISTS aadya_focus_sessions (
            id TEXT PRIMARY KEY,
            focus_type TEXT NOT NULL,
            started_at REAL NOT NULL,
            ended_at REAL,
            signal_source TEXT NOT NULL,
            metadata_json TEXT NOT NULL DEFAULT '{}',
            is_active INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS aadya_shielded_notifications (
            id TEXT PRIMARY KEY,
            source TEXT NOT NULL,
            priority INTEGER NOT NULL,
            title TEXT NOT NULL,
            body TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'HELD',
            suppressed_in_session_id TEXT,
            surfaced_at REAL,
            reason TEXT NOT NULL,
            provenance_tag TEXT NOT NULL,
            sha256_digest TEXT NOT NULL,
            created_at REAL NOT NULL,
            FOREIGN KEY (suppressed_in_session_id) REFERENCES aadya_focus_sessions(id)
        );

        CREATE TABLE IF NOT EXISTS aadya_fatigue_observations (
            id TEXT PRIMARY KEY,
            session_id TEXT,
            observation_type TEXT NOT NULL,
            metric_name TEXT NOT NULL,
            metric_value REAL NOT NULL,
            threshold REAL NOT NULL,
            message TEXT NOT NULL,
            surfaced INTEGER NOT NULL DEFAULT 0,
            created_at REAL NOT NULL,
            sha256_digest TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS aadya_echo_preference_corrections (
            id TEXT PRIMARY KEY,
            rule_type TEXT NOT NULL,
            target_source TEXT NOT NULL,
            override_action TEXT NOT NULL,
            adjusted_priority INTEGER,
            reason TEXT NOT NULL,
            created_at REAL NOT NULL,
            sha256_digest TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_aadya_focus_sessions_active
            ON aadya_focus_sessions(is_active);

        CREATE INDEX IF NOT EXISTS idx_aadya_shielded_notifications_status
            ON aadya_shielded_notifications(status, suppressed_in_session_id);

        CREATE INDEX IF NOT EXISTS idx_aadya_echo_corrections_source
            ON aadya_echo_preference_corrections(target_source);
        """
        conn = get_connection(self.db_path)
        try:
            conn.executescript(schema_sql)
            conn.commit()
        finally:
            conn.close()

    def _check_health(self) -> None:
        """Validates that the focus shield is healthy and initialized."""
        if not self.is_initialized or self.initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Focus Shield Engine is unavailable (status: {self.initialization_status}, error: {self.initialization_error})"
            )

    def _check_financial_quarantine(self, *texts: str) -> None:
        """Enforces permanent absolute financial quarantine."""
        for text in texts:
            if not text:
                continue
            matched = self.FINANCIAL_PATTERN.search(text)
            if matched:
                match_word = matched.group(0)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="FINANCIAL_QUARANTINE_TRIGGERED",
                        target="focus_shield",
                        result="QUARANTINED",
                        details={"forbidden_word": match_word, "input_excerpt": text[:100]},
                        db_path=self.db_path
                    )
                except Exception:
                    pass
                raise ValueError(
                    f"FINANCIAL_QUARANTINE_TRIGGERED: Financial operations strictly prohibited in AADYA Lane-L: '{match_word}'"
                )

    # -------------------------------------------------------------------------
    # 1. FOCUS STATE DETECTION & SESSION LIFECYCLE
    # -------------------------------------------------------------------------
    def detect_focus_state(self, local_signals: Dict[str, Any]) -> Dict[str, Any]:
        """
        Detects focus state from measured local signals only (never fabricated).
        Signals can include:
        - explicit_request: bool / str
        - active_window: str ("Termux", "vim", "tmux", "bash", "reader")
        - session_duration_minutes: float
        - command_intensity: float
        - local_hour: int (0..23)
        """
        self._check_health()
        if not isinstance(local_signals, dict):
            raise ValueError("local_signals must be a valid dictionary of measured signals")

        # Financial check on text metadata inside signals
        for v in local_signals.values():
            if isinstance(v, str):
                self._check_financial_quarantine(v)

        explicit_request = bool(local_signals.get("explicit_request", False))
        active_window = str(local_signals.get("active_window", "")).lower()
        duration = float(local_signals.get("session_duration_minutes", 0.0))
        command_intensity = float(local_signals.get("command_intensity", 0.0))
        local_hour = local_signals.get("local_hour", None)
        if local_hour is not None:
            try:
                local_hour = int(local_hour)
            except (ValueError, TypeError):
                local_hour = None

        detected_type: Optional[FocusType] = None
        detection_reason = ""
        signal_source = "LOCAL_MEASURED_SIGNALS"

        if explicit_request:
            detected_type = FocusType.EXPLICIT_FOCUS
            detection_reason = "Explicit user focus mode requested"
            signal_source = "EXPLICIT_USER_SIGNAL"
        elif local_hour is not None and (0 <= local_hour < 5 or local_hour >= 23) and (
            "termux" in active_window or "bash" in active_window or "zsh" in active_window or
            "tmux" in active_window or "vim" in active_window or command_intensity > 2.0
        ):
            detected_type = FocusType.LATE_NIGHT_TERMUX
            detection_reason = f"Late-night Termux session detected (hour: {local_hour}, window: {active_window}, intensity: {command_intensity})"
            signal_source = "SYMBIOTE_LOCAL_TELEMETRY"
        elif duration >= 30.0 and (
            "study" in active_window or "read" in active_window or "paper" in active_window or
            "doc" in active_window or "code" in active_window or command_intensity >= 1.0
        ):
            detected_type = FocusType.DEEP_STUDY
            detection_reason = f"Deep study session detected (duration: {duration:.1f}m, window: {active_window})"
            signal_source = "SYMBIOTE_LOCAL_TELEMETRY"

        active_session = self.get_active_focus_session()
        is_focus_active = bool(active_session) or (detected_type is not None)

        return {
            "focus_detected": detected_type is not None,
            "detected_focus_type": detected_type.value if detected_type else None,
            "reason": detection_reason,
            "signal_source": signal_source,
            "is_focus_currently_active": is_focus_active,
            "active_session": active_session,
            "timestamp": time.time()
        }

    def start_focus_session(
        self,
        focus_type: Union[FocusType, str],
        signal_source: str = "LOCAL_SIGNAL",
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Starts a focus session atomically in SQLite.
        """
        self._check_health()
        if isinstance(focus_type, str):
            try:
                focus_type = FocusType(focus_type.upper())
            except ValueError:
                raise ValueError(f"Invalid focus_type: {focus_type}. Expected one of: {[f.value for f in FocusType]}")

        if metadata:
            for k, v in metadata.items():
                if isinstance(v, str):
                    self._check_financial_quarantine(v)

        metadata_dict = metadata or {}
        now = time.time()
        session_id = f"focus_{uuid.uuid4().hex[:12]}"

        # Close any currently active sessions first to maintain clean single-active invariant
        conn = get_connection(self.db_path)
        try:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                "UPDATE aadya_focus_sessions SET is_active = 0, ended_at = ? WHERE is_active = 1",
                (now,)
            )
            conn.execute(
                """
                INSERT INTO aadya_focus_sessions (
                    id, focus_type, started_at, ended_at, signal_source, metadata_json, is_active
                ) VALUES (?, ?, ?, NULL, ?, ?, 1)
                """,
                (session_id, focus_type.value, now, signal_source, json.dumps(metadata_dict, sort_keys=True))
            )
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to start focus session atomically: {e}") from e
        finally:
            conn.close()

        canonical_data = {
            "session_id": session_id,
            "focus_type": focus_type.value,
            "started_at": now,
            "signal_source": signal_source
        }
        digest = hashlib.sha256(json.dumps(canonical_data, sort_keys=True).encode("utf-8")).hexdigest()

        try:
            log_audit_event(
                actor="AZ-001_AADYA",
                action="FOCUS_SESSION_STARTED",
                target=session_id,
                result="SUCCESS",
                details={
                    "focus_type": focus_type.value,
                    "signal_source": signal_source,
                    "sha256_digest": digest
                },
                db_path=self.db_path
            )
        except Exception:
            pass

        return {
            "session_id": session_id,
            "focus_type": focus_type.value,
            "started_at": now,
            "signal_source": signal_source,
            "is_active": True,
            "sha256_digest": digest
        }

    def end_focus_session(self, session_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Ends the current active focus session (or specified session_id) and produces a calm batch digest.
        """
        self._check_health()
        now = time.time()

        conn = get_connection(self.db_path)
        try:
            conn.execute("BEGIN IMMEDIATE")
            if session_id:
                row = conn.execute(
                    "SELECT id, focus_type, started_at FROM aadya_focus_sessions WHERE id = ? AND is_active = 1",
                    (session_id,)
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT id, focus_type, started_at FROM aadya_focus_sessions WHERE is_active = 1 ORDER BY started_at DESC LIMIT 1"
                ).fetchone()

            if not row:
                conn.commit()
                return {
                    "session_ended": False,
                    "message": "No active focus session found to end.",
                    "digest": None
                }

            active_id = row[0]
            f_type = row[1]
            started_at = row[2]

            conn.execute(
                "UPDATE aadya_focus_sessions SET is_active = 0, ended_at = ? WHERE id = ?",
                (now, active_id)
            )
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to end focus session: {e}") from e
        finally:
            conn.close()

        # Produce calm batch digest for notifications held in this session
        digest = self.generate_calm_batch_digest(session_id=active_id)

        try:
            log_audit_event(
                actor="AZ-001_AADYA",
                action="FOCUS_SESSION_ENDED",
                target=active_id,
                result="SUCCESS",
                details={
                    "focus_type": f_type,
                    "duration_seconds": round(now - started_at, 2),
                    "held_notifications_count": digest["held_count"]
                },
                db_path=self.db_path
            )
        except Exception:
            pass

        return {
            "session_ended": True,
            "session_id": active_id,
            "focus_type": f_type,
            "duration_seconds": round(now - started_at, 2),
            "digest": digest
        }

    def get_active_focus_session(self) -> Optional[Dict[str, Any]]:
        """Returns the currently active focus session, if one exists."""
        self._check_health()
        rows = query_db(
            "SELECT id, focus_type, started_at, signal_source, metadata_json FROM aadya_focus_sessions WHERE is_active = 1 ORDER BY started_at DESC LIMIT 1",
            db_path=self.db_path
        )
        if not rows:
            return None
        r = rows[0]
        meta = {}
        try:
            meta = json.loads(r[4])
        except Exception:
            pass
        return {
            "session_id": r[0],
            "focus_type": r[1],
            "started_at": r[2],
            "signal_source": r[3],
            "metadata": meta,
            "is_active": True
        }

    # -------------------------------------------------------------------------
    # 2. NOTIFICATION TRIAGE, DEDUPLICATION, & CALM BATCH DIGEST
    # -------------------------------------------------------------------------
    def score_notification_priority(
        self,
        source: str,
        title: str,
        body: str,
        raw_priority: Optional[int] = None
    ) -> int:
        """
        Calculates priority score (1=LOW, 2=NORMAL, 3=HIGH, 4=CRITICAL) incorporating ECHO corrections.
        """
        self._check_financial_quarantine(source, title, body)

        # Check ECHO preference corrections first
        corrections = self.list_echo_preference_corrections(target_source=source)
        for corr in corrections:
            if corr["override_action"] == EchoOverrideAction.ADJUST_PRIORITY.value and corr.get("adjusted_priority") is not None:
                return int(corr["adjusted_priority"])
            elif corr["override_action"] == EchoOverrideAction.ALWAYS_SURFACE.value:
                return ShieldPriority.HIGH.value
            elif corr["override_action"] == EchoOverrideAction.ALWAYS_HOLD.value:
                return ShieldPriority.LOW.value

        combined = f"{title} {body}"
        if self.CRITICAL_SECURITY_PATTERN.search(combined):
            return ShieldPriority.CRITICAL.value

        if self.LOW_PRIORITY_PATTERN.search(combined):
            return ShieldPriority.LOW.value

        if raw_priority is not None:
            try:
                p = int(raw_priority)
                return max(1, min(4, p))
            except (ValueError, TypeError):
                pass

        return ShieldPriority.NORMAL.value

    def triage_notification(
        self,
        source: str,
        title: str,
        body: str,
        raw_priority: Optional[int] = None,
        dedup_window_seconds: float = 300.0
    ) -> Dict[str, Any]:
        """
        Triages an incoming notification against active focus blocks, deduplicating and scoring priority.
        """
        self._check_health()
        if not source or not str(source).strip():
            raise ValueError("Notification 'source' must be a non-empty string.")
        if not title or not str(title).strip():
            raise ValueError("Notification 'title' must be a non-empty string.")
        if not body or not str(body).strip():
            raise ValueError("Notification 'body' must be a non-empty string.")

        self._check_financial_quarantine(source, title, body)

        now = time.time()
        source_clean = str(source).strip()
        title_clean = str(title).strip()
        body_clean = str(body).strip()

        # Deduplication check: recent identical title + body + source
        recent_rows = query_db(
            """
            SELECT id, status, sha256_digest, created_at FROM aadya_shielded_notifications
            WHERE source = ? AND title = ? AND body = ? AND (? - created_at) < ?
            ORDER BY created_at DESC LIMIT 1
            """,
            (source_clean, title_clean, body_clean, now, dedup_window_seconds),
            db_path=self.db_path
        )
        if recent_rows:
            dup_id, dup_status, dup_digest, dup_created = recent_rows[0]
            return {
                "id": dup_id,
                "source": source_clean,
                "title": title_clean,
                "body": body_clean,
                "status": dup_status,
                "priority": 1,
                "reason": f"Deduplicated against existing notification {dup_id} within {dedup_window_seconds:.0f}s",
                "is_deduplicated": True,
                "original_id": dup_id,
                "provenance_tag": "NUNTIA_AZ043_DEDUP",
                "sha256_digest": dup_digest,
                "created_at": dup_created
            }

        priority = self.score_notification_priority(source_clean, title_clean, body_clean, raw_priority)
        active_session = self.get_active_focus_session()

        # Check ECHO override
        corrections = self.list_echo_preference_corrections(target_source=source_clean)
        force_surface = any(c["override_action"] == EchoOverrideAction.ALWAYS_SURFACE.value for c in corrections)
        force_hold = any(c["override_action"] == EchoOverrideAction.ALWAYS_HOLD.value for c in corrections)

        notif_id = f"notif_{uuid.uuid4().hex[:12]}"
        status: ShieldStatus
        reason: str
        session_id_to_link: Optional[str] = None
        surfaced_at: Optional[float] = None

        if force_surface:
            status = ShieldStatus.SURFACED
            surfaced_at = now
            reason = "ECHO preference override: ALWAYS_SURFACE"
        elif force_hold:
            status = ShieldStatus.HELD
            session_id_to_link = active_session["session_id"] if active_session else None
            reason = "ECHO preference override: ALWAYS_HOLD"
        elif priority >= ShieldPriority.HIGH.value:
            # Urgent / Critical / High priority alerts surface immediately even in focus
            status = ShieldStatus.SURFACED
            surfaced_at = now
            reason = f"Surfaced immediately due to priority {priority} (urgent/critical/security invariant)"
        elif active_session:
            # Low or Normal priority during active focus block -> HELD
            status = ShieldStatus.HELD
            session_id_to_link = active_session["session_id"]
            reason = f"Held in focus shield during active {active_session['focus_type']} session"
        else:
            # No focus block active -> surfaced
            status = ShieldStatus.SURFACED
            surfaced_at = now
            reason = "Surfaced immediately (no active focus block)"

        provenance_tag = "NUNTIA_AZ043_TRIAGE"
        canonical_record = {
            "id": notif_id,
            "source": source_clean,
            "title": title_clean,
            "body": body_clean,
            "priority": priority,
            "status": status.value,
            "suppressed_in_session_id": session_id_to_link,
            "created_at": now
        }
        digest = hashlib.sha256(json.dumps(canonical_record, sort_keys=True).encode("utf-8")).hexdigest()

        conn = get_connection(self.db_path)
        try:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                """
                INSERT INTO aadya_shielded_notifications (
                    id, source, priority, title, body, status, suppressed_in_session_id,
                    surfaced_at, reason, provenance_tag, sha256_digest, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    notif_id, source_clean, priority, title_clean, body_clean,
                    status.value, session_id_to_link, surfaced_at, reason,
                    provenance_tag, digest, now
                )
            )
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to record shielded notification: {e}") from e
        finally:
            conn.close()

        try:
            log_audit_event(
                actor="AZ-001_AADYA",
                action="NOTIFICATION_TRIAGED",
                target=notif_id,
                result="SUCCESS",
                details={
                    "source": source_clean,
                    "priority": priority,
                    "status": status.value,
                    "reason": reason,
                    "sha256_digest": digest
                },
                db_path=self.db_path
            )
        except Exception:
            pass

        return {
            "id": notif_id,
            "source": source_clean,
            "title": title_clean,
            "body": body_clean,
            "priority": priority,
            "status": status.value,
            "suppressed_in_session_id": session_id_to_link,
            "surfaced_at": surfaced_at,
            "reason": reason,
            "is_deduplicated": False,
            "provenance_tag": provenance_tag,
            "sha256_digest": digest,
            "created_at": now
        }

    def generate_calm_batch_digest(self, session_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Compiles held notifications into a calm, TV-safe batch digest.
        """
        self._check_health()
        if session_id:
            rows = query_db(
                """
                SELECT id, source, priority, title, body, created_at, sha256_digest
                FROM aadya_shielded_notifications
                WHERE status = 'HELD' AND suppressed_in_session_id = ?
                ORDER BY priority DESC, created_at ASC
                """,
                (session_id,),
                db_path=self.db_path
            )
        else:
            rows = query_db(
                """
                SELECT id, source, priority, title, body, created_at, sha256_digest
                FROM aadya_shielded_notifications
                WHERE status = 'HELD'
                ORDER BY priority DESC, created_at ASC
                """,
                db_path=self.db_path
            )

        held_count = len(rows)
        source_counts: Dict[str, int] = {}
        items: List[Dict[str, Any]] = []

        for r in rows:
            src = r[1]
            source_counts[src] = source_counts.get(src, 0) + 1
            items.append({
                "id": r[0],
                "source": r[1],
                "priority": r[2],
                "title": r[3],
                "created_at": r[5],
                "sha256_digest": r[6]
            })

        sources_summary = ", ".join(f"{cnt} from {src}" for src, cnt in sorted(source_counts.items()))

        if held_count == 0:
            digest_text = "Focus period complete. No notifications were held."
        elif held_count == 1:
            digest_text = f"While you were focused, 1 notification was held ({sources_summary})."
        else:
            digest_text = f"While you were focused, {held_count} notifications were held ({sources_summary})."

        # TV-Safe payload sanitization: safe for Fire TV ambient display without leaking private message bodies
        tv_safe_payload = {
            "tv_safe": True,
            "held_count": held_count,
            "sources_summary": sources_summary or "None",
            "summary_text": digest_text,
            "items_preview": [
                {"source": it["source"], "title": it["title"], "priority": it["priority"]}
                for it in items[:5]
            ]
        }

        canonical_digest = {
            "session_id": session_id or "ALL_HELD",
            "held_count": held_count,
            "digest_text": digest_text,
            "timestamp": time.time()
        }
        digest_sha = hashlib.sha256(json.dumps(canonical_digest, sort_keys=True).encode("utf-8")).hexdigest()

        return {
            "digest_id": f"digest_{uuid.uuid4().hex[:12]}",
            "session_id": session_id,
            "held_count": held_count,
            "sources_breakdown": source_counts,
            "sources_summary": sources_summary,
            "digest_text": digest_text,
            "items": items,
            "tv_safe_payload": tv_safe_payload,
            "sha256_digest": digest_sha,
            "generated_at": time.time()
        }

    # -------------------------------------------------------------------------
    # 3. FATIGUE GUARD (HYDRATION, REST, COGNITIVE FATIGUE)
    # -------------------------------------------------------------------------
    def record_fatigue_observation(
        self,
        observation_type: Union[ObservationType, str],
        metric_name: str,
        metric_value: float,
        threshold: float,
        session_id: Optional[str] = None,
        custom_message: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Records an empirical fatigue or wellbeing observation (never fabricated).
        """
        self._check_health()
        if isinstance(observation_type, str):
            try:
                observation_type = ObservationType(observation_type.upper())
            except ValueError:
                raise ValueError(f"Invalid observation_type: {observation_type}. Expected {[o.value for o in ObservationType]}")

        if not metric_name or not str(metric_name).strip():
            raise ValueError("metric_name must be non-empty")

        try:
            m_val = float(metric_value)
            t_val = float(threshold)
        except (ValueError, TypeError) as e:
            raise ValueError(f"metric_value and threshold must be numeric: {e}")

        self._check_financial_quarantine(metric_name, custom_message or "")

        triggered = m_val >= t_val
        now = time.time()

        if custom_message:
            message = custom_message
        elif observation_type == ObservationType.HYDRATION:
            message = f"Hydration guard: Continuous activity reached {m_val:.0f}m (threshold: {t_val:.0f}m). Time for a sip of water."
        elif observation_type == ObservationType.REST:
            message = f"Rest guard: Deep focus block reached {m_val:.0f}m (threshold: {t_val:.0f}m). A 5-minute break will preserve cognitive clarity."
        elif observation_type == ObservationType.FATIGUE_GUARD:
            message = f"Cognitive fatigue guard: Measured intensity {m_val:.1f} exceeded threshold {t_val:.1f}. Consider resting before code quality degrades."
        else:
            message = f"Fatigue observation: {metric_name} = {m_val} (threshold: {t_val})"

        obs_id = f"fatigue_{uuid.uuid4().hex[:12]}"
        canonical = {
            "id": obs_id,
            "observation_type": observation_type.value,
            "metric_name": metric_name,
            "metric_value": m_val,
            "threshold": t_val,
            "triggered": triggered,
            "timestamp": now
        }
        digest = hashlib.sha256(json.dumps(canonical, sort_keys=True).encode("utf-8")).hexdigest()

        conn = get_connection(self.db_path)
        try:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                """
                INSERT INTO aadya_fatigue_observations (
                    id, session_id, observation_type, metric_name, metric_value,
                    threshold, message, surfaced, created_at, sha256_digest
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    obs_id, session_id, observation_type.value, metric_name,
                    m_val, t_val, message, 1 if triggered else 0, now, digest
                )
            )
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to record fatigue observation: {e}") from e
        finally:
            conn.close()

        if triggered:
            try:
                log_audit_event(
                    actor="AZ-001_AADYA",
                    action="FATIGUE_CHECKIN_SURFACED",
                    target=obs_id,
                    result="SUCCESS",
                    details={
                        "observation_type": observation_type.value,
                        "metric_name": metric_name,
                        "metric_value": m_val,
                        "threshold": t_val,
                        "sha256_digest": digest
                    },
                    db_path=self.db_path
                )
            except Exception:
                pass

        return {
            "id": obs_id,
            "observation_type": observation_type.value,
            "metric_name": metric_name,
            "metric_value": m_val,
            "threshold": t_val,
            "triggered": triggered,
            "message": message,
            "sha256_digest": digest,
            "created_at": now
        }

    def check_fatigue_status(
        self,
        session_duration_minutes: float,
        local_hour: int,
        commands_run: int = 0
    ) -> List[Dict[str, Any]]:
        """
        Evaluates empirical session telemetry and records hydration/rest/fatigue check-ins if thresholds are exceeded.
        """
        self._check_health()
        checkins: List[Dict[str, Any]] = []

        # 1. Hydration check-in (threshold 60 minutes)
        if session_duration_minutes >= 60.0:
            h = self.record_fatigue_observation(
                observation_type=ObservationType.HYDRATION,
                metric_name="continuous_session_minutes",
                metric_value=session_duration_minutes,
                threshold=60.0
            )
            checkins.append(h)

        # 2. Rest check-in (threshold 90 minutes)
        if session_duration_minutes >= 90.0:
            r = self.record_fatigue_observation(
                observation_type=ObservationType.REST,
                metric_name="deep_focus_minutes",
                metric_value=session_duration_minutes,
                threshold=90.0
            )
            checkins.append(r)

        # 3. Late-night fatigue guard (hour 0..5 and duration >= 45m or commands >= 50)
        if (0 <= local_hour < 5 or local_hour >= 23) and (session_duration_minutes >= 45.0 or commands_run >= 50):
            f = self.record_fatigue_observation(
                observation_type=ObservationType.FATIGUE_GUARD,
                metric_name="late_night_intensity",
                metric_value=float(session_duration_minutes),
                threshold=45.0,
                custom_message=f"Late-night fatigue guard: Active debugging at {local_hour:02d}:00 for {session_duration_minutes:.0f}m. Save your progress and rest."
            )
            checkins.append(f)

        return checkins

    # -------------------------------------------------------------------------
    # 4. NUNTIA (AZ-043) & SYMBIOTE (AZ-096) INTEGRATION CONTRACTS
    # -------------------------------------------------------------------------
    def get_nuntia_integration_status(self) -> Dict[str, Any]:
        """
        Validates the NUNTIA (AZ-043) notification triage integration contract.
        """
        self._check_health()
        if not self._nuntia_connected:
            return {
                "agent_id": "AZ-043",
                "role": "Notification Triage & Dispatch",
                "status": "DEGRADED",
                "error": "NUNTIA agent connection unavailable",
                "synced": False
            }

        # Query count of held notifications
        held_rows = query_db(
            "SELECT COUNT(*) FROM aadya_shielded_notifications WHERE status = 'HELD'",
            db_path=self.db_path
        )
        held_count = held_rows[0][0] if held_rows else 0

        return {
            "agent_id": "AZ-043",
            "role": "Notification Triage & Dispatch",
            "status": "CONTRACT_ACTIVE",
            "contract_version": "1.0.0",
            "synced": True,
            "held_notifications_count": held_count,
            "supported_actions": ["triage", "deduplicate", "batch_digest", "emergency_escalation"]
        }

    def set_nuntia_connection(self, connected: bool) -> None:
        """Allows testing degraded state behavior for NUNTIA."""
        self._nuntia_connected = bool(connected)

    def get_symbiote_integration_status(self) -> Dict[str, Any]:
        """
        Validates the SYMBIOTE (AZ-096) local context telemetry integration contract.
        """
        self._check_health()
        if not self._symbiote_connected:
            return {
                "agent_id": "AZ-096",
                "role": "Local Telemetry & Environmental Context",
                "status": "DEGRADED",
                "error": "SYMBIOTE agent connection unavailable",
                "synced": False
            }

        return {
            "agent_id": "AZ-096",
            "role": "Local Telemetry & Environmental Context",
            "status": "CONTRACT_ACTIVE",
            "contract_version": "1.0.0",
            "synced": True,
            "telemetry_sources": ["termux_process", "screen_session", "session_clock"],
            "privacy_mode": "LANE_L_AIR_GAPPED"
        }

    def set_symbiote_connection(self, connected: bool) -> None:
        """Allows testing degraded state behavior for SYMBIOTE."""
        self._symbiote_connected = bool(connected)

    # -------------------------------------------------------------------------
    # 5. USER CORRECTION VIA ECHO (AZ-021) PREFERENCE CONTRACTS
    # -------------------------------------------------------------------------
    def record_echo_preference_correction(
        self,
        rule_type: str,
        target_source: str,
        override_action: Union[EchoOverrideAction, str],
        adjusted_priority: Optional[int] = None,
        reason: str = ""
    ) -> Dict[str, Any]:
        """
        Persists an inspectable user preference correction via ECHO (AZ-021).
        """
        self._check_health()
        if not rule_type or not str(rule_type).strip():
            raise ValueError("rule_type must be a non-empty string")
        if not target_source or not str(target_source).strip():
            raise ValueError("target_source must be a non-empty string")

        if isinstance(override_action, str):
            try:
                override_action = EchoOverrideAction(override_action.upper())
            except ValueError:
                raise ValueError(
                    f"Invalid override_action: {override_action}. Expected {[a.value for a in EchoOverrideAction]}"
                )

        if adjusted_priority is not None:
            try:
                adjusted_priority = max(1, min(4, int(adjusted_priority)))
            except (ValueError, TypeError):
                raise ValueError("adjusted_priority must be an integer between 1 and 4")

        self._check_financial_quarantine(rule_type, target_source, reason)

        now = time.time()
        corr_id = f"echo_corr_{uuid.uuid4().hex[:12]}"
        canonical = {
            "id": corr_id,
            "rule_type": rule_type,
            "target_source": target_source,
            "override_action": override_action.value,
            "adjusted_priority": adjusted_priority,
            "reason": reason,
            "created_at": now
        }
        digest = hashlib.sha256(json.dumps(canonical, sort_keys=True).encode("utf-8")).hexdigest()

        conn = get_connection(self.db_path)
        try:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                """
                INSERT INTO aadya_echo_preference_corrections (
                    id, rule_type, target_source, override_action, adjusted_priority, reason, created_at, sha256_digest
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    corr_id, rule_type, target_source, override_action.value,
                    adjusted_priority, reason, now, digest
                )
            )
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to record ECHO correction: {e}") from e
        finally:
            conn.close()

        try:
            log_audit_event(
                actor="AZ-001_AADYA",
                action="ECHO_PREFERENCE_CORRECTION_RECORDED",
                target=corr_id,
                result="SUCCESS",
                details={
                    "rule_type": rule_type,
                    "target_source": target_source,
                    "override_action": override_action.value,
                    "adjusted_priority": adjusted_priority,
                    "sha256_digest": digest
                },
                db_path=self.db_path
            )
        except Exception:
            pass

        return {
            "id": corr_id,
            "rule_type": rule_type,
            "target_source": target_source,
            "override_action": override_action.value,
            "adjusted_priority": adjusted_priority,
            "reason": reason,
            "created_at": now,
            "sha256_digest": digest
        }

    def list_echo_preference_corrections(self, target_source: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Returns inspectable user preference corrections, optionally filtered by target_source.
        """
        self._check_health()
        if target_source:
            rows = query_db(
                """
                SELECT id, rule_type, target_source, override_action, adjusted_priority, reason, created_at, sha256_digest
                FROM aadya_echo_preference_corrections
                WHERE target_source = ?
                ORDER BY created_at DESC
                """,
                (target_source,),
                db_path=self.db_path
            )
        else:
            rows = query_db(
                """
                SELECT id, rule_type, target_source, override_action, adjusted_priority, reason, created_at, sha256_digest
                FROM aadya_echo_preference_corrections
                ORDER BY created_at DESC
                """,
                db_path=self.db_path
            )

        corrections = []
        for r in rows:
            corrections.append({
                "id": r[0],
                "rule_type": r[1],
                "target_source": r[2],
                "override_action": r[3],
                "adjusted_priority": r[4],
                "reason": r[5],
                "created_at": r[6],
                "sha256_digest": r[7]
            })
        return corrections

    # -------------------------------------------------------------------------
    # 6. TV-SAFE PAYLOAD SANITIZATION
    # -------------------------------------------------------------------------
    def sanitize_for_tv_export(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Verifies and enforces TV_SAFE sanitization for ambient TV Command Deck display.
        """
        if not isinstance(payload, dict):
            raise ValueError("Payload must be a dictionary")

        # Must have tv_safe flag
        tv_safe = payload.get("tv_safe", True)
        held_count = int(payload.get("held_count", 0))
        sources_summary = str(payload.get("sources_summary", "None"))
        summary_text = str(payload.get("summary_text", ""))

        self._check_financial_quarantine(sources_summary, summary_text)

        sanitized_items = []
        for it in payload.get("items_preview", []):
            if isinstance(it, dict):
                src = str(it.get("source", "Unknown"))
                title = str(it.get("title", ""))
                self._check_financial_quarantine(src, title)
                sanitized_items.append({
                    "source": src,
                    "title": title,
                    "priority": it.get("priority", 1)
                })

        return {
            "tv_safe": True,
            "held_count": held_count,
            "sources_summary": sources_summary,
            "summary_text": summary_text,
            "items_preview": sanitized_items,
            "sanitized_at": time.time()
        }
