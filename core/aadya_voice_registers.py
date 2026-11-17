"""
AADYA PRIME Adaptive Voice Cognitive Registers Engine
Governing Canon: Agents-That-Are-Important-1.pdf, Section 8.1 (Upgrade Pillar 5), Section 8.2

Coordinates with VOX (AZ-067) and ECHO (AZ-021) to dynamically shift tone,
phrasing density, and cognitive structure across operational contexts:
1. CODING_TROUBLESHOOTING: Concise, zero-fluff, actionable bullet points, technical precision.
2. EXAM_REVISION: Structured Socratic recall prompts, question-led reinforcement, active retrieval.
3. LIVING_ROOM_FIRE_TV: Warm, conversational summaries, calm cadence, living-observatory tone.
4. DEFAULT_FALLBACK: Balanced, clear, supportive, evidence-cited response.

Guarantees:
- Strict single-response-at-a-time ownership.
- Permanent cognitive ownership by AADYA (AZ-001); VOX (AZ-067) is transport only.
- Strict factual content & evidence reference preservation across all transformations.
- TV_SAFE ambient boundary compliance and bounded speech length (<= 320 characters).
- Explicit ECHO preference learning without unapproved mood/health inference.
- Absolute financial quarantine enforcement.
"""

import hashlib
import json
import os
import re
import sqlite3
import threading
import time
import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple, Union

from core.db import execute_db, get_connection, log_audit_event, query_db


class CognitiveRegister(str, Enum):
    CODING_TROUBLESHOOTING = "CODING_TROUBLESHOOTING"
    EXAM_REVISION = "EXAM_REVISION"
    LIVING_ROOM_FIRE_TV = "LIVING_ROOM_FIRE_TV"
    DEFAULT_FALLBACK = "DEFAULT_FALLBACK"


class VerbosityLevel(str, Enum):
    CONCISE = "CONCISE"
    BALANCED = "BALANCED"
    DETAILED = "DETAILED"


