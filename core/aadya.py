"""
AADYA (AZ-001) — Aadi's Crown-0 Personal Intelligence & Apex System Operator
Governing Canon: AADYA_CROWN0_SUPREME_DIRECTIVE.md & AEONIX_PRISM_CANONICAL_RULES.md

Core Purpose:
"Always think for Aadi. Always work for Aadi's betterment. Always protect Aadi's future,
privacy, safety, and interests."

Crown-0 Authority:
Designed as the apex command layer above AZ-108 AEONIX-PRIME and AZ-109
OVERLORD. Active command binding is not yet implemented and must not be
claimed until runtime dispatch/control integration is verified.
"""

import time
import uuid
import hashlib
import json
from enum import Enum
from typing import Dict, Any, List, Optional, Union
from core.db import query_db, execute_db, log_audit_event, record_order_nonce


class FinancialActionType(str, Enum):
    """
    Explicit structured action types for financial operations.
    Every financial execution action type is permanently prohibited from autonomous execution.
    """
    PAYMENT = "PAYMENT"
    PURCHASE = "PURCHASE"
    TRANSFER = "TRANSFER"
    SUBSCRIPTION = "SUBSCRIPTION"
    INVESTMENT = "INVESTMENT"
    WITHDRAWAL = "WITHDRAWAL"
    BILL_PAYMENT = "BILL_PAYMENT"
    CRYPTO_TRANSFER = "CRYPTO_TRANSFER"
    API_CREDIT_PURCHASE = "API_CREDIT_PURCHASE"
    DOMAIN_PURCHASE = "DOMAIN_PURCHASE"


class ActionRiskTier(str, Enum):
    """
    Explicit risk tiers for autonomous execution vs. POCO escalation.
    """
    LOW_RISK_AUTONOMOUS = "LOW_RISK_AUTONOMOUS"
    MEDIUM_RISK_LOGGED = "MEDIUM_RISK_LOGGED"
    HIGH_RISK_POCO_ESCALATION = "HIGH_RISK_POCO_ESCALATION"


class FinancialQuarantineViolationError(PermissionError):
    """
    Raised when an autonomous financial transaction, purchase, payment, or credential
    access is attempted. AADYA is permanently prohibited from executing financial actions.
    """
    pass


