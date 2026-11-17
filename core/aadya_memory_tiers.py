"""
AADYA PRIME Three-Tier Memory Engine (NOEMA Partitioning)
Governing Canon: Agents-That-Are-Important-1.pdf, Section 8.1 (Upgrade Pillar 1), Section 8.2

Partitions personal intelligence storage into:
1. Ephemeral Session Context: Live focus, immediate conversation context, TTL expiry, explicit clear.
2. Active Working Memory: Ongoing academic sprints, project tasks, active investigations, commitments.
3. Consolidated Core Identity: Long-term goals, recurring behavioral patterns, stable preferences, durable priorities.

Enforces:
- SHA-256 provenance tags and mutation audit trail.
- Immutable privacy guardrails: Local-only Lane L vault, TV-safe payload sanitization, no auto-leak to global NEXUS.
- Absolute financial quarantine: Blocks financial actions with FinancialQuarantineViolationError.
- Degraded state resilience when uninitialized or database errors occur.
"""

import hashlib
import json
import os
import re
import sqlite3
import time
import uuid
from enum import Enum
from typing import Any, Dict, List, Optional, Union

from core.db import execute_db, get_connection, log_audit_event, query_db


class MemoryTier(str, Enum):
    EPHEMERAL = "EPHEMERAL"
    ACTIVE_WORKING = "ACTIVE_WORKING"
    CONSOLIDATED_IDENTITY = "CONSOLIDATED_IDENTITY"


class MemoryStatus(str, Enum):
    ACTIVE = "ACTIVE"
    COMPLETED = "COMPLETED"
    ARCHIVED = "ARCHIVED"
    EXPIRED = "EXPIRED"


