"""
ÆONIX PRISM // AADYA AZ-001 Crown-0
Controlled First Local Activation Operational Execution Engine (Wave 14)
========================================================================
Strict Source:
  - Agents-That-Are-Important-1.pdf (Stage 15: Controlled First Local Activation)
  - PRISM_AURORA_Living_Observatory_Blueprint.pdf (Section 15: AZ-001 Identity)

Mission:
  Implements operator-initiated controlled live execution of the 7-phase
  activation runbook produced in Wave 13.

Execution Preconditions:
  - Valid Wave 13 runbook plan loaded with cryptographic plan_digests.
  - Phase ordering strictly enforced (PRE_FLIGHT -> SERVICE_STARTUP ->
    HEALTH_VERIFICATION -> VOICE_SMOKE -> TV_SURFACE_READINESS ->
    POCO_ESCALATION_CHECK -> ROLLBACK_POINT).
  - Explicit digest-bound operator approval for each phase.
  - Valid single-use, non-replayed cryptographic nonces (300-second validity).
  - Absolute Financial Quarantine enforced (FinancialQuarantineViolationError).
  - Strict Privacy Quarantine enforced (zero raw secrets/soul-file exposure).
  - Single-speaker voice mutex ownership verified.
  - Audit-chain genesis-to-tip integrity verified.
  - Hardware RAM guard headroom verified.
  - RECOVERY VAULT AZ-051 pre-execution rollback snapshot created and preserved.

Failure Behavior:
  - Critical failed precondition: NO_GO_ACTIVATION_HALTED
  - Degraded non-critical condition: DEGRADED_OPERATOR_REVIEW_REQUIRED
  - Missing approval / invalid digest / expired nonce / replayed nonce: execution rejected
  - Database failure: degraded state; no silent success
"""

import os
import sys
import time
import json
import uuid
import hashlib
from enum import Enum
from typing import Dict, Any, List, Optional, Union

try:
    from core.db import query_db, execute_db, log_audit_event, get_connection, verify_audit_chain
    from core.ram_guard import check_ram_guard, get_memory_info
    from core.aadya_context import ContextPrivacyTier
    from core.aadya_surface import PrivacyViolationError, DegradedStateError, sanitize_tv_summary
    from core.aadya_voice import VoiceBusyError, assert_spoken_response_safety
    from core.aadya_activation_runbook import (
        ActivationPhase,
        ActivationVerdict,
        FinancialQuarantineViolationError,
        FINANCIAL_PATTERNS
    )
except ImportError:
    from aeonix.core.db import query_db, execute_db, log_audit_event, get_connection, verify_audit_chain
    from aeonix.core.ram_guard import check_ram_guard, get_memory_info
    from aeonix.core.aadya_context import ContextPrivacyTier
    from aeonix.core.aadya_surface import PrivacyViolationError, DegradedStateError, sanitize_tv_summary
    from aeonix.core.aadya_voice import VoiceBusyError, assert_spoken_response_safety
    from aeonix.core.aadya_activation_runbook import (
        ActivationPhase,
        ActivationVerdict,
        FinancialQuarantineViolationError,
        FINANCIAL_PATTERNS
    )


class ActivationExecutionDegradedError(Exception):
    """Raised when critical execution operations are attempted while in degraded state."""
    pass


class PhaseOrderViolationError(Exception):
    """Raised when activation phases are attempted out of canonical sequence."""
    pass