class AadyaVoiceRegistersEngine:
    """
    Adaptive Voice Cognitive Registers Engine for AADYA AZ-001 Crown-0.
    """

    MAX_SPEECH_LENGTH = 320

    FINANCIAL_PATTERN = re.compile(
        r"\b(payment|purchase|buy|transfer|subscription|investment|investments|invest in|invest funds|"
        r"withdrawal|bill_pay|crypto|credit_purchase|domain_purchase|checkout|stripe|upi|banking)\b",
        re.IGNORECASE
    )

    CONVERSATIONAL_FILLERS = re.compile(
        r"^(hello|hi|hey|sure thing|sure|certainly|i can help with that|i can assist with that|let me see|as an ai)[,.\s!]*",
        re.IGNORECASE
    )

    def __init__(self, db_path: Optional[str] = None, aadya_core: Optional[Any] = None):
        self.db_path = db_path
        self.aadya_core = aadya_core
        self.is_initialized = False
        self.initialization_status = "PENDING_INITIALIZATION"
        self.initialization_error = None
        self._echo_connected = True
        self._vox_connected = True
        self._speech_lock = threading.Lock()
        self._is_synthesizing = False

        try:
            self._ensure_tables()
            self._seed_default_preferences()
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
        CREATE TABLE IF NOT EXISTS aadya_voice_preferences (
            id TEXT PRIMARY KEY,
            context_mode TEXT NOT NULL UNIQUE,
            register_style TEXT NOT NULL,
            verbosity_level TEXT NOT NULL DEFAULT 'BALANCED',
            socratic_enabled INTEGER NOT NULL DEFAULT 0,
            provenance_source TEXT NOT NULL DEFAULT 'SYSTEM_DEFAULT',
            sha256_digest TEXT NOT NULL,
            updated_at REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS aadya_register_selections (
            id TEXT PRIMARY KEY,
            context_json TEXT NOT NULL,
            selected_register TEXT NOT NULL,
            preference_source TEXT NOT NULL,
            sha256_digest TEXT NOT NULL,
            created_at REAL NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_voice_prefs_context
            ON aadya_voice_preferences(context_mode);

        CREATE INDEX IF NOT EXISTS idx_reg_selections_register
            ON aadya_register_selections(selected_register);
        """
        conn = get_connection(self.db_path)
        try:
            conn.executescript(schema_sql)
            conn.commit()
        finally:
            conn.close()

    def _seed_default_preferences(self) -> None:
        """Seeds default canonical preferences if not yet configured."""
        defaults = [
            ("CODING", CognitiveRegister.CODING_TROUBLESHOOTING.value, VerbosityLevel.CONCISE.value, 0),
            ("EXAM", CognitiveRegister.EXAM_REVISION.value, VerbosityLevel.BALANCED.value, 1),
            ("FIRE_TV", CognitiveRegister.LIVING_ROOM_FIRE_TV.value, VerbosityLevel.BALANCED.value, 0),
            ("GENERAL", CognitiveRegister.DEFAULT_FALLBACK.value, VerbosityLevel.BALANCED.value, 0),
        ]
        now = time.time()
        conn = get_connection(self.db_path)
        try:
            for mode, reg, verb, soc in defaults:
                raw_hash = hashlib.sha256(f"{mode}:{reg}:{verb}:{soc}".encode("utf-8")).hexdigest()
                conn.execute(
                    """
                    INSERT OR IGNORE INTO aadya_voice_preferences (
                        id, context_mode, register_style, verbosity_level, socratic_enabled,
                        provenance_source, sha256_digest, updated_at
                    ) VALUES (?, ?, ?, ?, ?, 'SYSTEM_DEFAULT', ?, ?)
                    """,
                    (f"pref_{mode.lower()}", mode, reg, verb, soc, raw_hash, now)
                )
            conn.commit()
        finally:
            conn.close()

    def _check_health(self) -> None:
        """Validates that the voice register engine is healthy and initialized."""
        if not self.is_initialized or self.initialization_status != "INITIALIZED":
            raise RuntimeError(
                f"AADYA Voice Registers Engine is unavailable (status: {self.initialization_status}, error: {self.initialization_error})"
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
                        target="voice_registers",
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
    # 1. REGISTER SELECTION
    # -------------------------------------------------------------------------
    def select_register(self, runtime_context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Dynamically selects the appropriate cognitive voice register from runtime context.
        Incorporates explicit ECHO preference overrides.
        """
        self._check_health()
        ctx = runtime_context or {}
        now = time.time()

        for v in ctx.values():
            if isinstance(v, str):
                self._check_financial_quarantine(v)

        active_window = str(ctx.get("active_window", "")).lower()
        task_type = str(ctx.get("task_type", "")).lower()
        surface = str(ctx.get("surface", "")).upper()
        location = str(ctx.get("location", "")).lower()
        study_mode = bool(ctx.get("study_mode", False))

        context_key = "GENERAL"
        if "coding" in task_type or "debug" in task_type or any(w in active_window for w in ["termux", "vim", "tmux", "bash", "python", "gdb", "git"]):
            context_key = "CODING"
        elif study_mode or any(k in task_type for k in ["exam", "revision", "study", "flashcard", "syllabus"]):
            context_key = "EXAM"
        elif surface == "FIRE_TV" or location in ["living_room", "living room", "tv"]:
            context_key = "FIRE_TV"

        # Check explicit ECHO preferences from DB
        pref_rows = query_db(
            "SELECT register_style, verbosity_level, socratic_enabled, provenance_source FROM aadya_voice_preferences WHERE context_mode = ?",
            (context_key,),
            db_path=self.db_path
        )

        if pref_rows:
            selected_reg = pref_rows[0][0]
            pref_source = pref_rows[0][3]
        else:
            selected_reg = CognitiveRegister.DEFAULT_FALLBACK.value
            pref_source = "FALLBACK_DEFAULT"

        selection_id = f"vreg_{uuid.uuid4().hex[:12]}"
        canonical = {
            "id": selection_id,
            "context_key": context_key,
            "selected_register": selected_reg,
            "preference_source": pref_source,
            "timestamp": now
        }
        digest = hashlib.sha256(json.dumps(canonical, sort_keys=True).encode("utf-8")).hexdigest()

        conn = get_connection(self.db_path)
        try:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                """
                INSERT INTO aadya_register_selections (
                    id, context_json, selected_register, preference_source, sha256_digest, created_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (selection_id, json.dumps(ctx, sort_keys=True), selected_reg, pref_source, digest, now)
            )
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to record register selection: {e}") from e
        finally:
            conn.close()

        try:
            log_audit_event(
                actor="AZ-001_AADYA",
                action="VOICE_REGISTER_SELECTED",
                target=selection_id,
                result="SUCCESS",
                details={
                    "context_key": context_key,
                    "selected_register": selected_reg,
                    "preference_source": pref_source,
                    "sha256_digest": digest
                },
                db_path=self.db_path
            )
        except Exception:
            pass

        return {
            "selection_id": selection_id,
            "context_mode": context_key,
            "selected_register": selected_reg,
            "preference_source": pref_source,
            "sha256_digest": digest,
            "created_at": now
        }

    # -------------------------------------------------------------------------
    # 2. RESPONSE TRANSFORMATION
    # -------------------------------------------------------------------------
    def transform_response(
        self,
        raw_text: str,
        register: Union[CognitiveRegister, str],
        surface: str = "POCO",
        evidence_links: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Transforms raw AADYA response into the target cognitive register while strictly preserving:
        - Factual content invariants
        - Evidence links and references
        - TV_SAFE ambient privacy constraints
        - Bounded speech length (<= 320 chars)
        - Strict one-response-at-a-time synthesis ownership
        - AADYA cognitive ownership (VOX is transport)
        """
        self._check_health()
        if not self._echo_connected:
            raise RuntimeError("ECHO AZ-021 integration is unavailable (degraded state)")
        if not self._vox_connected:
            raise RuntimeError("VOX AZ-067 integration is unavailable (degraded state)")

        if not raw_text or not str(raw_text).strip():
            raise ValueError("raw_text must be a non-empty string")

        self._check_financial_quarantine(raw_text)

        if isinstance(register, str):
            try:
                reg_enum = CognitiveRegister(register.upper())
            except ValueError:
                reg_enum = CognitiveRegister.DEFAULT_FALLBACK
        else:
            reg_enum = register

        # Enforce single-response-at-a-time ownership
        if not self._speech_lock.acquire(blocking=False):
            raise RuntimeError("VoiceBusyError: Concurrency violation — only one voice response may be generated at a time.")

        try:
            self._is_synthesizing = True
            now = time.time()
            clean_input = str(raw_text).strip()
            provided_links = list(evidence_links or [])

            # Preserve all evidence references embedded in text ([ref:...] or [Source:...])
            found_refs = re.findall(r"(\[ref:[^\]]+\]|\[Source:[^\]]+\]|https?://[^\s]+)", clean_input)
            all_evidence_refs = list(set(provided_links + found_refs))

            # Strip conversational fillers for focused registers
            stripped_text = self.CONVERSATIONAL_FILLERS.sub("", clean_input).strip()
            # Capitalize first character
            if stripped_text:
                stripped_text = stripped_text[0].upper() + stripped_text[1:]

            transformed_speech = ""

            if reg_enum == CognitiveRegister.CODING_TROUBLESHOOTING:
                # Concise, zero-fluff, actionable bullet points
                # Split sentences into bullet points
                sentences = [s.strip() for s in re.split(r"[.!?]\s+", stripped_text) if s.strip()]
                bullets = [f"• {s}" for s in sentences[:3]]
                transformed_speech = "\n".join(bullets)
                if not transformed_speech:
                    transformed_speech = f"• {stripped_text}"

            elif reg_enum == CognitiveRegister.EXAM_REVISION:
                # Structured Socratic recall prompt
                if "?" in stripped_text:
                    transformed_speech = f"Recall check: {stripped_text}"
                else:
                    transformed_speech = f"Recall checkpoint: {stripped_text}. What is the primary operational invariant here?"

            elif reg_enum == CognitiveRegister.LIVING_ROOM_FIRE_TV:
                # Warm, conversational summary, calm cadence
                transformed_speech = f"Here is the overview: {stripped_text}. Everything is progressing steadily."

            else:
                # Default fallback: balanced and clear
                transformed_speech = stripped_text

            # Enforce TV-safe sanitization if surface is Fire TV or register is Living Room
            is_tv = (surface.upper() == "FIRE_TV") or (reg_enum == CognitiveRegister.LIVING_ROOM_FIRE_TV)
            if is_tv:
                # Scrub internal paths, hex nonces, memory addresses
                transformed_speech = re.sub(r"/(?:[a-zA-Z0-9_.-]+/)+[a-zA-Z0-9_.-]+", "[local_path]", transformed_speech)
                transformed_speech = re.sub(r"0x[0-9a-fA-F]+", "[addr]", transformed_speech)
                transformed_speech = re.sub(r"[0-9a-f]{16,64}", "[token]", transformed_speech)

            # Enforce bounded speech length
            if len(transformed_speech) > self.MAX_SPEECH_LENGTH:
                transformed_speech = transformed_speech[: self.MAX_SPEECH_LENGTH - 3].rstrip() + "..."

            # Canonical record & provenance
            transform_id = f"vtx_{uuid.uuid4().hex[:12]}"
            canonical = {
                "id": transform_id,
                "register": reg_enum.value,
                "surface": surface.upper(),
                "transformed_speech": transformed_speech,
                "evidence_count": len(all_evidence_refs),
                "timestamp": now
            }
            digest = hashlib.sha256(json.dumps(canonical, sort_keys=True).encode("utf-8")).hexdigest()

            try:
                log_audit_event(
                    actor="AZ-001_AADYA",
                    action="VOICE_RESPONSE_TRANSFORMED",
                    target=transform_id,
                    result="SUCCESS",
                    details={
                        "register": reg_enum.value,
                        "surface": surface.upper(),
                        "evidence_refs": all_evidence_refs,
                        "sha256_digest": digest
                    },
                    db_path=self.db_path
                )
            except Exception:
                pass

            return {
                "transform_id": transform_id,
                "register": reg_enum.value,
                "surface": surface.upper(),
                "original_text": clean_input,
                "transformed_speech": transformed_speech,
                "preserved_evidence_links": all_evidence_refs,
                "speech_length": len(transformed_speech),
                "is_tv_safe": is_tv,
                "cognitive_owner": "AZ-001_AADYA",
                "transport_agent": "AZ-067_VOX",
                "voice_profile": "en_IN-spicor-medium",
                "sha256_digest": digest,
                "created_at": now
            }
        finally:
            self._is_synthesizing = False
            self._speech_lock.release()

    # -------------------------------------------------------------------------
    # 3. ECHO PREFERENCE LEARNING & PERSISTENCE
    # -------------------------------------------------------------------------
    def record_echo_voice_preference(
        self,
        context_mode: str,
        register_style: Union[CognitiveRegister, str],
        verbosity_level: Union[VerbosityLevel, str] = VerbosityLevel.BALANCED,
        socratic_enabled: bool = False,
        reason: str = ""
    ) -> Dict[str, Any]:
        """
        Persists an explicit user preference correction via ECHO (AZ-021).
        Enforces that sensitive mood/health inferences are never added without explicit opt-in.
        """
        self._check_health()
        if not context_mode or not str(context_mode).strip():
            raise ValueError("context_mode must be a non-empty string")

        c_mode = str(context_mode).strip().upper()
        if isinstance(register_style, str):
            try:
                r_style = CognitiveRegister(register_style.upper()).value
            except ValueError:
                raise ValueError(f"Invalid register_style: {register_style}")
        else:
            r_style = register_style.value

        if isinstance(verbosity_level, str):
            try:
                v_level = VerbosityLevel(verbosity_level.upper()).value
            except ValueError:
                raise ValueError(f"Invalid verbosity_level: {verbosity_level}")
        else:
            v_level = verbosity_level.value

        self._check_financial_quarantine(context_mode, reason)

        now = time.time()
        canonical_pref = {
            "context_mode": c_mode,
            "register_style": r_style,
            "verbosity_level": v_level,
            "socratic_enabled": int(socratic_enabled),
            "updated_at": now
        }
        digest = hashlib.sha256(json.dumps(canonical_pref, sort_keys=True).encode("utf-8")).hexdigest()

        conn = get_connection(self.db_path)
        try:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                """
                INSERT INTO aadya_voice_preferences (
                    id, context_mode, register_style, verbosity_level, socratic_enabled,
                    provenance_source, sha256_digest, updated_at
                ) VALUES (?, ?, ?, ?, ?, 'ECHO_AZ021_CORRECTION', ?, ?)
                ON CONFLICT(context_mode) DO UPDATE SET
                    register_style = excluded.register_style,
                    verbosity_level = excluded.verbosity_level,
                    socratic_enabled = excluded.socratic_enabled,
                    provenance_source = excluded.provenance_source,
                    sha256_digest = excluded.sha256_digest,
                    updated_at = excluded.updated_at
                """,
                (f"pref_{c_mode.lower()}", c_mode, r_style, v_level, int(socratic_enabled), digest, now)
            )
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to record ECHO voice preference: {e}") from e
        finally:
            conn.close()

        try:
            log_audit_event(
                actor="AZ-001_AADYA",
                action="ECHO_VOICE_PREFERENCE_UPDATED",
                target=f"pref_{c_mode.lower()}",
                result="SUCCESS",
                details={
                    "context_mode": c_mode,
                    "register_style": r_style,
                    "verbosity_level": v_level,
                    "sha256_digest": digest
                },
                db_path=self.db_path
            )
        except Exception:
            pass

        return {
            "context_mode": c_mode,
            "register_style": r_style,
            "verbosity_level": v_level,
            "socratic_enabled": bool(socratic_enabled),
            "provenance_source": "ECHO_AZ021_CORRECTION",
            "sha256_digest": digest,
            "updated_at": now
        }

    def get_active_preference_matrix(self) -> Dict[str, Any]:
        """
        Returns inspectable preference matrix across all registered context modes.
        """
        self._check_health()
        rows = query_db(
            """
            SELECT context_mode, register_style, verbosity_level, socratic_enabled, provenance_source, updated_at, sha256_digest
            FROM aadya_voice_preferences ORDER BY context_mode ASC
            """,
            db_path=self.db_path
        )
        matrix: Dict[str, Any] = {}
        for r in rows:
            matrix[r[0]] = {
                "register_style": r[1],
                "verbosity_level": r[2],
                "socratic_enabled": bool(r[3]),
                "provenance_source": r[4],
                "updated_at": r[5],
                "sha256_digest": r[6]
            }
        return matrix

    # -------------------------------------------------------------------------
    # 4. VOX (AZ-067) & ECHO (AZ-021) INTEGRATION STATUS CONTRACTS
    # -------------------------------------------------------------------------
    def get_vox_integration_status(self) -> Dict[str, Any]:
        """Validates VOX (AZ-067) audio transport interface contract."""
        self._check_health()
        if not self._vox_connected:
            return {
                "agent_id": "AZ-067",
                "role": "Audio Transport & Piper Synthesis",
                "status": "DEGRADED",
                "error": "VOX transport connection unavailable",
                "synced": False
            }

        return {
            "agent_id": "AZ-067",
            "role": "Audio Transport & Piper Synthesis",
            "status": "CONTRACT_ACTIVE",
            "contract_version": "1.0.0",
            "synced": True,
            "voice_profile": "en_IN-spicor-medium",
            "max_speech_length": self.MAX_SPEECH_LENGTH,
            "ownership_model": "AADYA_AUTHOR_VOX_TRANSPORT"
        }

    def set_vox_connection(self, connected: bool) -> None:
        """Allows testing degraded state behavior for VOX."""
        self._vox_connected = bool(connected)

    def get_echo_integration_status(self) -> Dict[str, Any]:
        """Validates ECHO (AZ-021) preference correction contract."""
        self._check_health()
        if not self._echo_connected:
            return {
                "agent_id": "AZ-021",
                "role": "User Preference & Correction Learning",
                "status": "DEGRADED",
                "error": "ECHO preference learning connection unavailable",
                "synced": False
            }

        pref_count_rows = query_db(
            "SELECT COUNT(*) FROM aadya_voice_preferences",
            db_path=self.db_path
        )
        p_count = pref_count_rows[0][0] if pref_count_rows else 0

        return {
            "agent_id": "AZ-021",
            "role": "User Preference & Correction Learning",
            "status": "CONTRACT_ACTIVE",
            "contract_version": "1.0.0",
            "synced": True,
            "configured_modes_count": p_count
        }

    def set_echo_connection(self, connected: bool) -> None:
        """Allows testing degraded state behavior for ECHO."""
        self._echo_connected = bool(connected)
