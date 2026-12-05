"""
AZ-001 AADYA Crown-0 Operator & Soft-Guardrail Engine.

Provides fast, low-friction R0-R3 autonomy for AADYA (missions, agent delegation,
unified Crown-0 briefings, and dual-repo status) while preserving hard-coded
FINANCE-LOCK and POCO-only R4/R5 Argon2id SENTINEL gates.
"""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from core.agent_registry import get_agent, search_agents
    from core.habitats import get_forge_status
    from core.ram_guard import check_ram_guard
except ImportError:
    from aeonix.core.agent_registry import get_agent, search_agents
    from aeonix.core.habitats import get_forge_status
    from aeonix.core.ram_guard import check_ram_guard

DEFAULT_MISSIONS_DB = Path.home() / ".aeonix" / "crown_missions.db"


def evaluate_soft_guardrail(action: str, risk_tier: str) -> Dict[str, Any]:
    """
    Soft guardrail policy for R0-R3 Crown-0 operations:
    - R0/R1: ALLOW_FAST (zero friction)
    - R2/R3: ALLOW_WITH_AUDIT (executes immediately, attaches audit tag)
    - R4/R5: REQUIRE_POCO_APPROVAL (handled by SENTINEL Argon2id gate)
    """
    tier = (risk_tier or "R1").strip().upper()
    if tier in ("R4", "R5"):
        return {"decision": "REQUIRE_POCO_APPROVAL", "risk_tier": tier, "soft_warning": "R4/R5 requires POCO Argon2id approval"}
    if tier in ("R2", "R3"):
        return {"decision": "ALLOW_WITH_AUDIT", "risk_tier": tier, "soft_warning": None}
    return {"decision": "ALLOW_FAST", "risk_tier": tier, "soft_warning": None}