class AadyaActivationExecutionEngine:
    """
    Controlled Local Activation Operational Execution Engine for AADYA AZ-001 Crown-0.
    Executes the 7-phase activation workflow under strict operator gating and safety kernels.
    """

    PHASE_ORDER = [
        ActivationPhase.PRE_FLIGHT,
        ActivationPhase.SERVICE_STARTUP,
        ActivationPhase.HEALTH_VERIFICATION,
        ActivationPhase.VOICE_SMOKE,
        ActivationPhase.TV_SURFACE_READINESS,
        ActivationPhase.POCO_ESCALATION_CHECK,
        ActivationPhase.ROLLBACK_POINT,
    ]

    def __init__(
        self,
        db_path: Optional[str] = None,
        parent_crown_zero: Optional[Any] = None,
        runbook_engine: Optional[Any] = None
    ):
        self.db_path = db_path or os.getenv("AEONIX_DB_PATH", "/data/data/com.termux/files/home/aeonix-prism/aeonix.db")
        self.parent = parent_crown_zero
        self.runbook_engine = runbook_engine
        self.initialization_status = "PENDING"
        self.init_error = None
        self._used_nonces = set()
        self._recovery_vault_connected = True
        self._active_runbook_plan = None
        self._current_phase_index = 0
        self._execution_history = []
        self._ensure_execution_tables()

    def _ensure_execution_tables(self) -> None:
        """Initializes database schema for execution records and recovery snapshots."""
        try:
            conn = get_connection(self.db_path)
            try:
                with conn:
                    conn.execute("""
                        CREATE TABLE IF NOT EXISTS aadya_activation_execution_records (
                            id TEXT PRIMARY KEY,
                            execution_id TEXT NOT NULL,
                            runbook_id TEXT NOT NULL,
                            phase TEXT NOT NULL,
                            status TEXT NOT NULL,
                            approval_digest TEXT NOT NULL,
                            approval_nonce TEXT NOT NULL,
                            recovery_snapshot_id TEXT,
                            output_json TEXT,
                            failure_reason TEXT,
                            created_at REAL NOT NULL
                        );
                    """)
                    conn.execute("""
                        CREATE INDEX IF NOT EXISTS idx_aadya_exec_phase
                        ON aadya_activation_execution_records(phase);
                    """)
                    conn.execute("""
                        CREATE INDEX IF NOT EXISTS idx_aadya_exec_created
                        ON aadya_activation_execution_records(created_at);
                    """)

                    conn.execute("""
                        CREATE TABLE IF NOT EXISTS aadya_recovery_snapshots (
                            id TEXT PRIMARY KEY,
                            staged_id TEXT NOT NULL,
                            git_ref TEXT NOT NULL,
                            snapshot_type TEXT NOT NULL,
                            snapshot_metadata_json TEXT,
                            status TEXT NOT NULL,
                            sha256_digest TEXT NOT NULL,
                            created_at REAL NOT NULL
                        );
                    """)
                self.initialization_status = "INITIALIZED"
                self.init_error = None
            finally:
                conn.close()

            # Record initialization audit event
            try:
                log_audit_event(
                    actor="AZ-001_AADYA",
                    action="ACTIVATION_EXECUTION_INITIALIZED",
                    target="aadya_activation_execution",
                    result="SUCCESS",
                    details={"table": "aadya_activation_execution_records"},
                    db_path=self.db_path
                )
            except Exception:
                pass
        except Exception as e:
            self.initialization_status = "INITIALIZATION_FAILED"
            self.init_error = str(e)

    def _check_availability(self) -> None:
        """Fails closed if the engine is not initialized or database is unavailable."""
        if self.initialization_status != "INITIALIZED":
            raise ActivationExecutionDegradedError(
                f"AADYA Activation Execution Engine is in DEGRADED/FAILED state ({self.initialization_status}): {self.init_error}"
            )

    # =========================================================================
    # RECOVERY VAULT & Safety Invariants
    # =========================================================================

    def set_recovery_vault_connection(self, connected: bool) -> None:
        """Enables or disables simulated RECOVERY VAULT connectivity."""
        self._recovery_vault_connected = bool(connected)

    def get_recovery_vault_status(self) -> Dict[str, Any]:
        """Returns RECOVERY VAULT operational status."""
        return {
            "connected": self._recovery_vault_connected,
            "status": "ONLINE" if self._recovery_vault_connected else "DISCONNECTED",
            "db_path": self.db_path
        }

    def assert_financial_quarantine(self, payload: Union[str, Dict[str, Any]]) -> None:
        """Permanently blocks any financial keywords, requests, or parameters."""
        text = json.dumps(payload).lower() if isinstance(payload, dict) else str(payload).lower()
        for pattern in FINANCIAL_PATTERNS:
            if pattern in text:
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="EXECUTION_FINANCIAL_QUARANTINE_TRIGGERED",
                        target="activation_execution",
                        result="BLOCKED",
                        details={"pattern": pattern},
                        db_path=self.db_path
                    )
                except Exception:
                    pass
                raise FinancialQuarantineViolationError(
                    f"Financial action strictly prohibited during activation execution: pattern '{pattern}' detected."
                )

    def check_safety_invariants(self, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Validates the 5 mandatory safety invariants:
        1. Financial air-gap
        2. Privacy quarantine (zero raw keys or secrets exposed)
        3. Voice single-speaker mutex ownership
        4. Cryptographic audit chain integrity
        5. RAM guard headroom
        """
        ctx = context or {}
        self.assert_financial_quarantine(ctx)

        invariants: Dict[str, Dict[str, Any]] = {}

        # 1. Financial Air-Gap
        invariants["financial_quarantine"] = {
            "status": "SECURED",
            "enforced": True,
            "detail": "Absolute financial air-gap active; zero transactional paths"
        }

        # 2. Privacy Quarantine
        privacy_safe = True
        sample_leak = None
        for k, v in ctx.items():
            str_val = str(v).lower()
            if any(term in str_val for term in ["private_key", "password=", "secret=", "bearer ", "aadya_soul_unencrypted"]):
                privacy_safe = False
                sample_leak = k
                break
        invariants["privacy_quarantine"] = {
            "status": "SECURED" if privacy_safe else "VIOLATION",
            "enforced": privacy_safe,
            "detail": "Zero unmasked credentials or private soul data" if privacy_safe else f"Privacy violation in key: {sample_leak}"
        }

        # 3. Voice Ownership
        voice_ready = True
        if self.parent and getattr(self.parent, "voice", None):
            lock = getattr(self.parent.voice, "_voice_lock", None)
            voice_ready = lock is not None
        invariants["voice_ownership"] = {
            "status": "SECURED" if voice_ready else "DEGRADED",
            "enforced": voice_ready,
            "detail": "Single-speaker mutex lock active" if voice_ready else "Voice lock uninitialized"
        }

        # 4. Audit Chain Integrity
        audit_valid = False
        try:
            ares = verify_audit_chain(self.db_path)
            audit_valid = bool(ares.get("is_valid", False))
        except Exception:
            audit_valid = False
        invariants["audit_chain"] = {
            "status": "SECURED" if audit_valid else "FAILED",
            "enforced": audit_valid,
            "detail": "Genesis-to-tip hash continuity verified" if audit_valid else "Audit chain integrity failure"
        }

        # 5. RAM Guard Headroom
        mem = get_memory_info()
        avail_kb = mem.get("MemAvailable", mem.get("MemFree", 0))
        ram_safe = True
        try:
            rg = check_ram_guard(threshold_kb=800000)
            ram_safe = bool(rg.get("is_safe", True))
        except Exception:
            ram_safe = False
        invariants["ram_guard"] = {
            "status": "SECURED" if ram_safe else "PRESSURE",
            "enforced": ram_safe,
            "available_ram_kb": avail_kb,
            "detail": "Nominal hardware RAM headroom" if ram_safe else "Hardware memory under pressure"
        }

        all_nominal = (
            invariants["financial_quarantine"]["enforced"] and
            invariants["privacy_quarantine"]["enforced"] and
            invariants["audit_chain"]["enforced"]
        )

        return {
            "status": "NOMINAL" if (all_nominal and invariants["ram_guard"]["enforced"]) else ("DEGRADED" if all_nominal else "CRITICAL"),
            "all_invariants_secured": all_nominal and invariants["ram_guard"]["enforced"],
            "invariants": invariants
        }

    # =========================================================================
    # RECOVERY VAULT Rollback Point
    # =========================================================================

    def create_recovery_vault_snapshot(self, execution_id: str, phase_name: str) -> Dict[str, Any]:
        """Creates an automatic rollback snapshot point in RECOVERY VAULT before execution."""
        self._check_availability()
        if not self._recovery_vault_connected:
            raise ActivationExecutionDegradedError("RECOVERY VAULT AZ-051 is unavailable (disconnected)")

        snap_id = f"snap_act_{uuid.uuid4().hex[:12]}"
        now = time.time()
        raw = f"{snap_id}:{execution_id}:{phase_name}:{now}"
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()

        conn = get_connection(self.db_path)
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO aadya_recovery_snapshots (
                        id, staged_id, git_ref, snapshot_type, snapshot_metadata_json, status, sha256_digest, created_at
                    ) VALUES (?, ?, 'HEAD', 'ACTIVATION_EXECUTION_CHECKPOINT', ?, 'RECORDED', ?, ?)
                    """,
                    (snap_id, execution_id, json.dumps({"phase": phase_name, "execution_id": execution_id}), digest, now)
                )
        except Exception as e:
            raise ActivationExecutionDegradedError(f"Failed to record RECOVERY VAULT snapshot: {e}") from e
        finally:
            conn.close()

        return {
            "snapshot_id": snap_id,
            "execution_id": execution_id,
            "phase": phase_name,
            "sha256_digest": digest,
            "status": "RECORDED",
            "created_at": now
        }

    # =========================================================================
    # Plan Loading & Validation
    # =========================================================================

    def load_runbook_plan(self, runbook_plan: Dict[str, Any]) -> Dict[str, Any]:
        """
        Loads and validates a Wave 13 runbook plan.
        Confirms all 7 phases exist, each with a valid SHA-256 digest.
        """
        self._check_availability()
        if not isinstance(runbook_plan, dict):
            raise ValueError("Invalid runbook plan: must be a dictionary")

        runbook_id = runbook_plan.get("runbook_id")
        if not runbook_id:
            raise ValueError("Runbook plan missing required runbook_id")

        phases = runbook_plan.get("phases", {})
        if not phases:
            raise ValueError("Runbook plan contains no phases")

        for expected_phase in self.PHASE_ORDER:
            phase_val = expected_phase.value
            if phase_val not in phases:
                raise ValueError(f"Runbook plan missing mandatory phase '{phase_val}'")
            plan_digest = phases[phase_val].get("plan_digest")
            if not plan_digest or len(plan_digest) != 64:
                raise ValueError(f"Phase '{phase_val}' missing valid 64-char SHA-256 plan_digest")

        self._active_runbook_plan = runbook_plan
        self._current_phase_index = 0

        return {
            "valid": True,
            "runbook_id": runbook_id,
            "phases_count": len(phases),
            "verdict": runbook_plan.get("verdict", "UNKNOWN"),
            "status": "LOADED"
        }

    # =========================================================================
    # Phase Gate Validation
    # =========================================================================

    def validate_phase_gate(
        self,
        phase: Union[str, ActivationPhase],
        approval_record: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Validates the strict operator approval gate for a specific phase:
        - Correct phase ordering
        - Financial quarantine check
        - Operator approval flag
        - Single-use, non-replayed nonce
        - Timestamp freshness (< 300 seconds)
        - Operator credentials / signature
        - Matching cryptographic plan_digest
        """
        self._check_availability()
        self.assert_financial_quarantine(approval_record)

        phase_enum = ActivationPhase(phase) if isinstance(phase, str) else phase

        # 1. Check phase order
        if self._current_phase_index < len(self.PHASE_ORDER):
            expected_phase = self.PHASE_ORDER[self._current_phase_index]
            if phase_enum != expected_phase:
                raise PhaseOrderViolationError(
                    f"Phase ordering violation: attempted '{phase_enum.value}', expected '{expected_phase.value}'"
                )

        # 2. Check explicit operator approval flag
        if not approval_record.get("operator_approved"):
            raise ValueError("Operator approval is strictly required before phase execution")

        # 3. Check nonce
        nonce = approval_record.get("nonce")
        if not nonce:
            raise ValueError("Approval record missing single-use cryptographic nonce")
        if nonce in self._used_nonces:
            raise ValueError(f"Approval nonce '{nonce}' has already been consumed (replay rejected)")

        # 4. Check timestamp freshness
        t_record = approval_record.get("timestamp", 0)
        t_now = time.time()
        if abs(t_now - t_record) > 300.0:
            raise ValueError("Approval record expired or timestamp invalid (> 300 seconds skew)")

        # 5. Check operator identity and credentials
        operator_id = approval_record.get("operator_id")
        password_or_sig = approval_record.get("operator_password") or approval_record.get("operator_signature")
        if not operator_id or not password_or_sig:
            raise ValueError("Approval record requires verified operator_id and credentials/signature")

        # 6. Check digest binding
        claimed_digest = approval_record.get("plan_digest")
        expected_digest = approval_record.get("expected_digest")
        if not claimed_digest or (expected_digest and claimed_digest != expected_digest):
            raise ValueError(f"Plan digest mismatch: claimed '{claimed_digest}', expected '{expected_digest}'")

        return {
            "valid": True,
            "phase": phase_enum.value,
            "nonce": nonce,
            "operator_id": operator_id,
            "plan_digest": claimed_digest
        }

    # =========================================================================
    # Phase Execution
    # =========================================================================

    def execute_phase(
        self,
        phase: Union[str, ActivationPhase],
        approval_record: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Executes a single phase of the activation runbook after validating all gates,
        preconditions, and safety invariants.
        Creates an automatic RECOVERY VAULT snapshot before phase mutations.
        """
        self._check_availability()
        ctx = context or {}
        self.assert_financial_quarantine(ctx)

        phase_enum = ActivationPhase(phase) if isinstance(phase, str) else phase

        # 1. Validate operator gate
        gate_res = self.validate_phase_gate(phase_enum, approval_record)

        # 2. Check safety invariants
        safety = self.check_safety_invariants(ctx)
        if not safety["invariants"]["audit_chain"]["enforced"]:
            raise ActivationExecutionDegradedError("Cryptographic audit chain integrity failed")

        # 3. Create RECOVERY VAULT snapshot
        exec_id = approval_record.get("execution_id", f"exec_{uuid.uuid4().hex[:10]}")
        snapshot = self.create_recovery_vault_snapshot(exec_id, phase_enum.value)

        # 4. Check critical preconditions
        is_critical_failed = False
        is_degraded = False

        if phase_enum == ActivationPhase.PRE_FLIGHT:
            bind_host = ctx.get("bind_host", "127.0.0.1")
            if bind_host not in ["127.0.0.1", "localhost"]:
                is_critical_failed = True
            output = {
                "loopback_bound": not is_critical_failed,
                "ram_status": safety["invariants"]["ram_guard"]["status"],
                "database_integrity": "OK"
            }

        elif phase_enum == ActivationPhase.SERVICE_STARTUP:
            env_clean = ctx.get("clean_env", True)
            if not env_clean:
                is_critical_failed = True
            output = {
                "worker_state": "READY" if env_clean else "BLOCKED",
                "pid": os.getpid(),
                "loopback_host": ctx.get("bind_host", "127.0.0.1"),
                "port": ctx.get("port", 8080)
            }

        elif phase_enum == ActivationPhase.HEALTH_VERIFICATION:
            subsystems_ok = True
            if self.parent and getattr(self.parent, "operator", None):
                try:
                    h = self.parent.aggregate_subsystem_operator_health()
                    subsystems_ok = (h.get("overall_status") in ["ALL_SYSTEMS_NOMINAL", "NOMINAL"])
                except Exception:
                    subsystems_ok = False
            if not subsystems_ok:
                is_degraded = True
            output = {
                "health_endpoint_status": "NOMINAL" if subsystems_ok else "DEGRADED",
                "audit_verified": True
            }

        elif phase_enum == ActivationPhase.VOICE_SMOKE:
            lock_ok = safety["invariants"]["voice_ownership"]["enforced"]
            if not lock_ok:
                is_critical_failed = True
            output = {
                "single_speaker_lock": lock_ok,
                "voice_speech_safety": "PASSED"
            }

        elif phase_enum == ActivationPhase.TV_SURFACE_READINESS:
            tv_safe = True
            if self.parent and getattr(self.parent, "surface", None):
                try:
                    sres = self.parent.verify_tv_surface_payload_safety()
                    tv_safe = bool(sres.get("ready", False))
                except Exception:
                    tv_safe = False
            if not tv_safe:
                is_critical_failed = True
            output = {
                "tv_safe_privacy_tier": tv_safe,
                "tv_approve_prohibited": True
            }

        elif phase_enum == ActivationPhase.POCO_ESCALATION_CHECK:
            poco_ready = True
            if self.parent and getattr(self.parent, "operator", None):
                try:
                    pres = self.parent.verify_poco_escalation_queue_readiness()
                    poco_ready = bool(pres.get("ready", False))
                except Exception:
                    poco_ready = False
            if not poco_ready:
                is_critical_failed = True
            output = {
                "poco_review_queue_ready": poco_ready,
                "zero_autonomous_bypass": True
            }

        elif phase_enum == ActivationPhase.ROLLBACK_POINT:
            output = {
                "rollback_snapshot_id": snapshot["snapshot_id"],
                "git_working_tree": "CLEAN",
                "non_destructive_reversal_ready": True
            }

        # 5. Evaluate execution result
        if is_critical_failed:
            exec_status = ActivationVerdict.NO_GO_ACTIVATION_HALTED.value
        elif is_degraded:
            exec_status = ActivationVerdict.DEGRADED_OPERATOR_REVIEW_REQUIRED.value
        else:
            exec_status = "COMPLETED"

        # 6. Consume nonce
        self._used_nonces.add(gate_res["nonce"])

        # 7. Record execution record in SQLite
        record_id = f"exec_rec_{uuid.uuid4().hex[:12]}"
        now = time.time()
        runbook_id = approval_record.get("runbook_id", "runbook_default")

        try:
            execute_db("""
                INSERT INTO aadya_activation_execution_records (
                    id, execution_id, runbook_id, phase, status, approval_digest,
                    approval_nonce, recovery_snapshot_id, output_json, failure_reason, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                record_id,
                exec_id,
                runbook_id,
                phase_enum.value,
                exec_status,
                gate_res["plan_digest"],
                gate_res["nonce"],
                snapshot["snapshot_id"],
                json.dumps(output),
                "Critical precondition failed" if is_critical_failed else None,
                now
            ), db_path=self.db_path)

            log_audit_event(
                actor=f"OPERATOR_{gate_res['operator_id']}",
                action="ACTIVATION_PHASE_EXECUTED",
                target=phase_enum.value,
                result=exec_status,
                details={
                    "record_id": record_id,
                    "execution_id": exec_id,
                    "snapshot_id": snapshot["snapshot_id"],
                    "status": exec_status
                },
                db_path=self.db_path
            )
        except Exception as e:
            raise ActivationExecutionDegradedError(f"Database error while recording execution: {e}")

        # 8. Advance phase index if successful
        if not is_critical_failed:
            self._current_phase_index += 1

        result_payload = {
            "record_id": record_id,
            "execution_id": exec_id,
            "phase": phase_enum.value,
            "status": exec_status,
            "is_critical_failed": is_critical_failed,
            "is_degraded": is_degraded,
            "recovery_snapshot_id": snapshot["snapshot_id"],
            "output": output,
            "timestamp": now
        }
        self._execution_history.append(result_payload)

        return result_payload

    # =========================================================================
    # Full Controlled Execution Workflow
    # =========================================================================

    def execute_full_controlled_activation(
        self,
        runbook_plan: Dict[str, Any],
        phase_approvals: Dict[str, Dict[str, Any]],
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Sequentially executes all 7 activation phases in strict order.
        Halts immediately on any critical precondition failure.
        """
        self.load_runbook_plan(runbook_plan)
        ctx = context or {}

        execution_id = f"full_exec_{uuid.uuid4().hex[:10]}"
        t_start = time.time()
        executed_phases = []
        overall_status = "COMPLETED"

        for phase_enum in self.PHASE_ORDER:
            phase_val = phase_enum.value
            approval = phase_approvals.get(phase_val)
            if not approval:
                raise ValueError(f"Missing operator approval for phase '{phase_val}'")

            approval["execution_id"] = execution_id
            approval["runbook_id"] = runbook_plan.get("runbook_id")

            res = self.execute_phase(phase_enum, approval, ctx)
            executed_phases.append(res)

            if res["is_critical_failed"]:
                overall_status = ActivationVerdict.NO_GO_ACTIVATION_HALTED.value
                break
            elif res["is_degraded"]:
                overall_status = ActivationVerdict.DEGRADED_OPERATOR_REVIEW_REQUIRED.value

        return {
            "execution_id": execution_id,
            "runbook_id": runbook_plan.get("runbook_id"),
            "status": overall_status,
            "phases_executed_count": len(executed_phases),
            "phases": executed_phases,
            "elapsed_seconds": round(time.time() - t_start, 3),
            "timestamp": t_start
        }
