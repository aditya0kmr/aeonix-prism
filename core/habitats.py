"""
Pilot 3-Zone Habitat & Specialist Read-Only Backends (AZ-001, AZ-005, AZ-006, AZ-023).
Returns real SQLite / git state; marks unavailable metrics explicitly as 'UNKNOWN'.
"""

import os
import subprocess
from typing import Any, Dict, List, Optional

from aeonix.core.db import query_db

PILOT_HABITATS: Dict[str, Dict[str, Any]] = {
    "AZ-001": {
        "agent_id": "AZ-001",
        "name": "AADYA",
        "habitat_title": "Central Intelligence Residence",
        "endpoint": "/api/mesh/state",
        "zones": ["PRESENCE", "WORK", "INFORMATION"],
    },
    "AZ-005": {
        "agent_id": "AZ-005",
        "name": "ANALYST",
        "habitat_title": "Evidence Laboratory",
        "endpoint": "/api/mesh/analyst/evidence",
        "zones": ["PRESENCE", "WORK", "INFORMATION"],
    },
    "AZ-006": {
        "agent_id": "AZ-006",
        "name": "ARCHIVIST",
        "habitat_title": "Memory Archive",
        "endpoint": "/api/mesh/archivist/search",
        "zones": ["PRESENCE", "WORK", "INFORMATION"],
    },
    "AZ-023": {
        "agent_id": "AZ-023",
        "name": "FORGE",
        "habitat_title": "Engineering Workshop",
        "endpoint": "/api/mesh/forge/status",
        "zones": ["PRESENCE", "WORK", "INFORMATION"],
    },
}


def get_habitat_spec(agent_id: str) -> Optional[Dict[str, Any]]:
    return PILOT_HABITATS.get((agent_id or "").strip().upper())


def get_analyst_evidence(db_path: Optional[str] = None) -> Dict[str, Any]:
    try:
        cases = query_db("SELECT id, title, status FROM cases ORDER BY id DESC LIMIT 10;", db_path=db_path)
        ev = query_db("SELECT id, case_id, source, sha256_hash FROM evidence ORDER BY id DESC LIMIT 10;", db_path=db_path)
        return {
            "agent_id": "AZ-005",
            "status": "AVAILABLE",
            "case_count": len(cases),
            "evidence_count": len(ev),
            "cases": [{"id": r[0], "title": r[1], "status": r[2]} for r in cases],
            "evidence": [{"id": r[0], "case_id": r[1], "source": r[2], "sha256": r[3]} for r in ev],
        }
    except Exception:
        return {
            "agent_id": "AZ-005",
            "status": "UNKNOWN",
            "case_count": "UNKNOWN",
            "evidence_count": "UNKNOWN",
            "cases": [],
            "evidence": [],
        }


def search_archivist_memories(query: str = "", db_path: Optional[str] = None) -> Dict[str, Any]:
    q = (query or "").strip()
    try:
        if q:
            rows = query_db(
                "SELECT id, category, content, created_at FROM memories WHERE content LIKE ? ORDER BY id DESC LIMIT 15;",
                (f"%{q}%",),
                db_path=db_path,
            )
        else:
            rows = query_db(
                "SELECT id, category, content, created_at FROM memories ORDER BY id DESC LIMIT 15;",
                db_path=db_path,
            )
        return {
            "agent_id": "AZ-006",
            "status": "AVAILABLE",
            "query": q,
            "count": len(rows),
            "memories": [
                {"id": r[0], "category": r[1], "content": str(r[2])[:200], "created_at": r[3]}
                for r in rows
            ],
        }
    except Exception:
        return {
            "agent_id": "AZ-006",
            "status": "UNKNOWN",
            "query": q,
            "count": "UNKNOWN",
            "memories": [],
        }


def get_forge_status(repo_dir: Optional[str] = None) -> Dict[str, Any]:
    target = repo_dir or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    try:
        st = subprocess.run(
            ["git", "status", "-sb"],
            cwd=target,
            capture_output=True,
            text=True,
            timeout=3,
        )
        lg = subprocess.run(
            ["git", "log", "-n", "3", "--oneline"],
            cwd=target,
            capture_output=True,
            text=True,
            timeout=3,
        )
        if st.returncode != 0 or lg.returncode != 0:
            raise RuntimeError("git failed")
        lines = st.stdout.strip().splitlines()
        return {
            "agent_id": "AZ-023",
            "status": "AVAILABLE",
            "branch": lines[0] if lines else "UNKNOWN",
            "dirty_files": max(0, len(lines) - 1),
            "recent_commits": lg.stdout.strip().splitlines(),
        }
    except Exception:
        return {
            "agent_id": "AZ-023",
            "status": "UNKNOWN",
            "branch": "UNKNOWN",
            "dirty_files": "UNKNOWN",
            "recent_commits": [],
        }