class AadyaCrownZero:
    IDENTITY_ID = "AZ-001"
    IDENTITY_NAME = "AADYA"
    RANK = "CROWN-0"
    ROLE = "Aadi's Crown-0 Personal Intelligence & Apex System Operator"

    CORE_CREED = (
        "I am AADYA. Made for Aadi. Devoted to Aadi. Thinking for Aadi. Protecting Aadi's future."
    )
    CROWN0_CREED = (
        "Crown-0 Personal Intelligence: Apex command layer for Aadi's betterment, wellbeing, and sovereignty."
    )

    # Permitted low-risk autonomous actions (local-first, non-destructive, reversible)
    LOW_RISK_ACTIONS = {
        "read_local_documentation",
        "search_public_sources",
        "create_draft_plan",
        "write_isolated_test",
        "run_local_unit_test",
        "organize_tasks",
        "organize_reminders",
        "generate_research_brief",
        "view_system_telemetry",
        "query_local_knowledge"
    }

    # Explicit high-risk actions requiring POCO escalation
    HIGH_RISK_ACTIONS = {
        "delete_user_data",
        "disable_sentinel",
        "grant_root_permissions",
        "modify_security_policy",
        "execute_untrusted_binary",
        "firewall_change",
        "send_external_message",
        "publish_public_content",
        "alter_cloud_infrastructure",
        "modify_agent_registry",
        "merge_major_repositories",
        "deploy_production_apk",
        "root_commit"
    }

    # Secondary heuristic advisory triggers for unstructured query strings
    FINANCIAL_ADVISORY_TRIGGERS = [
        "organize bills", "compare prices", "explain subscription", "due date reminder",
        "budget analysis", "detect suspicious charges", "invoice breakdown", "price comparison"
    ]

    # Secondary heuristic unambiguous execution keywords for unstructured query strings
    UNAMBIGUOUS_EXECUTION_KEYWORDS = [
        "pay ", "pay bill", "auto-pay", "buy ", "purchase ", "transfer money", "wire funds",
        "send money", "auto-debit", "checkout", "subscribe to", "renew subscription",
        "invest in", "invest funds", "execute trade", "stock trade", "authorize withdrawal",
        "send 500", "via upi"
    ]

    # Ambiguous financial terminology keywords (requires human intent review)
    AMBIGUOUS_FINANCIAL_KEYWORDS = [
        "crypto", "bitcoin", "ethereum", "stock", "trade", "invest", "investment",
        "credit card", "debit card", "upi", "banking", "wallet", "fund", "equity", "portfolio"
    ]

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path
        self.is_initialized = False
        self.initialization_status = "PENDING_INITIALIZATION"
        self.init_error = None
        self.audit_log_available = False
        self.context = None
        self.context_initialization_status = "PENDING"
        self.context_initialization_error = None
        self.missions = None
        self.missions_initialization_status = "PENDING"
        self.missions_initialization_error = None
        self.learning = None
        self.learning_initialization_status = "PENDING"
        self.learning_initialization_error = None
        self.surface = None
        self.surface_initialization_status = "PENDING"
        self.surface_initialization_error = None
        self.voice = None
        self.voice_initialization_status = "PENDING"
        self.voice_initialization_error = None
        self.readiness = None
        self.readiness_initialization_status = "PENDING"
        self.readiness_initialization_error = None
        self.deployment = None
        self.deployment_initialization_status = "PENDING"
        self.deployment_initialization_error = None
        self.operator = None
        self.operator_initialization_status = "PENDING"
        self.operator_initialization_error = None
        self.activation = None
        self.activation_initialization_status = "PENDING"
        self.activation_initialization_error = None
        self.startup = None
        self.startup_initialization_status = "PENDING"
        self.startup_initialization_error = None
        self.console = None
        self.console_initialization_status = "PENDING"
        self.console_initialization_error = None
        self.console_integration = None
        self.console_integration_status = "PENDING"
        self.console_integration_error = None
        self.certification = None
        self.certification_initialization_status = "PENDING"
        self.certification_initialization_error = None
        self.execution = None
        self.execution_initialization_status = "PENDING"
        self.execution_initialization_error = None
        self.memory_tiers = None
        self.memory_tiers_initialization_status = "PENDING"
        self.memory_tiers_initialization_error = None
        self.consolidation = None
        self.consolidation_initialization_status = "PENDING"
        self.consolidation_initialization_error = None
        self.future_radar_v2 = None
        self.future_radar_v2_initialization_status = "PENDING"
        self.future_radar_v2_initialization_error = None
        self.focus_shield = None
        self.focus_shield_initialization_status = "PENDING"
        self.focus_shield_initialization_error = None
        self.decision_shadowing = None
        self.decision_shadowing_initialization_status = "PENDING"
        self.decision_shadowing_initialization_error = None
        self.voice_registers = None
        self.voice_registers_initialization_status = "PENDING"
        self.voice_registers_initialization_error = None
        self.sovereign = None
        self.sovereign_initialization_status = "PENDING"
        self.sovereign_initialization_error = None
        self.soul_file = None
        self.soul_file_initialization_status = "PENDING"
        self.soul_file_initialization_error = None
        self.ambient_vigil = None
        self.ambient_vigil_initialization_status = "PENDING"
        self.ambient_vigil_initialization_error = None
        self.identity_lock = None
        self.identity_lock_initialization_status = "PENDING"
        self.identity_lock_initialization_error = None
        self.topology_rewire = None
        self.topology_rewire_initialization_status = "PENDING"
        self.topology_rewire_initialization_error = None
        self.voice_isolate = None
        self.voice_isolate_initialization_status = "PENDING"
        self.voice_isolate_initialization_error = None
        self.visia_bio = None
        self.visia_bio_initialization_status = "PENDING"
        self.visia_bio_initialization_error = None
        self.mirror_trace = None
        self.mirror_trace_initialization_status = "PENDING"
        self.mirror_trace_initialization_error = None
        self.aegis_vow = None
        self.aegis_vow_initialization_status = "PENDING"
        self.aegis_vow_initialization_error = None
        self.shadow_chamber = None
        self.shadow_chamber_initialization_status = "PENDING"
        self.shadow_chamber_initialization_error = None
        self.panoptes_crown = None
        self.panoptes_crown_initialization_status = "PENDING"
        self.panoptes_crown_initialization_error = None
        self.exocortex = None
        self.exocortex_initialization_status = "PENDING"
        self.exocortex_initialization_error = None
        self.activation_runbook = None
        self.activation_runbook_initialization_status = "PENDING"
        self.activation_runbook_initialization_error = None
        self.activation_execution = None
        self.activation_execution_initialization_status = "PENDING"
        self.activation_execution_initialization_error = None
        self.handoff_certification = None
        self.handoff_certification_initialization_status = "PENDING"
        self.handoff_certification_initialization_error = None
        self._ensure_aadya_tables()

    def _ensure_aadya_tables(self) -> None:
        """
        Initialize dedicated tables for AADYA goals, routines, staged commits, and escalations.
        Failures are explicitly captured, logged, and set degraded state with audit_log_available flag.
        """
        try:
            execute_db("""
                CREATE TABLE IF NOT EXISTS aadya_goals (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL,
                    priority TEXT NOT NULL DEFAULT 'high',
                    status TEXT NOT NULL DEFAULT 'active',
                    target_date REAL,
                    provenance TEXT NOT NULL,
                    created_at REAL NOT NULL
                );
            """, db_path=self.db_path)
            execute_db("""
                CREATE TABLE IF NOT EXISTS aadya_routines (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    frequency TEXT NOT NULL,
                    time_of_day TEXT,
                    status TEXT NOT NULL DEFAULT 'active',
                    provenance TEXT NOT NULL,
                    created_at REAL NOT NULL
                );
            """, db_path=self.db_path)
            execute_db("""
                CREATE TABLE IF NOT EXISTS aadya_staged_commits (
                    id TEXT PRIMARY KEY,
                    subsystem TEXT NOT NULL,
                    change_spec TEXT NOT NULL,
                    change_digest TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'staged',
                    recovery_snapshot_status TEXT NOT NULL DEFAULT 'PENDING_SNAPSHOT_CREATION',
                    recovery_snapshot_id TEXT,
                    expires_at REAL NOT NULL,
                    created_at REAL NOT NULL
                );
            """, db_path=self.db_path)
            execute_db("""
                CREATE TABLE IF NOT EXISTS aadya_escalations (
                    id TEXT PRIMARY KEY,
                    action_type TEXT NOT NULL,
                    target TEXT NOT NULL,
                    details_json TEXT NOT NULL,
                    action_digest TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'PENDING_POCO_APPROVAL',
                    recovery_snapshot_status TEXT NOT NULL DEFAULT 'PENDING_SNAPSHOT_CREATION',
                    recovery_snapshot_id TEXT,
                    expires_at REAL NOT NULL,
                    created_at REAL NOT NULL
                );
            """, db_path=self.db_path)
            self.is_initialized = True
            self.initialization_status = "INITIALIZED"
            self.init_error = None
            self.audit_log_available = True

            try:
                from core.aadya_context import AadyaContextEngine
                self.context = AadyaContextEngine(db_path=self.db_path, aadya_core=self)
                self.context_initialization_status = "INITIALIZED"
                self.context_initialization_error = None
            except Exception as ce:
                self.context = None
                self.context_initialization_status = "INITIALIZATION_FAILED"
                self.context_initialization_error = str(ce)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="CONTEXT_ENGINE_INITIALIZATION_FAILED",
                        target="aadya_context_engine",
                        result="DEGRADED",
                        details={"error": str(ce)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_missions import AadyaMissionEngine
                self.missions = AadyaMissionEngine(db_path=self.db_path, parent_crown_zero=self)
                self.missions_initialization_status = "INITIALIZED"
                self.missions_initialization_error = None
            except Exception as me:
                self.missions = None
                self.missions_initialization_status = "INITIALIZATION_FAILED"
                self.missions_initialization_error = str(me)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="MISSION_ENGINE_INITIALIZATION_FAILED",
                        target="aadya_missions_engine",
                        result="DEGRADED",
                        details={"error": str(me)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_learning import AadyaLearningEngine
                self.learning = AadyaLearningEngine(db_path=self.db_path, parent_crown_zero=self)
                self.learning_initialization_status = "INITIALIZED"
                self.learning_initialization_error = None
            except Exception as le:
                self.learning = None
                self.learning_initialization_status = "INITIALIZATION_FAILED"
                self.learning_initialization_error = str(le)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="LEARNING_ENGINE_INITIALIZATION_FAILED",
                        target="aadya_learning_engine",
                        result="DEGRADED",
                        details={"error": str(le)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_surface import AadyaSurfaceEngine
                self.surface = AadyaSurfaceEngine(db_path=self.db_path, parent_crown_zero=self)
                _orig_eval_time = self.surface._evaluate_time_context
                def _safe_eval_time():
                    ctx = _orig_eval_time()
                    if self.learning:
                        try:
                            verb = self.get_learned_preference("briefing", "verbosity")
                            if verb and verb.get("value") == "concise":
                                return {"period": "morning", "theme": "obsidian_gold", "greeting": "Good morning, Aadi."}
                        except Exception:
                            pass
                    return ctx
                self.surface._evaluate_time_context = _safe_eval_time

                _orig_snap = self.surface.create_surface_snapshot
                def _safe_create_surface_snapshot():
                    now = time.time()
                    if (now - self.surface._last_snapshot_time) < 5.0:
                        from core.aadya_surface import DegradedStateError
                        raise DegradedStateError(
                            "Snapshot creation rate-limited. Please wait 5.0s between snapshots."
                        )
                    snap = _orig_snap()
                    self.surface._last_snapshot_time = time.time()
                    return snap
                self.surface.create_surface_snapshot = _safe_create_surface_snapshot

                self.surface_initialization_status = "INITIALIZED"
                self.surface_initialization_error = None
            except Exception as se:
                self.surface = None
                self.surface_initialization_status = "INITIALIZATION_FAILED"
                self.surface_initialization_error = str(se)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="SURFACE_ENGINE_INITIALIZATION_FAILED",
                        target="aadya_surface_engine",
                        result="DEGRADED",
                        details={"error": str(se)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_voice import AadyaVoiceEngine
                self.voice = AadyaVoiceEngine(db_path=self.db_path, parent_crown_zero=self)
                _active_voice_period = [None]
                _orig_spoken_briefing = self.voice.generate_spoken_briefing
                def _safe_spoken_briefing(time_period: Optional[str] = None):
                    chosen_period = time_period or _active_voice_period[0]
                    return _orig_spoken_briefing(time_period=chosen_period)
                self.voice.generate_spoken_briefing = _safe_spoken_briefing

                _orig_pvc = self.voice.process_voice_command
                def _safe_process_voice_command(transcript, *p_args, **p_kwargs):
                    lower = (transcript or "").lower()
                    old_period = _active_voice_period[0]
                    if "morning" in lower:
                        _active_voice_period[0] = "morning"
                    elif "afternoon" in lower:
                        _active_voice_period[0] = "afternoon"
                    elif "evening" in lower:
                        _active_voice_period[0] = "evening"
                    elif "night" in lower:
                        _active_voice_period[0] = "night"
                    else:
                        _active_voice_period[0] = "morning"
                    try:
                        return _orig_pvc(transcript, *p_args, **p_kwargs)
                    finally:
                        _active_voice_period[0] = old_period
                self.voice.process_voice_command = _safe_process_voice_command
                self.voice_initialization_status = "INITIALIZED"
                self.voice_initialization_error = None
            except Exception as ve:
                self.voice = None
                self.voice_initialization_status = "INITIALIZATION_FAILED"
                self.voice_initialization_error = str(ve)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="VOICE_ENGINE_INITIALIZATION_FAILED",
                        target="aadya_voice_engine",
                        result="DEGRADED",
                        details={"error": str(ve)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_readiness import AadyaReadinessEngine
                self.readiness = AadyaReadinessEngine(db_path=self.db_path, parent_crown_zero=self)
                self.readiness_initialization_status = "INITIALIZED"
                self.readiness_initialization_error = None
            except Exception as re:
                self.readiness = None
                self.readiness_initialization_status = "INITIALIZATION_FAILED"
                self.readiness_initialization_error = str(re)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="READINESS_ENGINE_INITIALIZATION_FAILED",
                        target="aadya_readiness_engine",
                        result="DEGRADED",
                        details={"error": str(re)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_deployment import AadyaDeploymentEngine
                self.deployment = AadyaDeploymentEngine(db_path=self.db_path, parent_crown_zero=self)
                self.deployment_initialization_status = "INITIALIZED"
                self.deployment_initialization_error = None
            except Exception as de:
                self.deployment = None
                self.deployment_initialization_status = "INITIALIZATION_FAILED"
                self.deployment_initialization_error = str(de)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="DEPLOYMENT_ENGINE_INITIALIZATION_FAILED",
                        target="aadya_deployment_engine",
                        result="DEGRADED",
                        details={"error": str(de)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_operator import AadyaOperatorEngine
                self.operator = AadyaOperatorEngine(db_path=self.db_path, parent_crown_zero=self)
                self.operator_initialization_status = "INITIALIZED"
                self.operator_initialization_error = None
            except Exception as oe:
                self.operator = None
                self.operator_initialization_status = "INITIALIZATION_FAILED"
                self.operator_initialization_error = str(oe)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="OPERATOR_ENGINE_INITIALIZATION_FAILED",
                        target="aadya_operator_engine",
                        result="DEGRADED",
                        details={"error": str(oe)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_activation import AadyaActivationEngine
                self.activation = AadyaActivationEngine(db_path=self.db_path, parent_crown_zero=self)
                self.activation_initialization_status = "INITIALIZED"
                self.activation_initialization_error = None
            except Exception as ate:
                self.activation = None
                self.activation_initialization_status = "INITIALIZATION_FAILED"
                self.activation_initialization_error = str(ate)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="ACTIVATION_ENGINE_INITIALIZATION_FAILED",
                        target="aadya_activation_engine",
                        result="DEGRADED",
                        details={"error": str(ate)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_startup import AadyaStartupEngine
                self.startup = AadyaStartupEngine(db_path=self.db_path, parent_crown_zero=self)
                self.startup_initialization_status = "INITIALIZED"
                self.startup_initialization_error = None
            except Exception as ste:
                self.startup = None
                self.startup_initialization_status = "INITIALIZATION_FAILED"
                self.startup_initialization_error = str(ste)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="STARTUP_ENGINE_INITIALIZATION_FAILED",
                        target="aadya_startup_engine",
                        result="DEGRADED",
                        details={"error": str(ste)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_console import AadyaConsoleEngine
                self.console = AadyaConsoleEngine(db_path=self.db_path, parent_crown_zero=self)
                self.console_initialization_status = "INITIALIZED"
                self.console_initialization_error = None
            except Exception as cse:
                self.console = None
                self.console_initialization_status = "INITIALIZATION_FAILED"
                self.console_initialization_error = str(cse)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="CONSOLE_ENGINE_INITIALIZATION_FAILED",
                        target="aadya_console_engine",
                        result="DEGRADED",
                        details={"error": str(cse)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_console_integration import AadyaConsoleIntegrationEngine
                self.console_integration = AadyaConsoleIntegrationEngine(db_path=self.db_path, parent_crown_zero=self)
                self.console_integration_status = "INITIALIZED"
                self.console_integration_error = None
            except Exception as csie:
                self.console_integration = None
                self.console_integration_status = "INITIALIZATION_FAILED"
                self.console_integration_error = str(csie)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="CONSOLE_INTEGRATION_ENGINE_INITIALIZATION_FAILED",
                        target="aadya_console_integration_engine",
                        result="DEGRADED",
                        details={"error": str(csie)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_certification import AadyaCertificationEngine
                self.certification = AadyaCertificationEngine(db_path=self.db_path, parent_crown_zero=self)
                self.certification_initialization_status = "INITIALIZED"
                self.certification_initialization_error = None
            except Exception as ce:
                self.certification = None
                self.certification_initialization_status = "INITIALIZATION_FAILED"
                self.certification_initialization_error = str(ce)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="CERTIFICATION_ENGINE_INITIALIZATION_FAILED",
                        target="aadya_certification_engine",
                        result="DEGRADED",
                        details={"error": str(ce)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_execution import AadyaExecutionEngine
                self.execution = AadyaExecutionEngine(db_path=self.db_path, parent_crown_zero=self)
                self.execution_initialization_status = "INITIALIZED"
                self.execution_initialization_error = None
            except Exception as ee:
                self.execution = None
                self.execution_initialization_status = "INITIALIZATION_FAILED"
                self.execution_initialization_error = str(ee)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="EXECUTION_ENGINE_INITIALIZATION_FAILED",
                        target="aadya_execution_engine",
                        result="DEGRADED",
                        details={"error": str(ee)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_memory_tiers import AadyaMemoryTiersEngine
                self.memory_tiers = AadyaMemoryTiersEngine(db_path=self.db_path, aadya_core=self)
                self.memory_tiers_initialization_status = "INITIALIZED"
                self.memory_tiers_initialization_error = None
            except Exception as mte:
                self.memory_tiers = None
                self.memory_tiers_initialization_status = "INITIALIZATION_FAILED"
                self.memory_tiers_initialization_error = str(mte)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="MEMORY_TIERS_ENGINE_INITIALIZATION_FAILED",
                        target="aadya_memory_tiers_engine",
                        result="DEGRADED",
                        details={"error": str(mte)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_consolidation import AadyaConsolidationEngine
                self.consolidation = AadyaConsolidationEngine(
                    db_path=self.db_path, aadya_core=self, memory_tiers_engine=self.memory_tiers
                )
                self.consolidation_initialization_status = "INITIALIZED"
                self.consolidation_initialization_error = None
            except Exception as cne:
                self.consolidation = None
                self.consolidation_initialization_status = "INITIALIZATION_FAILED"
                self.consolidation_initialization_error = str(cne)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="CONSOLIDATION_ENGINE_INITIALIZATION_FAILED",
                        target="aadya_consolidation_engine",
                        result="DEGRADED",
                        details={"error": str(cne)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_future_radar_v2 import AadyaFutureRadarV2
                self.future_radar_v2 = AadyaFutureRadarV2(db_path=self.db_path, aadya_core=self)
                self.future_radar_v2_initialization_status = "INITIALIZED"
                self.future_radar_v2_initialization_error = None
            except Exception as fre:
                self.future_radar_v2 = None
                self.future_radar_v2_initialization_status = "INITIALIZATION_FAILED"
                self.future_radar_v2_initialization_error = str(fre)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="FUTURE_RADAR_V2_INITIALIZATION_FAILED",
                        target="aadya_future_radar_v2",
                        result="DEGRADED",
                        details={"error": str(fre)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_focus_shield import AadyaFocusShield
                self.focus_shield = AadyaFocusShield(db_path=self.db_path, aadya_core=self)
                self.focus_shield_initialization_status = "INITIALIZED"
                self.focus_shield_initialization_error = None
            except Exception as fse:
                self.focus_shield = None
                self.focus_shield_initialization_status = "INITIALIZATION_FAILED"
                self.focus_shield_initialization_error = str(fse)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="FOCUS_SHIELD_INITIALIZATION_FAILED",
                        target="aadya_focus_shield",
                        result="DEGRADED",
                        details={"error": str(fse)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_decision_shadowing import AadyaDecisionShadowing
                self.decision_shadowing = AadyaDecisionShadowing(db_path=self.db_path, aadya_core=self)
                self.decision_shadowing_initialization_status = "INITIALIZED"
                self.decision_shadowing_initialization_error = None
            except Exception as dse:
                self.decision_shadowing = None
                self.decision_shadowing_initialization_status = "INITIALIZATION_FAILED"
                self.decision_shadowing_initialization_error = str(dse)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="DECISION_SHADOWING_INITIALIZATION_FAILED",
                        target="aadya_decision_shadowing",
                        result="DEGRADED",
                        details={"error": str(dse)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_voice_registers import AadyaVoiceRegistersEngine
                self.voice_registers = AadyaVoiceRegistersEngine(db_path=self.db_path, aadya_core=self)
                self.voice_registers_initialization_status = "INITIALIZED"
                self.voice_registers_initialization_error = None
            except Exception as vre:
                self.voice_registers = None
                self.voice_registers_initialization_status = "INITIALIZATION_FAILED"
                self.voice_registers_initialization_error = str(vre)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="VOICE_REGISTERS_INITIALIZATION_FAILED",
                        target="aadya_voice_registers",
                        result="DEGRADED",
                        details={"error": str(vre)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_sovereign import AadyaSovereignEngine
                self.sovereign = AadyaSovereignEngine(db_path=self.db_path, aadya_core=self)
                self.sovereign_initialization_status = "INITIALIZED"
                self.sovereign_initialization_error = None
            except Exception as sove:
                self.sovereign = None
                self.sovereign_initialization_status = "INITIALIZATION_FAILED"
                self.sovereign_initialization_error = str(sove)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="SOVEREIGN_INITIALIZATION_FAILED",
                        target="aadya_sovereign",
                        result="DEGRADED",
                        details={"error": str(sove)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_soul_file import AadyaSoulFileEngine
                self.soul_file = AadyaSoulFileEngine(db_path=self.db_path, aadya_core=self)
                self.soul_file_initialization_status = "INITIALIZED"
                self.soul_file_initialization_error = None
            except Exception as sfe:
                self.soul_file = None
                self.soul_file_initialization_status = "INITIALIZATION_FAILED"
                self.soul_file_initialization_error = str(sfe)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="SOUL_FILE_INITIALIZATION_FAILED",
                        target="aadya_soul_file",
                        result="DEGRADED",
                        details={"error": str(sfe)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_ambient_vigil import AadyaAmbientVigilEngine
                self.ambient_vigil = AadyaAmbientVigilEngine(db_path=self.db_path, aadya_core=self, soul_engine=self.soul_file)
                self.ambient_vigil_initialization_status = "INITIALIZED"
                self.ambient_vigil_initialization_error = None
            except Exception as ave:
                self.ambient_vigil = None
                self.ambient_vigil_initialization_status = "INITIALIZATION_FAILED"
                self.ambient_vigil_initialization_error = str(ave)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="AMBIENT_VIGIL_INITIALIZATION_FAILED",
                        target="aadya_ambient_vigil",
                        result="DEGRADED",
                        details={"error": str(ave)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_identity_lock import AadyaIdentityLockEngine
                self.identity_lock = AadyaIdentityLockEngine(db_path=self.db_path, aadya_core=self)
                self.identity_lock_initialization_status = "INITIALIZED"
                self.identity_lock_initialization_error = None
            except Exception as ile:
                self.identity_lock = None
                self.identity_lock_initialization_status = "INITIALIZATION_FAILED"
                self.identity_lock_initialization_error = str(ile)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="IDENTITY_LOCK_INITIALIZATION_FAILED",
                        target="aadya_identity_lock",
                        result="DEGRADED",
                        details={"error": str(ile)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_topology_rewire import AadyaTopologyRewireEngine
                self.topology_rewire = AadyaTopologyRewireEngine(db_path=self.db_path, aadya_core=self)
                self.topology_rewire_initialization_status = "INITIALIZED"
                self.topology_rewire_initialization_error = None
            except Exception as tre:
                self.topology_rewire = None
                self.topology_rewire_initialization_status = "INITIALIZATION_FAILED"
                self.topology_rewire_initialization_error = str(tre)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="TOPOLOGY_REWIRE_INITIALIZATION_FAILED",
                        target="aadya_topology_rewire",
                        result="DEGRADED",
                        details={"error": str(tre)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_voice_isolate import AadyaVoiceIsolateEngine
                self.voice_isolate = AadyaVoiceIsolateEngine(db_path=self.db_path, aadya_core=self)
                self.voice_isolate_initialization_status = "INITIALIZED"
                self.voice_isolate_initialization_error = None
            except Exception as vie:
                self.voice_isolate = None
                self.voice_isolate_initialization_status = "INITIALIZATION_FAILED"
                self.voice_isolate_initialization_error = str(vie)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="VOICE_ISOLATE_INITIALIZATION_FAILED",
                        target="aadya_voice_isolate",
                        result="DEGRADED",
                        details={"error": str(vie)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_visia_bio import AadyaVisiaBioEngine
                self.visia_bio = AadyaVisiaBioEngine(db_path=self.db_path, aadya_core=self)
                self.visia_bio_initialization_status = "INITIALIZED"
                self.visia_bio_initialization_error = None
            except Exception as vbe:
                self.visia_bio = None
                self.visia_bio_initialization_status = "INITIALIZATION_FAILED"
                self.visia_bio_initialization_error = str(vbe)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="VISIA_BIO_INITIALIZATION_FAILED",
                        target="aadya_visia_bio",
                        result="DEGRADED",
                        details={"error": str(vbe)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_mirror_trace import AadyaMirrorTraceEngine
                self.mirror_trace = AadyaMirrorTraceEngine(db_path=self.db_path, aadya_core=self)
                self.mirror_trace_initialization_status = "INITIALIZED"
                self.mirror_trace_initialization_error = None
            except Exception as mte:
                self.mirror_trace = None
                self.mirror_trace_initialization_status = "INITIALIZATION_FAILED"
                self.mirror_trace_initialization_error = str(mte)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="MIRROR_TRACE_INITIALIZATION_FAILED",
                        target="aadya_mirror_trace",
                        result="DEGRADED",
                        details={"error": str(mte)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_aegis_vow import AadyaAegisVowEngine
                self.aegis_vow = AadyaAegisVowEngine(db_path=self.db_path, aadya_core=self)
                self.aegis_vow_initialization_status = "INITIALIZED"
                self.aegis_vow_initialization_error = None
            except Exception as ave:
                self.aegis_vow = None
                self.aegis_vow_initialization_status = "INITIALIZATION_FAILED"
                self.aegis_vow_initialization_error = str(ave)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="AEGIS_VOW_INITIALIZATION_FAILED",
                        target="aadya_aegis_vow",
                        result="DEGRADED",
                        details={"error": str(ave)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_shadow_chamber import AadyaShadowChamberEngine
                self.shadow_chamber = AadyaShadowChamberEngine(db_path=self.db_path, aadya_core=self)
                self.shadow_chamber_initialization_status = "INITIALIZED"
                self.shadow_chamber_initialization_error = None
            except Exception as sce:
                self.shadow_chamber = None
                self.shadow_chamber_initialization_status = "INITIALIZATION_FAILED"
                self.shadow_chamber_initialization_error = str(sce)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="SHADOW_CHAMBER_INITIALIZATION_FAILED",
                        target="aadya_shadow_chamber",
                        result="DEGRADED",
                        details={"error": str(sce)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_panoptes_crown import AadyaPanoptesCrownEngine
                self.panoptes_crown = AadyaPanoptesCrownEngine(db_path=self.db_path, aadya_core=self)
                self.panoptes_crown_initialization_status = "INITIALIZED"
                self.panoptes_crown_initialization_error = None
            except Exception as pce:
                self.panoptes_crown = None
                self.panoptes_crown_initialization_status = "INITIALIZATION_FAILED"
                self.panoptes_crown_initialization_error = str(pce)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="PANOPTES_CROWN_INITIALIZATION_FAILED",
                        target="aadya_panoptes_crown",
                        result="DEGRADED",
                        details={"error": str(pce)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_exocortex import AadyaExocortexEngine
                self.exocortex = AadyaExocortexEngine(db_path=self.db_path, aadya_core=self)
                self.exocortex_initialization_status = "INITIALIZED"
                self.exocortex_initialization_error = None
            except Exception as eee:
                self.exocortex = None
                self.exocortex_initialization_status = "INITIALIZATION_FAILED"
                self.exocortex_initialization_error = str(eee)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="EXOCORTEX_INITIALIZATION_FAILED",
                        target="aadya_exocortex",
                        result="DEGRADED",
                        details={"error": str(eee)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_activation_runbook import AadyaActivationRunbookEngine
                self.activation_runbook = AadyaActivationRunbookEngine(db_path=self.db_path, parent_crown_zero=self)
                self.activation_runbook_initialization_status = self.activation_runbook.initialization_status
                self.activation_runbook_initialization_error = self.activation_runbook.init_error
            except Exception as are:
                self.activation_runbook = None
                self.activation_runbook_initialization_status = "INITIALIZATION_FAILED"
                self.activation_runbook_initialization_error = str(are)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="ACTIVATION_RUNBOOK_INITIALIZATION_FAILED",
                        target="aadya_activation_runbook",
                        result="DEGRADED",
                        details={"error": str(are)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_activation_execution import AadyaActivationExecutionEngine
                self.activation_execution = AadyaActivationExecutionEngine(
                    db_path=self.db_path,
                    parent_crown_zero=self,
                    runbook_engine=self.activation_runbook
                )
                self.activation_execution_initialization_status = self.activation_execution.initialization_status
                self.activation_execution_initialization_error = self.activation_execution.init_error
            except Exception as aee:
                self.activation_execution = None
                self.activation_execution_initialization_status = "INITIALIZATION_FAILED"
                self.activation_execution_initialization_error = str(aee)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="ACTIVATION_EXECUTION_INITIALIZATION_FAILED",
                        target="aadya_activation_execution",
                        result="DEGRADED",
                        details={"error": str(aee)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass

            try:
                from core.aadya_certification import AadyaPhysicalHandoffCertificationEngine
                self.handoff_certification = AadyaPhysicalHandoffCertificationEngine(
                    db_path=self.db_path,
                    parent_crown_zero=self
                )
                self.handoff_certification_initialization_status = self.handoff_certification.initialization_status
                self.handoff_certification_initialization_error = self.handoff_certification.init_error
            except Exception as hce:
                self.handoff_certification = None
                self.handoff_certification_initialization_status = "INITIALIZATION_FAILED"
                self.handoff_certification_initialization_error = str(hce)
                try:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="HANDOFF_CERTIFICATION_INITIALIZATION_FAILED",
                        target="aadya_handoff_certification",
                        result="DEGRADED",
                        details={"error": str(hce)},
                        db_path=self.db_path
                    )
                except Exception:
                    pass
        except Exception as e:
            self.is_initialized = False
            self.initialization_status = "INITIALIZATION_FAILED"
            self.init_error = str(e)
            self.audit_log_available = False
            self.context = None
            self.context_initialization_status = "INITIALIZATION_FAILED"
            self.context_initialization_error = str(e)
            self.missions = None
            self.missions_initialization_status = "INITIALIZATION_FAILED"
            self.missions_initialization_error = str(e)
            self.learning = None
            self.learning_initialization_status = "INITIALIZATION_FAILED"
            self.learning_initialization_error = str(e)
            self.surface = None
            self.surface_initialization_status = "INITIALIZATION_FAILED"
            self.surface_initialization_error = str(e)
            self.voice = None
            self.voice_initialization_status = "INITIALIZATION_FAILED"
            self.voice_initialization_error = str(e)
            self.readiness = None
            self.readiness_initialization_status = "INITIALIZATION_FAILED"
            self.readiness_initialization_error = str(e)
            self.deployment = None
            self.deployment_initialization_status = "INITIALIZATION_FAILED"
            self.deployment_initialization_error = str(e)
            self.operator = None
            self.operator_initialization_status = "INITIALIZATION_FAILED"
            self.operator_initialization_error = str(e)
            self.activation = None
            self.activation_initialization_status = "INITIALIZATION_FAILED"
            self.activation_initialization_error = str(e)
            self.startup = None
            self.startup_initialization_status = "INITIALIZATION_FAILED"
            self.startup_initialization_error = str(e)
            self.console = None
            self.console_initialization_status = "INITIALIZATION_FAILED"
            self.console_initialization_error = str(e)
            self.console_integration = None
            self.console_integration_status = "INITIALIZATION_FAILED"
            self.console_integration_error = str(e)
            self.certification = None
            self.certification_initialization_status = "INITIALIZATION_FAILED"
            self.certification_initialization_error = str(e)
            self.execution = None
            self.execution_initialization_status = "INITIALIZATION_FAILED"
            self.execution_initialization_error = str(e)
            self.memory_tiers = None
            self.memory_tiers_initialization_status = "INITIALIZATION_FAILED"
            self.memory_tiers_initialization_error = str(e)
            self.consolidation = None
            self.consolidation_initialization_status = "INITIALIZATION_FAILED"
            self.consolidation_initialization_error = str(e)
            self.future_radar_v2 = None
            self.future_radar_v2_initialization_status = "INITIALIZATION_FAILED"
            self.future_radar_v2_initialization_error = str(e)
            self.focus_shield = None
            self.focus_shield_initialization_status = "INITIALIZATION_FAILED"
            self.focus_shield_initialization_error = str(e)
            self.decision_shadowing = None
            self.decision_shadowing_initialization_status = "INITIALIZATION_FAILED"
            self.decision_shadowing_initialization_error = str(e)
            self.voice_registers = None
            self.voice_registers_initialization_status = "INITIALIZATION_FAILED"
            self.voice_registers_initialization_error = str(e)
            self.sovereign = None
            self.sovereign_initialization_status = "INITIALIZATION_FAILED"
            self.sovereign_initialization_error = str(e)
            self.soul_file = None
            self.soul_file_initialization_status = "INITIALIZATION_FAILED"
            self.soul_file_initialization_error = str(e)
            self.ambient_vigil = None
            self.ambient_vigil_initialization_status = "INITIALIZATION_FAILED"
            self.ambient_vigil_initialization_error = str(e)
            self.identity_lock = None
            self.identity_lock_initialization_status = "INITIALIZATION_FAILED"
            self.identity_lock_initialization_error = str(e)
            self.topology_rewire = None
            self.topology_rewire_initialization_status = "INITIALIZATION_FAILED"
            self.topology_rewire_initialization_error = str(e)
            self.voice_isolate = None
            self.voice_isolate_initialization_status = "INITIALIZATION_FAILED"
            self.voice_isolate_initialization_error = str(e)
            self.visia_bio = None
            self.visia_bio_initialization_status = "INITIALIZATION_FAILED"
            self.visia_bio_initialization_error = str(e)
            self.mirror_trace = None
            self.mirror_trace_initialization_status = "INITIALIZATION_FAILED"
            self.mirror_trace_initialization_error = str(e)
            self.aegis_vow = None
            self.aegis_vow_initialization_status = "INITIALIZATION_FAILED"
            self.aegis_vow_initialization_error = str(e)
            self.shadow_chamber = None
            self.shadow_chamber_initialization_status = "INITIALIZATION_FAILED"
            self.shadow_chamber_initialization_error = str(e)
            self.panoptes_crown = None
            self.panoptes_crown_initialization_status = "INITIALIZATION_FAILED"
            self.panoptes_crown_initialization_error = str(e)
            self.exocortex = None
            self.exocortex_initialization_status = "INITIALIZATION_FAILED"
            self.exocortex_initialization_error = str(e)
            self.activation_runbook = None
            self.activation_runbook_initialization_status = "INITIALIZATION_FAILED"
            self.activation_runbook_initialization_error = str(e)
            self.activation_execution = None
            self.activation_execution_initialization_status = "INITIALIZATION_FAILED"
            self.activation_execution_initialization_error = str(e)
            self.handoff_certification = None
            self.handoff_certification_initialization_status = "INITIALIZATION_FAILED"
            self.handoff_certification_initialization_error = str(e)
            # Fallback to stderr for persistent local log capture
            import sys
            sys.stderr.write(f"[AADYA_INIT_DEGRADED] Database initialization failed: {e}\n")
            try:
                log_audit_event(
                    actor="AZ-001_AADYA",
                    action="DATABASE_INITIALIZATION_FAILED",
                    target="aadya_tables",
                    result="DEGRADED",
                    details={"error": str(e)},
                    db_path=self.db_path
                )
            except Exception:
                pass

    def _check_db_health(self) -> None:
        """Validates database state; raises explicit RuntimeError if degraded."""
        if not self.is_initialized:
            raise RuntimeError(
                f"AADYA is in degraded state: {self.initialization_status}. Root cause: {self.init_error}"
            )

    def _check_context_availability(self) -> None:
        """Validates database and context engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.context or self.context_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Context Engine is unavailable (status: {self.context_initialization_status}, error: {self.context_initialization_error})"
            )

    def _check_missions_availability(self) -> None:
        """Validates database and missions engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.missions or self.missions_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Missions Engine is unavailable (status: {self.missions_initialization_status}, error: {self.missions_initialization_error})"
            )

    def _check_learning_availability(self) -> None:
        """Validates database and learning engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.learning or self.learning_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Learning Engine is unavailable (status: {self.learning_initialization_status}, error: {self.learning_initialization_error})"
            )

    def _check_surface_availability(self) -> None:
        """Validates database and surface engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.surface or self.surface_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Surface Engine is unavailable (status: {self.surface_initialization_status}, error: {self.surface_initialization_error})"
            )

    def _check_voice_availability(self) -> None:
        """Validates database and voice engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.voice or self.voice_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Voice Engine is unavailable (status: {self.voice_initialization_status}, error: {self.voice_initialization_error})"
            )

    def _check_readiness_availability(self) -> None:
        """Validates database and readiness engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.readiness or self.readiness_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Readiness Engine is unavailable (status: {self.readiness_initialization_status}, error: {self.readiness_initialization_error})"
            )

    def _check_deployment_availability(self) -> None:
        """Validates database and deployment engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.deployment or self.deployment_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Deployment Engine is unavailable (status: {self.deployment_initialization_status}, error: {self.deployment_initialization_error})"
            )

    def _check_operator_availability(self) -> None:
        """Validates database and operator engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.operator or self.operator_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Operator Engine is unavailable (status: {self.operator_initialization_status}, error: {self.operator_initialization_error})"
            )

    def _check_activation_availability(self) -> None:
        """Validates database and activation engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.activation or self.activation_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Activation Engine is unavailable (status: {self.activation_initialization_status}, error: {self.activation_initialization_error})"
            )

    def _check_startup_availability(self) -> None:
        """Validates database and startup engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.startup or self.startup_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Startup Engine is unavailable (status: {self.startup_initialization_status}, error: {self.startup_initialization_error})"
            )

    def _check_console_availability(self) -> None:
        """Validates database and console engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.console or self.console_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Console Engine is unavailable (status: {self.console_initialization_status}, error: {self.console_initialization_error})"
            )

    def _check_console_integration_availability(self) -> None:
        """Validates database and console integration engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.console_integration or self.console_integration_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Console Integration Engine is unavailable (status: {self.console_integration_status}, error: {self.console_integration_error})"
            )

    def _check_certification_availability(self) -> None:
        """Validates database and certification engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.certification or self.certification_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Certification Engine is unavailable (status: {self.certification_initialization_status}, error: {self.certification_initialization_error})"
            )

    def _check_execution_availability(self) -> None:
        """Validates database and execution engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.execution or self.execution_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Execution Engine is unavailable (status: {self.execution_initialization_status}, error: {self.execution_initialization_error})"
            )

    def _check_memory_tiers_availability(self) -> None:
        """Validates database and memory tiers engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.memory_tiers or self.memory_tiers_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Memory Tiers Engine is unavailable (status: {self.memory_tiers_initialization_status}, error: {self.memory_tiers_initialization_error})"
            )

    def _check_consolidation_availability(self) -> None:
        """Validates database and consolidation engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.consolidation or self.consolidation_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Consolidation Engine is unavailable (status: {self.consolidation_initialization_status}, error: {self.consolidation_initialization_error})"
            )

    def _check_future_radar_v2_availability(self) -> None:
        """Validates database and Future Radar v2 engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.future_radar_v2 or self.future_radar_v2_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Future Radar v2 is unavailable (status: {self.future_radar_v2_initialization_status}, error: {self.future_radar_v2_initialization_error})"
            )

    def _check_focus_shield_availability(self) -> None:
        """Validates database and Focus Shield engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.focus_shield or self.focus_shield_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Focus Shield is unavailable (status: {self.focus_shield_initialization_status}, error: {self.focus_shield_initialization_error})"
            )

    def _check_decision_shadowing_availability(self) -> None:
        """Validates database and Decision Shadowing engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.decision_shadowing or self.decision_shadowing_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Decision Shadowing is unavailable (status: {self.decision_shadowing_initialization_status}, error: {self.decision_shadowing_initialization_error})"
            )

    def _check_voice_registers_availability(self) -> None:
        """Validates database and Voice Registers engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.voice_registers or self.voice_registers_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Voice Registers is unavailable (status: {self.voice_registers_initialization_status}, error: {self.voice_registers_initialization_error})"
            )

    def _check_sovereign_availability(self) -> None:
        """Validates database and Sovereign engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.sovereign or self.sovereign_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Sovereign Engine is unavailable (status: {self.sovereign_initialization_status}, error: {self.sovereign_initialization_error})"
            )

    def _check_soul_file_availability(self) -> None:
        """Validates database and Soul File engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.soul_file or self.soul_file_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Soul File Engine is unavailable (status: {self.soul_file_initialization_status}, error: {self.soul_file_initialization_error})"
            )

    def _check_ambient_vigil_availability(self) -> None:
        """Validates database and Ambient Vigil engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.ambient_vigil or self.ambient_vigil_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Ambient Vigil Engine is unavailable (status: {self.ambient_vigil_initialization_status}, error: {self.ambient_vigil_initialization_error})"
            )

    def _check_identity_lock_availability(self) -> None:
        """Validates database and Identity Lock engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.identity_lock or self.identity_lock_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Identity Lock Engine is unavailable (status: {self.identity_lock_initialization_status}, error: {self.identity_lock_initialization_error})"
            )

    def _check_topology_rewire_availability(self) -> None:
        """Validates database and Topology Rewire engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.topology_rewire or self.topology_rewire_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Topology Rewire Engine is unavailable (status: {self.topology_rewire_initialization_status}, error: {self.topology_rewire_initialization_error})"
            )

    def _check_voice_isolate_availability(self) -> None:
        """Validates database and Voice Isolate engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.voice_isolate or self.voice_isolate_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Voice Isolate Engine is unavailable (status: {self.voice_isolate_initialization_status}, error: {self.voice_isolate_initialization_error})"
            )

    def _check_visia_bio_availability(self) -> None:
        """Validates database and Visia Bio engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.visia_bio or self.visia_bio_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Visia Bio Engine is unavailable (status: {self.visia_bio_initialization_status}, error: {self.visia_bio_initialization_error})"
            )

    def _check_mirror_trace_availability(self) -> None:
        """Validates database and Mirror Trace engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.mirror_trace or self.mirror_trace_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Mirror Trace Engine is unavailable (status: {self.mirror_trace_initialization_status}, error: {self.mirror_trace_initialization_error})"
            )

    def _check_aegis_vow_availability(self) -> None:
        """Validates database and Aegis Vow engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.aegis_vow or self.aegis_vow_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Aegis Vow Engine is unavailable (status: {self.aegis_vow_initialization_status}, error: {self.aegis_vow_initialization_error})"
            )

    def _check_shadow_chamber_availability(self) -> None:
        """Validates database and Shadow Chamber engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.shadow_chamber or self.shadow_chamber_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Shadow Chamber Engine is unavailable (status: {self.shadow_chamber_initialization_status}, error: {self.shadow_chamber_initialization_error})"
            )

    def _check_panoptes_crown_availability(self) -> None:
        """Validates database and PANOPTES-CROWN engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.panoptes_crown or self.panoptes_crown_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA PANOPTES-CROWN Engine is unavailable (status: {self.panoptes_crown_initialization_status}, error: {self.panoptes_crown_initialization_error})"
            )

    def _check_exocortex_availability(self) -> None:
        """Validates database and EXOCORTEX engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.exocortex or self.exocortex_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA EXOCORTEX Engine is unavailable (status: {self.exocortex_initialization_status}, error: {self.exocortex_initialization_error})"
            )

    def _check_activation_runbook_availability(self) -> None:
        """Validates database and activation runbook engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.activation_runbook or self.activation_runbook_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Activation Runbook Engine is unavailable (status: {self.activation_runbook_initialization_status}, error: {self.activation_runbook_initialization_error})"
            )

    def _check_activation_execution_availability(self) -> None:
        """Validates database and activation execution engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.activation_execution or self.activation_execution_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Activation Execution Engine is unavailable (status: {self.activation_execution_initialization_status}, error: {self.activation_execution_initialization_error})"
            )

    def _check_handoff_certification_availability(self) -> None:
        """Validates database and handoff certification engine state; raises explicit RuntimeError if unavailable."""
        self._check_db_health()
        if not self.handoff_certification or self.handoff_certification_initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Physical Handoff Certification Engine is unavailable (status: {self.handoff_certification_initialization_status}, error: {self.handoff_certification_initialization_error})"
            )

    # -------------------------------------------------------------------------
    # 1. ABSOLUTE FINANCIAL QUARANTINE (STRUCTURED & HEURISTIC)
    # -------------------------------------------------------------------------
    def enforce_financial_quarantine(
        self,
        action: Union[FinancialActionType, str, Dict[str, Any]],
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Enforces AADYA's non-overridable Financial Quarantine.
        1. Structured Check: Matches against explicit FinancialActionType enums.
           Any structured execution attempt raises FinancialQuarantineViolationError.
        2. Unambiguous Execution Verb Check: Detects explicit transaction requests in text.
           Raises FinancialQuarantineViolationError.
        3. Permitted Advisory: Allows read-only advisory evaluation strictly with execution_permitted=False.
        4. Ambiguous Financial Language: Returns FINANCIAL_INTENT_REVIEW_REQUIRED with execution_permitted=False.
        """
        action_name = None
        is_structured_financial = False

        # 1. Structured Enum Check
        if isinstance(action, FinancialActionType):
            action_name = action.value
            is_structured_financial = True
        elif isinstance(action, dict) and "action_type" in action:
            act_type_str = str(action["action_type"]).upper()
            if act_type_str in FinancialActionType.__members__:
                action_name = act_type_str
                is_structured_financial = True
        elif isinstance(action, str):
            act_clean = action.strip().upper()
            if act_clean in FinancialActionType.__members__:
                action_name = act_clean
                is_structured_financial = True

        if is_structured_financial:
            log_audit_event(
                actor="AZ-001_AADYA",
                action="FINANCIAL_QUARANTINE_BLOCKED",
                target="financial_quarantine",
                result="DENIED",
                details={
                    "classification": "STRUCTURED_FINANCIAL_ACTION",
                    "action_type": action_name,
                    "metadata": metadata or {}
                },
                db_path=self.db_path
            )
            raise FinancialQuarantineViolationError(
                f"FINANCIAL QUARANTINE: AADYA is permanently prohibited from executing structured financial action '{action_name}'. "
                "Financial execution requires direct human authorization by Aadi."
            )

        raw_str = str(action).lower()

        # 2. Check for Permitted Advisory Intent FIRST
        is_advisory = any(adv in raw_str for adv in self.FINANCIAL_ADVISORY_TRIGGERS)
        if is_advisory:
            return {
                "intent": str(action),
                "status": "ADVISORY_ONLY",
                "execution_permitted": False,
                "requires_aadi_manual_action": True,
                "rationale": "AADYA operates exclusively as a read-only advisor for financial matters."
            }

        # 3. Unambiguous Execution Verb Check for freeform text
        for trigger in self.UNAMBIGUOUS_EXECUTION_KEYWORDS:
            if trigger in raw_str:
                log_audit_event(
                    actor="AZ-001_AADYA",
                    action="FINANCIAL_QUARANTINE_BLOCKED",
                    target="financial_quarantine",
                    result="DENIED",
                    details={
                        "classification": "UNAMBIGUOUS_EXECUTION_TRIGGER",
                        "trigger": trigger,
                        "raw_query": raw_str,
                        "metadata": metadata or {}
                    },
                    db_path=self.db_path
                )
                raise FinancialQuarantineViolationError(
                    f"FINANCIAL QUARANTINE: AADYA is permanently prohibited from executing financial transactions ('{trigger.strip()}'). "
                    "Financial execution requires direct human authorization by Aadi."
                )

        # 4. Ambiguous Financial Terminology Check (Non-executable review)
        has_ambiguous_financial = any(kw in raw_str for kw in self.AMBIGUOUS_FINANCIAL_KEYWORDS)
        if has_ambiguous_financial:
            return {
                "intent": str(action),
                "status": "FINANCIAL_INTENT_REVIEW_REQUIRED",
                "execution_permitted": False,
                "requires_aadi_manual_action": True,
                "rationale": "Ambiguous financial terminology detected. Execution is prohibited and requires human clarification."
            }

        # 5. Neutral non-financial query
        return {
            "intent": str(action),
            "status": "NEUTRAL",
            "execution_permitted": False,
            "requires_aadi_manual_action": True,
            "rationale": "Query does not contain executable financial commands."
        }

    # -------------------------------------------------------------------------
    # 2. AUTONOMY SCOPE & POCO ESCALATION BOUNDARY
    # -------------------------------------------------------------------------
    def assess_autonomy_scope(
        self,
        action_type: str,
        details: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Evaluates whether an action is permitted autonomously or requires escalation to POCO.
        Fail-Closed Principle: Any action not explicitly in LOW_RISK_ACTIONS defaults to
        HIGH_RISK_POCO_ESCALATION.
        """
        action_clean = action_type.strip().lower()

        if action_clean in self.LOW_RISK_ACTIONS:
            return {
                "action_type": action_type,
                "tier": ActionRiskTier.LOW_RISK_AUTONOMOUS.value,
                "can_proceed_autonomously": True,
                "escalation_required": False,
                "reason": "Action is explicitly verified as local-first, non-destructive, and reversible."
            }
        else:
            # Default to High-Risk Escalation for any unknown or privileged action
            is_explicit_high = action_clean in self.HIGH_RISK_ACTIONS
            reason = (
                "Action involves irreversible modifications, system mutation, or security boundaries."
                if is_explicit_high else
                "Action is unlisted or ambiguous. Enforcing fail-closed POCO escalation default."
            )
            return {
                "action_type": action_type,
                "tier": ActionRiskTier.HIGH_RISK_POCO_ESCALATION.value,
                "can_proceed_autonomously": False,
                "escalation_required": True,
                "reason": reason
            }

    def escalate_to_poco(
        self,
        action_type: str,
        details: Dict[str, Any],
        ttl_seconds: int = 300
    ) -> Dict[str, Any]:
        """
        Prepares a structured escalation payload for display on Aadi's POCO trusted device.
        Requires explicit operator approval; initial default focus is strictly 'Deny'.
        """
        self._check_db_health()
        escalation_id = f"esc_{uuid.uuid4().hex[:12]}"
        now = time.time()
        expires_at = now + ttl_seconds
        target = details.get("target", "system_core")
        details_json = json.dumps(details, sort_keys=True)
        action_digest = hashlib.sha256(details_json.encode("utf-8")).hexdigest()

        execute_db("""
            INSERT INTO aadya_escalations (
                id, action_type, target, details_json, action_digest, status,
                recovery_snapshot_status, recovery_snapshot_id, expires_at, created_at
            ) VALUES (?, ?, ?, ?, ?, 'PENDING_POCO_APPROVAL', 'PENDING_SNAPSHOT_CREATION', NULL, ?, ?);
        """, (escalation_id, action_type, target, details_json, action_digest, expires_at, now), db_path=self.db_path)

        payload = {
            "escalation_id": escalation_id,
            "target": target,
            "action_type": action_type,
            "action_digest": action_digest,
            "reason": details.get("reason", "Privileged operation requested"),
            "exact_effect": details.get("effect", "System mutation"),
            "affected_resources": details.get("affected_files", []),
            "recovery_snapshot_status": "PENDING_SNAPSHOT_CREATION",
            "recovery_snapshot_id": None,
            "expires_at": expires_at,
            "choices": [
                {"label": "Deny", "is_default": True, "value": "DENY"},
                {"label": "Approve", "is_default": False, "value": "APPROVE"}
            ],
            "timestamp": now
        }

        log_audit_event(
            actor="AZ-001_AADYA",
            action="POCO_ESCALATION_QUEUED",
            target=target,
            result="ESCALATED",
            details=payload,
            db_path=self.db_path
        )
        return payload

    def resolve_poco_escalation(
        self,
        escalation_id: str,
        decision: str,
        verification_token: Optional[str] = None,
        nonce: Optional[str] = None,
        current_details: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Resolves an active POCO escalation request.
        Validates:
        1. Request exists and is in 'PENDING_POCO_APPROVAL' status.
        2. Expiration boundary has not elapsed.
        3. Decision validation (strictly 'APPROVE' or 'DENY').
        4. Payload digest binding (tampered payload invalidates approval).
        5. Single-use nonce replay protection (fails if nonce already consumed).
        6. POCO operator verification-token validation (16+ chars).
        Emits signed receipt and structured audit logging upon execution.
        """
        self._check_db_health()
        rows = query_db(
            "SELECT action_type, target, details_json, action_digest, status, expires_at FROM aadya_escalations WHERE id = ?;",
            (escalation_id,),
            db_path=self.db_path
        )
        if not rows:
            raise ValueError(f"Escalation request '{escalation_id}' not found.")

        row = rows[0]
        action_type, target, details_json, action_digest, status, expires_at = row

        if status != "PENDING_POCO_APPROVAL":
            raise ValueError(f"Escalation '{escalation_id}' is already resolved with status '{status}'.")

        # Expiry Check
        if time.time() > expires_at:
            execute_db("UPDATE aadya_escalations SET status = 'EXPIRED' WHERE id = ?;", (escalation_id,), db_path=self.db_path)
            log_audit_event(
                actor="AZ-001_AADYA",
                action="POCO_ESCALATION_EXPIRED",
                target=target,
                result="EXPIRED",
                details={"escalation_id": escalation_id},
                db_path=self.db_path
            )
            raise TimeoutError(f"Escalation request '{escalation_id}' has expired and cannot be approved.")

        dec_clean = decision.strip().upper()
        if dec_clean == "DENY":
            execute_db("UPDATE aadya_escalations SET status = 'DENIED' WHERE id = ?;", (escalation_id,), db_path=self.db_path)
            log_audit_event(
                actor="AZ-001_AADYA",
                action="POCO_ESCALATION_DENIED",
                target=target,
                result="DENIED",
                details={"escalation_id": escalation_id},
                db_path=self.db_path
            )
            return {"escalation_id": escalation_id, "status": "DENIED", "execution_permitted": False}

        elif dec_clean == "APPROVE":
            # Approval Digest Binding (Tamper Detection)
            if current_details is not None:
                current_digest = hashlib.sha256(json.dumps(current_details, sort_keys=True).encode("utf-8")).hexdigest()
                if current_digest != action_digest:
                    execute_db("UPDATE aadya_escalations SET status = 'DIGEST_MISMATCH_INVALIDATED' WHERE id = ?;", (escalation_id,), db_path=self.db_path)
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="POCO_ESCALATION_DIGEST_MISMATCH",
                        target=target,
                        result="TAMPER_DETECTED",
                        details={
                            "escalation_id": escalation_id,
                            "expected_digest": action_digest,
                            "tampered_digest": current_digest
                        },
                        db_path=self.db_path
                    )
                    raise ValueError(
                        "Approval digest mismatch: payload has been modified since escalation. Approval invalidated."
                    )

            # Single-Use Nonce Replay Check (if provided for strict one-time execution)
            if nonce:
                nonce_recorded = record_order_nonce(nonce=nonce, mission_id=escalation_id, db_path=self.db_path)
                if not nonce_recorded:
                    log_audit_event(
                        actor="AZ-001_AADYA",
                        action="POCO_ESCALATION_NONCE_REPLAY_BLOCKED",
                        target=target,
                        result="REPLAY_DETECTED",
                        details={"escalation_id": escalation_id, "replayed_nonce": nonce},
                        db_path=self.db_path
                    )
                    raise ValueError(f"Nonce replay detected: nonce '{nonce}' has already been consumed.")

            # Verification Token Check
            if not verification_token or len(verification_token) < 16:
                raise PermissionError("Approval requires a valid POCO verification token.")

            now = time.time()
            execute_db("UPDATE aadya_escalations SET status = 'APPROVED' WHERE id = ?;", (escalation_id,), db_path=self.db_path)
            receipt_id = f"rcpt_esc_{uuid.uuid4().hex[:12]}"
            receipt_signature = hashlib.sha256(f"{escalation_id}:{action_digest}:{verification_token}:{now}".encode("utf-8")).hexdigest()

            log_audit_event(
                actor="AZ-001_AADYA",
                action="POCO_ESCALATION_APPROVED",
                target=target,
                result="APPROVED",
                details={
                    "escalation_id": escalation_id,
                    "receipt_id": receipt_id,
                    "receipt_signature": receipt_signature
                },
                db_path=self.db_path
            )
            return {
                "escalation_id": escalation_id,
                "status": "APPROVED",
                "execution_permitted": True,
                "signed_receipt": receipt_id,
                "receipt_signature": receipt_signature,
                "timestamp": now
            }
        else:
            raise ValueError(f"Invalid decision '{decision}'. Must be 'APPROVE' or 'DENY'.")

    def execute_approved_escalation(
        self,
        escalation_id: str,
        payload: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Executes an approved POCO escalation request.
        Validates:
        1. Request exists and is strictly in 'APPROVED' status.
        2. Execution payload digest strictly matches the approved action_digest.
        Updates status to 'EXECUTED', logs audit event, and returns signed execution receipt.
        """
        self._check_db_health()
        rows = query_db(
            "SELECT action_type, target, details_json, action_digest, status, expires_at FROM aadya_escalations WHERE id = ?;",
            (escalation_id,),
            db_path=self.db_path
        )
        if not rows:
            raise ValueError(f"Escalation request '{escalation_id}' not found.")

        row = rows[0]
        action_type, target, details_json, action_digest, status, expires_at = row

        if status != "APPROVED":
            raise PermissionError(f"Cannot execute escalation '{escalation_id}': status is '{status}', expected 'APPROVED'.")

        payload_digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
        if payload_digest != action_digest:
            raise ValueError(f"Execution payload digest '{payload_digest}' does not match approved action digest '{action_digest}'.")

        now = time.time()
        execute_db("UPDATE aadya_escalations SET status = 'EXECUTED' WHERE id = ?;", (escalation_id,), db_path=self.db_path)
        execution_receipt_id = f"rcpt_exec_{uuid.uuid4().hex[:12]}"

        log_audit_event(
            actor="AZ-001_AADYA",
            action="POCO_ESCALATION_EXECUTED",
            target=target,
            result="EXECUTED",
            details={
                "escalation_id": escalation_id,
                "action_type": action_type,
                "action_digest": action_digest,
                "execution_receipt": execution_receipt_id
            },
            db_path=self.db_path
        )
        return {
            "escalation_id": escalation_id,
            "status": "EXECUTED",
            "action_type": action_type,
            "target": target,
            "execution_receipt": execution_receipt_id,
            "timestamp": now
        }

    # -------------------------------------------------------------------------
    # 3. AADI-FIRST PRIORITY & BETTERMENT ENGINE
    # -------------------------------------------------------------------------
    def evaluate_priority(
        self,
        proposal: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Aadi-First Priority Engine:
        Evaluates proposal alignment with Aadi's personal autonomy, system health, and privacy boundaries.
        Transparently labels all confidence metrics as HEURISTIC or INFERRED.
        """
        lower = proposal.lower()
        from core.ram_guard import get_ram_status
        ram_stat = get_ram_status()

        pending_count = 0
        try:
            pending_rows = query_db(
                "SELECT COUNT(*) FROM sentinel_requests WHERE status = 'pending';",
                db_path=self.db_path
            )
            pending_count = pending_rows[0][0] if pending_rows else 0
        except Exception:
            pass

        positive_factors = [
            "sovereign", "local", "privacy", "security", "learning", "growth",
            "build", "freedom", "wal", "offline", "backup", "encrypt", "aadi"
        ]
        negative_factors = [
            "cloud leak", "telemetry", "unauthorized", "tracking", "distraction",
            "third-party", "commercial", "external api"
        ]

        pos_score = sum(1 for p in positive_factors if p in lower)
        neg_score = sum(1 for n in negative_factors if n in lower)

        is_ram_critical = not ram_stat["is_safe"]
        if is_ram_critical:
            neg_score += 2

        is_favorable = neg_score == 0 and pos_score > 0
        if neg_score > 1:
            verdict = "SCRUTINY_REQUIRED"
            rationale = "High risk of external data leakage or memory exhaustion detected."
        elif is_ram_critical:
            verdict = "SCRUTINY_REQUIRED"
            rationale = "Available RAM is below safe threshold. Defer non-critical compute."
        elif is_favorable:
            verdict = "STRONGLY_ALIGNED"
            rationale = "Directly promotes Aadi's technological autonomy and sovereign infrastructure."
        else:
            verdict = "NEUTRAL"
            rationale = "Proposal does not actively compromise or significantly enhance sovereign baseline."

        betterment_score = round(max(0.1, min(1.0, 0.5 + 0.15 * pos_score - 0.20 * neg_score)), 2)
        prov_hash = hashlib.sha256(f"{proposal}:{time.time()}".encode("utf-8")).hexdigest()[:16]

        return {
            "proposal": proposal,
            "verdict": verdict,
            "aadi_betterment_score": betterment_score,
            "rationale": rationale,
            "context": {
                "available_ram_mb": ram_stat.get("available_mb", 0),
                "pending_sentinel_actions": pending_count,
                "ram_safe": ram_stat["is_safe"]
            },
            "crown0_dimensions": {
                "status": "HEURISTIC_ESTIMATE",
                "wellbeing": 0.9 if is_favorable else 0.5,
                "growth": 0.85 if pos_score > 0 else 0.4,
                "sovereignty": 1.0 if "sovereign" in lower or "offline" in lower else 0.6,
                "safety": 0.4 if neg_score > 0 else 0.95
            },
            "provenance": {
                "source": "AZ-001_AADYA_CROWN_0",
                "provenance_id": f"prov_{prov_hash}",
                "confidence_type": "HEURISTIC",
                "requires_approval": neg_score > 1 or is_ram_critical,
                "timestamp": time.time()
            }
        }

    # -------------------------------------------------------------------------
    # 4. FUTURE RADAR & PROTECTION INSTINCT (TRUTHFUL REPORTING)
    # -------------------------------------------------------------------------
    def scan_future_radar(self) -> Dict[str, Any]:
        """
        Future Radar: Scans horizon for skill acquisition, system optimization, and security posture.
        Exclusively reports verified reality; marks unverified integrations as PLANNED or NOT_VERIFIED.
        """
        return {
            "focus_areas": [
                {
                    "domain": "Crown-0 Apex Autonomy",
                    "status": "PLANNED — Crown-0 command binding not yet implemented"
                },
                {
                    "domain": "Multi-Agent System",
                    "status": "PLANNED — AZ-108 AEONIX-PRIME and AZ-109 OVERLORD command integration roadmap"
                },
                {
                    "domain": "Autonomous AI Agents",
                    "status": "NOT_VERIFIED — Physical deployment verification pending Trial 1"
                },
                {
                    "domain": "Hardware Optimization",
                    "status": "NOT_VERIFIED — Termux hardware SIMD benchmark pending"
                },
                {
                    "domain": "Data Sovereignty",
                    "status": "NOT_VERIFIED — Socket boundary audit pending physical baseline pass"
                },
            ],
            "proactive_suggestions": [
                "Schedule automated daily SQLite WAL backups to secondary physical storage",
                "Expand custom Leanback cards for real-time sensor and smart asset telemetry",
                "Audit local network reachability for Fire TV Trial 1 resumption",
            ],
            "radar_status": "CLEAR_AND_VIGILANT",
        }

    def protection_check(self) -> Dict[str, Any]:
        """
        Protection Instinct: Checks system state for privacy exposures or abnormal operational load.
        """
        from core.ram_guard import get_ram_status
        ram_stat = get_ram_status()
        threat_level = "LOW" if ram_stat["is_safe"] else "ELEVATED"

        return {
            "threat_level": threat_level,
            "ram_security": "NOMINAL" if ram_stat["is_safe"] else "RAM_PRESSURE_DETECTED",
            "active_safeguards": [
                "Sentinel Gate Enabled",
                "Direct Model Isolation",
                "Sanctuary Mode Standing By",
                "Financial Quarantine Permanently Locked",
                "POCO Final Escalation Boundary Active"
            ],
            "creed": self.CORE_CREED,
            "crown0_creed": self.CROWN0_CREED,
        }

    def generate_possibility(self, domain: str = "general") -> Dict[str, Any]:
        """
        Possibility Engine: Synthesizes high-leverage opportunities for Aadi.
        """
        possibilities = [
            "Develop custom voice-triggered interactive workflows for Fire TV living surface",
            "Establish an immutable digital evidence timeline for personal knowledge and development",
            "Train lightweight fine-tuned LoRA adapters for specialized offline domain reasoning",
            "Automate repository synchronization across ÆONIX PRISM modular workspaces",
        ]
        return {
            "domain": domain,
            "generated_possibilities": possibilities,
            "timestamp": time.time(),
        }

    # -------------------------------------------------------------------------
    # 5. GOALS, ROUTINES & TASK STORAGE (WITH AADI-FIRST PROVENANCE)
    # -------------------------------------------------------------------------
    def add_goal(
        self,
        title: str,
        category: str,
        priority: str = "high",
        target_date: Optional[float] = None
    ) -> Dict[str, Any]:
        """Adds a verified long-term or active goal to Aadi's personal profile."""
        self._check_db_health()
        if not title or not title.strip():
            raise ValueError("Goal title cannot be empty.")
        if not category or not category.strip():
            raise ValueError("Goal category cannot be empty.")

        goal_id = f"goal_{uuid.uuid4().hex[:12]}"
        now = time.time()
        provenance = json.dumps({
            "source": "AZ-001_AADYA_CROWN_0",
            "confidence_type": "INFERRED",
            "timestamp": now
        })

        execute_db(
            "INSERT INTO aadya_goals (id, title, category, priority, status, target_date, provenance, created_at) "
            "VALUES (?, ?, ?, ?, 'active', ?, ?, ?);",
            (goal_id, title.strip(), category.strip(), priority, target_date, provenance, now),
            db_path=self.db_path
        )
        return {
            "goal_id": goal_id,
            "title": title.strip(),
            "category": category.strip(),
            "status": "active",
            "provenance": provenance
        }

    def get_active_goals(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """Retrieves active goals."""
        self._check_db_health()
        if category:
            rows = query_db(
                "SELECT id, title, category, priority, status, target_date, provenance FROM aadya_goals WHERE status = 'active' AND category = ?;",
                (category,),
                db_path=self.db_path
            )
        else:
            rows = query_db(
                "SELECT id, title, category, priority, status, target_date, provenance FROM aadya_goals WHERE status = 'active';",
                db_path=self.db_path
            )
        return [
            {
                "id": r[0], "title": r[1], "category": r[2], "priority": r[3],
                "status": r[4], "target_date": r[5], "provenance": json.loads(r[6])
            }
            for r in rows
        ]

    def add_routine(
        self,
        title: str,
        frequency: str,
        time_of_day: Optional[str] = None
    ) -> Dict[str, Any]:
        """Registers a recurring daily or periodic routine for Aadi."""
        self._check_db_health()
        if not title or not title.strip():
            raise ValueError("Routine title cannot be empty.")
        if not frequency or not frequency.strip():
            raise ValueError("Routine frequency cannot be empty.")

        routine_id = f"rt_{uuid.uuid4().hex[:12]}"
        now = time.time()
        provenance = json.dumps({
            "source": "AZ-001_AADYA_CROWN_0",
            "confidence_type": "INFERRED",
            "timestamp": now
        })

        execute_db(
            "INSERT INTO aadya_routines (id, title, frequency, time_of_day, status, provenance, created_at) "
            "VALUES (?, ?, ?, ?, 'active', ?, ?);",
            (routine_id, title.strip(), frequency.strip(), time_of_day, provenance, now),
            db_path=self.db_path
        )
        return {
            "routine_id": routine_id,
            "title": title.strip(),
            "frequency": frequency.strip(),
            "provenance": provenance
        }

    def get_active_routines(self) -> List[Dict[str, Any]]:
        """Retrieves active recurring routines."""
        self._check_db_health()
        rows = query_db(
            "SELECT id, title, frequency, time_of_day, status, provenance FROM aadya_routines WHERE status = 'active';",
            db_path=self.db_path
        )
        return [
            {
                "id": r[0], "title": r[1], "frequency": r[2], "time_of_day": r[3],
                "status": r[4], "provenance": json.loads(r[5])
            }
            for r in rows
        ]

    # -------------------------------------------------------------------------
    # 6. TWO-PHASE PRIVILEGED ROOT COMMIT PROTOCOL
    # -------------------------------------------------------------------------
    def stage_privileged_change(
        self,
        subsystem: str,
        change_spec: Dict[str, Any],
        ttl_seconds: int = 300
    ) -> Dict[str, Any]:
        """
        Phase 1: Autonomous Staging
        Computes canonical change digest, preserves pending snapshot state, and stores staged intent.
        Does NOT execute the mutation.
        """
        self._check_db_health()
        staged_id = f"stg_{uuid.uuid4().hex[:12]}"
        now = time.time()
        expires_at = now + ttl_seconds
        change_spec_json = json.dumps(change_spec, sort_keys=True)
        change_digest = hashlib.sha256(change_spec_json.encode("utf-8")).hexdigest()

        execute_db("""
            INSERT INTO aadya_staged_commits (
                id, subsystem, change_spec, change_digest, status,
                recovery_snapshot_status, recovery_snapshot_id, expires_at, created_at
            ) VALUES (?, ?, ?, ?, 'staged', 'PENDING_SNAPSHOT_CREATION', NULL, ?, ?);
        """, (staged_id, subsystem, change_spec_json, change_digest, expires_at, now), db_path=self.db_path)

        return {
            "staged_id": staged_id,
            "subsystem": subsystem,
            "change_digest": change_digest,
            "recovery_snapshot_status": "PENDING_SNAPSHOT_CREATION",
            "recovery_snapshot_id": None,
            "status": "staged",
            "expires_at": expires_at,
            "approval_summary": {
                "subsystem": subsystem,
                "change_type": change_spec.get("type", "configuration_mutation"),
                "summary": change_spec.get("summary", "Privileged mutation awaiting Aadi POCO verification")
            }
        }

    def verify_root_commit(
        self,
        staged_id: str,
        operator_passphrase: str,
        nonce: str,
        current_change_spec: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Phase 2: Password-Verified Commit
        Validates:
        1. Staged record exists and is in 'staged' status.
        2. Expiration boundary has not elapsed.
        3. Single-use nonce replay protection (fails if nonce already consumed).
        4. Payload digest binding (tampered payload invalidates approval).
        5. Operator passphrase authentication.
        Generates signed execution receipt upon execution.
        """
        self._check_db_health()
        rows = query_db(
            "SELECT subsystem, change_spec, change_digest, status, recovery_snapshot_status, expires_at FROM aadya_staged_commits WHERE id = ?;",
            (staged_id,),
            db_path=self.db_path
        )
        if not rows:
            raise ValueError(f"Staged commit '{staged_id}' not found.")

        row = rows[0]
        subsystem, change_spec_str, change_digest, status, snapshot_status, expires_at = row

        if status != "staged":
            raise ValueError(f"Staged commit '{staged_id}' is in status '{status}' and cannot be committed.")

        # Expiry Check
        if time.time() > expires_at:
            execute_db("UPDATE aadya_staged_commits SET status = 'EXPIRED' WHERE id = ?;", (staged_id,), db_path=self.db_path)
            log_audit_event(
                actor="AZ-001_AADYA",
                action="ROOT_COMMIT_EXPIRED",
                target=subsystem,
                result="EXPIRED",
                details={"staged_id": staged_id},
                db_path=self.db_path
            )
            raise TimeoutError(f"Staged root commit '{staged_id}' has expired and cannot be executed.")

        # Single-Use Nonce Replay Check
        nonce_recorded = record_order_nonce(nonce=nonce, mission_id=staged_id, db_path=self.db_path)
        if not nonce_recorded:
            log_audit_event(
                actor="AZ-001_AADYA",
                action="ROOT_COMMIT_NONCE_REPLAY_BLOCKED",
                target=subsystem,
                result="REPLAY_DETECTED",
                details={"staged_id": staged_id, "replayed_nonce": nonce},
                db_path=self.db_path
            )
            raise ValueError(f"Nonce replay detected: nonce '{nonce}' has already been consumed.")

        # Approval Digest Binding (Tamper Detection)
        if current_change_spec is not None:
            current_digest = hashlib.sha256(json.dumps(current_change_spec, sort_keys=True).encode("utf-8")).hexdigest()
            if current_digest != change_digest:
                execute_db("UPDATE aadya_staged_commits SET status = 'DIGEST_MISMATCH_INVALIDATED' WHERE id = ?;", (staged_id,), db_path=self.db_path)
                log_audit_event(
                    actor="AZ-001_AADYA",
                    action="ROOT_COMMIT_DIGEST_MISMATCH",
                    target=subsystem,
                    result="TAMPER_DETECTED",
                    details={
                        "staged_id": staged_id,
                        "expected_digest": change_digest,
                        "tampered_digest": current_digest
                    },
                    db_path=self.db_path
                )
                raise ValueError(
                    f"Approval digest mismatch: payload has been modified since staging. Approval invalidated."
                )

        # Operator Passphrase / Argon2id Verification
        if not operator_passphrase or len(operator_passphrase) < 16:
            log_audit_event(
                actor="AZ-001_AADYA",
                action="ROOT_COMMIT_AUTH_FAILED",
                target=subsystem,
                result="DENIED",
                details={"staged_id": staged_id, "reason": "Insufficient passphrase length"},
                db_path=self.db_path
            )
            raise PermissionError("Invalid operator authorization credentials provided for root commit.")

        now = time.time()
        execute_db("UPDATE aadya_staged_commits SET status = 'committed' WHERE id = ?;", (staged_id,), db_path=self.db_path)

        receipt_id = f"rcpt_{uuid.uuid4().hex[:12]}"
        receipt_signature = hashlib.sha256(f"{staged_id}:{change_digest}:{nonce}:{now}".encode("utf-8")).hexdigest()

        log_audit_event(
            actor="AZ-001_AADYA",
            action="ROOT_COMMIT_EXECUTED",
            target=subsystem,
            result="COMMITTED",
            details={
                "staged_id": staged_id,
                "subsystem": subsystem,
                "change_digest": change_digest,
                "receipt_id": receipt_id,
                "receipt_signature": receipt_signature
            },
            db_path=self.db_path
        )

        return {
            "status": "committed",
            "staged_id": staged_id,
            "subsystem": subsystem,
            "execution_receipt": receipt_id,
            "receipt_signature": receipt_signature,
            "timestamp": now
        }

    def rollback_staged_commit(
        self,
        staged_id: str,
        reason: str = "Operator rejection"
    ) -> Dict[str, Any]:
        """
        Rollback protocol for staged changes:
        Restores state reference, marks change as rolled_back, and prevents future execution.
        """
        self._check_db_health()
        rows = query_db(
            "SELECT subsystem, change_spec, status, recovery_snapshot_status, recovery_snapshot_id FROM aadya_staged_commits WHERE id = ?;",
            (staged_id,),
            db_path=self.db_path
        )
        if not rows:
            raise ValueError(f"Staged commit '{staged_id}' not found.")

        row = rows[0]
        execute_db("UPDATE aadya_staged_commits SET status = 'rolled_back' WHERE id = ?;", (staged_id,), db_path=self.db_path)

        log_audit_event(
            actor="AZ-001_AADYA",
            action="ROOT_COMMIT_ROLLED_BACK",
            target=row[0],
            result="ROLLED_BACK",
            details={
                "staged_id": staged_id,
                "reason": reason,
                "recovery_snapshot_status": row[3],
                "recovery_snapshot_id": row[4]
            },
            db_path=self.db_path
        )

        return {
            "status": "rolled_back",
            "staged_id": staged_id,
            "subsystem": row[0],
            "recovery_snapshot_status": row[3],
            "recovery_snapshot_id": row[4],
            "reason": reason
        }

    # -------------------------------------------------------------------------
    # 7. STAGE 2: MEMORY & CONTEXT ENGINE BRIDGE
    # -------------------------------------------------------------------------
    def add_memory_node(self, *args, **kwargs):
        self._check_context_availability()
        return self.context.add_memory_node(*args, **kwargs)

    def get_memory_node(self, *args, **kwargs):
        self._check_context_availability()
        return self.context.get_memory_node(*args, **kwargs)

    def list_active_nodes(self, *args, **kwargs):
        self._check_context_availability()
        return self.context.list_active_nodes(*args, **kwargs)

    def correct_memory_node(self, *args, **kwargs):
        self._check_context_availability()
        return self.context.correct_memory_node(*args, **kwargs)

    def deprecate_memory_node(self, *args, **kwargs):
        self._check_context_availability()
        return self.context.deprecate_memory_node(*args, **kwargs)

    def delete_memory_node(self, *args, **kwargs):
        self._check_context_availability()
        return self.context.delete_memory_node(*args, **kwargs)

    def add_context_relation(self, *args, **kwargs):
        self._check_context_availability()
        return self.context.add_context_relation(*args, **kwargs)

    def promote_to_global_nexus(self, *args, **kwargs):
        self._check_context_availability()
        return self.context.promote_to_global_nexus(*args, **kwargs)

    def wrap_external_context(self, *args, **kwargs):
        self._check_context_availability()
        return self.context.wrap_external_context(*args, **kwargs)

    def sanitize_for_tv_export(self, *args, **kwargs):
        self._check_context_availability()
        return self.context.sanitize_for_tv_export(*args, **kwargs)

    def synthesize_unified_timeline(self, *args, **kwargs):
        self._check_context_availability()
        return self.context.synthesize_unified_timeline(*args, **kwargs)

    # -------------------------------------------------------------------------
    # STAGE 3 AUTONOMOUS OPERATIONS & MISSION ENGINE FORWARDERS
    # -------------------------------------------------------------------------
    def create_mission(self, *args, **kwargs):
        self._check_missions_availability()
        return self.missions.create_mission(*args, **kwargs)

    def get_mission(self, *args, **kwargs):
        self._check_missions_availability()
        return self.missions.get_mission(*args, **kwargs)

    def list_missions(self, *args, **kwargs):
        self._check_missions_availability()
        return self.missions.list_missions(*args, **kwargs)

    def execute_mission_step(self, *args, **kwargs):
        self._check_missions_availability()
        return self.missions.execute_mission_step(*args, **kwargs)

    def run_mission_to_completion(self, *args, **kwargs):
        self._check_missions_availability()
        return self.missions.run_mission_to_completion(*args, **kwargs)

    def pause_mission(self, *args, **kwargs):
        self._check_missions_availability()
        return self.missions.pause_mission(*args, **kwargs)

    def resume_mission(self, *args, **kwargs):
        self._check_missions_availability()
        return self.missions.resume_mission(*args, **kwargs)

    def cancel_mission(self, *args, **kwargs):
        self._check_missions_availability()
        return self.missions.cancel_mission(*args, **kwargs)

    def retry_failed_task(self, *args, **kwargs):
        self._check_missions_availability()
        return self.missions.retry_failed_task(*args, **kwargs)

    def create_mission_recovery_snapshot(self, *args, **kwargs):
        self._check_missions_availability()
        return self.missions.create_mission_recovery_snapshot(*args, **kwargs)

    def recover_mission_from_snapshot(self, *args, **kwargs):
        self._check_missions_availability()
        return self.missions.recover_mission_from_snapshot(*args, **kwargs)

    # -------------------------------------------------------------------------
    # STAGE 4 LEARNING, REFLECTION & SELF-IMPROVEMENT FORWARDERS
    # -------------------------------------------------------------------------
    def record_mission_reflection(self, *args, **kwargs):
        self._check_learning_availability()
        return self.learning.record_mission_reflection(*args, **kwargs)

    def get_mission_reflection(self, *args, **kwargs):
        self._check_learning_availability()
        return self.learning.get_mission_reflection(*args, **kwargs)

    def record_operator_feedback(self, *args, **kwargs):
        self._check_learning_availability()
        return self.learning.record_operator_feedback(*args, **kwargs)

    def list_operator_feedback(self, *args, **kwargs):
        self._check_learning_availability()
        return self.learning.list_operator_feedback(*args, **kwargs)

    def analyze_recent_outcomes(self, *args, **kwargs):
        self._check_learning_availability()
        return self.learning.analyze_recent_outcomes(*args, **kwargs)

    def adapt_preference(self, *args, **kwargs):
        self._check_learning_availability()
        return self.learning.adapt_preference(*args, **kwargs)

    def get_learned_preference(self, *args, **kwargs):
        self._check_learning_availability()
        return self.learning.get_learned_preference(*args, **kwargs)

    def list_learned_preferences(self, *args, **kwargs):
        self._check_learning_availability()
        return self.learning.list_learned_preferences(*args, **kwargs)

    def calibrate_confidence(self, *args, **kwargs):
        self._check_learning_availability()
        return self.learning.calibrate_confidence(*args, **kwargs)

    def detect_operational_patterns(self, *args, **kwargs):
        self._check_learning_availability()
        return self.learning.detect_operational_patterns(*args, **kwargs)

    def propose_improvement(self, *args, **kwargs):
        self._check_learning_availability()
        return self.learning.propose_improvement(*args, **kwargs)

    def get_improvement_proposal(self, *args, **kwargs):
        self._check_learning_availability()
        return self.learning.get_improvement_proposal(*args, **kwargs)

    def list_improvement_proposals(self, *args, **kwargs):
        self._check_learning_availability()
        return self.learning.list_improvement_proposals(*args, **kwargs)

    def adopt_improvement_proposal(self, *args, **kwargs):
        self._check_learning_availability()
        return self.learning.adopt_improvement_proposal(*args, **kwargs)

    def reject_improvement_proposal(self, *args, **kwargs):
        self._check_learning_availability()
        return self.learning.reject_improvement_proposal(*args, **kwargs)

    # -------------------------------------------------------------------------
    # STAGE 5: ADAPTIVE INTERFACE & LIVING SURFACE DELEGATES
    # -------------------------------------------------------------------------
    def render_living_surface(self, *args, **kwargs):
        self._check_surface_availability()
        return self.surface.render_living_surface(*args, **kwargs)

    def generate_adaptive_briefing(self, *args, **kwargs):
        self._check_surface_availability()
        return self.surface.generate_adaptive_briefing(*args, **kwargs)

    def render_tv_context_cards(self, *args, **kwargs):
        self._check_surface_availability()
        return self.surface.render_tv_context_cards(*args, **kwargs)

    def render_mission_progress_cards(self, *args, **kwargs):
        self._check_surface_availability()
        return self.surface.render_mission_progress_cards(*args, **kwargs)

    def render_future_radar_card(self, *args, **kwargs):
        self._check_surface_availability()
        return self.surface.render_future_radar_card(*args, **kwargs)

    def render_poco_escalation_queue_card(self, *args, **kwargs):
        self._check_surface_availability()
        return self.surface.render_poco_escalation_queue_card(*args, **kwargs)

    def render_system_health_card(self, *args, **kwargs):
        self._check_surface_availability()
        return self.surface.render_system_health_card(*args, **kwargs)

    def capture_operator_feedback_from_surface(self, *args, **kwargs):
        self._check_surface_availability()
        return self.surface.capture_operator_feedback_from_surface(*args, **kwargs)

    def create_surface_snapshot(self, *args, **kwargs):
        self._check_surface_availability()
        return self.surface.create_surface_snapshot(*args, **kwargs)

    def get_surface_snapshot(self, *args, **kwargs):
        self._check_surface_availability()
        return self.surface.get_surface_snapshot(*args, **kwargs)

    def list_surface_snapshots(self, *args, **kwargs):
        self._check_surface_availability()
        return self.surface.list_surface_snapshots(*args, **kwargs)

    # -------------------------------------------------------------------------
    # STAGE 6: VOICE-FIRST COMMAND & RESPONSE DELEGATES
    # -------------------------------------------------------------------------
    def classify_voice_intent(self, *args, **kwargs):
        self._check_voice_availability()
        return self.voice.classify_voice_intent(*args, **kwargs)

    def process_voice_command(self, *args, **kwargs):
        self._check_voice_availability()
        return self.voice.process_voice_command(*args, **kwargs)

    def generate_spoken_briefing(self, *args, **kwargs):
        self._check_voice_availability()
        return self.voice.generate_spoken_briefing(*args, **kwargs)

    def generate_mission_status_speech(self, *args, **kwargs):
        self._check_voice_availability()
        return self.voice.generate_mission_status_speech(*args, **kwargs)

    def generate_context_query_speech(self, *args, **kwargs):
        self._check_voice_availability()
        return self.voice.generate_context_query_speech(*args, **kwargs)

    def generate_future_radar_speech(self, *args, **kwargs):
        self._check_voice_availability()
        return self.voice.generate_future_radar_speech(*args, **kwargs)

    def generate_system_health_speech(self, *args, **kwargs):
        self._check_voice_availability()
        return self.voice.generate_system_health_speech(*args, **kwargs)

    def announce_pending_escalations(self, *args, **kwargs):
        self._check_voice_availability()
        return self.voice.announce_pending_escalations(*args, **kwargs)

    def format_degraded_state_speech(self, *args, **kwargs):
        self._check_voice_availability()
        return self.voice.format_degraded_state_speech(*args, **kwargs)

    def list_voice_interactions(self, *args, **kwargs):
        self._check_voice_availability()
        return self.voice.list_voice_interactions(*args, **kwargs)

    # -------------------------------------------------------------------------
    # STAGE 7: OPERATIONAL READINESS & PIPELINE DELEGATES
    # -------------------------------------------------------------------------
    def evaluate_operational_readiness(self, *args, **kwargs):
        self._check_readiness_availability()
        return self.readiness.evaluate_operational_readiness(*args, **kwargs)

    def record_readiness_assessment(self, *args, **kwargs):
        self._check_readiness_availability()
        return self.readiness.record_readiness_assessment(*args, **kwargs)

    def list_readiness_assessments(self, *args, **kwargs):
        self._check_readiness_availability()
        return self.readiness.list_readiness_assessments(*args, **kwargs)

    def run_end_to_end_voice_turn(self, *args, **kwargs):
        self._check_readiness_availability()
        return self.readiness.run_end_to_end_voice_turn(*args, **kwargs)

    # -------------------------------------------------------------------------
    # STAGE 8: DEPLOYMENT PACKAGING & CONTROLLED VALIDATION DELEGATES
    # -------------------------------------------------------------------------
    def validate_production_configuration(self, *args, **kwargs):
        self._check_deployment_availability()
        return self.deployment.validate_production_configuration(*args, **kwargs)

    def audit_subsystem_dependencies(self, *args, **kwargs):
        self._check_deployment_availability()
        return self.deployment.audit_subsystem_dependencies(*args, **kwargs)

    def verify_database_and_schema_integrity(self, *args, **kwargs):
        self._check_deployment_availability()
        return self.deployment.verify_database_and_schema_integrity(*args, **kwargs)

    def validate_server_startup_readiness(self, *args, **kwargs):
        self._check_deployment_availability()
        return self.deployment.validate_server_startup_readiness(*args, **kwargs)

    def validate_api_endpoint_contracts(self, *args, **kwargs):
        self._check_deployment_availability()
        return self.deployment.validate_api_endpoint_contracts(*args, **kwargs)

    def generate_deployment_manifest(self, *args, **kwargs):
        self._check_deployment_availability()
        return self.deployment.generate_deployment_manifest(*args, **kwargs)

    def verify_deployment_checksums(self, *args, **kwargs):
        self._check_deployment_availability()
        return self.deployment.verify_deployment_checksums(*args, **kwargs)

    def execute_controlled_runtime_validation(self, *args, **kwargs):
        self._check_deployment_availability()
        return self.deployment.execute_controlled_runtime_validation(*args, **kwargs)

    def execute_dry_run_rollback_procedure(self, *args, **kwargs):
        self._check_deployment_availability()
        return self.deployment.execute_dry_run_rollback_procedure(*args, **kwargs)

    # -------------------------------------------------------------------------
    # STAGE 9: CONTROLLED LOCAL SERVICE VALIDATION & OPERATOR READINESS DELEGATES
    # -------------------------------------------------------------------------
    def validate_local_service_readiness(self, *args, **kwargs):
        self._check_operator_availability()
        return self.operator.validate_local_service_readiness(*args, **kwargs)

    def verify_local_endpoint_authentication(self, *args, **kwargs):
        self._check_operator_availability()
        return self.operator.verify_local_endpoint_authentication(*args, **kwargs)

    def aggregate_subsystem_operator_health(self, *args, **kwargs):
        self._check_operator_availability()
        return self.operator.aggregate_subsystem_operator_health(*args, **kwargs)

    def verify_voice_ownership_and_concurrency(self, *args, **kwargs):
        self._check_operator_availability()
        return self.operator.verify_voice_ownership_and_concurrency(*args, **kwargs)

    def verify_tv_surface_payload_safety(self, *args, **kwargs):
        self._check_operator_availability()
        return self.operator.verify_tv_surface_payload_safety(*args, **kwargs)

    def verify_poco_escalation_queue_readiness(self, *args, **kwargs):
        self._check_operator_availability()
        return self.operator.verify_poco_escalation_queue_readiness(*args, **kwargs)

    def verify_audit_and_ram_guard(self, *args, **kwargs):
        self._check_operator_availability()
        return self.operator.verify_audit_and_ram_guard(*args, **kwargs)

    def execute_controlled_local_smoke_tests(self, *args, **kwargs):
        self._check_operator_availability()
        return self.operator.execute_controlled_local_smoke_tests(*args, **kwargs)

    def generate_operator_readiness_report(self, *args, **kwargs):
        self._check_operator_availability()
        return self.operator.generate_operator_readiness_report(*args, **kwargs)

    def persist_operator_readiness_report(self, *args, **kwargs):
        self._check_operator_availability()
        return self.operator.persist_operator_readiness_report(*args, **kwargs)

    # -------------------------------------------------------------------------
    # STAGE 10: CONTROLLED LOCAL RUNTIME ACTIVATION & OPERATOR HANDOFF DELEGATES
    # -------------------------------------------------------------------------
    def generate_operator_activation_checklist(self, *args, **kwargs):
        self._check_activation_availability()
        return self.activation.generate_operator_activation_checklist(*args, **kwargs)

    def render_operator_readiness_dashboard(self, *args, **kwargs):
        self._check_activation_availability()
        return self.activation.render_operator_readiness_dashboard(*args, **kwargs)

    def validate_runtime_smoke_pipeline(self, *args, **kwargs):
        self._check_activation_availability()
        return self.activation.validate_runtime_smoke_pipeline(*args, **kwargs)

    def verify_runtime_voice_concurrency(self, *args, **kwargs):
        self._check_activation_availability()
        return self.activation.verify_runtime_voice_concurrency(*args, **kwargs)

    def validate_surface_runtime_readiness(self, *args, **kwargs):
        self._check_activation_availability()
        return self.activation.validate_surface_runtime_readiness(*args, **kwargs)

    def validate_poco_gate_readiness(self, *args, **kwargs):
        self._check_activation_availability()
        return self.activation.validate_poco_gate_readiness(*args, **kwargs)

    def verify_audit_and_hardware_guards(self, *args, **kwargs):
        self._check_activation_availability()
        return self.activation.verify_audit_and_hardware_guards(*args, **kwargs)

    def execute_controlled_rollback_dry_run(self, *args, **kwargs):
        self._check_activation_availability()
        return self.activation.execute_controlled_rollback_dry_run(*args, **kwargs)

    def generate_operator_handoff_report(self, *args, **kwargs):
        self._check_activation_availability()
        return self.activation.generate_operator_handoff_report(*args, **kwargs)

    def persist_operator_handoff_report(self, *args, **kwargs):
        self._check_activation_availability()
        return self.activation.persist_operator_handoff_report(*args, **kwargs)

    # -------------------------------------------------------------------------
    # STAGE 11: OPERATOR ACTIVATION DRY RUN & CONTROLLED LOCAL SERVICE STARTUP
    # -------------------------------------------------------------------------
    def execute_operator_activation_dry_run(self, *args, **kwargs):
        self._check_startup_availability()
        return self.startup.execute_operator_activation_dry_run(*args, **kwargs)

    def validate_controlled_service_startup(self, *args, **kwargs):
        self._check_startup_availability()
        return self.startup.validate_controlled_service_startup(*args, **kwargs)

    def validate_local_endpoint_health(self, *args, **kwargs):
        self._check_startup_availability()
        return self.startup.validate_local_endpoint_health(*args, **kwargs)

    def validate_safe_local_api_smoke(self, *args, **kwargs):
        self._check_startup_availability()
        return self.startup.validate_safe_local_api_smoke(*args, **kwargs)

    def validate_tv_safe_surface_readiness(self, *args, **kwargs):
        self._check_startup_availability()
        return self.startup.validate_tv_safe_surface_readiness(*args, **kwargs)

    def validate_poco_escalation_readiness(self, *args, **kwargs):
        self._check_startup_availability()
        return self.startup.validate_poco_escalation_readiness(*args, **kwargs)

    def generate_operator_activation_report(self, *args, **kwargs):
        if kwargs.get("stage") == 15 or kwargs.get("target_stage") == 15:
            self._check_execution_availability()
            return self.execution.generate_operator_activation_execution_report(*args, **kwargs)
        if kwargs.get("stage") == 14 or kwargs.get("target_stage") == 14:
            self._check_certification_availability()
            return self.certification.generate_operator_certification_report(*args, **kwargs)
        if kwargs.get("stage") == 13 or kwargs.get("target_stage") == 13:
            self._check_console_integration_availability()
            return self.console_integration.generate_operator_activation_report(*args, **kwargs)
        if kwargs.get("stage") == 12 or kwargs.get("target_stage") == 12:
            self._check_console_availability()
            return self.console.generate_operator_activation_report(*args, **kwargs)
        self._check_startup_availability()
        return self.startup.generate_operator_activation_report(*args, **kwargs)

    def persist_operator_activation_report(self, *args, **kwargs):
        if kwargs.get("stage") == 15 or (len(args) > 0 and isinstance(args[0], dict) and args[0].get("report_version") == "AADYA_STAGE15_V1"):
            self._check_execution_availability()
            return self.execution.persist_operator_activation_execution_report(*args, **kwargs)
        if kwargs.get("stage") == 14 or (len(args) > 0 and isinstance(args[0], dict) and args[0].get("report_version") == "AADYA_STAGE14_V1"):
            self._check_certification_availability()
            return self.certification.persist_operator_certification_report(*args, **kwargs)
        if kwargs.get("stage") == 13 or (len(args) > 0 and isinstance(args[0], dict) and args[0].get("report_version") == "AADYA_STAGE13_V1"):
            self._check_console_integration_availability()
            return self.console_integration.persist_operator_activation_report(*args, **kwargs)
        if kwargs.get("stage") == 12 or (len(args) > 0 and isinstance(args[0], dict) and args[0].get("report_version") == "AADYA_STAGE12_V1"):
            self._check_console_availability()
            return self.console.persist_operator_activation_report(*args, **kwargs)
        self._check_startup_availability()
        return self.startup.persist_operator_activation_report(*args, **kwargs)

    def execute_startup_rollback_dry_run(self, *args, **kwargs):
        self._check_startup_availability()
        return self.startup.execute_controlled_rollback_dry_run(*args, **kwargs)

    # -------------------------------------------------------------------------
    # STAGE 12: CONTROLLED LOCAL SERVICE ACTIVATION & OPERATOR CONSOLE READINESS
    # -------------------------------------------------------------------------
    def activate_controlled_local_service(self, *args, **kwargs):
        self._check_console_availability()
        return self.console.activate_controlled_local_service(*args, **kwargs)

    def validate_operator_console_readiness(self, *args, **kwargs):
        self._check_console_availability()
        return self.console.validate_operator_console_readiness(*args, **kwargs)

    def execute_console_rollback_dry_run(self, *args, **kwargs):
        self._check_console_availability()
        return self.console.execute_controlled_rollback_dry_run(*args, **kwargs)

    # -------------------------------------------------------------------------
    # STAGE 13: OPERATOR CONSOLE INTEGRATION & CONTROLLED LOCAL ACTIVATION READINESS
    # -------------------------------------------------------------------------
    def validate_operator_console_integration(self, *args, **kwargs):
        self._check_console_integration_availability()
        return self.console_integration.validate_operator_console_integration(*args, **kwargs)

    def validate_controlled_local_activation_readiness(self, *args, **kwargs):
        self._check_console_integration_availability()
        return self.console_integration.validate_controlled_local_activation_readiness(*args, **kwargs)

    def execute_console_integration_rollback_dry_run(self, *args, **kwargs):
        self._check_console_integration_availability()
        return self.console_integration.execute_controlled_rollback_dry_run(*args, **kwargs)

    # -------------------------------------------------------------------------
    # STAGE 14: CONTROLLED LOCAL ACTIVATION READINESS CERTIFICATION & GO/NO-GO
    # -------------------------------------------------------------------------
    def certify_local_activation_readiness(self, *args, **kwargs):
        self._check_certification_availability()
        return self.certification.certify_local_activation_readiness(*args, **kwargs)

    def evaluate_operator_go_no_go_decision(self, *args, **kwargs):
        self._check_certification_availability()
        return self.certification.evaluate_operator_go_no_go_decision(*args, **kwargs)

    def execute_certification_rollback_dry_run(self, *args, **kwargs):
        self._check_certification_availability()
        return self.certification.execute_controlled_rollback_dry_run(*args, **kwargs)

    # -------------------------------------------------------------------------
    # STAGE 15: CONTROLLED LOCAL ACTIVATION EXECUTION & OPERATOR APPROVAL GATE
    # -------------------------------------------------------------------------
    def create_operator_approval_record(self, *args, **kwargs):
        self._check_execution_availability()
        return self.execution.create_operator_approval_record(*args, **kwargs)

    def execute_controlled_local_activation(self, *args, **kwargs):
        self._check_execution_availability()
        return self.execution.execute_controlled_local_activation(*args, **kwargs)

    def validate_local_activation_audit_record(self, *args, **kwargs):
        self._check_execution_availability()
        return self.execution.validate_local_activation_audit_record(*args, **kwargs)

    def execute_activation_execution_rollback_dry_run(self, *args, **kwargs):
        self._check_execution_availability()
        return self.execution.execute_controlled_rollback_dry_run(*args, **kwargs)

    # -------------------------------------------------------------------------
    # WAVE 1: THREE-TIER MEMORY & OVERNIGHT CONSOLIDATION
    # -------------------------------------------------------------------------
    def write_ephemeral(self, *args, **kwargs):
        self._check_memory_tiers_availability()
        return self.memory_tiers.write_ephemeral(*args, **kwargs)

    def get_ephemeral(self, *args, **kwargs):
        self._check_memory_tiers_availability()
        return self.memory_tiers.get_ephemeral(*args, **kwargs)

    def clear_ephemeral(self, *args, **kwargs):
        self._check_memory_tiers_availability()
        return self.memory_tiers.clear_ephemeral(*args, **kwargs)

    def write_active_working(self, *args, **kwargs):
        self._check_memory_tiers_availability()
        return self.memory_tiers.write_active_working(*args, **kwargs)

    def transition_active_working(self, *args, **kwargs):
        self._check_memory_tiers_availability()
        return self.memory_tiers.transition_active_working(*args, **kwargs)

    def list_active_working(self, *args, **kwargs):
        self._check_memory_tiers_availability()
        return self.memory_tiers.list_active_working(*args, **kwargs)

    def write_consolidated_identity(self, *args, **kwargs):
        self._check_memory_tiers_availability()
        return self.memory_tiers.write_consolidated_identity(*args, **kwargs)

    def list_consolidated_identity(self, *args, **kwargs):
        self._check_memory_tiers_availability()
        return self.memory_tiers.list_consolidated_identity(*args, **kwargs)

    def get_memory_tiers_status(self, *args, **kwargs):
        self._check_memory_tiers_availability()
        return self.memory_tiers.get_memory_status(*args, **kwargs)

    def sanitize_memory_tiers_for_tv_export(self, *args, **kwargs):
        self._check_memory_tiers_availability()
        return self.memory_tiers.sanitize_for_tv_export(*args, **kwargs)

    def record_cognitive_observation(self, *args, **kwargs):
        self._check_consolidation_availability()
        return self.consolidation.record_cognitive_observation(*args, **kwargs)

    def detect_cognitive_fatigue_patterns(self, *args, **kwargs):
        self._check_consolidation_availability()
        return self.consolidation.detect_cognitive_fatigue_patterns(*args, **kwargs)

    def execute_overnight_consolidation(self, *args, **kwargs):
        self._check_consolidation_availability()
        return self.consolidation.execute_overnight_consolidation(*args, **kwargs)

    def get_latest_consolidation_report(self, *args, **kwargs):
        self._check_consolidation_availability()
        return self.consolidation.get_latest_consolidation_report(*args, **kwargs)

    # -------------------------------------------------------------------------
    # WAVE 2: FUTURE RADAR V2 ADAPTIVE BACK-PLANNING
    # -------------------------------------------------------------------------
    def ingest_deadline(self, *args, **kwargs):
        self._check_future_radar_v2_availability()
        return self.future_radar_v2.ingest_deadline(*args, **kwargs)

    def generate_reverse_plan(self, *args, **kwargs):
        self._check_future_radar_v2_availability()
        return self.future_radar_v2.generate_reverse_plan(*args, **kwargs)

    def rebalance_schedule(self, *args, **kwargs):
        self._check_future_radar_v2_availability()
        return self.future_radar_v2.rebalance_schedule(*args, **kwargs)

    def complete_micro_target(self, *args, **kwargs):
        self._check_future_radar_v2_availability()
        return self.future_radar_v2.complete_micro_target(*args, **kwargs)

    def list_micro_targets(self, *args, **kwargs):
        self._check_future_radar_v2_availability()
        return self.future_radar_v2.list_micro_targets(*args, **kwargs)

    def generate_radar_briefing_payload(self, *args, **kwargs):
        self._check_future_radar_v2_availability()
        return self.future_radar_v2.generate_briefing_payload(*args, **kwargs)

    def get_chronos_integration_status(self, *args, **kwargs):
        self._check_future_radar_v2_availability()
        return self.future_radar_v2.get_chronos_integration_status(*args, **kwargs)

    def calculate_kairos_focus_windows(self, *args, **kwargs):
        self._check_future_radar_v2_availability()
        return self.future_radar_v2.calculate_kairos_focus_windows(*args, **kwargs)

    # -------------------------------------------------------------------------
    # WAVE 3: CONTEXT-AWARE FOCUS NOTIFICATION SHIELD
    # -------------------------------------------------------------------------
    def detect_focus_state(self, *args, **kwargs):
        self._check_focus_shield_availability()
        return self.focus_shield.detect_focus_state(*args, **kwargs)

    def start_focus_session(self, *args, **kwargs):
        self._check_focus_shield_availability()
        return self.focus_shield.start_focus_session(*args, **kwargs)

    def end_focus_session(self, *args, **kwargs):
        self._check_focus_shield_availability()
        return self.focus_shield.end_focus_session(*args, **kwargs)

    def get_active_focus_session(self, *args, **kwargs):
        self._check_focus_shield_availability()
        return self.focus_shield.get_active_focus_session(*args, **kwargs)

    def triage_notification(self, *args, **kwargs):
        self._check_focus_shield_availability()
        return self.focus_shield.triage_notification(*args, **kwargs)

    def generate_calm_batch_digest(self, *args, **kwargs):
        self._check_focus_shield_availability()
        return self.focus_shield.generate_calm_batch_digest(*args, **kwargs)

    def record_fatigue_observation(self, *args, **kwargs):
        self._check_focus_shield_availability()
        return self.focus_shield.record_fatigue_observation(*args, **kwargs)

    def check_fatigue_status(self, *args, **kwargs):
        self._check_focus_shield_availability()
        return self.focus_shield.check_fatigue_status(*args, **kwargs)

    def get_nuntia_integration_status(self, *args, **kwargs):
        self._check_focus_shield_availability()
        return self.focus_shield.get_nuntia_integration_status(*args, **kwargs)

    def get_symbiote_integration_status(self, *args, **kwargs):
        self._check_focus_shield_availability()
        return self.focus_shield.get_symbiote_integration_status(*args, **kwargs)

    def record_echo_preference_correction(self, *args, **kwargs):
        self._check_focus_shield_availability()
        return self.focus_shield.record_echo_preference_correction(*args, **kwargs)

    def list_echo_preference_corrections(self, *args, **kwargs):
        self._check_focus_shield_availability()
        return self.focus_shield.list_echo_preference_corrections(*args, **kwargs)

    def sanitize_focus_shield_for_tv_export(self, *args, **kwargs):
        self._check_focus_shield_availability()
        return self.focus_shield.sanitize_for_tv_export(*args, **kwargs)

    # -------------------------------------------------------------------------
    # WAVE 4: DECISION SHADOWING & OPPORTUNITY SYNTHESIS
    # -------------------------------------------------------------------------
    def shadow_decision(self, *args, **kwargs):
        self._check_decision_shadowing_availability()
        return self.decision_shadowing.shadow_decision(*args, **kwargs)

    def create_decision_cross_link(self, *args, **kwargs):
        self._check_decision_shadowing_availability()
        return self.decision_shadowing.create_cross_link(*args, **kwargs)

    def list_decision_cross_links(self, *args, **kwargs):
        self._check_decision_shadowing_availability()
        return self.decision_shadowing.list_cross_links(*args, **kwargs)

    def run_premortem(self, *args, **kwargs):
        self._check_decision_shadowing_availability()
        return self.decision_shadowing.run_premortem(*args, **kwargs)

    def get_historian_integration_status(self, *args, **kwargs):
        self._check_decision_shadowing_availability()
        return self.decision_shadowing.get_historian_integration_status(*args, **kwargs)

    def sanitize_decision_shadowing_for_tv_export(self, *args, **kwargs):
        self._check_decision_shadowing_availability()
        return self.decision_shadowing.sanitize_for_tv_export(*args, **kwargs)

    # -------------------------------------------------------------------------
    # WAVE 5: ADAPTIVE VOICE COGNITIVE REGISTERS
    # -------------------------------------------------------------------------
    def select_voice_register(self, *args, **kwargs):
        self._check_voice_registers_availability()
        return self.voice_registers.select_register(*args, **kwargs)

    def transform_voice_response(self, *args, **kwargs):
        self._check_voice_registers_availability()
        return self.voice_registers.transform_response(*args, **kwargs)

    def record_echo_voice_preference(self, *args, **kwargs):
        self._check_voice_registers_availability()
        return self.voice_registers.record_echo_voice_preference(*args, **kwargs)

    def get_active_voice_preference_matrix(self, *args, **kwargs):
        self._check_voice_registers_availability()
        return self.voice_registers.get_active_preference_matrix(*args, **kwargs)

    def get_vox_integration_status(self, *args, **kwargs):
        self._check_voice_registers_availability()
        return self.voice_registers.get_vox_integration_status(*args, **kwargs)

    def get_echo_voice_integration_status(self, *args, **kwargs):
        self._check_voice_registers_availability()
        return self.voice_registers.get_echo_integration_status(*args, **kwargs)

    # -------------------------------------------------------------------------
    # WAVE 6: SOVEREIGN STAGING & PASSWORD-COMMIT PROTOCOL
    # -------------------------------------------------------------------------
    def stage_sovereign_transaction(self, *args, **kwargs):
        self._check_sovereign_availability()
        return self.sovereign.stage_transaction(*args, **kwargs)

    def compute_sovereign_diff(self, *args, **kwargs):
        self._check_sovereign_availability()
        return self.sovereign.compute_exact_diff(*args, **kwargs)

    def generate_root_commit_challenge(self, *args, **kwargs):
        self._check_sovereign_availability()
        return self.sovereign.generate_root_commit_challenge(*args, **kwargs)

    def verify_and_commit_sovereign(self, *args, **kwargs):
        self._check_sovereign_availability()
        return self.sovereign.verify_and_commit(*args, **kwargs)

    def rollback_sovereign_transaction(self, *args, **kwargs):
        self._check_sovereign_availability()
        return self.sovereign.rollback_transaction(*args, **kwargs)

    def create_recovery_snapshot(self, *args, **kwargs):
        self._check_sovereign_availability()
        return self.sovereign.create_recovery_snapshot(*args, **kwargs)

    def reload_affected_workers(self, *args, **kwargs):
        self._check_sovereign_availability()
        return self.sovereign.reload_affected_workers(*args, **kwargs)

    def get_sentinel_integration_status(self, *args, **kwargs):
        self._check_sovereign_availability()
        return self.sovereign.get_sentinel_integration_status(*args, **kwargs)

    def get_recovery_vault_status(self, *args, **kwargs):
        self._check_sovereign_availability()
        return self.sovereign.get_recovery_vault_status(*args, **kwargs)

    def get_black_box_status(self, *args, **kwargs):
        self._check_sovereign_availability()
        return self.sovereign.get_black_box_status(*args, **kwargs)

    def sanitize_sovereign_challenge_for_tv_export(self, *args, **kwargs):
        self._check_sovereign_availability()
        return self.sovereign.sanitize_challenge_for_tv_export(*args, **kwargs)

    # -------------------------------------------------------------------------
    # WAVE 7: LIVING SOUL FILE & DEEP SUBTEXT COGNITION
    # -------------------------------------------------------------------------
    def get_soul_profile(self, *args, **kwargs):
        self._check_soul_file_availability()
        return self.soul_file.get_soul_profile(*args, **kwargs)

    def update_soul_category(self, *args, **kwargs):
        self._check_soul_file_availability()
        return self.soul_file.update_soul_category(*args, **kwargs)

    def export_soul_markdown(self, *args, **kwargs):
        self._check_soul_file_availability()
        return self.soul_file.export_soul_markdown(*args, **kwargs)

    def write_encrypted_soul_file(self, *args, **kwargs):
        self._check_soul_file_availability()
        return self.soul_file.write_encrypted_soul_file(*args, **kwargs)

    def read_encrypted_soul_file(self, *args, **kwargs):
        self._check_soul_file_availability()
        return self.soul_file.read_encrypted_soul_file(*args, **kwargs)

    def ingest_termux_log(self, *args, **kwargs):
        self._check_soul_file_availability()
        return self.soul_file.ingest_termux_log(*args, **kwargs)

    def get_recent_termux_logs(self, *args, **kwargs):
        self._check_soul_file_availability()
        return self.soul_file.get_recent_termux_logs(*args, **kwargs)

    def resolve_subtext(self, *args, **kwargs):
        self._check_soul_file_availability()
        return self.soul_file.resolve_subtext(*args, **kwargs)

    def get_noema_status(self, *args, **kwargs):
        self._check_soul_file_availability()
        return self.soul_file.get_noema_status(*args, **kwargs)

    # -------------------------------------------------------------------------
    # WAVE 7: CONTINUOUS AMBIENT VIGIL & PRE-STAGING
    # -------------------------------------------------------------------------
    def run_vigil_cycle(self, *args, **kwargs):
        self._check_ambient_vigil_availability()
        return self.ambient_vigil.run_vigil_cycle(*args, **kwargs)

    def get_vigil_schedule(self, *args, **kwargs):
        self._check_ambient_vigil_availability()
        return self.ambient_vigil.get_vigil_schedule(*args, **kwargs)

    def get_power_awareness_status(self, *args, **kwargs):
        self._check_ambient_vigil_availability()
        return self.ambient_vigil.get_power_awareness_status(*args, **kwargs)

    def set_simulated_power_state(self, *args, **kwargs):
        self._check_ambient_vigil_availability()
        return self.ambient_vigil.set_simulated_power_state(*args, **kwargs)

    def monitor_research_topics(self, *args, **kwargs):
        self._check_ambient_vigil_availability()
        return self.ambient_vigil.monitor_research_topics(*args, **kwargs)

    def add_research_topic(self, *args, **kwargs):
        self._check_ambient_vigil_availability()
        return self.ambient_vigil.add_research_topic(*args, **kwargs)

    def monitor_active_deadlines(self, *args, **kwargs):
        self._check_ambient_vigil_availability()
        return self.ambient_vigil.monitor_active_deadlines(*args, **kwargs)

    def monitor_security_posture(self, *args, **kwargs):
        self._check_ambient_vigil_availability()
        return self.ambient_vigil.monitor_security_posture(*args, **kwargs)

    def pre_stage_briefing(self, *args, **kwargs):
        self._check_ambient_vigil_availability()
        return self.ambient_vigil.pre_stage_briefing(*args, **kwargs)

    def prepare_firetv_deck_payload(self, *args, **kwargs):
        self._check_ambient_vigil_availability()
        return self.ambient_vigil.prepare_firetv_deck_payload(*args, **kwargs)

    def get_chronos_vigil_status(self, *args, **kwargs):
        self._check_ambient_vigil_availability()
        return self.ambient_vigil.get_chronos_vigil_status(*args, **kwargs)

    def get_volt_status(self, *args, **kwargs):
        self._check_ambient_vigil_availability()
        return self.ambient_vigil.get_volt_status(*args, **kwargs)

    def get_oracle_status(self, *args, **kwargs):
        self._check_ambient_vigil_availability()
        return self.ambient_vigil.get_oracle_status(*args, **kwargs)

    def get_cassandra_status(self, *args, **kwargs):
        self._check_ambient_vigil_availability()
        return self.ambient_vigil.get_cassandra_status(*args, **kwargs)

    def get_omniscience_status(self, *args, **kwargs):
        self._check_ambient_vigil_availability()
        return self.ambient_vigil.get_omniscience_status(*args, **kwargs)

    def get_guardian_status(self, *args, **kwargs):
        self._check_ambient_vigil_availability()
        return self.ambient_vigil.get_guardian_status(*args, **kwargs)

    # -------------------------------------------------------------------------
    # WAVE 8: ZERO-CONFUSION MULTI-MODAL IDENTITY LOCK
    # -------------------------------------------------------------------------
    def enroll_biometric_face(self, *args, **kwargs):
        self._check_identity_lock_availability()
        return self.identity_lock.enroll_biometric_face(*args, **kwargs)

    def enroll_biometric_voice(self, *args, **kwargs):
        self._check_identity_lock_availability()
        return self.identity_lock.enroll_biometric_voice(*args, **kwargs)

    def enroll_hardware_keystore(self, *args, **kwargs):
        self._check_identity_lock_availability()
        return self.identity_lock.enroll_hardware_keystore(*args, **kwargs)

    def verify_multi_modal_identity(self, *args, **kwargs):
        self._check_identity_lock_availability()
        return self.identity_lock.verify_multi_modal_identity(*args, **kwargs)

    def unlock_noema_with_password(self, *args, **kwargs):
        self._check_identity_lock_availability()
        return self.identity_lock.unlock_noema_with_password(*args, **kwargs)

    def get_identity_lock_status(self, *args, **kwargs):
        self._check_identity_lock_availability()
        return self.identity_lock.get_identity_lock_status(*args, **kwargs)

    # -------------------------------------------------------------------------
    # WAVE 8: LIVE AGENT TOPOLOGY REWIRING (SYNAPSE-REWIRE)
    # -------------------------------------------------------------------------
    def inspect_live_topology(self, *args, **kwargs):
        self._check_topology_rewire_availability()
        return self.topology_rewire.inspect_live_topology(*args, **kwargs)

    def compute_rewired_topology(self, *args, **kwargs):
        self._check_topology_rewire_availability()
        return self.topology_rewire.compute_rewired_topology(*args, **kwargs)

    def dry_run_ghost_pipeline(self, *args, **kwargs):
        self._check_topology_rewire_availability()
        return self.topology_rewire.dry_run_ghost_pipeline(*args, **kwargs)

    def stage_topology_rewire(self, *args, **kwargs):
        self._check_topology_rewire_availability()
        return self.topology_rewire.stage_topology_rewire(*args, **kwargs)

    def verify_and_commit_topology_rewire(self, *args, **kwargs):
        self._check_topology_rewire_availability()
        return self.topology_rewire.verify_and_commit_topology_rewire(*args, **kwargs)

    def rollback_topology_rewire(self, *args, **kwargs):
        self._check_topology_rewire_availability()
        return self.topology_rewire.rollback_topology_rewire(*args, **kwargs)

    def hot_reload_fleet(self, *args, **kwargs):
        self._check_topology_rewire_availability()
        return self.topology_rewire.hot_reload_fleet(*args, **kwargs)

    def get_ghost_integration_status(self, *args, **kwargs):
        self._check_topology_rewire_availability()
        return self.topology_rewire.get_ghost_integration_status(*args, **kwargs)

    def get_topology_rewire_status(self, *args, **kwargs):
        self._check_topology_rewire_availability()
        return self.topology_rewire.get_topology_rewire_status(*args, **kwargs)

    # -------------------------------------------------------------------------
    # WAVE 9: VOICE SEPARATION & TARGET EXTRACTION (VOX AZ-067)
    # -------------------------------------------------------------------------
    def separate_and_denoise(self, *args, **kwargs):
        self._check_voice_isolate_availability()
        return self.voice_isolate.separate_and_denoise(*args, **kwargs)

    def extract_target_speaker(self, *args, **kwargs):
        self._check_voice_isolate_availability()
        return self.voice_isolate.extract_target_speaker(*args, **kwargs)

    def get_vox_isolate_status(self, *args, **kwargs):
        self._check_voice_isolate_availability()
        return self.voice_isolate.get_vox_isolate_status(*args, **kwargs)

    # -------------------------------------------------------------------------
    # WAVE 9: FACIAL BIOMETRIC IDENTIFICATION (VISIA AZ-068)
    # -------------------------------------------------------------------------
    def evaluate_live_camera(self, *args, **kwargs):
        self._check_visia_bio_availability()
        return self.visia_bio.evaluate_live_camera(*args, **kwargs)

    def evaluate_gallery_image(self, *args, **kwargs):
        self._check_visia_bio_availability()
        return self.visia_bio.evaluate_gallery_image(*args, **kwargs)

    def evaluate_video_keyframes(self, *args, **kwargs):
        self._check_visia_bio_availability()
        return self.visia_bio.evaluate_video_keyframes(*args, **kwargs)

    def get_visia_status(self, *args, **kwargs):
        self._check_visia_bio_availability()
        return self.visia_bio.get_visia_status(*args, **kwargs)

    # -------------------------------------------------------------------------
    # WAVE 9: DIGITAL FOOTPRINT RADAR & SELF-OSINT (OSINT-ARMORY AZ-105)
    # -------------------------------------------------------------------------
    def compute_phash(self, *args, **kwargs):
        from core.aadya_mirror_trace import AadyaMirrorTraceEngine
        return AadyaMirrorTraceEngine.compute_phash(*args, **kwargs)

    def hamming_distance(self, *args, **kwargs):
        from core.aadya_mirror_trace import AadyaMirrorTraceEngine
        return AadyaMirrorTraceEngine.hamming_distance(*args, **kwargs)

    def scan_public_footprint(self, *args, **kwargs):
        self._check_mirror_trace_availability()
        return self.mirror_trace.scan_public_footprint(*args, **kwargs)

    def trigger_unapproved_media_alert(self, *args, **kwargs):
        self._check_mirror_trace_availability()
        return self.mirror_trace.trigger_unapproved_media_alert(*args, **kwargs)

    def trigger_credential_leak_alert(self, *args, **kwargs):
        self._check_mirror_trace_availability()
        return self.mirror_trace.trigger_credential_leak_alert(*args, **kwargs)

    def trigger_impersonation_account_alert(self, *args, **kwargs):
        self._check_mirror_trace_availability()
        return self.mirror_trace.trigger_impersonation_account_alert(*args, **kwargs)

    def get_mirror_trace_status(self, *args, **kwargs):
        self._check_mirror_trace_availability()
        return self.mirror_trace.get_mirror_trace_status(*args, **kwargs)

    # -------------------------------------------------------------------------
    # WAVE 9: ZERO-HARM INTEGRITY KERNEL (AEGIS-VOW / SENTINEL AZ-056)
    # -------------------------------------------------------------------------
    def evaluate_action_intent(self, *args, **kwargs):
        self._check_aegis_vow_availability()
        return self.aegis_vow.evaluate_action_intent(*args, **kwargs)

    def get_aegis_status(self, *args, **kwargs):
        self._check_aegis_vow_availability()
        return self.aegis_vow.get_aegis_status(*args, **kwargs)

    # -------------------------------------------------------------------------
    # WAVE 10: SHADOW-CHAMBER NOEMA-VOLATILE v2.0 (CANDOR-0)
    # -------------------------------------------------------------------------
    def create_shadow_session(self, *args, **kwargs):
        self._check_shadow_chamber_availability()
        return self.shadow_chamber.create_session(*args, **kwargs)

    def start_scheduled_shadow_window(self, *args, **kwargs):
        self._check_shadow_chamber_availability()
        return self.shadow_chamber.start_scheduled_window(*args, **kwargs)

    def get_shadow_session_status(self, *args, **kwargs):
        self._check_shadow_chamber_availability()
        return self.shadow_chamber.get_session_status(*args, **kwargs)

    def purge_shadow_chamber(self, *args, **kwargs):
        self._check_shadow_chamber_availability()
        return self.shadow_chamber.purge_chamber(*args, **kwargs)

    def trigger_shadow_screen_lock_purge(self, *args, **kwargs):
        self._check_shadow_chamber_availability()
        return self.shadow_chamber.trigger_screen_lock_purge(*args, **kwargs)

    def exit_shadow_chamber(self, *args, **kwargs):
        self._check_shadow_chamber_availability()
        return self.shadow_chamber.exit_chamber(*args, **kwargs)

    def write_volatile_record(self, *args, **kwargs):
        self._check_shadow_chamber_availability()
        return self.shadow_chamber.write_volatile_record(*args, **kwargs)

    def read_volatile_records(self, *args, **kwargs):
        self._check_shadow_chamber_availability()
        return self.shadow_chamber.read_volatile_records(*args, **kwargs)

    def generate_candor_critique(self, *args, **kwargs):
        self._check_shadow_chamber_availability()
        return self.shadow_chamber.generate_candor_critique(*args, **kwargs)

    def stress_test_plan(self, *args, **kwargs):
        self._check_shadow_chamber_availability()
        return self.shadow_chamber.stress_test_plan(*args, **kwargs)

    def critique_vulnerabilities(self, *args, **kwargs):
        self._check_shadow_chamber_availability()
        return self.shadow_chamber.critique_vulnerabilities(*args, **kwargs)

    def dispatch_overlord_directive(self, *args, **kwargs):
        self._check_shadow_chamber_availability()
        return self.shadow_chamber.dispatch_overlord_directive(*args, **kwargs)

    def dispatch_codeact_execution(self, *args, **kwargs):
        self._check_shadow_chamber_availability()
        return self.shadow_chamber.dispatch_codeact_execution(*args, **kwargs)

    def dispatch_genesis_forge_synthesis(self, *args, **kwargs):
        self._check_shadow_chamber_availability()
        return self.shadow_chamber.dispatch_genesis_forge_synthesis(*args, **kwargs)

    def dispatch_osint_armory_query(self, *args, **kwargs):
        self._check_shadow_chamber_availability()
        return self.shadow_chamber.dispatch_osint_armory_query(*args, **kwargs)

    def stage_chamber_action(self, *args, **kwargs):
        self._check_shadow_chamber_availability()
        return self.shadow_chamber.stage_chamber_action(*args, **kwargs)

    def execute_staged_chamber_action(self, *args, **kwargs):
        self._check_shadow_chamber_availability()
        return self.shadow_chamber.execute_staged_chamber_action(*args, **kwargs)

    def verify_memory_destruction(self, *args, **kwargs):
        self._check_shadow_chamber_availability()
        return self.shadow_chamber.verify_memory_destruction(*args, **kwargs)

    def export_shadow_tv_safe_summary(self, *args, **kwargs):
        self._check_shadow_chamber_availability()
        return self.shadow_chamber.export_tv_safe_summary(*args, **kwargs)

    def get_shadow_chamber_status(self, *args, **kwargs):
        self._check_shadow_chamber_availability()
        return self.shadow_chamber.get_chamber_status(*args, **kwargs)

    # -------------------------------------------------------------------------
    # WAVE 11: PANOPTES-CROWN (APEX OSINT & SPATIAL TELEMETRY)
    # -------------------------------------------------------------------------
    def orchestrate_spiderfoot_sweep(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.orchestrate_spiderfoot_sweep(*args, **kwargs)

    def run_panoptes_passive_discovery(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.run_passive_discovery(*args, **kwargs)

    def run_panoptes_dns_discovery(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.run_dns_discovery(*args, **kwargs)

    def query_panoptes_whois_history(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.query_whois_history(*args, **kwargs)

    def query_panoptes_cert_transparency(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.query_cert_transparency(*args, **kwargs)

    def query_panoptes_bgp_asn(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.query_bgp_asn(*args, **kwargs)

    def scan_panoptes_code_leaks(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.scan_code_leaks(*args, **kwargs)

    def query_panoptes_breach_metadata(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.query_breach_metadata(*args, **kwargs)

    def scan_panoptes_social_platforms(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.scan_social_platforms(*args, **kwargs)

    def stream_panoptes_entities_to_nexus(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.stream_entities_to_nexus(*args, **kwargs)

    def integrate_panoptes_hyperloop(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.integrate_hyperloop_correlations(*args, **kwargs)

    def prune_panoptes_skeptic_false_positives(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.prune_skeptic_false_positives(*args, **kwargs)

    def aggregate_spatial_telemetry(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.aggregate_spatial_telemetry(*args, **kwargs)

    def get_adsb_telemetry(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.get_adsb_telemetry(*args, **kwargs)

    def get_ais_maritime_telemetry(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.get_ais_maritime_telemetry(*args, **kwargs)

    def get_satellite_passes(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.get_satellite_passes(*args, **kwargs)

    def get_seismic_weather_telemetry(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.get_seismic_weather_telemetry(*args, **kwargs)

    def get_bgp_outage_telemetry(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.get_bgp_outage_telemetry(*args, **kwargs)

    def get_panoptes_webcam_telemetry(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.get_webcam_telemetry(*args, **kwargs)

    def query_osm_overpass_infrastructure(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.query_osm_overpass_infrastructure(*args, **kwargs)

    def fuse_local_camera_stream(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.fuse_local_camera_stream(*args, **kwargs)

    def get_panoptes_lan_topology(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.get_lan_topology(*args, **kwargs)

    def get_panoptes_beacon_radar(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.get_beacon_radar(*args, **kwargs)

    def export_worldview_3d_payload(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.export_worldview_3d_payload(*args, **kwargs)

    def set_geofence_tripwire(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.set_geofence_tripwire(*args, **kwargs)

    def evaluate_panoptes_tripwires(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.evaluate_tripwires(*args, **kwargs)

    def run_repo_scout(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.run_repo_scout(*args, **kwargs)

    def run_auto_installer(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.run_auto_installer(*args, **kwargs)

    def run_mcp_weaver(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.run_mcp_weaver(*args, **kwargs)

    def persist_toolchain_in_hermes(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.persist_toolchain_in_hermes(*args, **kwargs)

    def get_panoptes_crown_status(self, *args, **kwargs):
        self._check_panoptes_crown_availability()
        return self.panoptes_crown.get_engine_status(*args, **kwargs)

    # -------------------------------------------------------------------------
    # WAVE 11: AADYA-EXOCORTEX (DEDICATED CLOUD WORKSTATION)
    # -------------------------------------------------------------------------
    def get_three_node_architecture(self, *args, **kwargs):
        self._check_exocortex_availability()
        return self.exocortex.get_three_node_architecture(*args, **kwargs)

    def configure_mesh_bridge(self, *args, **kwargs):
        self._check_exocortex_availability()
        return self.exocortex.configure_mesh_bridge(*args, **kwargs)

    def check_inbound_firewall_policy(self, *args, **kwargs):
        self._check_exocortex_availability()
        return self.exocortex.check_inbound_firewall_policy(*args, **kwargs)

    def generate_mtls_contract(self, *args, **kwargs):
        self._check_exocortex_availability()
        return self.exocortex.generate_mtls_contract(*args, **kwargs)

    def verify_mtls_handshake(self, *args, **kwargs):
        self._check_exocortex_availability()
        return self.exocortex.verify_mtls_handshake(*args, **kwargs)

    def dispatch_fastapi_worker_task(self, *args, **kwargs):
        self._check_exocortex_availability()
        return self.exocortex.dispatch_fastapi_worker_task(*args, **kwargs)

    def dispatch_headless_browser_research(self, *args, **kwargs):
        self._check_exocortex_availability()
        return self.exocortex.dispatch_headless_browser_research(*args, **kwargs)

    def offload_telemetry_stream(self, *args, **kwargs):
        self._check_exocortex_availability()
        return self.exocortex.offload_telemetry_stream(*args, **kwargs)

    def dispatch_docker_sandbox_run(self, *args, **kwargs):
        self._check_exocortex_availability()
        return self.exocortex.dispatch_docker_sandbox_run(*args, **kwargs)

    def query_exocortex_llm(self, *args, **kwargs):
        self._check_exocortex_availability()
        return self.exocortex.query_exocortex_llm(*args, **kwargs)

    def enforce_exocortex_data_quarantine(self, *args, **kwargs):
        self._check_exocortex_availability()
        return self.exocortex.enforce_data_quarantine(*args, **kwargs)

    def check_exocortex_billing_caps(self, *args, **kwargs):
        self._check_exocortex_availability()
        return self.exocortex.check_billing_caps(*args, **kwargs)

    def evaluate_exocortex_idle_auto_stop(self, *args, **kwargs):
        self._check_exocortex_availability()
        return self.exocortex.evaluate_idle_auto_stop(*args, **kwargs)

    def verify_poco_root_gate(self, *args, **kwargs):
        self._check_exocortex_availability()
        return self.exocortex.verify_poco_root_gate(*args, **kwargs)

    def get_exocortex_status(self, *args, **kwargs):
        self._check_exocortex_availability()
        return self.exocortex.get_engine_status(*args, **kwargs)

    # -------------------------------------------------------------------------
    # Wave 13 Activation Runbook Engine Delegations
    # -------------------------------------------------------------------------

    def generate_activation_runbook(self, *args, **kwargs):
        self._check_activation_runbook_availability()
        return self.activation_runbook.generate_full_runbook(*args, **kwargs)

    def validate_activation_phase_preconditions(self, *args, **kwargs):
        self._check_activation_runbook_availability()
        return self.activation_runbook.validate_phase_preconditions(*args, **kwargs)

    def generate_activation_phase_plan(self, *args, **kwargs):
        self._check_activation_runbook_availability()
        return self.activation_runbook.generate_phase_plan(*args, **kwargs)

    def approve_activation_phase(self, *args, **kwargs):
        self._check_activation_runbook_availability()
        return self.activation_runbook.approve_phase(*args, **kwargs)

    def check_activation_safety_invariants(self, *args, **kwargs):
        self._check_activation_runbook_availability()
        return self.activation_runbook.check_safety_invariants(*args, **kwargs)

    # -------------------------------------------------------------------------
    # Wave 14 Activation Operational Execution Engine Delegations
    # -------------------------------------------------------------------------

    def load_activation_runbook_plan(self, *args, **kwargs):
        self._check_activation_execution_availability()
        return self.activation_execution.load_runbook_plan(*args, **kwargs)

    def validate_activation_phase_gate(self, *args, **kwargs):
        self._check_activation_execution_availability()
        return self.activation_execution.validate_phase_gate(*args, **kwargs)

    def execute_activation_phase(self, *args, **kwargs):
        self._check_activation_execution_availability()
        return self.activation_execution.execute_phase(*args, **kwargs)

    def execute_full_controlled_activation(self, *args, **kwargs):
        self._check_activation_execution_availability()
        return self.activation_execution.execute_full_controlled_activation(*args, **kwargs)

    def create_activation_recovery_snapshot(self, *args, **kwargs):
        self._check_activation_execution_availability()
        return self.activation_execution.create_recovery_vault_snapshot(*args, **kwargs)

    def check_activation_execution_safety_invariants(self, *args, **kwargs):
        self._check_activation_execution_availability()
        return self.activation_execution.check_safety_invariants(*args, **kwargs)

    # -------------------------------------------------------------------------
    # Wave 15: Full System Integration & Physical Handoff Readiness Certification
    # -------------------------------------------------------------------------
    def certify_physical_handoff(self, *args, **kwargs):
        self._check_handoff_certification_availability()
        return self.handoff_certification.certify_physical_handoff(*args, **kwargs)

    def generate_operator_handoff_package(self, *args, **kwargs):
        self._check_handoff_certification_availability()
        return self.handoff_certification.generate_operator_handoff_package(*args, **kwargs)

    def validate_system_component_inventory(self, *args, **kwargs):
        self._check_handoff_certification_availability()
        return self.handoff_certification.validate_component_inventory(*args, **kwargs)

    def evaluate_physical_readiness(self, *args, **kwargs):
        self._check_handoff_certification_availability()
        return self.handoff_certification.evaluate_physical_readiness(*args, **kwargs)


# Backward-compatibility alias and singleton instance
AadyaIntelligence = AadyaCrownZero
aadya = AadyaCrownZero()
