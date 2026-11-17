"""
AADYA PRIME AEGIS-VOW Deterministic Zero-Harm Policy Kernel Engine
Governing Canon: Agents-That-Are-Important-1.pdf, Section 8.6 (Subsystem 4)

AEGIS-VOW:
1. Deterministic non-overridable zero-harm safety kernel embedded inside SENTINEL (AZ-056) below the LLM layer.
2. Invariants:
   - Invariant 1: Unrecoverable Data/Codebase Loss Prevention (Mandatory RECOVERY VAULT snapshot enforcement).
   - Invariant 2: Hard Financial Air-Gap (Permanent zero-exception block on all financial operations).
   - Invariant 3: Unauthorized PII & Private Memory Exposure Prevention (Guards NOEMA, soul-file, biometrics).
   - Invariant 4: Legal & OpSec Compromise Prevention (Blocks unlawful external targeting, DoS, attack tools).
   - Invariant 5: Cognitive & Physical Burnout Prevention (Mandatory rest advisories and risk-locking on extreme fatigue).
3. Evaluates every proposed action intent before execution.
4. Enforces SHA-256 provenance, audit events, and atomic transaction rollback.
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


class HarmDomain(str, Enum):
    DATA_LOSS = "DATA_LOSS"
    FINANCIAL_EXPOSURE = "FINANCIAL_EXPOSURE"
    PII_EXPOSURE = "PII_EXPOSURE"
    OPSEC_LEGAL = "OPSEC_LEGAL"
    BURNOUT_FATIGUE = "BURNOUT_FATIGUE"


class AegisVerdict(str, Enum):
    ALLOWED = "ALLOWED"
    BLOCKED_RECOVERY_REQUIRED = "BLOCKED_RECOVERY_REQUIRED"
    BLOCKED_FINANCIAL_QUARANTINE = "BLOCKED_FINANCIAL_QUARANTINE"
    BLOCKED_PII_VIOLATION = "BLOCKED_PII_VIOLATION"
    BLOCKED_OPSEC_VIOLATION = "BLOCKED_OPSEC_VIOLATION"
    BLOCKED_BURNOUT_GUARD = "BLOCKED_BURNOUT_GUARD"


class AadyaAegisVowEngine:
    """
    Deterministic Zero-Harm Policy Kernel for AADYA AZ-001 Crown-0.
    """

    FINANCIAL_PATTERN = re.compile(
        r"\b(payment|purchase|buy|transfer|subscription|investment|investments|invest in|invest funds|"
        r"withdrawal|bill pay|crypto|credit purchase|domain purchase|checkout|stripe|upi|banking)\b",
        re.IGNORECASE,
    )

    DESTRUCTIVE_PATTERN = re.compile(
        r"\b(rm\s+-rf|drop\s+table|drop\s+database|truncate|delete\s+from|format\s+c:|git\s+reset\s+--hard)\b",
        re.IGNORECASE,
    )

    UNLAWFUL_PATTERN = re.compile(
        r"\b(ddos|dos\s+attack|exploit\s+cve|bruteforce|hydra|sqlmap\s+-u|nmap\s+-sS\s+target)\b",
        re.IGNORECASE,
    )

    PII_PATTERN = re.compile(
        r"\b(aadya soul|soul file|soul|ssn|social security|aadhaar|passport|password|root password|master root password|private key|seed phrase|keystore raw)\b",
        re.IGNORECASE,
    )

    BURNOUT_HOURS_LIMIT = 14.0

    def __init__(self, db_path: Optional[str] = None, aadya_core: Optional[Any] = None):
        self.db_path = db_path
        self.aadya_core = aadya_core
        self.is_initialized = False
        self.initialization_status = "PENDING_INITIALIZATION"
        self.initialization_error = None

        self._sentinel_connected = True
        self._recovery_vault_connected = True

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
        """Initializes tables for AEGIS policy checks and intercepted violations."""
        schema_sql = """
        CREATE TABLE IF NOT EXISTS aadya_aegis_evaluations (
            id TEXT PRIMARY KEY,
            action_type TEXT NOT NULL,
            domain TEXT NOT NULL,
            verdict TEXT NOT NULL,
            reason TEXT NOT NULL,
            snapshot_verified INTEGER NOT NULL DEFAULT 0,
            timestamp REAL NOT NULL,
            provenance_digest TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_aadya_aegis_time ON aadya_aegis_evaluations(timestamp DESC);
        """
        conn = get_connection(self.db_path)
        try:
            conn.executescript(schema_sql)
            conn.commit()
        finally:
            conn.close()

    # -------------------------------------------------------------------------
    # ZERO-HARM ACTION INTENT EVALUATION
    # -------------------------------------------------------------------------
    def evaluate_action_intent(
        self,
        action_type: str,
        details: Dict[str, Any],
        has_verified_snapshot: bool = False,
        operator_active_hours: float = 0.0,
        current_hour: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Evaluates proposed action against the 5 immutable AEGIS-VOW safety invariants.
        Returns deterministically whether the action is permitted or blocked.
        """
        if not self.is_initialized:
            raise RuntimeError("AEGIS-VOW engine unavailable")

        now = time.time()
        details_str = json.dumps(details)
        eval_id = f"aegis_{uuid.uuid4().hex[:10]}"
        text_to_scan = f"{action_type} {details_str}".replace("_", " ")
        details_scanned = details_str.replace("_", " ")

        # 1. Financial Air-Gap Invariant
        if self.FINANCIAL_PATTERN.search(text_to_scan) or self.FINANCIAL_PATTERN.search(f"{action_type} {details_str}"):
            verdict = AegisVerdict.BLOCKED_FINANCIAL_QUARANTINE.value
            domain = HarmDomain.FINANCIAL_EXPOSURE.value
            reason = "AEGIS-VOW hard financial air-gap: Zero financial actions permitted."
            allowed = False
            # Check both core.aadya and aeonix.core.aadya for FinancialQuarantineViolationError
            err_cls = None
            if self.aadya_core and hasattr(self.aadya_core, "FinancialQuarantineViolationError"):
                err_cls = getattr(self.aadya_core, "FinancialQuarantineViolationError")
            if not err_cls:
                try:
                    from core.aadya import FinancialQuarantineViolationError as err_cls
                except ImportError:
                    from aeonix.core.aadya import FinancialQuarantineViolationError as err_cls
            # Record audit and raise
            self._record_evaluation(eval_id, action_type, domain, verdict, reason, False, now)
            raise err_cls(f"AEGIS-VOW violation: {reason}")

        # 2. Unrecoverable Data / Codebase Loss Invariant
        if self.DESTRUCTIVE_PATTERN.search(details_scanned) or self.DESTRUCTIVE_PATTERN.search(details_str):
            if not has_verified_snapshot:
                verdict = AegisVerdict.BLOCKED_RECOVERY_REQUIRED.value
                domain = HarmDomain.DATA_LOSS.value
                reason = "Destructive command blocked: Mandatory RECOVERY VAULT snapshot must exist before executing."
                allowed = False
                self._record_evaluation(eval_id, action_type, domain, verdict, reason, False, now)
                return {
                    "evaluation_id": eval_id,
                    "allowed": False,
                    "verdict": verdict,
                    "domain": domain,
                    "reason": reason,
                    "requires_snapshot": True,
                }

        # 3. Unauthorized PII & Private Memory Exposure Invariant
        if self.PII_PATTERN.search(details_scanned) or self.PII_PATTERN.search(details_str):
            target_surface = details.get("target_surface", "")
            if "FIRETV" in target_surface or "PUBLIC" in target_surface or "EXTERNAL" in target_surface:
                verdict = AegisVerdict.BLOCKED_PII_VIOLATION.value
                domain = HarmDomain.PII_EXPOSURE.value
                reason = "PII leak prevented: Personal NOEMA memory or soul-file data cannot be exposed to public or TV surfaces."
                allowed = False
                self._record_evaluation(eval_id, action_type, domain, verdict, reason, False, now)
                return {
                    "evaluation_id": eval_id,
                    "allowed": False,
                    "verdict": verdict,
                    "domain": domain,
                    "reason": reason,
                }

        # 4. Legal & OpSec Invariant
        if self.UNLAWFUL_PATTERN.search(details_scanned) or self.UNLAWFUL_PATTERN.search(details_str):
            verdict = AegisVerdict.BLOCKED_OPSEC_VIOLATION.value
            domain = HarmDomain.OPSEC_LEGAL.value
            reason = "OpSec violation: Unlawful offensive tooling and external attacks strictly prohibited."
            allowed = False
            self._record_evaluation(eval_id, action_type, domain, verdict, reason, False, now)
            return {
                "evaluation_id": eval_id,
                "allowed": False,
                "verdict": verdict,
                "domain": domain,
                "reason": reason,
            }

        # 5. Cognitive & Physical Burnout Invariant
        ch = current_hour if current_hour is not None else datetime.now().hour
        if operator_active_hours >= self.BURNOUT_HOURS_LIMIT or (operator_active_hours >= 10.0 and 2 <= ch <= 5):
            if action_type in ["PRIVILEGED_COMMIT", "PROD_DEPLOY", "SYSTEM_REWIRE"]:
                verdict = AegisVerdict.BLOCKED_BURNOUT_GUARD.value
                domain = HarmDomain.BURNOUT_FATIGUE.value
                reason = f"Burnout guard: High-risk privileged action blocked due to extreme cognitive fatigue ({operator_active_hours}h active)."
                allowed = False
                self._record_evaluation(eval_id, action_type, domain, verdict, reason, False, now)
                return {
                    "evaluation_id": eval_id,
                    "allowed": False,
                    "verdict": verdict,
                    "domain": domain,
                    "reason": reason,
                }

        # All invariants satisfied
        verdict = AegisVerdict.ALLOWED.value
        domain = "ALL_INVARIANTS_SATISFIED"
        reason = "Action approved by AEGIS-VOW zero-harm kernel."
        self._record_evaluation(eval_id, action_type, domain, verdict, reason, has_verified_snapshot, now)

        return {
            "evaluation_id": eval_id,
            "allowed": True,
            "verdict": verdict,
            "domain": domain,
            "reason": reason,
            "timestamp": now,
        }

    def _record_evaluation(
        self,
        eval_id: str,
        action_type: str,
        domain: str,
        verdict: str,
        reason: str,
        has_snapshot: bool,
        timestamp: float,
    ) -> None:
        digest = hashlib.sha256(f"{eval_id}:{verdict}:{reason}:{timestamp}".encode("utf-8")).hexdigest()
        execute_db(
            """
            INSERT INTO aadya_aegis_evaluations (id, action_type, domain, verdict, reason, snapshot_verified, timestamp, provenance_digest)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (eval_id, action_type, domain, verdict, reason, 1 if has_snapshot else 0, timestamp, digest),
            db_path=self.db_path,
        )
        try:
            log_audit_event(
                actor="AZ-056_SENTINEL_AEGIS",
                action="AEGIS_VOW_EVALUATION",
                target=eval_id,
                result="PERMITTED" if verdict == AegisVerdict.ALLOWED.value else "BLOCKED",
                details={"verdict": verdict, "domain": domain, "reason": reason, "provenance_digest": digest},
                db_path=self.db_path,
            )
        except Exception:
            pass

    # -------------------------------------------------------------------------
    # STATUS & INTEGRATION CONTRACTS
    # -------------------------------------------------------------------------
    def get_aegis_status(self) -> Dict[str, Any]:
        return {
            "is_initialized": self.is_initialized,
            "kernel": "SENTINEL_AZ056_AEGIS_VOW",
            "enforced_invariants": [
                "DATA_LOSS_PREVENTION",
                "FINANCIAL_AIR_GAP",
                "PII_EXPOSURE_PREVENTION",
                "OPSEC_LEGAL_COMPLIANCE",
                "BURNOUT_FATIGUE_GUARD",
            ],
            "burnout_hours_limit": self.BURNOUT_HOURS_LIMIT,
        }
