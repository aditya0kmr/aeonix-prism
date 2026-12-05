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
    "AZ-056": {
        "agent_id": "AZ-056",
        "name": "SENTINEL",
        "habitat_title": "Security Chamber",
        "endpoint": "/api/mesh/sentinel/chamber",
        "zones": ["PRESENCE", "WORK", "INFORMATION"],
    },
    "AZ-037": {
        "agent_id": "AZ-037",
        "name": "NAVIGATOR",
        "habitat_title": "Mission Control",
        "endpoint": "/api/mesh/navigator/missions",
        "zones": ["PRESENCE", "WORK", "INFORMATION"],
    },
    "AZ-015": {
        "agent_id": "AZ-015",
        "name": "CHRONOS",
        "habitat_title": "Temporal Observatory",
        "endpoint": "/api/mesh/chronos/timeline",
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


def get_sentinel_chamber(db_path: Optional[str] = None) -> Dict[str, Any]:
    try:
        audits = query_db(
            "SELECT id, actor, action, result, timestamp FROM audit_log ORDER BY id DESC LIMIT 10;",
            db_path=db_path,
        )
        pending = query_db(
            "SELECT id, action_type, target, risk_level FROM sentinel_requests WHERE UPPER(status)='PENDING' ORDER BY created_at DESC LIMIT 10;",
            db_path=db_path,
        )
        return {
            "agent_id": "AZ-056",
            "status": "AVAILABLE",
            "finance_lock": "ACTIVE",
            "privacy_gate": "ACTIVE",
            "pending_count": len(pending),
            "pending": [
                {"id": r[0], "action_type": r[1], "target": r[2], "risk_level": r[3]}
                for r in pending
            ],
            "audit_count": len(audits),
            "audits": [
                {"id": r[0], "actor": r[1], "action": r[2], "result": r[3], "ts": r[4]}
                for r in audits
            ],
        }
    except Exception:
        return {
            "agent_id": "AZ-056",
            "status": "UNKNOWN",
            "finance_lock": "ACTIVE",
            "privacy_gate": "ACTIVE",
            "pending_count": "UNKNOWN",
            "pending": [],
            "audit_count": "UNKNOWN",
            "audits": [],
        }


def get_navigator_missions(db_path: Optional[str] = None) -> Dict[str, Any]:
    try:
        rows = query_db(
            "SELECT id, title, status, created_at FROM missions ORDER BY created_at DESC LIMIT 15;",
            db_path=db_path,
        )
        return {
            "agent_id": "AZ-037",
            "status": "AVAILABLE" if rows else "UNKNOWN",
            "mission_count": len(rows),
            "missions": [
                {"id": r[0], "title": r[1], "status": r[2], "created_at": r[3]}
                for r in rows
            ],
        }
    except Exception:
        return {
            "agent_id": "AZ-037",
            "status": "UNKNOWN",
            "mission_count": "UNKNOWN",
            "missions": [],
        }


def get_chronos_timeline(db_path: Optional[str] = None) -> Dict[str, Any]:
    tasks_count: Any = "UNKNOWN"
    events_count: Any = "UNKNOWN"
    latest_backup = "UNKNOWN"
    try:
        t_rows = query_db("SELECT id, title, status FROM tasks ORDER BY id DESC LIMIT 10;", db_path=db_path)
        tasks_count = len(t_rows)
    except Exception:
        pass
    try:
        e_rows = query_db("SELECT id, event_type, created_at FROM events ORDER BY id DESC LIMIT 10;", db_path=db_path)
        events_count = len(e_rows)
    except Exception:
        pass
    try:
        bkp_dir = os.path.expanduser("~/.aeonix/backups")
        if os.path.isdir(bkp_dir):
            files = sorted(os.listdir(bkp_dir))
            if files:
                latest_backup = files[-1]
    except Exception:
        pass
    return {
        "agent_id": "AZ-015",
        "status": "AVAILABLE" if tasks_count != "UNKNOWN" or events_count != "UNKNOWN" else "UNKNOWN",
        "tasks_count": tasks_count,
        "events_count": events_count,
        "latest_backup": latest_backup,
    }