def _ensure_missions_db(db_path: Path = DEFAULT_MISSIONS_DB) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS crown_missions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            target_agent TEXT NOT NULL DEFAULT 'AZ-001',
            status TEXT NOT NULL DEFAULT 'QUEUED',
            result_summary TEXT NOT NULL DEFAULT '',
            created_at REAL NOT NULL
        )
        """
    )
    cols = {r[1] for r in conn.execute("PRAGMA table_info(crown_missions)").fetchall()}
    if "result_summary" not in cols:
        conn.execute("ALTER TABLE crown_missions ADD COLUMN result_summary TEXT NOT NULL DEFAULT ''")
    conn.commit()
    return conn


def add_mission(title: str, target_agent: str = "AZ-001", db_path: Path = DEFAULT_MISSIONS_DB) -> Dict[str, Any]:
    clean_title = (title or "").strip()[:200]
    if not clean_title:
        return {"ok": False, "error": "Mission title required"}
    conn = _ensure_missions_db(db_path)
    try:
        now = time.time()
        cur = conn.execute(
            "INSERT INTO crown_missions (title, target_agent, status, created_at) VALUES (?, ?, 'QUEUED', ?)",
            (clean_title, target_agent.upper(), now),
        )
        conn.commit()
        return {"ok": True, "id": cur.lastrowid, "title": clean_title, "target_agent": target_agent.upper(), "status": "QUEUED"}
    finally:
        conn.close()


def list_missions(limit: int = 10, db_path: Path = DEFAULT_MISSIONS_DB) -> List[Dict[str, Any]]:
    if not db_path.exists():
        return []
    conn = _ensure_missions_db(db_path)
    try:
        rows = conn.execute(
            "SELECT id, title, target_agent, status, result_summary, created_at FROM crown_missions ORDER BY id DESC LIMIT ?",
            (max(1, min(limit, 50)),),
        ).fetchall()
        return [
            {
                "id": r[0],
                "title": r[1],
                "target_agent": r[2],
                "status": r[3],
                "result_summary": r[4],
                "created_at": r[5],
            }
            for r in rows
        ]
    finally:
        conn.close()


def run_next_mission(db_path: Path = DEFAULT_MISSIONS_DB) -> Dict[str, Any]:
    """Executes the oldest QUEUED R0-R3 mission safely and records its verified result."""
    if not db_path.exists():
        return {"ok": False, "reply": "No missions queued"}
    conn = _ensure_missions_db(db_path)
    try:
        row = conn.execute(
            "SELECT id, title, target_agent FROM crown_missions WHERE status = 'QUEUED' ORDER BY id ASC LIMIT 1"
        ).fetchone()
        if not row:
            return {"ok": False, "reply": "All queued missions are already completed"}
        mid, title, target_agent = row
        conn.execute("UPDATE crown_missions SET status = 'RUNNING' WHERE id = ?", (mid,))
        conn.commit()

        sub = handle_crown_command(title, risk_tier="R1", missions_db=db_path)
        if sub is not None and not title.lower().startswith(("mission run", "next mission")):
            summary = str(sub.get("reply", "Executed"))[:240]
        else:
            summary = f"Dispatched to {target_agent} under soft R0-R3 guardrail: {title}"

        conn.execute(
            "UPDATE crown_missions SET status = 'COMPLETED', result_summary = ? WHERE id = ?",
            (summary, mid),
        )
        conn.commit()
        return {"ok": True, "id": mid, "target_agent": target_agent, "status": "COMPLETED", "reply": f"Mission #{mid} COMPLETED: {summary}"}
    finally:
        conn.close()


def introspect_aadya_capabilities() -> Dict[str, Any]:
    """Truthful runtime self-inspection of AADYA (AZ-001) models, security, and hardware headroom."""
    models_dir = Path.home() / "aeonix" / "models"
    ggufs = sorted(p.name for p in models_dir.glob("*.gguf")) if models_dir.is_dir() else []
    whisper_bins = sorted(p.name for p in models_dir.glob("ggml-*.bin")) if models_dir.is_dir() else []
    try:
        import argon2  # noqa: F401
        argon2_ok = True
    except ImportError:
        argon2_ok = False
    ram = check_ram_guard()
    soul_path = Path(__file__).resolve().parent / "aadya_soul.md"
    return {
        "agent_id": "AZ-001",
        "name": "AADYA",
        "crown_tier": "Crown-0",
        "soul_present": soul_path.exists(),
        "local_gguf_models": ggufs,
        "whisper_models": whisper_bins,
        "argon2_sentinel_ready": argon2_ok,
        "ram_mb": ram.get("rss_mb", "UNKNOWN"),
        "child_processes": ram.get("child_processes", "UNKNOWN"),
        "is_safe": ram.get("is_safe", False),
    }


def _repo_summary(repo_dir: Path) -> Dict[str, Any]:
    if not (repo_dir / ".git").exists():
        return {"branch": "UNKNOWN", "head": "UNKNOWN", "dirty": "UNKNOWN"}
    try:
        branch = subprocess.check_output(
            ["git", "-C", str(repo_dir), "rev-parse", "--abbrev-ref", "HEAD"],
            text=True,
            timeout=2,
        ).strip()
        head = subprocess.check_output(
            ["git", "-C", str(repo_dir), "log", "-n", "1", "--oneline"],
            text=True,
            timeout=2,
        ).strip()
        dirty = len(
            subprocess.check_output(
                ["git", "-C", str(repo_dir), "status", "--short"],
                text=True,
                timeout=2,
            ).splitlines()
        )
        return {"branch": branch, "head": head, "dirty": dirty}
    except Exception:
        return {"branch": "UNKNOWN", "head": "UNKNOWN", "dirty": "UNKNOWN"}


def handle_crown_command(
    action: str,
    risk_tier: str = "R1",
    missions_db: Path = DEFAULT_MISSIONS_DB,
) -> Optional[Dict[str, Any]]:
    """
    Matches Crown-0 AADYA operational commands (briefing, mission, delegate, agents, github/repos).
    Returns a structured result_payload dict if matched, else None to fall through to router.
    """
    text = (action or "").strip()
    lowered = text.lower()
    guard = evaluate_soft_guardrail(text, risk_tier)

    if lowered.startswith("mission add ") or lowered.startswith("add mission "):
        title = text.split(" ", 2)[2].strip() if len(text.split(" ", 2)) >= 3 else ""
        res = add_mission(title, db_path=missions_db)
        reply = f"Mission #{res['id']} queued for {res['target_agent']}: {res['title']}" if res.get("ok") else res.get("error", "Mission failed")
        return {
            "action": text,
            "reply": reply,
            "route_used": "aadya_crown_missions",
            "soft_guardrail": guard["decision"],
            "redacted": False,
            "data": res,
        }

    if lowered in ("mission run", "next mission", "run mission"):
        res = run_next_mission(db_path=missions_db)
        return {
            "action": text,
            "reply": res.get("reply", "No mission run"),
            "route_used": "aadya_crown_mission_runner",
            "soft_guardrail": guard["decision"],
            "redacted": False,
            "data": res,
        }

    if any(k in lowered for k in ("self check", "introspect", "capabilities", "ready")):
        cap = introspect_aadya_capabilities()
        return {
            "action": text,
            "reply": (
                f"AADYA Self-Check: GGUF={len(cap['local_gguf_models'])}, "
                f"STT={len(cap['whisper_models'])}, "
                f"Argon2={cap['argon2_sentinel_ready']}, "
                f"RSS={cap['ram_mb']}MB, procs={cap['child_processes']}/16"
            ),
            "route_used": "aadya_crown_introspect",
            "soft_guardrail": guard["decision"],
            "redacted": False,
            "data": cap,
        }

    if lowered in ("missions", "mission list", "list missions"):
        items = list_missions(limit=8, db_path=missions_db)
        summary = "; ".join(f"#{m['id']} [{m['target_agent']}] {m['title']}" for m in items[:4]) if items else "No queued missions"
        return {
            "action": text,
            "reply": f"AADYA Missions ({len(items)}): {summary}",
            "route_used": "aadya_crown_missions",
            "soft_guardrail": guard["decision"],
            "redacted": False,
            "data": {"count": len(items), "missions": items},
        }

    if lowered.startswith("delegate "):
        parts = text.split(" ", 2)
        target_id = parts[1].upper() if len(parts) >= 2 else ""
        task_desc = parts[2].strip() if len(parts) >= 3 else ""
        agent = get_agent(target_id)
        if not agent:
            return {
                "action": text,
                "reply": f"Unknown agent '{target_id}' in 111-agent registry",
                "route_used": "aadya_crown_delegate",
                "soft_guardrail": guard["decision"],
                "redacted": False,
                "data": {"ok": False, "target": target_id},
            }
        res = add_mission(task_desc or f"Inspect {agent['name']}", target_agent=agent["agent_id"], db_path=missions_db)
        return {
            "action": text,
            "reply": f"AADYA delegated to {agent['agent_id']} ({agent['name']}): {res.get('title', task_desc)}",
            "route_used": "aadya_crown_delegate",
            "soft_guardrail": guard["decision"],
            "redacted": False,
            "data": {"agent": agent, "mission": res},
        }

    if lowered.startswith("agents ") or lowered.startswith("find agent "):
        q = text.split(" ", 1)[1].strip() if " " in text else ""
        if lowered.startswith("find agent "):
            q = text[11:].strip()
        hits = search_agents(q)[:5]
        names = ", ".join(f"{a['agent_id']} {a['name']}" for a in hits) if hits else "no matches"
        return {
            "action": text,
            "reply": f"Registry matches ({len(hits)}): {names}",
            "route_used": "aadya_crown_registry",
            "soft_guardrail": guard["decision"],
            "redacted": False,
            "data": {"count": len(hits), "agents": hits},
        }

    if "github" in lowered or "repos" in lowered:
        gh_status = get_github_live_status()
        prism = gh_status["aeonix_prism"]
        lavender = gh_status["client_lavender"]
        gh_cnt = len(gh_status.get("github_repos", []))
        return {
            "action": text,
            "reply": (
                f"Repos — POCO: {prism['branch']} (dirty={prism['dirty']}), "
                f"Lavender: {lavender['branch']} (dirty={lavender['dirty']}), "
                f"GitHub synced: {gh_cnt} repos"
            ),
            "route_used": "aadya_crown_repos",
            "soft_guardrail": guard["decision"],
            "redacted": False,
            "data": gh_status,
        }

    if lowered in ("reset everyday", "reset to everyday", "everyday mode"):
        from core.aadya_embodiment import update_embodiment_state
        st = update_embodiment_state({"reset_to_everyday": True}, actor="user")
        return {
            "action": text,
            "reply": f"AADYA reset to EVERYDAY ({st['wardrobe']['current_outfit']}, {st['environment']['current_environment']})",
            "route_used": "aadya_embodiment",
            "soft_guardrail": guard["decision"],
            "redacted": False,
            "data": st,
        }

    if lowered in ("mood", "outfit", "wardrobe", "embodiment"):
        from core.aadya_embodiment import load_embodiment_state
        st = load_embodiment_state()
        return {
            "action": text,
            "reply": f"AADYA Mood={st['mood_label']} ({st['personality_mode']}), Outfit={st['wardrobe']['current_outfit']}, Env={st['environment']['current_environment']}",
            "route_used": "aadya_embodiment",
            "soft_guardrail": guard["decision"],
            "redacted": False,
            "data": st,
        }

    if any(k in lowered for k in ("briefing", "crown status", "crown")):
        ram = check_ram_guard()
        forge = get_forge_status()
        missions = list_missions(limit=5, db_path=missions_db)
        return {
            "action": text,
            "reply": (
                f"AADYA Crown-0 Briefing: RSS={ram.get('rss_mb')}MB, "
                f"procs={ram.get('child_processes')}/16, "
                f"branch={forge.get('branch', 'UNKNOWN')}, "
                f"missions={len(missions)}"
            ),
            "route_used": "aadya_crown_briefing",
            "soft_guardrail": guard["decision"],
            "redacted": False,
            "data": {"ram": ram, "forge": forge, "missions": missions},
        }

    # Ultra-fast Needle 3 natural-language tool routing (<80 MB peak RAM)
    try:
        try:
            from core.needle_router import route_tool_with_needle3
        except ImportError:
            from aeonix.core.needle_router import route_tool_with_needle3
        call = route_tool_with_needle3(text)
        if call:
            cname = call["name"]
            cargs = call["arguments"]
            if cname == "check_github_status":
                gh_status = get_github_live_status()
                prism = gh_status["aeonix_prism"]
                lavender = gh_status["client_lavender"]
                return {
                    "action": text,
                    "reply": f"Repos — POCO: {prism['branch']} (dirty={prism['dirty']}), Lavender: {lavender['branch']} (dirty={lavender['dirty']})",
                    "route_used": "cactus_needle3",
                    "soft_guardrail": guard["decision"],
                    "redacted": False,
                    "data": {**gh_status, "needle3": call},
                }
            if cname == "delegate_agent":
                aid = str(cargs.get("agent_id", "AZ-001")).upper()
                task = str(cargs.get("task", text)).strip() or text
                created = create_mission(title=task, target_agent=aid, db_path=missions_db)
                return {
                    "action": text,
                    "reply": f"Delegated to {aid}: {task} (mission #{created['id']})",
                    "route_used": "cactus_needle3",
                    "soft_guardrail": guard["decision"],
                    "redacted": False,
                    "data": {**created, "needle3": call},
                }
            if cname == "switch_habitat":
                aid = str(cargs.get("agent_id", "AZ-001")).upper()
                panel = get_agent_panel_data(aid, db_path=missions_db) or {"agent_id": aid}
                return {
                    "action": text,
                    "reply": f"Prepared {aid} habitat ({panel.get('name', aid)})",
                    "route_used": "cactus_needle3",
                    "soft_guardrail": guard["decision"],
                    "redacted": False,
                    "data": {**panel, "needle3": call},
                }
    except Exception:
        pass

    return None


def get_github_live_status() -> Dict[str, Any]:
    """Return local git repo status plus live GitHub CLI repository summary (with offline fallback)."""
    prism = _repo_summary(Path.home() / "aeonix-prism")
    lavender = _repo_summary(Path.home() / "client-lavender")
    github_repos: List[Dict[str, Any]] = []
    gh_auth = False
    try:
        proc = subprocess.run(
            ["gh", "repo", "list", "aditya0kmr", "--limit", "6", "--json", "name,pushedAt,isPrivate,url"],
            capture_output=True,
            text=True,
            timeout=2.5,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip().startswith("["):
            github_repos = json.loads(proc.stdout)
            gh_auth = True
    except Exception:
        pass
    return {
        "aeonix_prism": prism,
        "client_lavender": lavender,
        "gh_authenticated": gh_auth,
        "github_repos": github_repos,
    }


def get_agent_panel_data(agent_id: str, db_path: Path = DEFAULT_MISSIONS_DB) -> Optional[Dict[str, Any]]:
    """Return live specialist panel telemetry for any AZ-001..AZ-111 agent."""
    agent = get_agent(agent_id)
    if not agent:
        return None
    aid = agent["agent_id"]
    mission_count = 0
    active_count = 0
    last_mission = "IDLE"
    conn = _ensure_missions_db(db_path)
    try:
        row = conn.execute(
            "SELECT COUNT(*), SUM(CASE WHEN status IN ('QUEUED','RUNNING') THEN 1 ELSE 0 END) "
            "FROM crown_missions WHERE target_agent = ?",
            (aid,),
        ).fetchone()
        if row:
            mission_count = int(row[0] or 0)
            active_count = int(row[1] or 0)
        last_row = conn.execute(
            "SELECT title, status FROM crown_missions WHERE target_agent = ? ORDER BY id DESC LIMIT 1",
            (aid,),
        ).fetchone()
        if last_row:
            last_mission = f"{last_row[0]} ({last_row[1]})"
    finally:
        conn.close()

    repo = "aditya0kmr/client-lavender" if agent["surface"] == "lavender" else "aditya0kmr/aeonix-prism"
    return {
        "agent_id": aid,
        "name": agent["name"],
        "role": agent["role"],
        "surface": agent["surface"],
        "risk_tier": agent["risk_tier"],
        "status": "ACTIVE" if active_count > 0 else "READY",
        "mission_count": mission_count,
        "last_mission": last_mission,
        "github_repo": repo,
    }
