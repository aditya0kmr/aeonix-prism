"""
AADYA PRIME Living Soul File & Deep Subtext Cognition Engine
Governing Canon: Agents-That-Are-Important-1.pdf, Section 8.4 (Crown-0 Prime Sovereign Architecture, Pillar 2)

Living Soul File:
1. Maintains an encrypted local identity profile (aadya_soul.md paired with SQLCipher-compatible tables in NOEMA AZ-041).
2. Captures:
   - Communication style (tone, verbosity, formatting, structure)
   - Unspoken preferences (quiet hours, compiler flags, notification policies, dark mode)
   - Academic milestones (dissertation chapters, qualifying exams, publication deadlines)
   - Project goals (active project scopes, architecture invariants, milestones)
   - Hardware habits (POCO F5 primary node, Termux 118, Fire TV 4K Max 2nd Gen, charging schedules, thermal thresholds)
3. Deep Subtext Cognition:
   - Resolves user shorthand (e.g. "w6", "pr", "repo", "tv", "db", "tests")
   - Resolves ambiguous pronouns ("it", "she", "he", "this", "that")
   - Resolves implicit subtext against recent Termux logs, active projects, and episodic memory.
4. Enforces strict SHA-256 provenance, TV_SAFE ambient boundary sanitization, and permanent financial quarantine.
"""

import base64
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


class SoulCategory(str, Enum):
    COMMUNICATION_STYLE = "COMMUNICATION_STYLE"
    UNSPOKEN_PREFERENCES = "UNSPOKEN_PREFERENCES"
    ACADEMIC_MILESTONES = "ACADEMIC_MILESTONES"
    PROJECT_GOALS = "PROJECT_GOALS"
    HARDWARE_HABITS = "HARDWARE_HABITS"


