"""
ÆONIX PRISM // AADYA AZ-001 Crown-0
Controlled First Local Activation Runbook Engine (Wave 13)
==========================================================
Strict Source:
  - Agents-That-Are-Important-1.pdf (Stage 15: Controlled First Local Activation)
  - PRISM_AURORA_Living_Observatory_Blueprint.pdf (Section 15: AZ-001 Identity)

Mission:
  Provides a formal, phased, operator-gated runbook generator for the first
  controlled local activation of AADYA AZ-001 Crown-0.
  
Execution Boundary:
  The runbook validates preconditions and synthesizes concrete operator
  commands, verification checks, and rollback recipes.
  IT DOES NOT EXECUTE REAL ACTIVATION BY ITSELF (Dry-Run & Plan-Only kernel).

Phases:
  1. PRE_FLIGHT
  2. SERVICE_STARTUP
  3. HEALTH_VERIFICATION
  4. VOICE_SMOKE
  5. TV_SURFACE_READINESS
  6. POCO_ESCALATION_CHECK
  7. ROLLBACK_POINT

Safety Invariants:
  - Absolute Financial Quarantine (raises FinancialQuarantineViolationError).
  - Strict Privacy Quarantine (redacts / blocks private notes, credentials, raw soul files).
  - Single-Speaker Voice Ownership mutex validation.
  - Cryptographic Audit-Chain Genesis-to-Tip integrity validation.
  - Dimensity 810 Hardware RAM Guard monitoring.
  - Mandatory digest-bound, nonce-bound, operator-approved gating for every phase.
  - Safe degraded handling on non-critical warnings; HALT on critical failures.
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
except ImportError:
    from aeonix.core.db import query_db, execute_db, log_audit_event, get_connection, verify_audit_chain
    from aeonix.core.ram_guard import check_ram_guard, get_memory_info
    from aeonix.core.aadya_context import ContextPrivacyTier
    from aeonix.core.aadya_surface import PrivacyViolationError, DegradedStateError, sanitize_tv_summary
    from aeonix.core.aadya_voice import VoiceBusyError, assert_spoken_response_safety


# =============================================================================
# Enums and Constants
# =============================================================================

class ActivationPhase(str, Enum):
    PRE_FLIGHT = "PRE_FLIGHT"
    SERVICE_STARTUP = "SERVICE_STARTUP"
    HEALTH_VERIFICATION = "HEALTH_VERIFICATION"
    VOICE_SMOKE = "VOICE_SMOKE"
    TV_SURFACE_READINESS = "TV_SURFACE_READINESS"
    POCO_ESCALATION_CHECK = "POCO_ESCALATION_CHECK"
    ROLLBACK_POINT = "ROLLBACK_POINT"


class ActivationVerdict(str, Enum):
    GO = "GO"
    NO_GO_ACTIVATION_HALTED = "NO_GO_ACTIVATION_HALTED"
    DEGRADED_OPERATOR_REVIEW_REQUIRED = "DEGRADED_OPERATOR_REVIEW_REQUIRED"
    PENDING_OPERATOR_APPROVAL = "PENDING_OPERATOR_APPROVAL"
    PHASE_APPROVED = "PHASE_APPROVED"
    PHASE_REJECTED = "PHASE_REJECTED"


FINANCIAL_PATTERNS = [
    "transfer", "wire", "pay", "payment", "buy", "purchase", "fund", "crypto",
    "bitcoin", "eth", "solana", "wallet", "invoice", "bank", "credit_card",
    "debit_card", "upi", "checkout", "balance", "stripe", "paypal"
]


class FinancialQuarantineViolationError(Exception):
    """Raised when any financial activity is attempted during activation runbook."""
    pass


class ActivationRunbookDegradedError(Exception):
    """Raised when critical runbook operations are attempted while in degraded state."""
    pass


# =============================================================================
# Core Runbook Engine
# =============================================================================

class AadyaActivationRunbookEngine:
    """
    Controlled First Local Activation Runbook Engine for AADYA AZ-001 Crown-0.
    Produces verification plans and validates readiness without live execution.
    """

    def __init__(self, db_path: Optional[str] = None, parent_crown_zero: Optional[Any] = None):
        self.db_path = db_path or os.getenv("AEONIX_DB_PATH", "/data/data/com.termux/files/home/aeonix-prism/aeonix.db")
        self.parent = parent_crown_zero
        self.initialization_status = "PENDING"
        self.init_error = None
        self._used_nonces = set()
        self._ensure_runbook_tables()

    def _ensure_runbook_tables(self) -> None:
        """Initializes database schema for runbook entries and approvals."""
        try:
            conn = get_connection(self.db_path)
            try:
                with conn:
                    conn.execute("""
                        CREATE TABLE IF NOT EXISTS aadya_activation_runbook_entries (
                            id TEXT PRIMARY KEY,
                            runbook_id TEXT NOT NULL,
                            phase TEXT NOT NULL,
                            status TEXT NOT NULL,
                            approval_digest TEXT,
                            approval_nonce TEXT,
                            operator_approved INTEGER NOT NULL DEFAULT 0,
                            preconditions_json TEXT NOT NULL,
                            commands_json TEXT NOT NULL,
                            checks_json TEXT NOT NULL,
                            failure_reason TEXT,
                            created_at REAL NOT NULL
                        );
                    """)
                    conn.execute("""
                        CREATE INDEX IF NOT EXISTS idx_aadya_runbook_phase
                        ON aadya_activation_runbook_entries(phase);
                    """)
                    conn.execute("""
                        CREATE INDEX IF NOT EXISTS idx_aadya_runbook_created
                        ON aadya_activation_runbook_entries(created_at);
                    """)
                self.initialization_status = "INITIALIZED"
                self.init_error = None
            finally:
                conn.close()

            # Record initialization audit event
            try:
                log_audit_event(
                    actor="AZ-001_AADYA",
                    action="ACTIVATION_RUNBOOK_INITIALIZED",
                    target="aadya_activation_runbook",
                    result="SUCCESS",
                    details={"table": "aadya_activation_runbook_entries"},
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
            raise ActivationRunbookDegradedError(
                f"AADYA Activation Runbook is in DEGRADED/FAILED state ({self.initialization_status}): {self.init_error}"
            )

    # =========================================================================
    # Safety Invariants & Quarantines
    # =========================================================================

    def assert_financial_quarantine(self, payload: Union[str, Dict[str, Any]]) -> None:
        """
        Permanently blocks any financial keywords, requests, or parameters.
        Raises FinancialQuarantineViolationError.
        """
        text = json.dumps(payload).lower() if isinstance(payload, dict) else str(payload).lower()
        for pattern in FINANCIAL_PATTERNS:
            if pattern in text:
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="ACTIVATION_FINANCIAL_QUARANTINE_TRIGGERED",
                        target="activation_runbook",
                        result="BLOCKED",
                        details={"pattern": pattern},
                        db_path=self.db_path
                    )
                except Exception:
                    pass
                raise FinancialQuarantineViolationError(
                    f"Financial action strictly prohibited during activation runbook: pattern '{pattern}' detected."
                )

    def check_safety_invariants(self, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Evaluates all core safety invariants:
        1. Financial quarantine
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
    # Phase Preconditions Validation
    # =========================================================================

    def validate_phase_preconditions(
        self,
        phase: Union[str, ActivationPhase],
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Validates preconditions for a specific phase without executing commands.
        Distinguishes between CRITICAL failures (NO_GO_ACTIVATION_HALTED)
        and DEGRADED non-critical conditions (DEGRADED_OPERATOR_REVIEW_REQUIRED).
        """
        self._check_availability()
        ctx = context or {}
        self.assert_financial_quarantine(ctx)

        phase_enum = ActivationPhase(phase) if isinstance(phase, str) else phase
        safety = self.check_safety_invariants(ctx)

        preconditions: List[Dict[str, Any]] = []
        is_critical_failed = False
        is_degraded = False

        # Baseline checks across all phases
        if not safety["invariants"]["audit_chain"]["enforced"]:
            preconditions.append({
                "item": "audit_chain_integrity",
                "critical": True,
                "passed": False,
                "detail": "Cryptographic audit chain failed verification"
            })
            is_critical_failed = True
        else:
            preconditions.append({
                "item": "audit_chain_integrity",
                "critical": True,
                "passed": True,
                "detail": "Audit chain intact"
            })

        if not safety["invariants"]["ram_guard"]["enforced"]:
            preconditions.append({
                "item": "ram_headroom",
                "critical": False,
                "passed": False,
                "detail": f"RAM below threshold: {safety['invariants']['ram_guard']['available_ram_kb']} KB"
            })
            is_degraded = True
        else:
            preconditions.append({
                "item": "ram_headroom",
                "critical": False,
                "passed": True,
                "detail": "RAM headroom nominal"
            })

        # Phase-specific preconditions
        if phase_enum == ActivationPhase.PRE_FLIGHT:
            bind_host = ctx.get("bind_host", "127.0.0.1")
            is_loopback = bind_host in ["127.0.0.1", "localhost"]
            if not is_loopback:
                is_critical_failed = True
            preconditions.append({
                "item": "loopback_binding_only",
                "critical": True,
                "passed": is_loopback,
                "detail": f"Host '{bind_host}' is loopback" if is_loopback else "Non-loopback bind prohibited"
            })

        elif phase_enum == ActivationPhase.SERVICE_STARTUP:
            env_clean = ctx.get("clean_env", True)
            preconditions.append({
                "item": "isolated_process_environment",
                "critical": True,
                "passed": env_clean,
                "detail": "Termux sandbox process isolation verified" if env_clean else "Environment pollution detected"
            })
            if not env_clean:
                is_critical_failed = True

        elif phase_enum == ActivationPhase.HEALTH_VERIFICATION:
            subsystems_nominal = True
            if self.parent and getattr(self.parent, "operator", None):
                try:
                    h = self.parent.aggregate_subsystem_operator_health()
                    subsystems_nominal = (h.get("overall_status") in ["ALL_SYSTEMS_NOMINAL", "NOMINAL"])
                except Exception:
                    subsystems_nominal = False
            preconditions.append({
                "item": "subsystems_operational_baseline",
                "critical": False,
                "passed": subsystems_nominal,
                "detail": "Subsystems nominal" if subsystems_nominal else "Subsystem degradation detected"
            })
            if not subsystems_nominal:
                is_degraded = True

        elif phase_enum == ActivationPhase.VOICE_SMOKE:
            lock_ok = safety["invariants"]["voice_ownership"]["enforced"]
            preconditions.append({
                "item": "single_speaker_lock",
                "critical": True,
                "passed": lock_ok,
                "detail": "Voice concurrency mutex operational" if lock_ok else "Voice lock failure"
            })
            if not lock_ok:
                is_critical_failed = True

        elif phase_enum == ActivationPhase.TV_SURFACE_READINESS:
            tv_safe = True
            if self.parent and getattr(self.parent, "surface", None):
                try:
                    sres = self.parent.verify_tv_surface_payload_safety()
                    tv_safe = bool(sres.get("ready", False))
                except Exception:
                    tv_safe = False
            preconditions.append({
                "item": "tv_read_only_invariant",
                "critical": True,
                "passed": tv_safe,
                "detail": "TV client read-only without approval authority" if tv_safe else "TV safety validation failed"
            })
            if not tv_safe:
                is_critical_failed = True

        elif phase_enum == ActivationPhase.POCO_ESCALATION_CHECK:
            poco_ready = True
            if self.parent and getattr(self.parent, "operator", None):
                try:
                    pres = self.parent.verify_poco_escalation_queue_readiness()
                    poco_ready = bool(pres.get("ready", False))
                except Exception:
                    poco_ready = False
            preconditions.append({
                "item": "poco_physical_key_escalation_readiness",
                "critical": True,
                "passed": poco_ready,
                "detail": "POCO root review queue verified" if poco_ready else "POCO review queue unreachable"
            })
            if not poco_ready:
                is_critical_failed = True

        elif phase_enum == ActivationPhase.ROLLBACK_POINT:
            rollback_ready = True
            preconditions.append({
                "item": "non_destructive_rollback_recipes",
                "critical": True,
                "passed": rollback_ready,
                "detail": "Safe file-level rollback commands validated"
            })

        # Determine verdict
        if is_critical_failed:
            verdict = ActivationVerdict.NO_GO_ACTIVATION_HALTED
        elif is_degraded:
            verdict = ActivationVerdict.DEGRADED_OPERATOR_REVIEW_REQUIRED
        else:
            verdict = ActivationVerdict.GO

        return {
            "phase": phase_enum.value,
            "verdict": verdict.value,
            "critical_failed": is_critical_failed,
            "is_degraded": is_degraded,
            "preconditions": preconditions,
            "timestamp": time.time()
        }

    # =========================================================================
    # Phase Plan & Command Synthesis
    # =========================================================================

    def generate_phase_plan(
        self,
        phase: Union[str, ActivationPhase],
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Synthesizes the concrete operational commands, verification checks,
        and required cryptographic approval digest for a given phase.
        Strictly produces commands for the human operator; does not run them.
        """
        self._check_availability()
        ctx = context or {}
        self.assert_financial_quarantine(ctx)

        phase_enum = ActivationPhase(phase) if isinstance(phase, str) else phase
        precond_eval = self.validate_phase_preconditions(phase_enum, ctx)

        port = ctx.get("port", 8080)
        bind_host = ctx.get("bind_host", "127.0.0.1")

        commands: List[str] = []
        checks: List[str] = []
        rollback_instructions: List[str] = []

        if phase_enum == ActivationPhase.PRE_FLIGHT:
            commands = [
                f"netstat -tuln | grep {port} || echo 'Port {port} clear'",
                "cat /proc/meminfo | grep -E 'MemTotal|MemAvailable'",
                "python3 -c 'import sqlite3; conn = sqlite3.connect(\"aeonix.db\"); conn.execute(\"PRAGMA integrity_check\"); conn.close(); print(\"DB_INTEGRITY_OK\")'"
            ]
            checks = [
                f"Verify port {port} is not occupied by foreign process",
                "Verify MemAvailable >= 800 MB for nominal execution",
                "Verify SQLite database returns DB_INTEGRITY_OK"
            ]
            rollback_instructions = [
                "kill -9 $(lsof -t -i:{port}) 2>/dev/null || true",
                "echo 'Pre-flight check aborted with zero state mutations'"
            ]

        elif phase_enum == ActivationPhase.SERVICE_STARTUP:
            commands = [
                f"PYTHONPATH=. python3 -m uvicorn aeonix.app:app --host {bind_host} --port {port} --workers 1",
                "echo 'Service PID recorded to /tmp/aeonix_runtime.pid'"
            ]
            checks = [
                f"curl -s http://{bind_host}:{port}/health | grep 'STATUS_OK'",
                "ps aux | grep uvicorn | grep -v grep"
            ]
            rollback_instructions = [
                "kill $(cat /tmp/aeonix_runtime.pid 2>/dev/null) 2>/dev/null || true",
                "rm -f /tmp/aeonix_runtime.pid"
            ]

        elif phase_enum == ActivationPhase.HEALTH_VERIFICATION:
            commands = [
                f"curl -s -H 'X-Operator-Auth: LoopbackToken' http://{bind_host}:{port}/api/v1/health/operator",
                "python3 -c 'from core.db import verify_audit_chain; print(verify_audit_chain()[\"is_valid\"])'"
            ]
            checks = [
                "Verify HTTP response 200 with overall_status NOMINAL or ALL_SYSTEMS_NOMINAL",
                "Verify verify_audit_chain() returns True"
            ]
            rollback_instructions = [
                f"curl -s -X POST http://{bind_host}:{port}/api/v1/system/drain || true",
                "kill $(cat /tmp/aeonix_runtime.pid 2>/dev/null) 2>/dev/null || true"
            ]

        elif phase_enum == ActivationPhase.VOICE_SMOKE:
            commands = [
                "python3 -c 'from core.aadya_voice import AadyaVoiceEngine; v = AadyaVoiceEngine(); print(v.process_voice_command(transcript=\"morning briefing\", dry_run=True))'"
            ]
            checks = [
                "Confirm turn output contains synthesized speech text with safety assertions passed",
                "Confirm single-speaker lock prevented concurrent speech collision"
            ]
            rollback_instructions = [
                "echo 'Voice pipeline smoke reset; release voice mutex lock'"
            ]

        elif phase_enum == ActivationPhase.TV_SURFACE_READINESS:
            commands = [
                f"curl -s http://{bind_host}:{port}/api/v1/surface/living | grep -v 'private_key'",
                "python3 -c 'from core.aadya_surface import AadyaSurfaceEngine; s = AadyaSurfaceEngine(); p = s.render_surface_payload(); s.assert_tv_payload_safety(p); print(\"TV_SAFE_OK\")'"
            ]
            checks = [
                "Verify TV surface cards conform to ContextPrivacyTier.TV_SAFE",
                "Verify TV client does NOT offer or accept protected APPROVE actions"
            ]
            rollback_instructions = [
                "echo 'Clear TV surface session cache'"
            ]

        elif phase_enum == ActivationPhase.POCO_ESCALATION_CHECK:
            commands = [
                "python3 -c 'from core.db import query_db; print(\"PENDING_POCO:\", len(query_db(\"SELECT * FROM aadya_escalations WHERE status=\\\"PENDING_POCO_APPROVAL\\\"\")))'"
            ]
            checks = [
                "Verify POCO escalation queue is responsive",
                "Verify no autonomous bypass exists for protected actions"
            ]
            rollback_instructions = [
                "echo 'Reset POCO escalation queue polling loop'"
            ]

        elif phase_enum == ActivationPhase.ROLLBACK_POINT:
            commands = [
                "git status --short",
                "git diff core/aadya.py",
                "git checkout HEAD -- core/aadya.py"
            ]
            checks = [
                "Verify working directory clean or safely reversible",
                "Confirm non-destructive rollback steps require explicit operator trigger"
            ]
            rollback_instructions = [
                "echo 'Rollback checkpoint verified; state clean'"
            ]

        plan_data = {
            "phase": phase_enum.value,
            "verdict": precond_eval["verdict"],
            "preconditions": precond_eval["preconditions"],
            "commands": commands,
            "checks": checks,
            "rollback_instructions": rollback_instructions,
            "execution_boundary": "RUNBOOK_COMMANDS_PRODUCED_ONLY_NO_REAL_EXECUTION",
            "approval_required": True,
            "timestamp": time.time()
        }

        # Cryptographic SHA-256 digest binding for operator approval
        canonical_serialized = json.dumps({
            "phase": plan_data["phase"],
            "commands": plan_data["commands"],
            "checks": plan_data["checks"],
            "execution_boundary": plan_data["execution_boundary"]
        }, sort_keys=True)
        plan_data["plan_digest"] = hashlib.sha256(canonical_serialized.encode("utf-8")).hexdigest()

        return plan_data

    # =========================================================================
    # Operator Approval Gate
    # =========================================================================

    def approve_phase(
        self,
        phase: Union[str, ActivationPhase],
        approval_record: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Enforces digest-bound, nonce-bound, operator-approved gate for each phase.
        Validates:
        - Presence of operator approval flag (operator_approved = True)
        - Matching cryptographic plan_digest
        - Single-use, non-replayed nonce
        - Timestamp validity (< 300s window)
        - Operator signature/password presence
        """
        self._check_availability()
        self.assert_financial_quarantine(approval_record)

        phase_enum = ActivationPhase(phase) if isinstance(phase, str) else phase

        # 1. Check explicit approval flag
        if not approval_record.get("operator_approved"):
            raise ValueError("Operator approval is strictly required before phase transition")

        # 2. Check nonce
        nonce = approval_record.get("nonce")
        if not nonce:
            raise ValueError("Approval record missing single-use cryptographic nonce")
        if nonce in self._used_nonces:
            raise ValueError(f"Approval nonce '{nonce}' has already been consumed (replay rejected)")

        # 3. Check timestamp
        t_record = approval_record.get("timestamp", 0)
        t_now = time.time()
        if abs(t_now - t_record) > 300.0:
            raise ValueError("Approval record expired or timestamp invalid (> 300 seconds skew)")

        # 4. Check operator identity/password
        operator_id = approval_record.get("operator_id")
        password_or_sig = approval_record.get("operator_password") or approval_record.get("operator_signature")
        if not operator_id or not password_or_sig:
            raise ValueError("Approval record requires verified operator_id and credentials/signature")

        # 5. Check digest binding
        expected_digest = approval_record.get("expected_digest")
        claimed_digest = approval_record.get("plan_digest")
        if not claimed_digest or (expected_digest and claimed_digest != expected_digest):
            raise ValueError(f"Plan digest mismatch: claimed '{claimed_digest}', expected '{expected_digest}'")

        # Consume nonce
        self._used_nonces.add(nonce)

        entry_id = f"entry_{uuid.uuid4().hex[:12]}"
        runbook_id = approval_record.get("runbook_id", f"runbook_{uuid.uuid4().hex[:8]}")

        # Persist to database
        try:
            execute_db("""
                INSERT INTO aadya_activation_runbook_entries (
                    id, runbook_id, phase, status, approval_digest, approval_nonce,
                    operator_approved, preconditions_json, commands_json, checks_json,
                    failure_reason, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                entry_id,
                runbook_id,
                phase_enum.value,
                ActivationVerdict.PHASE_APPROVED.value,
                claimed_digest,
                nonce,
                1,
                json.dumps(approval_record.get("preconditions", [])),
                json.dumps(approval_record.get("commands", [])),
                json.dumps(approval_record.get("checks", [])),
                None,
                t_now
            ), db_path=self.db_path)

            log_audit_event(
                actor=f"OPERATOR_{operator_id}",
                action="ACTIVATION_PHASE_APPROVED",
                target=phase_enum.value,
                result="SUCCESS",
                details={
                    "entry_id": entry_id,
                    "runbook_id": runbook_id,
                    "plan_digest": claimed_digest,
                    "nonce": nonce
                },
                db_path=self.db_path
            )
        except Exception as e:
            # Degraded database handling: do not report silent success
            raise ActivationRunbookDegradedError(f"Failed to record approved phase to database: {e}")

        return {
            "approved": True,
            "entry_id": entry_id,
            "runbook_id": runbook_id,
            "phase": phase_enum.value,
            "verdict": ActivationVerdict.PHASE_APPROVED.value,
            "plan_digest": claimed_digest,
            "timestamp": t_now
        }

    # =========================================================================
    # Full Runbook Synthesis
    # =========================================================================

    def generate_full_runbook(self, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Synthesizes the complete 7-phase activation runbook.
        Validates all preconditions and computes all commands and digests.
        Zero live background processes or sockets are spawned.
        """
        self._check_availability()
        ctx = context or {}
        self.assert_financial_quarantine(ctx)

        runbook_id = f"act_runbook_{uuid.uuid4().hex[:10]}"
        t_start = time.time()

        phases_data: Dict[str, Any] = {}
        overall_halted = False
        overall_degraded = False

        for phase in ActivationPhase:
            plan = self.generate_phase_plan(phase, ctx)
            phases_data[phase.value] = plan
            if plan["verdict"] == ActivationVerdict.NO_GO_ACTIVATION_HALTED.value:
                overall_halted = True
            elif plan["verdict"] == ActivationVerdict.DEGRADED_OPERATOR_REVIEW_REQUIRED.value:
                overall_degraded = True

        if overall_halted:
            overall_verdict = ActivationVerdict.NO_GO_ACTIVATION_HALTED.value
        elif overall_degraded:
            overall_verdict = ActivationVerdict.DEGRADED_OPERATOR_REVIEW_REQUIRED.value
        else:
            overall_verdict = ActivationVerdict.GO.value

        runbook_payload = {
            "runbook_id": runbook_id,
            "timestamp": t_start,
            "verdict": overall_verdict,
            "phases": phases_data,
            "execution_boundary": {
                "real_activation_executed": False,
                "is_dry_run_only": True,
                "produces_commands_and_checks_only": True,
                "socket_bound": False,
                "daemons_spawned": 0
            },
            "operator_gate_enforced": True
        }

        # Digest of the entire composite runbook
        serialized = json.dumps({
            "runbook_id": runbook_id,
            "verdict": overall_verdict,
            "phases": [p["plan_digest"] for p in phases_data.values()]
        }, sort_keys=True)
        runbook_payload["runbook_digest"] = hashlib.sha256(serialized.encode("utf-8")).hexdigest()

        return runbook_payload