class AadyaMemoryTiersEngine:
    """
    Three-Tier Memory Architecture for AADYA AZ-001 Crown-0.
    Directly partitions personal memory in NOEMA (AZ-041) while upholding
    Lane-L local isolation and TV_SAFE presentation boundaries.
    """

    FINANCIAL_PATTERN = re.compile(
        r"\b(payment|purchase|buy|transfer|subscription|investment|investments|invest in|invest funds|"
        r"withdrawal|bill_pay|crypto|credit_purchase|domain_purchase|checkout|stripe|upi|banking)\b",
        re.IGNORECASE
    )

    def __init__(self, db_path: Optional[str] = None, aadya_core: Optional[Any] = None):
        self.db_path = db_path
        self.aadya_core = aadya_core
        self.is_initialized = False
        self.initialization_status = "PENDING_INITIALIZATION"
        self.initialization_error = None
        self._ensure_tables()

    def _ensure_tables(self) -> None:
        """
        Creates dedicated tables for 3-tier memory nodes and their mutation history.
        Fails cleanly into degraded status upon database errors.
        """
        try:
            execute_db("""
                CREATE TABLE IF NOT EXISTS aadya_memory_tiers (
                    id TEXT PRIMARY KEY,
                    tier TEXT NOT NULL CHECK (tier IN ('EPHEMERAL', 'ACTIVE_WORKING', 'CONSOLIDATED_IDENTITY')),
                    category TEXT NOT NULL,
                    title TEXT NOT NULL,
                    content_json TEXT NOT NULL,
                    provenance_tag TEXT NOT NULL,
                    payload_digest TEXT NOT NULL,
                    ttl_seconds REAL,
                    expires_at REAL,
                    status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'COMPLETED', 'ARCHIVED', 'EXPIRED')),
                    is_tv_safe INTEGER NOT NULL DEFAULT 0,
                    is_global_nexus INTEGER NOT NULL DEFAULT 0,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                );
            """, db_path=self.db_path)

            execute_db("""
                CREATE TABLE IF NOT EXISTS aadya_memory_tier_mutations (
                    id TEXT PRIMARY KEY,
                    memory_id TEXT NOT NULL,
                    mutation_type TEXT NOT NULL CHECK (mutation_type IN ('CREATE', 'UPDATE', 'STATUS_CHANGE', 'CLEAR', 'PRUNE', 'MERGE')),
                    actor TEXT NOT NULL DEFAULT 'AZ-001_AADYA',
                    prior_digest TEXT,
                    new_digest TEXT NOT NULL,
                    provenance_tag TEXT NOT NULL,
                    details_json TEXT NOT NULL,
                    timestamp REAL NOT NULL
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
                    action="MEMORY_TIERS_DATABASE_INITIALIZATION_FAILED",
                    target="aadya_memory_tiers_tables",
                    result="DEGRADED",
                    details={"error": str(e)},
                    db_path=self.db_path
                )
            except Exception:
                pass
            raise

    def _check_health(self) -> None:
        if not self.is_initialized:
            raise RuntimeError(f"AadyaMemoryTiersEngine is in degraded state: {self.initialization_error}")

    def _assert_financial_quarantine(self, title: str, content: Any) -> None:
        """
        Enforces immutable financial quarantine on memory writes.
        Prevents injection of financial execution parameters into personal memory.
        """
        text_repr = f"{title} {json.dumps(content) if isinstance(content, (dict, list)) else str(content)}"
        match = self.FINANCIAL_PATTERN.search(text_repr)
        if match:
            matched_kw = match.group(0)
            try:
                from core.aadya import FinancialQuarantineViolationError
            except ImportError:
                class FinancialQuarantineViolationError(PermissionError):
                    pass
            raise FinancialQuarantineViolationError(
                f"Financial quarantine violation: keyword '{matched_kw}' detected in memory payload. "
                "AADYA strictly prohibits financial execution records."
            )

    def _compute_digest(self, content: Any) -> str:
        canonical = json.dumps(content, sort_keys=True) if isinstance(content, (dict, list)) else str(content)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    # -------------------------------------------------------------------------
    # Tier 1: Ephemeral Session Context
    # -------------------------------------------------------------------------
    def write_ephemeral(
        self,
        title: str,
        content: Dict[str, Any],
        ttl_seconds: float = 3600.0,
        provenance_tag: str = "[Source: Session Context]",
        is_tv_safe: bool = False
    ) -> Dict[str, Any]:
        """
        Writes ephemeral session context (e.g., active focus item, conversational turn).
        Enforces TTL-based expiry and local privacy.
        """
        self._check_health()
        self._assert_financial_quarantine(title, content)

        now = time.time()
        node_id = f"mem_ephem_{uuid.uuid4().hex[:12]}"
        digest = self._compute_digest(content)
        expires_at = now + ttl_seconds if ttl_seconds > 0 else None

        execute_db("""
            INSERT INTO aadya_memory_tiers (
                id, tier, category, title, content_json, provenance_tag, payload_digest,
                ttl_seconds, expires_at, status, is_tv_safe, is_global_nexus, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, 0, ?, ?);
        """, (
            node_id, MemoryTier.EPHEMERAL.value, "session_context", title,
            json.dumps(content, sort_keys=True), provenance_tag, digest,
            ttl_seconds, expires_at, 1 if is_tv_safe else 0, now, now
        ), db_path=self.db_path)

        # Mutation record
        mutation_id = f"mut_{uuid.uuid4().hex[:12]}"
        execute_db("""
            INSERT INTO aadya_memory_tier_mutations (
                id, memory_id, mutation_type, actor, prior_digest, new_digest,
                provenance_tag, details_json, timestamp
            ) VALUES (?, ?, 'CREATE', 'AZ-001_AADYA', NULL, ?, ?, ?, ?);
        """, (
            mutation_id, node_id, digest, provenance_tag,
            json.dumps({"tier": MemoryTier.EPHEMERAL.value, "title": title}), now
        ), db_path=self.db_path)

        log_audit_event(
            actor="AZ-001_AADYA",
            action="EPHEMERAL_MEMORY_CREATED",
            target=node_id,
            result="SUCCESS",
            details={"title": title, "digest": digest, "ttl_seconds": ttl_seconds},
            db_path=self.db_path
        )

        return {
            "id": node_id,
            "tier": MemoryTier.EPHEMERAL.value,
            "title": title,
            "content": content,
            "digest": digest,
            "provenance_tag": provenance_tag,
            "ttl_seconds": ttl_seconds,
            "expires_at": expires_at,
            "status": "ACTIVE",
            "is_tv_safe": is_tv_safe,
            "created_at": now
        }

    def get_ephemeral(self, memory_id: str, include_expired: bool = False) -> Optional[Dict[str, Any]]:
        """
        Retrieves ephemeral item. Automatically marks and suppresses expired entries.
        """
        self._check_health()
        rows = query_db("""
            SELECT * FROM aadya_memory_tiers WHERE id = ? AND tier = 'EPHEMERAL';
        """, (memory_id,), db_path=self.db_path)

        if not rows:
            return None

        row = rows[0]
        now = time.time()
        if row["expires_at"] and now > row["expires_at"] and row["status"] != MemoryStatus.EXPIRED.value:
            execute_db("""
                UPDATE aadya_memory_tiers SET status = 'EXPIRED', updated_at = ? WHERE id = ?;
            """, (now, memory_id), db_path=self.db_path)
            row = dict(row)
            row["status"] = MemoryStatus.EXPIRED.value

        if row["status"] == MemoryStatus.EXPIRED.value and not include_expired:
            return None

        return {
            "id": row["id"],
            "tier": row["tier"],
            "title": row["title"],
            "content": json.loads(row["content_json"]),
            "digest": row["payload_digest"],
            "provenance_tag": row["provenance_tag"],
            "expires_at": row["expires_at"],
            "status": row["status"],
            "is_tv_safe": bool(row["is_tv_safe"])
        }

    def clear_ephemeral(self, provenance_tag: str = "[Action: Explicit Session Clear]") -> int:
        """
        Explicitly clears all active ephemeral session context (e.g., upon user logout or session reset).
        Records audit and mutation provenance.
        """
        self._check_health()
        now = time.time()
        rows = query_db("""
            SELECT id, payload_digest FROM aadya_memory_tiers
            WHERE tier = 'EPHEMERAL' AND status = 'ACTIVE';
        """, db_path=self.db_path)

        if not rows:
            return 0

        cleared_count = len(rows)
        execute_db("""
            UPDATE aadya_memory_tiers
            SET status = 'EXPIRED', updated_at = ?
            WHERE tier = 'EPHEMERAL' AND status = 'ACTIVE';
        """, (now,), db_path=self.db_path)

        for row in rows:
            mut_id = f"mut_clr_{uuid.uuid4().hex[:12]}"
            execute_db("""
                INSERT INTO aadya_memory_tier_mutations (
                    id, memory_id, mutation_type, actor, prior_digest, new_digest,
                    provenance_tag, details_json, timestamp
                ) VALUES (?, ?, 'CLEAR', 'AZ-001_AADYA', ?, 'CLEARED_SESSION', ?, ?, ?);
            """, (
                mut_id, row["id"], row["payload_digest"], provenance_tag,
                json.dumps({"action": "clear_ephemeral"}), now
            ), db_path=self.db_path)

        log_audit_event(
            actor="AZ-001_AADYA",
            action="EPHEMERAL_MEMORY_CLEARED",
            target="tier_ephemeral",
            result="SUCCESS",
            details={"cleared_count": cleared_count, "provenance_tag": provenance_tag},
            db_path=self.db_path
        )
        return cleared_count

    # -------------------------------------------------------------------------
    # Tier 2: Active Working Memory
    # -------------------------------------------------------------------------
    def write_active_working(
        self,
        title: str,
        category: str,
        content: Dict[str, Any],
        provenance_tag: str = "[Source: Active Sprint]",
        is_tv_safe: bool = True
    ) -> Dict[str, Any]:
        """
        Writes active working memory items: academic sprints, project tasks,
        active investigations, current commitments.
        """
        self._check_health()
        self._assert_financial_quarantine(title, content)

        now = time.time()
        node_id = f"mem_work_{uuid.uuid4().hex[:12]}"
        digest = self._compute_digest(content)

        execute_db("""
            INSERT INTO aadya_memory_tiers (
                id, tier, category, title, content_json, provenance_tag, payload_digest,
                ttl_seconds, expires_at, status, is_tv_safe, is_global_nexus, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, NULL, NULL, 'ACTIVE', ?, 0, ?, ?);
        """, (
            node_id, MemoryTier.ACTIVE_WORKING.value, category, title,
            json.dumps(content, sort_keys=True), provenance_tag, digest,
            1 if is_tv_safe else 0, now, now
        ), db_path=self.db_path)

        mut_id = f"mut_wrk_{uuid.uuid4().hex[:12]}"
        execute_db("""
            INSERT INTO aadya_memory_tier_mutations (
                id, memory_id, mutation_type, actor, prior_digest, new_digest,
                provenance_tag, details_json, timestamp
            ) VALUES (?, ?, 'CREATE', 'AZ-001_AADYA', NULL, ?, ?, ?, ?);
        """, (
            mut_id, node_id, digest, provenance_tag,
            json.dumps({"tier": MemoryTier.ACTIVE_WORKING.value, "category": category, "title": title}), now
        ), db_path=self.db_path)

        log_audit_event(
            actor="AZ-001_AADYA",
            action="ACTIVE_WORKING_MEMORY_CREATED",
            target=node_id,
            result="SUCCESS",
            details={"title": title, "category": category, "digest": digest},
            db_path=self.db_path
        )

        return {
            "id": node_id,
            "tier": MemoryTier.ACTIVE_WORKING.value,
            "category": category,
            "title": title,
            "content": content,
            "digest": digest,
            "provenance_tag": provenance_tag,
            "status": "ACTIVE",
            "is_tv_safe": is_tv_safe,
            "created_at": now
        }

    def transition_active_working(
        self,
        memory_id: str,
        new_status: str,
        reason: str = "",
        provenance_tag: str = "[Action: Sprint Transition]"
    ) -> Dict[str, Any]:
        """
        Transitions active working memory items to COMPLETED or ARCHIVED.
        """
        self._check_health()
        if new_status not in (MemoryStatus.COMPLETED.value, MemoryStatus.ARCHIVED.value):
            raise ValueError(f"Invalid transition status: {new_status}. Expected COMPLETED or ARCHIVED.")

        rows = query_db("""
            SELECT * FROM aadya_memory_tiers WHERE id = ? AND tier = 'ACTIVE_WORKING';
        """, (memory_id,), db_path=self.db_path)

        if not rows:
            raise KeyError(f"Active working memory not found: {memory_id}")

        row = rows[0]
        now = time.time()
        prior_digest = row["payload_digest"]

        execute_db("""
            UPDATE aadya_memory_tiers
            SET status = ?, updated_at = ?
            WHERE id = ?;
        """, (new_status, now, memory_id), db_path=self.db_path)

        mut_id = f"mut_trn_{uuid.uuid4().hex[:12]}"
        execute_db("""
            INSERT INTO aadya_memory_tier_mutations (
                id, memory_id, mutation_type, actor, prior_digest, new_digest,
                provenance_tag, details_json, timestamp
            ) VALUES (?, ?, 'STATUS_CHANGE', 'AZ-001_AADYA', ?, ?, ?, ?, ?);
        """, (
            mut_id, memory_id, prior_digest, prior_digest, provenance_tag,
            json.dumps({"prior_status": row["status"], "new_status": new_status, "reason": reason}), now
        ), db_path=self.db_path)

        log_audit_event(
            actor="AZ-001_AADYA",
            action="ACTIVE_WORKING_TRANSITIONED",
            target=memory_id,
            result="SUCCESS",
            details={"prior_status": row["status"], "new_status": new_status, "reason": reason},
            db_path=self.db_path
        )

        return {
            "id": memory_id,
            "tier": MemoryTier.ACTIVE_WORKING.value,
            "status": new_status,
            "reason": reason,
            "updated_at": now
        }

    def list_active_working(self, category: Optional[str] = None, include_completed: bool = False) -> List[Dict[str, Any]]:
        self._check_health()
        query = "SELECT * FROM aadya_memory_tiers WHERE tier = 'ACTIVE_WORKING'"
        params: List[Any] = []

        if not include_completed:
            query += " AND status = 'ACTIVE'"

        if category:
            query += " AND category = ?"
            params.append(category)

        query += " ORDER BY created_at DESC"
        rows = query_db(query, tuple(params), db_path=self.db_path)

        results = []
        for r in rows:
            results.append({
                "id": r["id"],
                "tier": r["tier"],
                "category": r["category"],
                "title": r["title"],
                "content": json.loads(r["content_json"]),
                "digest": r["payload_digest"],
                "provenance_tag": r["provenance_tag"],
                "status": r["status"],
                "is_tv_safe": bool(r["is_tv_safe"]),
                "created_at": r["created_at"],
                "updated_at": r["updated_at"]
            })
        return results

    # -------------------------------------------------------------------------
    # Tier 3: Consolidated Core Identity
    # -------------------------------------------------------------------------
    def write_consolidated_identity(
        self,
        title: str,
        category: str,
        content: Dict[str, Any],
        provenance_tag: str = "[Source: Core Identity]",
        is_tv_safe: bool = False
    ) -> Dict[str, Any]:
        """
        Writes consolidated core identity items: long-term goals, recurring
        behavioral patterns, stable preferences, durable priorities.
        Stored persistently with full mutation lineage.
        """
        self._check_health()
        self._assert_financial_quarantine(title, content)

        now = time.time()
        node_id = f"mem_core_{uuid.uuid4().hex[:12]}"
        digest = self._compute_digest(content)

        execute_db("""
            INSERT INTO aadya_memory_tiers (
                id, tier, category, title, content_json, provenance_tag, payload_digest,
                ttl_seconds, expires_at, status, is_tv_safe, is_global_nexus, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, NULL, NULL, 'ACTIVE', ?, 0, ?, ?);
        """, (
            node_id, MemoryTier.CONSOLIDATED_IDENTITY.value, category, title,
            json.dumps(content, sort_keys=True), provenance_tag, digest,
            1 if is_tv_safe else 0, now, now
        ), db_path=self.db_path)

        mut_id = f"mut_core_{uuid.uuid4().hex[:12]}"
        execute_db("""
            INSERT INTO aadya_memory_tier_mutations (
                id, memory_id, mutation_type, actor, prior_digest, new_digest,
                provenance_tag, details_json, timestamp
            ) VALUES (?, ?, 'CREATE', 'AZ-001_AADYA', NULL, ?, ?, ?, ?);
        """, (
            mut_id, node_id, digest, provenance_tag,
            json.dumps({"tier": MemoryTier.CONSOLIDATED_IDENTITY.value, "category": category, "title": title}), now
        ), db_path=self.db_path)

        log_audit_event(
            actor="AZ-001_AADYA",
            action="CORE_IDENTITY_MEMORY_CREATED",
            target=node_id,
            result="SUCCESS",
            details={"title": title, "category": category, "digest": digest},
            db_path=self.db_path
        )

        return {
            "id": node_id,
            "tier": MemoryTier.CONSOLIDATED_IDENTITY.value,
            "category": category,
            "title": title,
            "content": content,
            "digest": digest,
            "provenance_tag": provenance_tag,
            "status": "ACTIVE",
            "is_tv_safe": is_tv_safe,
            "created_at": now
        }

    def list_consolidated_identity(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        self._check_health()
        query = "SELECT * FROM aadya_memory_tiers WHERE tier = 'CONSOLIDATED_IDENTITY' AND status = 'ACTIVE'"
        params: List[Any] = []
        if category:
            query += " AND category = ?"
            params.append(category)

        query += " ORDER BY created_at DESC"
        rows = query_db(query, tuple(params), db_path=self.db_path)

        results = []
        for r in rows:
            results.append({
                "id": r["id"],
                "tier": r["tier"],
                "category": r["category"],
                "title": r["title"],
                "content": json.loads(r["content_json"]),
                "digest": r["payload_digest"],
                "provenance_tag": r["provenance_tag"],
                "status": r["status"],
                "is_tv_safe": bool(r["is_tv_safe"]),
                "created_at": r["created_at"]
            })
        return results

    # -------------------------------------------------------------------------
    # Sanitization & Privacy Boundaries
    # -------------------------------------------------------------------------
    def sanitize_for_tv_export(self, item_or_list: Union[Dict[str, Any], List[Dict[str, Any]]]) -> Any:
        """
        Enforces strict TV_SAFE boundary:
        Strips private notes, raw conversational turns, and internal tokens.
        Exposes only title, category, and approved public summary fields.
        """
        def _clean_node(node: Dict[str, Any]) -> Optional[Dict[str, Any]]:
            # If explicit TV-safe flag is False, sanitize to high-level label or omit private content
            if not node.get("is_tv_safe", False):
                return {
                    "id": node.get("id"),
                    "title": node.get("title"),
                    "tier": node.get("tier"),
                    "category": node.get("category", "general"),
                    "status": node.get("status"),
                    "tv_presentation": "RESTRICTED_TV_SAFE_LABEL_ONLY"
                }
            
            content = node.get("content", {})
            safe_content = {}
            if isinstance(content, dict):
                # Omit private fields
                for k, v in content.items():
                    if k in ("private_notes", "pii", "credentials", "internal_thoughts"):
                        continue
                    safe_content[k] = v
            else:
                safe_content = {"summary": str(content)}

            return {
                "id": node.get("id"),
                "title": node.get("title"),
                "tier": node.get("tier"),
                "category": node.get("category", "general"),
                "status": node.get("status"),
                "content": safe_content,
                "tv_presentation": "TV_SAFE"
            }

        if isinstance(item_or_list, list):
            return [_clean_node(x) for x in item_or_list if x is not None]
        return _clean_node(item_or_list)

    def get_memory_status(self) -> Dict[str, Any]:
        """Returns counts and storage telemetry across all 3 tiers."""
        self._check_health()
        rows = query_db("""
            SELECT tier, status, COUNT(*) as cnt
            FROM aadya_memory_tiers
            GROUP BY tier, status;
        """, db_path=self.db_path)

        breakdown = {
            "EPHEMERAL": {"ACTIVE": 0, "EXPIRED": 0},
            "ACTIVE_WORKING": {"ACTIVE": 0, "COMPLETED": 0, "ARCHIVED": 0},
            "CONSOLIDATED_IDENTITY": {"ACTIVE": 0, "ARCHIVED": 0}
        }
        total_count = 0
        for r in rows:
            tier = r["tier"]
            status = r["status"]
            cnt = r["cnt"]
            total_count += cnt
            if tier in breakdown:
                breakdown[tier][status] = cnt

        return {
            "total_nodes": total_count,
            "breakdown": breakdown,
            "initialization_status": self.initialization_status
        }