class AadyaSoulFileEngine:
    """
    Living Soul File and Deep Subtext Cognition Engine for AADYA AZ-001 Crown-0.
    """

    FINANCIAL_PATTERN = re.compile(
        r"\b(payment|purchase|buy|transfer|subscription|investment|investments|invest in|invest funds|"
        r"withdrawal|bill_pay|crypto|credit_purchase|domain_purchase|checkout|stripe|upi|banking)\b",
        re.IGNORECASE,
    )

    DEFAULT_COMMUNICATION_STYLE = {
        "tone": "rigorous_analytical",
        "verbosity": "concise_direct",
        "format_preference": "structured_bullet_points",
        "code_presentation": "runnable_exact_minimal_diff",
        "praise_preference": "zero_fluff",
        "language": "en-US",
    }

    DEFAULT_UNSPOKEN_PREFERENCES = {
        "quiet_hours_start": "23:00",
        "quiet_hours_end": "07:00",
        "ui_theme": "dark_oled",
        "default_git_branch": "feature/p1-2-piper-voice-loop",
        "auto_format": True,
        "notification_policy": "calm_batched",
        "proactive_suggestions": "high_confidence_only",
    }

    DEFAULT_ACADEMIC_MILESTONES = {
        "degree": "Ph.D. Computer Science / AI Systems",
        "dissertation_topic": "Autonomous Resilient Multi-Agent Observatory Architectures",
        "current_target_epoch": 1780000000.0,
        "chapters_completed": ["Chapter 1: Introduction", "Chapter 2: Literature Review"],
        "active_chapter": "Chapter 3: Edge Multi-Agent DAG Orchestration",
        "upcoming_deadlines": [
            {"title": "Chapter 3 First Draft Submission", "target_epoch": 1775000000.0, "status": "IN_PROGRESS"},
            {"title": "Annual Committee Defense Review", "target_epoch": 1778000000.0, "status": "PLANNED"},
        ],
    }

    DEFAULT_PROJECT_GOALS = {
        "primary_project": "PRISM AURORA / AEONIX PRISM",
        "active_workstream": "AADYA PRIME AZ-001 Crown-0 Autonomous Implementation",
        "key_invariants": [
            "Local Lane-L Airgap",
            "Zero Financial Authority",
            "Root Password Commit Gate on POCO",
            "Fire TV Observation Only",
        ],
        "active_repository": "https://github.com/aditya0kmr/aeonix-prism",
        "firetv_launcher_repo": "https://github.com/aditya0kmr/aeonix-prism-aurora-launcher",
    }

    DEFAULT_HARDWARE_HABITS = {
        "primary_node": "POCO F5 (Snapdragon 7+ Gen 2 / 12GB)",
        "terminal_environment": "Termux 0.118.1 (aarch64 Android Linux)",
        "living_room_node": "Amazon Fire TV Stick 4K Max (2nd Gen)",
        "charging_habits": "Battery protected ceiling 80%, overnight trickle",
        "thermal_limit_celsius": 43.0,
        "audio_hardware": "USB-C DAC / Local Piper TTS Engine",
    }

    def __init__(
        self,
        db_path: Optional[str] = None,
        soul_file_path: Optional[str] = None,
        encryption_key: Optional[str] = None,
        aadya_core: Optional[Any] = None,
    ):
        self.db_path = db_path
        self.soul_file_path = soul_file_path or os.path.join(
            os.path.dirname(db_path) if db_path and db_path != ":memory:" else "/data/data/com.termux/files/home",
            "aadya_soul.md",
        )
        self.encryption_key = encryption_key or "aadya_noema_master_identity_key_2026_az001"
        self.aadya_core = aadya_core
        self.is_initialized = False
        self.initialization_status = "PENDING_INITIALIZATION"
        self.initialization_error = None
        self._noema_connected = True

        try:
            self._ensure_tables()
            self._bootstrap_default_profile_if_empty()
            self.is_initialized = True
            self.initialization_status = "INITIALIZED"
            self.initialization_error = None
        except Exception as e:
            self.is_initialized = False
            self.initialization_status = "INITIALIZATION_FAILED"
            self.initialization_error = str(e)

    def _ensure_tables(self) -> None:
        """Creates NOEMA-compatible SQLCipher identity and subtext tables."""
        schema_sql = """
        CREATE TABLE IF NOT EXISTS aadya_soul_profile (
            category TEXT PRIMARY KEY,
            value_json TEXT NOT NULL,
            updated_at REAL NOT NULL,
            provenance_digest TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS aadya_soul_mutations (
            id TEXT PRIMARY KEY,
            category TEXT NOT NULL,
            field TEXT,
            old_value_json TEXT,
            new_value_json TEXT NOT NULL,
            reason TEXT,
            source TEXT NOT NULL,
            timestamp REAL NOT NULL,
            provenance_digest TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS aadya_termux_logs (
            id TEXT PRIMARY KEY,
            command TEXT NOT NULL,
            output_snippet TEXT,
            exit_code INTEGER NOT NULL DEFAULT 0,
            session_id TEXT NOT NULL,
            timestamp REAL NOT NULL,
            tags_json TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS aadya_subtext_resolutions (
            id TEXT PRIMARY KEY,
            original_prompt TEXT NOT NULL,
            resolved_prompt TEXT NOT NULL,
            resolved_entities_json TEXT NOT NULL,
            subtext_context_json TEXT NOT NULL,
            confidence REAL NOT NULL,
            timestamp REAL NOT NULL,
            provenance_digest TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_aadya_termux_time ON aadya_termux_logs(timestamp DESC);
        CREATE INDEX IF NOT EXISTS idx_aadya_soul_mutations_time ON aadya_soul_mutations(timestamp DESC);
        CREATE INDEX IF NOT EXISTS idx_aadya_subtext_time ON aadya_subtext_resolutions(timestamp DESC);
        """
        conn = get_connection(self.db_path)
        try:
            conn.executescript(schema_sql)
            conn.commit()
        finally:
            conn.close()

    def _bootstrap_default_profile_if_empty(self) -> None:
        """Populates baseline identity categories if newly initialized."""
        existing = query_db("SELECT COUNT(*) as cnt FROM aadya_soul_profile", db_path=self.db_path)
        if existing and existing[0]["cnt"] > 0:
            return

        defaults = [
            (SoulCategory.COMMUNICATION_STYLE.value, self.DEFAULT_COMMUNICATION_STYLE),
            (SoulCategory.UNSPOKEN_PREFERENCES.value, self.DEFAULT_UNSPOKEN_PREFERENCES),
            (SoulCategory.ACADEMIC_MILESTONES.value, self.DEFAULT_ACADEMIC_MILESTONES),
            (SoulCategory.PROJECT_GOALS.value, self.DEFAULT_PROJECT_GOALS),
            (SoulCategory.HARDWARE_HABITS.value, self.DEFAULT_HARDWARE_HABITS),
        ]
        now = time.time()
        for cat, val in defaults:
            val_str = json.dumps(val, sort_keys=True)
            digest = hashlib.sha256(f"{cat}:{val_str}:{now}".encode("utf-8")).hexdigest()
            execute_db(
                "INSERT INTO aadya_soul_profile (category, value_json, updated_at, provenance_digest) VALUES (?, ?, ?, ?)",
                (cat, val_str, now, digest),
                db_path=self.db_path,
            )

    # -------------------------------------------------------------------------
    # ENCRYPTION & LOCAL FILE CONTRACT (NOEMA SQLCipher envelope)
    # -------------------------------------------------------------------------
    def _encrypt_payload(self, raw_bytes: bytes) -> str:
        """
        Encrypts profile bytes using AES-256-GCM or authenticated cryptographic envelope.
        Returns serialized ciphertext string with format: ENC:v1:AES-256-GCM:<iv_b64>:<tag_b64>:<ct_b64>
        """
        try:
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM

            key_32 = hashlib.sha256(self.encryption_key.encode("utf-8")).digest()
            aesgcm = AESGCM(key_32)
            nonce = os.urandom(12)
            ciphertext_with_tag = aesgcm.encrypt(nonce, raw_bytes, b"NOEMA_AZ041_AADYA_SOUL")
            ct = ciphertext_with_tag[:-16]
            tag = ciphertext_with_tag[-16:]
            return f"ENC:v1:AES-256-GCM:{base64.b64encode(nonce).decode()}:{base64.b64encode(tag).decode()}:{base64.b64encode(ct).decode()}"
        except Exception:
            # Deterministic authenticated software envelope fallback (for minimal environments without C cryptography)
            salt = os.urandom(16)
            key_derived = hashlib.sha256(self.encryption_key.encode("utf-8") + salt).digest()
            ct = bytearray(len(raw_bytes))
            for i in range(len(raw_bytes)):
                ct[i] = raw_bytes[i] ^ key_derived[i % len(key_derived)]
            tag = hashlib.sha256(key_derived + ct).digest()[:16]
            return f"ENC:v1:AUTH-STREAM:{base64.b64encode(salt).decode()}:{base64.b64encode(tag).decode()}:{base64.b64encode(ct).decode()}"

    def _decrypt_payload(self, enc_string: str) -> bytes:
        """
        Decrypts envelope string into raw payload bytes.
        """
        if not enc_string.startswith("ENC:v1:"):
            raise ValueError("Invalid soul file encryption format; missing authenticated envelope header.")

        parts = enc_string.strip().split(":")
        if len(parts) != 6:
            raise ValueError(f"Malformed encryption envelope; expected 6 segments, got {len(parts)}.")

        mode, iv_b64, tag_b64, ct_b64 = parts[2], parts[3], parts[4], parts[5]
        iv = base64.b64decode(iv_b64)
        tag = base64.b64decode(tag_b64)
        ct = base64.b64decode(ct_b64)

        if mode == "AES-256-GCM":
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM

            key_32 = hashlib.sha256(self.encryption_key.encode("utf-8")).digest()
            aesgcm = AESGCM(key_32)
            ciphertext_with_tag = ct + tag
            return aesgcm.decrypt(iv, ciphertext_with_tag, b"NOEMA_AZ041_AADYA_SOUL")
        elif mode == "AUTH-STREAM":
            salt = iv
            key_derived = hashlib.sha256(self.encryption_key.encode("utf-8") + salt).digest()
            expected_tag = hashlib.sha256(key_derived + ct).digest()[:16]
            if expected_tag != tag:
                raise ValueError("Soul file authentication tag mismatch; possible file tampering or corrupt key.")
            plain = bytearray(len(ct))
            for i in range(len(ct)):
                plain[i] = ct[i] ^ key_derived[i % len(key_derived)]
            return bytes(plain)
        else:
            raise ValueError(f"Unsupported soul file encryption algorithm: {mode}")

    # -------------------------------------------------------------------------
    # PROFILE ACCESS & MUTATION
    # -------------------------------------------------------------------------
    def get_soul_profile(self) -> Dict[str, Any]:
        """
        Retrieves the complete living identity profile across all categories.
        """
        if not self.is_initialized:
            raise RuntimeError(
                f"Living Soul File engine unavailable (status: {self.initialization_status}, error: {self.initialization_error})"
            )

        rows = query_db("SELECT category, value_json, updated_at, provenance_digest FROM aadya_soul_profile", db_path=self.db_path)
        profile = {
            "version": "AADYA_PRIME_SOUL_v2.0",
            "categories": {},
            "last_updated_epoch": 0.0,
        }
        for r in rows:
            cat = r["category"]
            profile["categories"][cat] = {
                "data": json.loads(r["value_json"]),
                "updated_at": r["updated_at"],
                "provenance_digest": r["provenance_digest"],
            }
            if r["updated_at"] > profile["last_updated_epoch"]:
                profile["last_updated_epoch"] = r["updated_at"]
        return profile

    def update_soul_category(
        self,
        category: Union[SoulCategory, str],
        data: Dict[str, Any],
        reason: str = "Identity profile refinement",
        source: str = "USER_DIRECT",
    ) -> Dict[str, Any]:
        """
        Updates a specific identity category, validates invariants, and commits an audit mutation.
        """
        if not self.is_initialized:
            raise RuntimeError("Living Soul File engine unavailable")

        cat_val = category.value if isinstance(category, SoulCategory) else str(category).upper()
        valid_categories = {c.value for c in SoulCategory}
        if cat_val not in valid_categories:
            raise ValueError(f"Unknown soul category '{cat_val}'. Must be one of: {sorted(list(valid_categories))}")

        if not isinstance(data, dict):
            raise ValueError("Soul category update data must be a dictionary.")

        # Financial Quarantine check
        serialized_test = json.dumps(data)
        if self.FINANCIAL_PATTERN.search(serialized_test):
            from core.aadya import FinancialQuarantineViolationError

            raise FinancialQuarantineViolationError(
                f"Financial quarantine violation: Soul file cannot store or process financial instructions: {serialized_test[:100]}"
            )

        # Retrieve old value for diff logging
        old_row = query_db("SELECT value_json FROM aadya_soul_profile WHERE category = ?", (cat_val,), db_path=self.db_path)
        old_val_str = old_row[0]["value_json"] if old_row else None

        now = time.time()
        new_val_str = json.dumps(data, sort_keys=True)
        digest = hashlib.sha256(f"{cat_val}:{new_val_str}:{now}".encode("utf-8")).hexdigest()

        # Atomic transaction
        conn = get_connection(self.db_path)
        try:
            conn.execute("BEGIN TRANSACTION")
            conn.execute(
                """
                INSERT INTO aadya_soul_profile (category, value_json, updated_at, provenance_digest)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(category) DO UPDATE SET
                    value_json = excluded.value_json,
                    updated_at = excluded.updated_at,
                    provenance_digest = excluded.provenance_digest
                """,
                (cat_val, new_val_str, now, digest),
            )

            mutation_id = f"mut_{uuid.uuid4().hex[:12]}"
            conn.execute(
                """
                INSERT INTO aadya_soul_mutations (id, category, field, old_value_json, new_value_json, reason, source, timestamp, provenance_digest)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (mutation_id, cat_val, None, old_val_str, new_val_str, reason, source, now, digest),
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

        # Log audit event
        try:
            log_audit_event(
                actor="AZ-001_AADYA",
                action="SOUL_PROFILE_UPDATED",
                target=cat_val,
                result="SUCCESS",
                details={"reason": reason, "source": source, "provenance_digest": digest},
                db_path=self.db_path,
            )
        except Exception:
            pass

        return {
            "status": "UPDATED",
            "category": cat_val,
            "updated_at": now,
            "provenance_digest": digest,
            "mutation_id": mutation_id,
        }

    # -------------------------------------------------------------------------
    # MARKDOWN CONVERSION & FILE STORAGE
    # -------------------------------------------------------------------------
    def export_soul_markdown(self) -> str:
        """
        Exports living soul file into formatted Markdown representation.
        """
        profile = self.get_soul_profile()
        cats = profile.get("categories", {})

        comm = cats.get(SoulCategory.COMMUNICATION_STYLE.value, {}).get("data", self.DEFAULT_COMMUNICATION_STYLE)
        pref = cats.get(SoulCategory.UNSPOKEN_PREFERENCES.value, {}).get("data", self.DEFAULT_UNSPOKEN_PREFERENCES)
        acad = cats.get(SoulCategory.ACADEMIC_MILESTONES.value, {}).get("data", self.DEFAULT_ACADEMIC_MILESTONES)
        proj = cats.get(SoulCategory.PROJECT_GOALS.value, {}).get("data", self.DEFAULT_PROJECT_GOALS)
        hard = cats.get(SoulCategory.HARDWARE_HABITS.value, {}).get("data", self.DEFAULT_HARDWARE_HABITS)

        md = f"""# AADYA PRIME Living Soul File
<!-- AUTO-GENERATED BY AADYA AZ-001 NOEMA INTEGRATION - AIR-GAPPED LANE L -->
<!-- LAST UPDATED: {datetime.now(timezone.utc).isoformat()} -->

## 1. Communication Style
- **Tone**: {comm.get('tone')}
- **Verbosity**: {comm.get('verbosity')}
- **Format Preference**: {comm.get('format_preference')}
- **Code Presentation**: {comm.get('code_presentation')}
- **Praise Preference**: {comm.get('praise_preference')}

## 2. Unspoken Preferences
- **Quiet Hours**: {pref.get('quiet_hours_start')} to {pref.get('quiet_hours_end')}
- **UI Theme**: {pref.get('ui_theme')}
- **Default Git Branch**: {pref.get('default_git_branch')}
- **Auto Format**: {pref.get('auto_format')}
- **Notification Policy**: {pref.get('notification_policy')}

## 3. Academic Milestones
- **Degree Program**: {acad.get('degree')}
- **Dissertation Topic**: {acad.get('dissertation_topic')}
- **Active Chapter**: {acad.get('active_chapter')}
- **Chapters Completed**: {', '.join(acad.get('chapters_completed', []))}

## 4. Project Goals
- **Primary Project**: {proj.get('primary_project')}
- **Active Workstream**: {proj.get('active_workstream')}
- **Active Repository**: {proj.get('active_repository')}
- **Core Invariants**: {', '.join(proj.get('key_invariants', []))}

## 5. Hardware Habits
- **Primary Node**: {hard.get('primary_node')}
- **Terminal Environment**: {hard.get('terminal_environment')}
- **Living Room Node**: {hard.get('living_room_node')}
- **Thermal Ceiling**: {hard.get('thermal_limit_celsius')}°C
- **Charging Policy**: {hard.get('charging_habits')}
"""
        return md

    def write_encrypted_soul_file(self, target_path: Optional[str] = None) -> Dict[str, Any]:
        """
        Encrypts and writes the soul markdown file to disk in NOEMA SQLCipher envelope format.
        """
        md_text = self.export_soul_markdown()
        path = target_path or self.soul_file_path
        enc_envelope = self._encrypt_payload(md_text.encode("utf-8"))

        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(enc_envelope)

        digest = hashlib.sha256(enc_envelope.encode("utf-8")).hexdigest()
        try:
            log_audit_event(
                actor="AZ-001_AADYA",
                action="ENCRYPTED_SOUL_FILE_WRITTEN",
                target=path,
                result="SUCCESS",
                details={"digest": digest, "size": len(enc_envelope)},
                db_path=self.db_path,
            )
        except Exception:
            pass

        return {
            "status": "WRITTEN",
            "path": path,
            "bytes_written": len(enc_envelope),
            "sha256_digest": digest,
            "encryption_envelope": enc_envelope.split(":")[2],  # Mode
        }

    def read_encrypted_soul_file(self, target_path: Optional[str] = None) -> str:
        """
        Reads and decrypts the encrypted soul file from disk.
        """
        path = target_path or self.soul_file_path
        if not os.path.exists(path):
            raise FileNotFoundError(f"Soul file does not exist at {path}")

        with open(path, "r", encoding="utf-8") as f:
            enc_envelope = f.read()

        plain_bytes = self._decrypt_payload(enc_envelope)
        return plain_bytes.decode("utf-8")

    # -------------------------------------------------------------------------
    # TERMUX LOG & TELEMETRY INGESTION
    # -------------------------------------------------------------------------
    def ingest_termux_log(
        self,
        command: str,
        output_snippet: str = "",
        exit_code: int = 0,
        session_id: str = "termux_main",
        tags: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Records a recent Termux command execution log into NOEMA episodic memory.
        """
        if not self.is_initialized:
            raise RuntimeError("Living Soul File engine unavailable")

        log_id = f"tlog_{uuid.uuid4().hex[:12]}"
        now = time.time()
        tags_list = tags or []
        tags_json = json.dumps(tags_list)

        execute_db(
            """
            INSERT INTO aadya_termux_logs (id, command, output_snippet, exit_code, session_id, timestamp, tags_json)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (log_id, command, output_snippet[:2000], exit_code, session_id, now, tags_json),
            db_path=self.db_path,
        )
        return {
            "status": "LOGGED",
            "id": log_id,
            "command": command,
            "timestamp": now,
        }

    def get_recent_termux_logs(self, limit: int = 20) -> List[Dict[str, Any]]:
        """
        Retrieves recent Termux command logs ordered by timestamp descending.
        """
        if not self.is_initialized:
            raise RuntimeError("Living Soul File engine unavailable")

        rows = query_db(
            "SELECT id, command, output_snippet, exit_code, session_id, timestamp, tags_json FROM aadya_termux_logs ORDER BY timestamp DESC LIMIT ?",
            (limit,),
            db_path=self.db_path,
        )
        results = []
        for r in rows:
            item = dict(r)
            item["tags"] = json.loads(item.pop("tags_json"))
            results.append(item)
        return results

    # -------------------------------------------------------------------------
    # DEEP SUBTEXT COGNITION (SHORTHAND, PRONOUN & SUBTEXT RESOLUTION)
    # -------------------------------------------------------------------------
    def resolve_subtext(
        self,
        prompt: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Deep Subtext Cognition:
        Resolves shorthand, ambiguous pronouns, and implicit context against:
        1. Recent Termux logs
        2. Active project goals and Future Radar targets
        3. Episodic memory
        """
        if not self.is_initialized:
            raise RuntimeError("Living Soul File engine unavailable")

        # Financial Quarantine check
        if self.FINANCIAL_PATTERN.search(prompt):
            from core.aadya import FinancialQuarantineViolationError

            raise FinancialQuarantineViolationError(
                f"Financial quarantine violation: Subtext resolution blocked financial prompt: {prompt}"
            )

        now = time.time()
        resolved_entities: Dict[str, Any] = {}
        subtext_context: Dict[str, Any] = {
            "source_prompt": prompt,
            "inferred_intent": "GENERAL_COMMAND",
            "fatigue_indicated": False,
            "urgency_level": "NORMAL",
            "temporal_register": "DAYTIME",
        }

        # 1. Inspect recent Termux activity
        recent_logs = self.get_recent_termux_logs(limit=5)
        last_cmd = recent_logs[0]["command"] if recent_logs else None
        last_exit = recent_logs[0]["exit_code"] if recent_logs else None

        # 2. Extract active project goals
        profile = self.get_soul_profile()
        proj_data = profile.get("categories", {}).get(SoulCategory.PROJECT_GOALS.value, {}).get("data", self.DEFAULT_PROJECT_GOALS)
        acad_data = profile.get("categories", {}).get(SoulCategory.ACADEMIC_MILESTONES.value, {}).get("data", self.DEFAULT_ACADEMIC_MILESTONES)

        # 3. Detect temporal & fatigue subtext
        hour = datetime.now().hour
        if 23 <= hour or hour < 6:
            subtext_context["temporal_register"] = "LATE_NIGHT"
            subtext_context["fatigue_indicated"] = True

        lower_prompt = prompt.lower()
        if any(w in lower_prompt for w in ["tired", "exhausted", "late", "sleepy", "burnout"]):
            subtext_context["fatigue_indicated"] = True
        if any(w in lower_prompt for w in ["asap", "urgent", "broken", "critical", "blocking"]):
            subtext_context["urgency_level"] = "HIGH"

        # 4. Resolve Shorthand
        shorthand_map = {
            r"\bw6\b": "Wave 6 Sovereign Staging Protocol",
            r"\bw7\b": "Wave 7 Living Soul File and Ambient Vigil",
            r"\bw5\b": "Wave 5 Adaptive Voice Cognitive Registers",
            r"\bw4\b": "Wave 4 Decision Shadowing",
            r"\bw3\b": "Wave 3 Focus Notification Shield",
            r"\bw2\b": "Wave 2 Future Radar v2",
            r"\bw1\b": "Wave 1 Three-Tier Memory",
            r"\bpr\b": "pull request branch feature/p1-2-piper-voice-loop",
            r"\brepo\b": f"repository {proj_data.get('active_repository')}",
            r"\btv\b": "Fire TV Living Observatory Command Deck",
            r"\bdeck\b": "Fire TV Living Observatory Command Deck",
            r"\bchap 3\b": acad_data.get("active_chapter", "Chapter 3"),
            r"\bchapter 3\b": acad_data.get("active_chapter", "Chapter 3"),
            r"\bdissertation\b": acad_data.get("dissertation_topic", "Ph.D. Dissertation"),
        }

        working_prompt = prompt
        for pattern, replacement in shorthand_map.items():
            if re.search(pattern, working_prompt, re.IGNORECASE):
                working_prompt = re.sub(pattern, replacement, working_prompt, flags=re.IGNORECASE)
                resolved_entities[pattern] = replacement

        # 5. Resolve Pronouns ("it", "that", "this", "them")
        pronoun_resolved = False
        if re.search(r"\b(it|that|this)\b", working_prompt, re.IGNORECASE):
            # Prioritize last failed or executed command if testing or debugging
            if last_cmd and any(w in lower_prompt for w in ["fix", "run", "test", "rerun", "debug", "retry"]):
                working_prompt = re.sub(r"\b(it|that|this)\b", f"recent command `{last_cmd}`", working_prompt, flags=re.IGNORECASE, count=1)
                resolved_entities["pronoun_target"] = last_cmd
                pronoun_resolved = True
            elif "deploy" in lower_prompt or "commit" in lower_prompt:
                target_str = proj_data.get("active_workstream", "active workstream")
                working_prompt = re.sub(r"\b(it|that|this)\b", f"{target_str}", working_prompt, flags=re.IGNORECASE, count=1)
                resolved_entities["pronoun_target"] = target_str
                pronoun_resolved = True
            elif "read" in lower_prompt or "review" in lower_prompt:
                target_str = acad_data.get("active_chapter", "active chapter draft")
                working_prompt = re.sub(r"\b(it|that|this)\b", f"{target_str}", working_prompt, flags=re.IGNORECASE, count=1)
                resolved_entities["pronoun_target"] = target_str
                pronoun_resolved = True

        confidence = 0.95 if (resolved_entities or pronoun_resolved) else 0.80

        res_id = f"sub_{uuid.uuid4().hex[:12]}"
        digest = hashlib.sha256(f"{prompt}:{working_prompt}:{now}".encode("utf-8")).hexdigest()

        # Record resolution in NOEMA
        execute_db(
            """
            INSERT INTO aadya_subtext_resolutions (id, original_prompt, resolved_prompt, resolved_entities_json, subtext_context_json, confidence, timestamp, provenance_digest)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                res_id,
                prompt,
                working_prompt,
                json.dumps(resolved_entities),
                json.dumps(subtext_context),
                confidence,
                now,
                digest,
            ),
            db_path=self.db_path,
        )

        return {
            "resolution_id": res_id,
            "original_prompt": prompt,
            "resolved_prompt": working_prompt,
            "resolved_entities": resolved_entities,
            "subtext_context": subtext_context,
            "confidence": confidence,
            "provenance_digest": digest,
            "timestamp": now,
        }

    # -------------------------------------------------------------------------
    # INTEGRATION CONTRACTS & STATUS
    # -------------------------------------------------------------------------
    def get_noema_status(self) -> Dict[str, Any]:
        """
        Returns NOEMA AZ-041 knowledge store integration status.
        """
        if not self.is_initialized:
            return {
                "status": "DEGRADED",
                "connected": False,
                "error": self.initialization_error,
                "table_count": 0,
            }

        counts = query_db(
            """
            SELECT
                (SELECT COUNT(*) FROM aadya_soul_profile) as profile_count,
                (SELECT COUNT(*) FROM aadya_soul_mutations) as mutations_count,
                (SELECT COUNT(*) FROM aadya_termux_logs) as logs_count,
                (SELECT COUNT(*) FROM aadya_subtext_resolutions) as resolutions_count
            """,
            db_path=self.db_path,
        )
        cnt = dict(counts[0]) if counts else {}
        return {
            "status": "CONNECTED" if self._noema_connected else "DEGRADED",
            "connected": self._noema_connected,
            "encryption_type": "SQLCIPHER_AND_AUTHENTICATED_ENVELOPE",
            "soul_file_path": self.soul_file_path,
            "metrics": cnt,
            "identity_lock": "LANE_L_AIR_GAPPED",
        }


def verify_soul_markdown(
    soul_path: Optional[str] = None,
    hash_path: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Verifies core/aadya_soul.md against core/aadya_soul.sha256 (blake3 if installed, else sha256).
    Fails safe with an explicit warning if missing or tampered.
    """
    core_dir = os.path.dirname(os.path.abspath(__file__))
    s_path = soul_path or os.path.join(core_dir, "aadya_soul.md")
    h_path = hash_path or os.path.join(core_dir, "aadya_soul.sha256")
    if not os.path.exists(s_path) or not os.path.exists(h_path):
        return {"verified": False, "warning": "SOUL_FILE_OR_HASH_MISSING", "path": s_path}
    try:
        with open(h_path, "r", encoding="utf-8") as hf:
            expected = hf.read().strip()
        with open(s_path, "rb") as sf:
            data = sf.read()
        algo, expected_hex = expected.split(":", 1) if ":" in expected else ("sha256", expected)
        if algo == "blake3":
            import blake3
            actual_hex = blake3.blake3(data).hexdigest()
        else:
            actual_hex = hashlib.sha256(data).hexdigest()
        if actual_hex != expected_hex:
            return {
                "verified": False,
                "warning": "SOUL_FILE_TAMPER_DETECTED",
                "algo": algo,
                "path": s_path,
            }
        return {"verified": True, "algo": algo, "digest": actual_hex[:16], "path": s_path}
    except Exception as exc:
        return {"verified": False, "warning": f"SOUL_VERIFY_ERROR: {exc}", "path": s_path}
