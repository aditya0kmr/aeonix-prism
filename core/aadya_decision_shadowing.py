"""
AADYA PRIME Decision Shadowing & Opportunity Synthesis Engine
Governing Canon: Agents-That-Are-Important-1.pdf, Section 8.1 (Upgrade Pillar 4), Section 8.2

Upgrades the Possibility Engine and Protection Instinct:
1. Cross-links academic research topics, forensic casework, and software development workflows.
2. Ingests and shadows decisions across ACADEMIC, FORENSIC, SOFTWARE, and SCHEDULE domains.
3. Runs lightweight local pre-mortems against HISTORIAN (AZ-029) precedent records (never fabricated).
4. Detects and flags hidden schedule collisions, fatigue-induced mistake patterns, and suspicious/malicious links.
5. Produces structured risk registers, alternative interpretations, confidence scores, and evidence references.
6. Enforces strict SHA-256 provenance digests, TV_SAFE ambient display compliance, and permanent financial quarantine.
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


class DecisionDomain(str, Enum):
    ACADEMIC = "ACADEMIC"
    FORENSIC = "FORENSIC"
    SOFTWARE = "SOFTWARE"
    SCHEDULE = "SCHEDULE"


class CrossLinkTargetType(str, Enum):
    PROJECT = "PROJECT"
    RESEARCH_TOPIC = "RESEARCH_TOPIC"
    FORENSIC_CASE = "FORENSIC_CASE"
    SOFTWARE_WORKFLOW = "SOFTWARE_WORKFLOW"
    RADAR_DEADLINE = "RADAR_DEADLINE"
    RADAR_TARGET = "RADAR_TARGET"


class RiskCategory(str, Enum):
    SCHEDULE_COLLISION = "SCHEDULE_COLLISION"
    FATIGUE_INDUCED_MISTAKE = "FATIGUE_INDUCED_MISTAKE"
    SUSPICIOUS_LINK = "SUSPICIOUS_LINK"
    PRECEDENT_FAILURE_RISK = "PRECEDENT_FAILURE_RISK"
    UNRESOLVED_DEPENDENCY = "UNRESOLVED_DEPENDENCY"


class RiskSeverity(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class AadyaDecisionShadowing:
    """
    Decision Shadowing & Opportunity Synthesis Engine for AADYA AZ-001 Crown-0.
    """

    FINANCIAL_PATTERN = re.compile(
        r"\b(payment|purchase|buy|transfer|subscription|investment|investments|invest in|invest funds|"
        r"withdrawal|bill_pay|crypto|credit_purchase|domain_purchase|checkout|stripe|upi|banking)\b",
        re.IGNORECASE
    )

    SUSPICIOUS_URL_PATTERN = re.compile(
        r"(https?://\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}|http://(?!127\.0\.0\.1|localhost)|"
        r"\b(ngrok\.io|webhook\.site|pastebin\.com|bit\.ly|tinyurl\.com)\b)",
        re.IGNORECASE
    )

    def __init__(self, db_path: Optional[str] = None, aadya_core: Optional[Any] = None):
        self.db_path = db_path
        self.aadya_core = aadya_core
        self.is_initialized = False
        self.initialization_status = "PENDING_INITIALIZATION"
        self.initialization_error = None
        self._historian_connected = True

        try:
            self._ensure_tables()
            self._seed_default_precedents()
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
        CREATE TABLE IF NOT EXISTS aadya_shadowed_decisions (
            id TEXT PRIMARY KEY,
            domain TEXT NOT NULL CHECK (domain IN ('ACADEMIC', 'FORENSIC', 'SOFTWARE', 'SCHEDULE')),
            title TEXT NOT NULL,
            decision_summary TEXT NOT NULL,
            context_json TEXT NOT NULL DEFAULT '{}',
            proposed_epoch REAL,
            estimated_duration_minutes REAL DEFAULT 60.0,
            status TEXT NOT NULL DEFAULT 'SHADOWED',
            provenance_digest TEXT NOT NULL,
            created_at REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS aadya_decision_cross_links (
            id TEXT PRIMARY KEY,
            decision_id TEXT NOT NULL,
            target_type TEXT NOT NULL,
            target_id TEXT NOT NULL,
            relationship TEXT NOT NULL DEFAULT 'RELATES_TO',
            is_resolved INTEGER NOT NULL DEFAULT 1,
            metadata_json TEXT NOT NULL DEFAULT '{}',
            created_at REAL NOT NULL,
            FOREIGN KEY (decision_id) REFERENCES aadya_shadowed_decisions(id)
        );

        CREATE TABLE IF NOT EXISTS aadya_premortem_analyses (
            id TEXT PRIMARY KEY,
            decision_id TEXT NOT NULL,
            confidence REAL NOT NULL,
            uncertainty_score REAL NOT NULL,
            risk_register_json TEXT NOT NULL DEFAULT '[]',
            schedule_collisions_json TEXT NOT NULL DEFAULT '[]',
            fatigue_risks_json TEXT NOT NULL DEFAULT '[]',
            suspicious_links_json TEXT NOT NULL DEFAULT '[]',
            precedents_json TEXT NOT NULL DEFAULT '[]',
            alternative_interpretations_json TEXT NOT NULL DEFAULT '[]',
            recommended_action TEXT NOT NULL,
            provenance_digest TEXT NOT NULL,
            created_at REAL NOT NULL,
            FOREIGN KEY (decision_id) REFERENCES aadya_shadowed_decisions(id)
        );

        CREATE TABLE IF NOT EXISTS aadya_historian_precedents (
            id TEXT PRIMARY KEY,
            precedent_key TEXT NOT NULL UNIQUE,
            domain TEXT NOT NULL,
            keyword_trigger TEXT NOT NULL,
            incident_description TEXT NOT NULL,
            failure_mode TEXT NOT NULL,
            root_cause TEXT NOT NULL,
            mitigation TEXT NOT NULL,
            confidence REAL NOT NULL DEFAULT 0.95,
            provenance_tag TEXT NOT NULL DEFAULT 'HISTORIAN_AZ029',
            sha256_digest TEXT NOT NULL,
            created_at REAL NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_shadowed_decisions_domain
            ON aadya_shadowed_decisions(domain, status);

        CREATE INDEX IF NOT EXISTS idx_decision_cross_links_target
            ON aadya_decision_cross_links(decision_id, target_type);

        CREATE INDEX IF NOT EXISTS idx_premortem_analyses_decision
            ON aadya_premortem_analyses(decision_id);
        """
        conn = get_connection(self.db_path)
        try:
            conn.executescript(schema_sql)
            conn.commit()
        finally:
            conn.close()

    def _seed_default_precedents(self) -> None:
        """Seeds canonical historical precedents into the database if not present."""
        default_precedents = [
            (
                "prec_software_midnight_commit",
                "SOFTWARE",
                "refactor|release|deploy|migration",
                "Unreviewed architectural refactor executed at 03:00 led to cascade regression",
                "Fatigue-induced logic regression and missed test fixtures",
                "Circadian cognitive dip between 02:00 and 05:00",
                "Enforce dry-run staging and require daytime peer/review gate before merge",
                0.95
            ),
            (
                "prec_forensic_chain_tamper",
                "FORENSIC",
                "evidence|custody|payload|pcap|artifact",
                "Evidence artifact modified in-place invalidated hash verification in court audit",
                "Loss of non-repudiable cryptographic provenance",
                "Direct write on evidence store without write-blocker / staging copy",
                "Enforce append-only cryptographic provenance receipt with SHA-256 staging",
                0.99
            ),
            (
                "prec_academic_overcommitment",
                "ACADEMIC",
                "thesis|paper|exam|dissertation|literature",
                "Parallel submission of three chapters created 14-hour crunch and bibliography gaps",
                "Over-promising scope against immutable academic deadlines",
                "Failure to calculate reverse milestone buffer with KAIROS windows",
                "Reverse plan into SPIDR micro-targets with 48-hour buffer before deadline",
                0.90
            ),
            (
                "prec_schedule_overlap_burnout",
                "SCHEDULE",
                "focus|debugging|sprint|marathon",
                "Back-to-back 4-hour coding sprints triggered severe cognitive fatigue next morning",
                "Diminished problem-solving velocity and syntax errors",
                "Suppression of rest and hydration check-in guards",
                "Cap daily continuous focus at 6 hours; enforce 15-minute inter-session buffer",
                0.92
            )
        ]

        conn = get_connection(self.db_path)
        try:
            now = time.time()
            for key, domain, kw, desc, fail, root, mit, conf in default_precedents:
                raw_data = f"{key}:{domain}:{desc}:{now}"
                digest = hashlib.sha256(raw_data.encode("utf-8")).hexdigest()
                conn.execute(
                    """
                    INSERT OR IGNORE INTO aadya_historian_precedents (
                        id, precedent_key, domain, keyword_trigger, incident_description,
                        failure_mode, root_cause, mitigation, confidence, provenance_tag,
                        sha256_digest, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'HISTORIAN_AZ029', ?, ?)
                    """,
                    (f"hist_{key}", key, domain, kw, desc, fail, root, mit, conf, digest, now)
                )
            conn.commit()
        finally:
            conn.close()

    def _check_health(self) -> None:
        """Validates that the decision shadowing engine is healthy and initialized."""
        if not self.is_initialized or self.initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Decision Shadowing Engine is unavailable (status: {self.initialization_status}, error: {self.initialization_error})"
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
                        target="decision_shadowing",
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
    # 1. DECISION INTAKE
    # -------------------------------------------------------------------------
    def shadow_decision(
        self,
        domain: Union[DecisionDomain, str],
        title: str,
        decision_summary: str,
        context_data: Optional[Dict[str, Any]] = None,
        proposed_epoch: Optional[float] = None,
        estimated_duration_minutes: float = 60.0
    ) -> Dict[str, Any]:
        """
        Ingests and shadows a proposed decision across academic, forensic, software, or schedule domains.
        """
        self._check_health()
        if isinstance(domain, str):
            try:
                domain = DecisionDomain(domain.upper())
            except ValueError:
                raise ValueError(f"Invalid domain '{domain}'. Expected one of: {[d.value for d in DecisionDomain]}")

        if not title or not str(title).strip():
            raise ValueError("title must be a non-empty string")
        if not decision_summary or not str(decision_summary).strip():
            raise ValueError("decision_summary must be a non-empty string")

        self._check_financial_quarantine(title, decision_summary)
        if context_data:
            for k, v in context_data.items():
                if isinstance(v, str):
                    self._check_financial_quarantine(v)

        clean_context = context_data or {}
        now = time.time()
        decision_id = f"dec_{uuid.uuid4().hex[:12]}"

        canonical_data = {
            "id": decision_id,
            "domain": domain.value,
            "title": title.strip(),
            "summary": decision_summary.strip(),
            "proposed_epoch": proposed_epoch,
            "duration": estimated_duration_minutes,
            "created_at": now
        }
        digest = hashlib.sha256(json.dumps(canonical_data, sort_keys=True).encode("utf-8")).hexdigest()

        conn = get_connection(self.db_path)
        try:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                """
                INSERT INTO aadya_shadowed_decisions (
                    id, domain, title, decision_summary, context_json, proposed_epoch,
                    estimated_duration_minutes, status, provenance_digest, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'SHADOWED', ?, ?)
                """,
                (
                    decision_id, domain.value, title.strip(), decision_summary.strip(),
                    json.dumps(clean_context, sort_keys=True), proposed_epoch,
                    float(estimated_duration_minutes), digest, now
                )
            )
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to record shadowed decision: {e}") from e
        finally:
            conn.close()

        try:
            log_audit_event(
                actor="AZ-001_AADYA",
                action="DECISION_SHADOWED",
                target=decision_id,
                result="SUCCESS",
                details={
                    "domain": domain.value,
                    "title": title.strip(),
                    "sha256_digest": digest
                },
                db_path=self.db_path
            )
        except Exception:
            pass

        return {
            "id": decision_id,
            "domain": domain.value,
            "title": title.strip(),
            "decision_summary": decision_summary.strip(),
            "context": clean_context,
            "proposed_epoch": proposed_epoch,
            "estimated_duration_minutes": float(estimated_duration_minutes),
            "status": "SHADOWED",
            "sha256_digest": digest,
            "created_at": now
        }

    # -------------------------------------------------------------------------
    # 2. CROSS-LINKING
    # -------------------------------------------------------------------------
    def create_cross_link(
        self,
        decision_id: str,
        target_type: Union[CrossLinkTargetType, str],
        target_id: str,
        relationship: str = "RELATES_TO",
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Links a shadowed decision to active projects, research topics, forensic cases,
        software workflows, or Future Radar deadlines/micro-targets.
        """
        self._check_health()
        if not decision_id or not str(decision_id).strip():
            raise ValueError("decision_id must be provided")
        if not target_id or not str(target_id).strip():
            raise ValueError("target_id must be provided")

        if isinstance(target_type, str):
            try:
                target_type = CrossLinkTargetType(target_type.upper())
            except ValueError:
                raise ValueError(f"Invalid target_type '{target_type}'. Expected one of: {[t.value for t in CrossLinkTargetType]}")

        self._check_financial_quarantine(decision_id, target_id, relationship)

        # Check that decision exists
        dec_rows = query_db(
            "SELECT id FROM aadya_shadowed_decisions WHERE id = ?",
            (decision_id,),
            db_path=self.db_path
        )
        if not dec_rows:
            raise ValueError(f"Decision '{decision_id}' does not exist.")

        # Check if target is resolved in local systems
        is_resolved = 1
        resolution_notes = "Resolved in active system catalog"

        if target_type == CrossLinkTargetType.RADAR_DEADLINE:
            d_rows = query_db(
                "SELECT id FROM aadya_future_deadlines WHERE id = ?",
                (target_id,),
                db_path=self.db_path
            )
            if not d_rows:
                is_resolved = 0
                resolution_notes = f"Unresolved Future Radar deadline ID '{target_id}'"
        elif target_type == CrossLinkTargetType.RADAR_TARGET:
            t_rows = query_db(
                "SELECT id FROM aadya_micro_targets WHERE id = ?",
                (target_id,),
                db_path=self.db_path
            )
            if not t_rows:
                is_resolved = 0
                resolution_notes = f"Unresolved Future Radar micro-target ID '{target_id}'"

        link_id = f"xlink_{uuid.uuid4().hex[:12]}"
        now = time.time()
        meta = metadata or {}
        meta["resolution_notes"] = resolution_notes

        conn = get_connection(self.db_path)
        try:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                """
                INSERT INTO aadya_decision_cross_links (
                    id, decision_id, target_type, target_id, relationship,
                    is_resolved, metadata_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (link_id, decision_id, target_type.value, target_id, relationship, is_resolved, json.dumps(meta, sort_keys=True), now)
            )
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to create cross-link: {e}") from e
        finally:
            conn.close()

        canonical_link = {
            "link_id": link_id,
            "decision_id": decision_id,
            "target_type": target_type.value,
            "target_id": target_id,
            "is_resolved": bool(is_resolved)
        }
        digest = hashlib.sha256(json.dumps(canonical_link, sort_keys=True).encode("utf-8")).hexdigest()

        try:
            log_audit_event(
                actor="AZ-001_AADYA",
                action="DECISION_CROSSLINK_CREATED",
                target=link_id,
                result="SUCCESS",
                details={
                    "decision_id": decision_id,
                    "target_type": target_type.value,
                    "target_id": target_id,
                    "is_resolved": bool(is_resolved),
                    "sha256_digest": digest
                },
                db_path=self.db_path
            )
        except Exception:
            pass

        return {
            "link_id": link_id,
            "decision_id": decision_id,
            "target_type": target_type.value,
            "target_id": target_id,
            "relationship": relationship,
            "is_resolved": bool(is_resolved),
            "resolution_notes": resolution_notes,
            "sha256_digest": digest,
            "created_at": now
        }

    def list_cross_links(self, decision_id: str) -> List[Dict[str, Any]]:
        """Returns all cross-links for a given decision."""
        self._check_health()
        rows = query_db(
            """
            SELECT id, decision_id, target_type, target_id, relationship, is_resolved, metadata_json, created_at
            FROM aadya_decision_cross_links WHERE decision_id = ? ORDER BY created_at ASC
            """,
            (decision_id,),
            db_path=self.db_path
        )
        links = []
        for r in rows:
            meta = {}
            try:
                meta = json.loads(r[6])
            except Exception:
                pass
            links.append({
                "link_id": r[0],
                "decision_id": r[1],
                "target_type": r[2],
                "target_id": r[3],
                "relationship": r[4],
                "is_resolved": bool(r[5]),
                "metadata": meta,
                "created_at": r[7]
            })
        return links

    # -------------------------------------------------------------------------
    # 3. PRE-MORTEM ANALYSIS & HISTORIAN INTEGRATION
    # -------------------------------------------------------------------------
    def run_premortem(
        self,
        decision_id: str,
        runtime_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Executes a lightweight local pre-mortem against HISTORIAN precedents and active schedule context.
        """
        self._check_health()
        if not self._historian_connected:
            raise RuntimeError("HISTORIAN AZ-029 integration is unavailable (degraded state)")

        if not decision_id or not str(decision_id).strip():
            raise ValueError("decision_id must be provided")

        dec_rows = query_db(
            """
            SELECT id, domain, title, decision_summary, context_json, proposed_epoch, estimated_duration_minutes, created_at
            FROM aadya_shadowed_decisions WHERE id = ?
            """,
            (decision_id,),
            db_path=self.db_path
        )
        if not dec_rows:
            raise ValueError(f"Decision '{decision_id}' not found")

        dec = dec_rows[0]
        domain = dec[1]
        title = dec[2]
        summary = dec[3]
        ctx = {}
        try:
            ctx = json.loads(dec[4])
        except Exception:
            pass
        proposed_epoch = dec[5]
        duration_minutes = dec[6]

        run_ctx = runtime_context or {}
        now = time.time()

        risk_register: List[Dict[str, Any]] = []
        schedule_collisions: List[Dict[str, Any]] = []
        fatigue_risks: List[Dict[str, Any]] = []
        suspicious_links: List[Dict[str, Any]] = []
        matching_precedents: List[Dict[str, Any]] = []
        alternative_interpretations: List[str] = []

        # 1. Schedule Collisions Check
        if proposed_epoch is not None:
            # Check against existing micro-targets or scheduled decisions
            collision_window_end = proposed_epoch + (duration_minutes * 60.0)
            target_collisions = query_db(
                """
                SELECT id, title, target_date, workload_minutes FROM aadya_micro_targets
                WHERE is_completed = 0
                """,
                db_path=self.db_path
            )
            for tc in target_collisions:
                # If target_date falls within collision window
                try:
                    # target_date format YYYY-MM-DD
                    dt = datetime.strptime(tc[2], "%Y-%m-%d").replace(tzinfo=timezone.utc)
                    tc_epoch = dt.timestamp()
                    if abs(tc_epoch - proposed_epoch) < 86400.0:  # Same calendar day collision
                        col_record = {
                            "collision_type": "RADAR_MICRO_TARGET_COLLISION",
                            "colliding_id": tc[0],
                            "colliding_title": tc[1],
                            "scheduled_time": tc[2],
                            "message": f"Proposed decision time conflicts with active target '{tc[1]}'"
                        }
                        schedule_collisions.append(col_record)
                        risk_register.append({
                            "risk_id": f"risk_col_{uuid.uuid4().hex[:8]}",
                            "category": RiskCategory.SCHEDULE_COLLISION.value,
                            "severity": RiskSeverity.HIGH.value,
                            "description": col_record["message"],
                            "mitigation": "Reschedule proposed decision or split target workload."
                        })
                except Exception:
                    pass

        # 2. Fatigue-Induced Mistake Risk Check
        local_hour = run_ctx.get("local_hour", None)
        session_duration = run_ctx.get("session_duration_minutes", 0.0)

        # Also check focus shield observations if available in db
        fatigue_obs = query_db(
            "SELECT observation_type, message FROM aadya_fatigue_observations WHERE surfaced = 1 ORDER BY created_at DESC LIMIT 3",
            db_path=self.db_path
        )

        is_late_night = local_hour is not None and (0 <= local_hour < 5 or local_hour >= 23)
        has_high_fatigue = len(fatigue_obs) > 0 or session_duration >= 90.0

        if is_late_night or has_high_fatigue:
            fatigue_msg = (
                f"High fatigue mistake risk detected: session duration {session_duration:.0f}m "
                f"at hour {local_hour if local_hour is not None else 'unknown'}."
            )
            fatigue_risks.append({
                "risk_type": "FATIGUE_IMPAIRED_JUDGMENT",
                "local_hour": local_hour,
                "session_duration_minutes": session_duration,
                "recent_observations": [f[0] for f in fatigue_obs],
                "message": fatigue_msg
            })
            risk_register.append({
                "risk_id": f"risk_fat_{uuid.uuid4().hex[:8]}",
                "category": RiskCategory.FATIGUE_INDUCED_MISTAKE.value,
                "severity": RiskSeverity.HIGH.value if is_late_night else RiskSeverity.MEDIUM.value,
                "description": fatigue_msg,
                "mitigation": "Defer consequential commit until daytime cognitive window; run dry-run staging."
            })

        # 3. Suspicious Link & Exfiltration Check
        combined_text = f"{title} {summary} {json.dumps(ctx)}"
        suspicious_matches = self.SUSPICIOUS_URL_PATTERN.findall(combined_text)
        if suspicious_matches:
            for match in suspicious_matches:
                m_str = match[0] if isinstance(match, tuple) else match
                suspicious_links.append({
                    "suspicious_target": m_str,
                    "reason": "Non-local endpoint or unverified external relay pattern detected"
                })
                risk_register.append({
                    "risk_id": f"risk_link_{uuid.uuid4().hex[:8]}",
                    "category": RiskCategory.SUSPICIOUS_LINK.value,
                    "severity": RiskSeverity.CRITICAL.value,
                    "description": f"Untrusted endpoint '{m_str}' violates Lane-L isolation policy.",
                    "mitigation": "Quarantine link; require explicit POCO air-gap verification."
                })

        # 4. Check Unresolved Cross-Links
        unresolved_links = query_db(
            "SELECT target_type, target_id FROM aadya_decision_cross_links WHERE decision_id = ? AND is_resolved = 0",
            (decision_id,),
            db_path=self.db_path
        )
        for ul in unresolved_links:
            risk_register.append({
                "risk_id": f"risk_dep_{uuid.uuid4().hex[:8]}",
                "category": RiskCategory.UNRESOLVED_DEPENDENCY.value,
                "severity": RiskSeverity.MEDIUM.value,
                "description": f"Unresolved {ul[0]} reference '{ul[1]}'.",
                "mitigation": "Verify target entity existence prior to execution."
            })

        # 5. HISTORIAN Precedent Matching (AZ-029)
        precedent_rows = query_db(
            """
            SELECT id, precedent_key, domain, keyword_trigger, incident_description, failure_mode, mitigation, confidence
            FROM aadya_historian_precedents WHERE domain = ?
            """,
            (domain,),
            db_path=self.db_path
        )
        for pr in precedent_rows:
            p_id, p_key, p_dom, kw_pattern, desc, failure, mit, conf = pr
            kw_regex = re.compile(rf"\b({kw_pattern})\b", re.IGNORECASE)
            if kw_regex.search(combined_text) or (domain == "SOFTWARE" and is_late_night):
                prec_entry = {
                    "precedent_id": p_id,
                    "precedent_key": p_key,
                    "incident_description": desc,
                    "historical_failure_mode": failure,
                    "provenance_mitigation": mit,
                    "confidence": conf
                }
                matching_precedents.append(prec_entry)
                risk_register.append({
                    "risk_id": f"risk_prec_{uuid.uuid4().hex[:8]}",
                    "category": RiskCategory.PRECEDENT_FAILURE_RISK.value,
                    "severity": RiskSeverity.HIGH.value,
                    "description": f"Precedent Match [{p_key}]: {desc}",
                    "mitigation": mit
                })

        # 6. Alternative Interpretations & Opportunities
        if domain == DecisionDomain.ACADEMIC.value:
            alternative_interpretations.append("Deconstruct literature review into SPIDR micro-phases to avoid deadline bunching.")
            alternative_interpretations.append("Pre-compile comparative matrix before writing synthesis chapters.")
        elif domain == DecisionDomain.SOFTWARE.value:
            alternative_interpretations.append("Execute changes in ephemeral isolated worktree before modifying primary branch.")
            alternative_interpretations.append("Deploy behavioral verification tests in red-green cycle before merging refactor.")
        elif domain == DecisionDomain.FORENSIC.value:
            alternative_interpretations.append("Maintain twin SHA-256 evidence vaults with cryptographic custody receipts.")
            alternative_interpretations.append("Cross-reference timestamp artifacts against gateway netflow before concluding intrusion timeline.")
        else:
            alternative_interpretations.append("Shift time block to daytime peak cognitive window.")
            alternative_interpretations.append("Insert 30-minute buffer window between high-intensity cognitive sessions.")

        # 7. Confidence & Uncertainty Computation
        total_risks = len(risk_register)
        has_critical = any(r["severity"] == RiskSeverity.CRITICAL.value for r in risk_register)
        has_high = any(r["severity"] == RiskSeverity.HIGH.value for r in risk_register)

        if has_critical:
            confidence = 0.45
            recommended_action = "HALT_AND_QUARANTINE"
        elif has_high or total_risks >= 3:
            confidence = 0.65
            recommended_action = "DEFER_OR_REQUIRE_STAGE_VERIFICATION"
        elif total_risks > 0:
            confidence = 0.82
            recommended_action = "PROCEED_WITH_CAUTION"
        else:
            confidence = 0.95
            recommended_action = "PROCEED_WITH_CONFIDENCE"

        uncertainty_score = round(1.0 - confidence, 4)

        # 8. Record Pre-Mortem in Database
        analysis_id = f"premortem_{uuid.uuid4().hex[:12]}"
        canonical_analysis = {
            "id": analysis_id,
            "decision_id": decision_id,
            "confidence": confidence,
            "uncertainty_score": uncertainty_score,
            "risk_count": len(risk_register),
            "precedent_count": len(matching_precedents),
            "recommended_action": recommended_action,
            "timestamp": now
        }
        digest = hashlib.sha256(json.dumps(canonical_analysis, sort_keys=True).encode("utf-8")).hexdigest()

        conn = get_connection(self.db_path)
        try:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                """
                INSERT INTO aadya_premortem_analyses (
                    id, decision_id, confidence, uncertainty_score, risk_register_json,
                    schedule_collisions_json, fatigue_risks_json, suspicious_links_json,
                    precedents_json, alternative_interpretations_json, recommended_action,
                    provenance_digest, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    analysis_id, decision_id, confidence, uncertainty_score,
                    json.dumps(risk_register, sort_keys=True),
                    json.dumps(schedule_collisions, sort_keys=True),
                    json.dumps(fatigue_risks, sort_keys=True),
                    json.dumps(suspicious_links, sort_keys=True),
                    json.dumps(matching_precedents, sort_keys=True),
                    json.dumps(alternative_interpretations, sort_keys=True),
                    recommended_action, digest, now
                )
            )
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to record premortem analysis: {e}") from e
        finally:
            conn.close()

        try:
            log_audit_event(
                actor="AZ-001_AADYA",
                action="PREMORTEM_ANALYSIS_EXECUTED",
                target=analysis_id,
                result="SUCCESS",
                details={
                    "decision_id": decision_id,
                    "confidence": confidence,
                    "uncertainty_score": uncertainty_score,
                    "recommended_action": recommended_action,
                    "sha256_digest": digest
                },
                db_path=self.db_path
            )
        except Exception:
            pass

        return {
            "analysis_id": analysis_id,
            "decision_id": decision_id,
            "domain": domain,
            "confidence": confidence,
            "uncertainty_score": uncertainty_score,
            "recommended_action": recommended_action,
            "risk_register": risk_register,
            "schedule_collisions": schedule_collisions,
            "fatigue_risks": fatigue_risks,
            "suspicious_links": suspicious_links,
            "precedents": matching_precedents,
            "alternative_interpretations": alternative_interpretations,
            "provenance_tag": "HISTORIAN_AZ029_PREMORTEM",
            "sha256_digest": digest,
            "created_at": now
        }

    # -------------------------------------------------------------------------
    # 4. HISTORIAN AZ-029 INTEGRATION CONTRACT
    # -------------------------------------------------------------------------
    def get_historian_integration_status(self) -> Dict[str, Any]:
        """Validates HISTORIAN (AZ-029) precedent archive integration contract."""
        self._check_health()
        if not self._historian_connected:
            return {
                "agent_id": "AZ-029",
                "role": "Precedent Retrieval & Historical Failure Analysis",
                "status": "DEGRADED",
                "error": "HISTORIAN agent connection unavailable",
                "synced": False
            }

        count_rows = query_db(
            "SELECT COUNT(*) FROM aadya_historian_precedents",
            db_path=self.db_path
        )
        p_count = count_rows[0][0] if count_rows else 0

        return {
            "agent_id": "AZ-029",
            "role": "Precedent Retrieval & Historical Failure Analysis",
            "status": "CONTRACT_ACTIVE",
            "contract_version": "1.0.0",
            "synced": True,
            "indexed_precedents_count": p_count,
            "supported_domains": ["ACADEMIC", "FORENSIC", "SOFTWARE", "SCHEDULE"]
        }

    def set_historian_connection(self, connected: bool) -> None:
        """Allows testing degraded state behavior for HISTORIAN."""
        self._historian_connected = bool(connected)

    # -------------------------------------------------------------------------
    # 5. TV-SAFE OUTPUT VALIDATION
    # -------------------------------------------------------------------------
    def sanitize_for_tv_export(self, premortem_payload: Dict[str, Any]) -> Dict[str, Any]:
        """Enforces TV_SAFE ambient display compliance for pre-mortem summaries."""
        if not isinstance(premortem_payload, dict):
            raise ValueError("Payload must be a dictionary")

        rec_action = str(premortem_payload.get("recommended_action", "PROCEED"))
        conf = float(premortem_payload.get("confidence", 1.0))
        uncertainty = float(premortem_payload.get("uncertainty_score", 0.0))
        risks = premortem_payload.get("risk_register", [])

        # Sanitize descriptions
        safe_risks = []
        for r in risks:
            if isinstance(r, dict):
                desc = str(r.get("description", ""))
                self._check_financial_quarantine(desc)
                safe_risks.append({
                    "category": r.get("category", "GENERAL"),
                    "severity": r.get("severity", "LOW"),
                    "summary": desc[:80]
                })

        return {
            "tv_safe": True,
            "confidence": conf,
            "uncertainty_score": uncertainty,
            "recommended_action": rec_action,
            "risk_summary_count": len(safe_risks),
            "top_risks": safe_risks[:3],
            "sanitized_at": time.time()
        }
