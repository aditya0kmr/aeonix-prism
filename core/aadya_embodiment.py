"""
AZ-001 AADYA Unified Living Embodiment & Autonomous Calling Engine.

Implements:
1. Simulated Neurochemistry & Mood Engine (strictly simulated, non-conscious).
2. Personality & Mode Management (Everyday/Work/Warm/Quiet; optional modes default OFF;
   AADYA cannot self-enable intimate modes; global RESET TO EVERYDAY always available).
3. Adaptive Wardrobe & Environment state persisted in SQLite WAL.
4. Calling & Availability Control Panel + Proactive Call Engine (respects quiet_mode).
"""

from __future__ import annotations

import json
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

DEFAULT_EMBODIMENT_DB = Path.home() / ".aeonix" / "aadya_embodiment.db"

OUTFIT_CATALOG = [
    "Basalt Tailored Blazer",
    "Warm Slate Lounge",
    "Crisp Studio Coat",
    "Minimal Evening Charcoal",
]

ENVIRONMENT_CATALOG = [
    {"name": "Central Residence", "lighting": "NEUTRAL_WARM", "accent_hex": "#E2C08D"},
    {"name": "Studio Daylight", "lighting": "DAYLIGHT_CRISP", "accent_hex": "#71D4FF"},
    {"name": "Evening Amber Lounge", "lighting": "AMBER_LOW", "accent_hex": "#E6A85C"},
    {"name": "Deep Focus Study", "lighting": "COOL_SLATE", "accent_hex": "#7BE0C3"},
]

PERSONALITY_MODES = ("EVERYDAY", "WORK_FOCUS", "WARM_COMPANION", "QUIET")


def _default_state() -> Dict[str, Any]:
    return {
        "neurochem": {
            "dopamine_sim": 0.58,
            "serotonin_sim": 0.66,
            "oxytocin_sim": 0.52,
            "noradrenaline_sim": 0.44,
            "endorphin_sim": 0.55,
            "cortisol_sim": 0.22,
        },
        "mood_label": "CALM",
        "personality_mode": "EVERYDAY",
        "intimate_mode_enabled": False,
        "wardrobe": {
            "current_outfit": OUTFIT_CATALOG[0],
            "auto_style": True,
        },
        "environment": {
            "current_environment": ENVIRONMENT_CATALOG[0]["name"],
            "lighting": ENVIRONMENT_CATALOG[0]["lighting"],
            "accent_hex": ENVIRONMENT_CATALOG[0]["accent_hex"],
        },
        "calling_prefs": {
            "user_can_call": True,
            "aadya_can_initiate": False,
            "casual_proactive_calls": False,
            "reminder_calls": True,
            "project_update_calls": True,
            "scheduled_checkins": False,
            "voice_notifications": True,
            "incoming_call_answering": True,
            "quiet_mode": False,
        },
        "active_call": {
            "call_id": "",
            "status": "IDLE",  # IDLE, IN_CALL, MUTED, RINGING
            "initiator": "",
            "reason": "",
            "started_at": 0.0,
        },
        "updated_at": time.time(),
    }


def _derive_mood(neuro: Dict[str, float], personality_mode: str) -> str:
    if personality_mode == "QUIET":
        return "QUIET"
    if personality_mode == "WORK_FOCUS":
        return "FOCUSED"
    dop = float(neuro.get("dopamine_sim", 0.5))
    oxy = float(neuro.get("oxytocin_sim", 0.5))
    ser = float(neuro.get("serotonin_sim", 0.6))
    if dop >= 0.72:
        return "ENERGIZED"
    if oxy >= 0.68:
        return "WARM"
    if ser >= 0.60:
        return "CALM"
    return "ATTENTIVE"


def _ensure_db(db_path: Path = DEFAULT_EMBODIMENT_DB) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS aadya_embodiment_state (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            state_json TEXT NOT NULL,
            updated_at REAL NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def load_embodiment_state(db_path: Path = DEFAULT_EMBODIMENT_DB) -> Dict[str, Any]:
    conn = _ensure_db(db_path)
    try:
        row = conn.execute("SELECT state_json FROM aadya_embodiment_state WHERE id = 1").fetchone()
        if not row:
            st = _default_state()
            conn.execute(
                "INSERT INTO aadya_embodiment_state (id, state_json, updated_at) VALUES (1, ?, ?)",
                (json.dumps(st), st["updated_at"]),
            )
            conn.commit()
            return st
        st = json.loads(row[0])
        st["mood_label"] = _derive_mood(st.get("neurochem", {}), st.get("personality_mode", "EVERYDAY"))
        st["catalogs"] = {
            "outfits": OUTFIT_CATALOG,
            "environments": ENVIRONMENT_CATALOG,
            "modes": list(PERSONALITY_MODES),
        }
        return st
    finally:
        conn.close()


def _save_state(st: Dict[str, Any], db_path: Path = DEFAULT_EMBODIMENT_DB) -> Dict[str, Any]:
    st["updated_at"] = time.time()
    st["mood_label"] = _derive_mood(st.get("neurochem", {}), st.get("personality_mode", "EVERYDAY"))
    conn = _ensure_db(db_path)
    try:
        to_store = {k: v for k, v in st.items() if k != "catalogs"}
        conn.execute(
            "INSERT OR REPLACE INTO aadya_embodiment_state (id, state_json, updated_at) VALUES (1, ?, ?)",
            (json.dumps(to_store), st["updated_at"]),
        )
        conn.commit()
    finally:
        conn.close()
    st["catalogs"] = {
        "outfits": OUTFIT_CATALOG,
        "environments": ENVIRONMENT_CATALOG,
        "modes": list(PERSONALITY_MODES),
    }
    return st


def update_embodiment_state(
    patch: Dict[str, Any],
    actor: str = "user",
    db_path: Path = DEFAULT_EMBODIMENT_DB,
) -> Dict[str, Any]:
    st = load_embodiment_state(db_path)

    if patch.get("reset_to_everyday"):
        st["personality_mode"] = "EVERYDAY"
        st["intimate_mode_enabled"] = False
        st["calling_prefs"]["quiet_mode"] = False
        st["wardrobe"]["current_outfit"] = OUTFIT_CATALOG[0]
        st["environment"] = {
            "current_environment": ENVIRONMENT_CATALOG[0]["name"],
            "lighting": ENVIRONMENT_CATALOG[0]["lighting"],
            "accent_hex": ENVIRONMENT_CATALOG[0]["accent_hex"],
        }
        st["neurochem"]["cortisol_sim"] = 0.20
        st["neurochem"]["serotonin_sim"] = 0.68
        return _save_state(st, db_path)

    mode = patch.get("personality_mode")
    if isinstance(mode, str) and mode.upper() in PERSONALITY_MODES:
        st["personality_mode"] = mode.upper()
        if mode.upper() == "QUIET":
            st["calling_prefs"]["quiet_mode"] = True

    # Safety rule: AADYA cannot self-enable intimate mode; user explicit toggle only
    if "intimate_mode_enabled" in patch:
        if actor == "user":
            st["intimate_mode_enabled"] = bool(patch["intimate_mode_enabled"])
        elif not patch["intimate_mode_enabled"]:
            st["intimate_mode_enabled"] = False

    outfit = patch.get("outfit")
    if isinstance(outfit, str) and outfit.strip():
        matched = next((o for o in OUTFIT_CATALOG if o.lower() == outfit.strip().lower()), None)
        if matched:
            st["wardrobe"]["current_outfit"] = matched

    if "auto_style" in patch:
        st["wardrobe"]["auto_style"] = bool(patch["auto_style"])

    env_name = patch.get("environment")
    if isinstance(env_name, str) and env_name.strip():
        matched_env = next((e for e in ENVIRONMENT_CATALOG if e["name"].lower() == env_name.strip().lower()), None)
        if matched_env:
            st["environment"] = {
                "current_environment": matched_env["name"],
                "lighting": matched_env["lighting"],
                "accent_hex": matched_env["accent_hex"],
            }

    cp = patch.get("calling_prefs")
    if isinstance(cp, dict):
        for k in st["calling_prefs"]:
            if k in cp:
                st["calling_prefs"][k] = bool(cp[k])

    return _save_state(st, db_path)


def handle_call_action(
    action: str,
    reason: str = "",
    db_path: Path = DEFAULT_EMBODIMENT_DB,
) -> Dict[str, Any]:
    st = load_embodiment_state(db_path)
    act = (action or "").strip().lower()
    prefs = st["calling_prefs"]

    if act == "start":
        if not prefs.get("user_can_call", True):
            return {"ok": False, "error": "User calling is disabled in Calling Control Panel", "state": st}
        st["active_call"] = {
            "call_id": str(uuid.uuid4())[:8],
            "status": "IN_CALL",
            "initiator": "user",
            "reason": reason or "User initiated voice call",
            "started_at": time.time(),
        }
        st["neurochem"]["dopamine_sim"] = min(1.0, st["neurochem"]["dopamine_sim"] + 0.08)
        st = _save_state(st, db_path)
        return {"ok": True, "call": st["active_call"], "state": st}

    if act == "trigger_proactive":
        if prefs.get("quiet_mode", False) or st.get("personality_mode") == "QUIET":
            return {"ok": False, "error": "Blocked by Quiet Mode", "state": st}
        if not prefs.get("aadya_can_initiate", False):
            return {"ok": False, "error": "AADYA proactive calling is OFF", "state": st}
        st["active_call"] = {
            "call_id": str(uuid.uuid4())[:8],
            "status": "RINGING",
            "initiator": "AZ-001",
            "reason": reason or "AADYA check-in",
            "started_at": time.time(),
        }
        st = _save_state(st, db_path)
        return {"ok": True, "call": st["active_call"], "state": st}

    if act == "mute":
        if st["active_call"]["status"] in ("IN_CALL", "RINGING"):
            st["active_call"]["status"] = "MUTED"
            st = _save_state(st, db_path)
        return {"ok": True, "call": st["active_call"], "state": st}

    if act == "unmute":
        if st["active_call"]["status"] == "MUTED":
            st["active_call"]["status"] = "IN_CALL"
            st = _save_state(st, db_path)
        return {"ok": True, "call": st["active_call"], "state": st}

    if act == "end":
        st["active_call"] = {
            "call_id": "",
            "status": "IDLE",
            "initiator": "",
            "reason": "",
            "started_at": 0.0,
        }
        st = _save_state(st, db_path)
        return {"ok": True, "call": st["active_call"], "state": st}

    return {"ok": False, "error": f"Unknown call action '{act}'", "state": st}
