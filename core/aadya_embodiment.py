"""
AZ-001 AADYA Unified Living Embodiment & Autonomous Calling Engine.

Implements:
1. Simulated Neurochemistry & Mood Engine (strictly simulated, non-conscious).
2. Personality & Mode Management (Everyday/Work/Warm/Quiet; optional modes default OFF;
   AADYA cannot self-enable intimate modes; auto-expires on restart; global RESET TO EVERYDAY).
3. Adaptive Wardrobe & Environment state persisted in SQLite WAL.
4. Calling & Availability Control Panel + Proactive Call Engine (Quiet Hours, Daily Cap,
   Rejected/Unanswered Cooldown, and Call History with clear/retention control).
"""

from __future__ import annotations

import datetime
import hashlib
import json
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

DEFAULT_EMBODIMENT_DB = Path.home() / ".aeonix" / "aadya_embodiment.db"
DEFAULT_BACKUP_DIR = Path.home() / ".aeonix" / "backups"

OUTFIT_CATALOG = [
    "Basalt Tailored Blazer",
    "Warm Slate Lounge",
    "Crisp Studio Coat",
    "Minimal Evening Charcoal",
    "Technical Field Jacket",
    "Social Café Trench",
    "Festive Silk Kurta",
    "Creative Studio Knit",
    "Weatherproof Rain Trench",
]

ENVIRONMENT_CATALOG = [
    {"name": "Central Residence", "lighting": "NEUTRAL_WARM", "accent_hex": "#E2C08D"},
    {"name": "Studio Daylight", "lighting": "DAYLIGHT_CRISP", "accent_hex": "#71D4FF"},
    {"name": "Evening Amber Lounge", "lighting": "AMBER_LOW", "accent_hex": "#E6A85C"},
    {"name": "Deep Focus Study", "lighting": "COOL_SLATE", "accent_hex": "#7BE0C3"},
    {"name": "Cosmic Observatory", "lighting": "STARLIGHT_DEEP", "accent_hex": "#818CF8"},
    {"name": "Forest Sanctuary", "lighting": "NATURE_SOFT", "accent_hex": "#4ADE80"},
    {"name": "Creative Loft", "lighting": "WARM_STUDIO", "accent_hex": "#F472B6"},
]

WARDROBE_AUTONOMY_LEVELS = ("AUTOMATIC", "SUGGESTED", "INDEPENDENT")
ENV_AUTONOMY_LEVELS = ("REACTIVE", "PROACTIVE", "CREATIVE")
ATMOSPHERES = ("CLEAR", "RAIN", "MIST", "AURORA", "STARFIELD")
SOUNDSCAPES = ("NONE", "ROOM_AMBIENCE", "RAIN_AMBIENCE", "NATURE")

PERSONALITY_MODES = (
    "EVERYDAY",
    "WORK_FOCUS",
    "WARM_COMPANION",
    "QUIET",
    "AFFECTION",
    "ROMANTIC",
    "THEATRICAL",
)
SENSITIVE_MODES = ("AFFECTION", "ROMANTIC", "THEATRICAL")
BODY_PRESETS = ("original", "petite", "athletic", "curvy", "custom")
HAIR_STYLES = ("Natural Waves", "Sleek Updo", "Soft Fringe", "Layered Shoulder")

DEFAULT_NEUROCHEM_100 = {
    "dopamine_sim": 58.0,
    "serotonin_sim": 66.0,
    "oxytocin_sim": 52.0,
    "cortisol_sim": 22.0,
    "noradrenaline_sim": 44.0,
    "endorphin_sim": 55.0,
    "energy": 68.0,
    "excitement": 53.0,
    "affection": 50.0,
    "romantic_interest": 15.0,
    "intimacy_drive": 29.0,
    "loneliness_sim": 12.0,
    "social_curiosity": 72.0,
    "confidence": 74.0,
    "frustration": 10.0,
    "motivation": 70.0,
    "calmness": 72.0,
    "playfulness": 56.0,
    "emotional_stability": 62.0,
}

DEFAULT_PERSONALITY_TRAITS = {
    "curiosity": 78.0,
    "playfulness": 58.0,
    "humour": 62.0,
    "confidence": 74.0,
    "patience": 76.0,
    "creativity": 72.0,
    "assertiveness": 64.0,
    "sociability": 68.0,
    "expressiveness": 66.0,
    "thoughtfulness": 80.0,
    "directness": 70.0,
    "adaptability": 75.0,
    "initiative": 78.0,
}


def _clamp100(val: float) -> float:
    return round(max(0.0, min(100.0, float(val))), 2)


def _today_str() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%d")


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
        "neurochem_100": dict(DEFAULT_NEUROCHEM_100),
        "personality_traits": dict(DEFAULT_PERSONALITY_TRAITS),
        "mood_label": "CALM",
        "personality_mode": "EVERYDAY",
        "intimate_mode_enabled": False,
        "mode_controls": {
            "affection_intensity": 25,
            "romantic_interest": 0,
            "flirting_frequency": 0,
            "theatrical_intensity": 0,
            "jealousy_sim": 0,
            "session_duration_min": 0,
            "session_expires_at": 0.0,
        },
        "wardrobe": {
            "current_outfit": OUTFIT_CATALOG[0],
            "auto_style": True,
            "wardrobe_autonomy": "SUGGESTED",
        },
        "appearance": {
            "body_preset": "original",
            "hair_style": HAIR_STYLES[0],
            "face_identity_lock": True,
            "expression": "CALM",
        },
        "environment": {
            "current_environment": ENVIRONMENT_CATALOG[0]["name"],
            "lighting": ENVIRONMENT_CATALOG[0]["lighting"],
            "accent_hex": ENVIRONMENT_CATALOG[0]["accent_hex"],
            "environment_autonomy": "REACTIVE",
            "environment_locked": False,
            "atmosphere": "CLEAR",
            "soundscape": "ROOM_AMBIENCE",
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
            "quiet_hours_enabled": True,
            "quiet_hours_start": 22,
            "quiet_hours_end": 7,
            "max_daily_proactive": 1,
            "rejected_cooldown_sec": 3600,
        },
        "proactive_tracker": {
            "day": _today_str(),
            "calls_today": 0,
            "last_rejected_at": 0.0,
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
    if personality_mode == "AFFECTION":
        return "AFFECTIONATE"
    if personality_mode == "ROMANTIC":
        return "ROMANTIC"
    if personality_mode == "THEATRICAL":
        return "PLAYFUL"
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


def _is_in_quiet_hours(hour: int, start_h: int, end_h: int) -> bool:
    if start_h == end_h:
        return False
    if start_h < end_h:
        return start_h <= hour < end_h
    return hour >= start_h or hour < end_h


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
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS aadya_call_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            call_id TEXT NOT NULL,
            initiator TEXT NOT NULL,
            outcome TEXT NOT NULL,
            reason TEXT NOT NULL DEFAULT '',
            started_at REAL NOT NULL,
            ended_at REAL NOT NULL,
            duration_sec INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS aadya_personality_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            trait TEXT NOT NULL,
            old_val REAL NOT NULL,
            new_val REAL NOT NULL,
            reason TEXT NOT NULL,
            source TEXT NOT NULL,
            created_at REAL NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS aadya_scheduled_comms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kind TEXT NOT NULL DEFAULT 'MESSAGE',
            message TEXT NOT NULL,
            due_at REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'PENDING',
            created_at REAL NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS aadya_routines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            kind TEXT NOT NULL DEFAULT 'REMINDER',
            interval_minutes INTEGER NOT NULL DEFAULT 60,
            enabled INTEGER NOT NULL DEFAULT 1,
            last_run_at REAL NOT NULL DEFAULT 0.0,
            next_run_at REAL NOT NULL,
            created_at REAL NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS aadya_memories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL DEFAULT 'user_memory',
            content TEXT NOT NULL,
            created_at REAL NOT NULL
        )
        """
    )
    try:
        conn.execute(
            "CREATE VIRTUAL TABLE IF NOT EXISTS aadya_memories_fts USING fts5(content, category, tokenize='porter')"
        )
    except sqlite3.OperationalError:
        pass
    conn.commit()
    return conn


def _recompute_neurochem_derived(st: Dict[str, Any]) -> None:
    n100 = st.setdefault("neurochem_100", dict(DEFAULT_NEUROCHEM_100))
    n6 = st.setdefault("neurochem", {})
    # Sync 0-100 primary vars from 0-1 if 0-1 was updated directly
    for key in ("dopamine_sim", "serotonin_sim", "oxytocin_sim", "noradrenaline_sim", "endorphin_sim", "cortisol_sim"):
        if key in n6 and key in n100:
            # Keep 0-100 authoritative when present, sync 0-1 back
            n6[key] = round(max(0.0, min(1.0, float(n100[key]) / 100.0)), 4)

    n100["excitement"] = _clamp100(
        0.35 * n100["dopamine_sim"]
        + 0.25 * n100["oxytocin_sim"]
        + 0.25 * n100["noradrenaline_sim"]
        + 0.15 * n100["endorphin_sim"]
    )
    n100["emotional_stability"] = _clamp100(
        0.60 * n100["serotonin_sim"]
        + 0.40 * n100["confidence"]
        - 0.30 * n100["cortisol_sim"]
    )
    n100["intimacy_drive"] = _clamp100(
        0.35 * n100["affection"]
        + 0.35 * n100["romantic_interest"]
        + 0.20 * n100["excitement"]
        - 0.20 * n100["cortisol_sim"]
    )


def _merge_defaults(st: Dict[str, Any]) -> Dict[str, Any]:
    d = _default_state()
    for k, v in d.items():
        if k not in st:
            st[k] = v
        elif isinstance(v, dict) and isinstance(st[k], dict):
            for sk, sv in v.items():
                st[k].setdefault(sk, sv)
    return st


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
        else:
            st = _merge_defaults(json.loads(row[0]))
        mc = st.get("mode_controls", {})
        exp = float(mc.get("session_expires_at", 0.0) or 0.0)
        if exp > 0.0 and time.time() >= exp:
            if st.get("personality_mode") in SENSITIVE_MODES or st.get("intimate_mode_enabled"):
                st["personality_mode"] = "EVERYDAY"
                st["intimate_mode_enabled"] = False
                mc["session_expires_at"] = 0.0
                mc["session_duration_min"] = 0
                conn.execute(
                    "INSERT OR REPLACE INTO aadya_embodiment_state (id, state_json, updated_at) VALUES (1, ?, ?)",
                    (json.dumps({k: v for k, v in st.items() if k != "catalogs"}), time.time()),
                )
                conn.commit()
        st["mood_label"] = _derive_mood(st.get("neurochem", {}), st.get("personality_mode", "EVERYDAY"))
        st.setdefault("appearance", {})["expression"] = st["mood_label"]
        st["catalogs"] = {
            "outfits": OUTFIT_CATALOG,
            "environments": ENVIRONMENT_CATALOG,
            "modes": list(PERSONALITY_MODES),
            "body_presets": list(BODY_PRESETS),
            "hair_styles": list(HAIR_STYLES),
        }
        return st
    finally:
        conn.close()


def _save_state(st: Dict[str, Any], db_path: Path = DEFAULT_EMBODIMENT_DB) -> Dict[str, Any]:
    st["updated_at"] = time.time()
    _recompute_neurochem_derived(st)
    st["mood_label"] = _derive_mood(st.get("neurochem", {}), st.get("personality_mode", "EVERYDAY"))
    st.setdefault("appearance", {})["expression"] = st["mood_label"]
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
        "body_presets": list(BODY_PRESETS),
        "hair_styles": list(HAIR_STYLES),
    }
    return st


def _record_call_history(
    call_id: str,
    initiator: str,
    outcome: str,
    reason: str,
    started_at: float,
    ended_at: float,
    db_path: Path = DEFAULT_EMBODIMENT_DB,
) -> None:
    if not call_id:
        return
    dur = max(0, int(ended_at - started_at)) if started_at > 0 else 0
    conn = _ensure_db(db_path)
    try:
        conn.execute(
            """
            INSERT INTO aadya_call_history (call_id, initiator, outcome, reason, started_at, ended_at, duration_sec)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (call_id, initiator or "user", outcome, reason or "", started_at, ended_at, dur),
        )
        conn.commit()
    finally:
        conn.close()


def list_call_history(limit: int = 20, db_path: Path = DEFAULT_EMBODIMENT_DB) -> List[Dict[str, Any]]:
    if not db_path.exists():
        return []
    conn = _ensure_db(db_path)
    try:
        rows = conn.execute(
            """
            SELECT call_id, initiator, outcome, reason, started_at, ended_at, duration_sec
            FROM aadya_call_history ORDER BY id DESC LIMIT ?
            """,
            (max(1, min(limit, 100)),),
        ).fetchall()
        return [
            {
                "call_id": r[0],
                "initiator": r[1],
                "outcome": r[2],
                "reason": r[3],
                "started_at": r[4],
                "ended_at": r[5],
                "duration_sec": r[6],
            }
            for r in rows
        ]
    finally:
        conn.close()


def clear_call_history(db_path: Path = DEFAULT_EMBODIMENT_DB) -> int:
    if not db_path.exists():
        return 0
    conn = _ensure_db(db_path)
    try:
        cur = conn.execute("DELETE FROM aadya_call_history")
        conn.commit()
        return cur.rowcount
    finally:
        conn.close()


def update_embodiment_state(
    patch: Dict[str, Any],
    actor: str = "user",
    db_path: Path = DEFAULT_EMBODIMENT_DB,
) -> Dict[str, Any]:
    st = load_embodiment_state(db_path)

    # Rule 5: Restarting Lavender must not silently reactivate an optional intimate session
    if patch.get("session_started"):
        st["intimate_mode_enabled"] = False
        if st.get("personality_mode") in SENSITIVE_MODES:
            st["personality_mode"] = "EVERYDAY"
        st["mode_controls"]["session_expires_at"] = 0.0
        st["mode_controls"]["session_duration_min"] = 0
        return _save_state(st, db_path)

    if patch.get("reset_to_everyday"):
        st["personality_mode"] = "EVERYDAY"
        st["intimate_mode_enabled"] = False
        st["mode_controls"]["romantic_interest"] = 0
        st["mode_controls"]["flirting_frequency"] = 0
        st["mode_controls"]["theatrical_intensity"] = 0
        st["mode_controls"]["jealousy_sim"] = 0
        st["mode_controls"]["session_duration_min"] = 0
        st["mode_controls"]["session_expires_at"] = 0.0
        st["calling_prefs"]["quiet_mode"] = False
        st["wardrobe"]["current_outfit"] = OUTFIT_CATALOG[0]
        st["environment"] = {
            "current_environment": ENVIRONMENT_CATALOG[0]["name"],
            "lighting": ENVIRONMENT_CATALOG[0]["lighting"],
            "accent_hex": ENVIRONMENT_CATALOG[0]["accent_hex"],
        }
        st["neurochem_100"]["cortisol_sim"] = 20.0
        st["neurochem_100"]["serotonin_sim"] = 68.0
        return _save_state(st, db_path)

    mode = patch.get("personality_mode")
    if isinstance(mode, str) and mode.upper() in PERSONALITY_MODES:
        target_mode = mode.upper()
        # Safety rule: AADYA cannot self-enable sensitive modes
        if target_mode in SENSITIVE_MODES and actor != "user":
            pass
        else:
            st["personality_mode"] = target_mode
            if target_mode == "QUIET":
                st["calling_prefs"]["quiet_mode"] = True
                st["intimate_mode_enabled"] = False
                st["mode_controls"]["session_expires_at"] = 0.0

    mc_patch = patch.get("mode_controls")
    if isinstance(mc_patch, dict):
        mc = st.setdefault("mode_controls", {})
        for k in ("affection_intensity", "romantic_interest", "flirting_frequency", "theatrical_intensity", "jealousy_sim"):
            if k in mc_patch and actor == "user":
                mc[k] = max(0, min(100, int(mc_patch[k])))
        if "session_duration_min" in mc_patch and actor == "user":
            dur = int(mc_patch["session_duration_min"])
            if dur in (15, 30, 60):
                mc["session_duration_min"] = dur
                mc["session_expires_at"] = time.time() + dur * 60.0
            else:
                mc["session_duration_min"] = 0
                mc["session_expires_at"] = 0.0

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

    wa = patch.get("wardrobe_autonomy")
    if isinstance(wa, str) and wa.strip().upper() in WARDROBE_AUTONOMY_LEVELS and actor == "user":
        st["wardrobe"]["wardrobe_autonomy"] = wa.strip().upper()

    bp = patch.get("body_preset")
    if isinstance(bp, str) and bp.strip().lower() in BODY_PRESETS:
        st.setdefault("appearance", {})["body_preset"] = bp.strip().lower()

    hs = patch.get("hair_style")
    if isinstance(hs, str) and hs.strip():
        matched_hs = next((h for h in HAIR_STYLES if h.lower() == hs.strip().lower()), None)
        if matched_hs:
            st.setdefault("appearance", {})["hair_style"] = matched_hs

    if "face_identity_lock" in patch and actor == "user":
        st.setdefault("appearance", {})["face_identity_lock"] = bool(patch["face_identity_lock"])

    if "environment_locked" in patch and actor == "user":
        st.setdefault("environment", {})["environment_locked"] = bool(patch["environment_locked"])

    ea = patch.get("environment_autonomy")
    if isinstance(ea, str) and ea.strip().upper() in ENV_AUTONOMY_LEVELS and actor == "user":
        st.setdefault("environment", {})["environment_autonomy"] = ea.strip().upper()

    atm = patch.get("atmosphere")
    if isinstance(atm, str) and atm.strip().upper() in ATMOSPHERES:
        if actor == "user" or not st.get("environment", {}).get("environment_locked", False):
            st.setdefault("environment", {})["atmosphere"] = atm.strip().upper()

    snd = patch.get("soundscape")
    if isinstance(snd, str) and snd.strip().upper() in SOUNDSCAPES:
        st.setdefault("environment", {})["soundscape"] = snd.strip().upper()

    env_name = patch.get("environment")
    if isinstance(env_name, str) and env_name.strip():
        if actor == "user" or not st.get("environment", {}).get("environment_locked", False):
            matched_env = next((e for e in ENVIRONMENT_CATALOG if e["name"].lower() == env_name.strip().lower()), None)
            if matched_env:
                env_obj = st.setdefault("environment", {})
                env_obj["current_environment"] = matched_env["name"]
                env_obj["lighting"] = matched_env["lighting"]
                env_obj["accent_hex"] = matched_env["accent_hex"]

    cp = patch.get("calling_prefs")
    if isinstance(cp, dict):
        for k, val in cp.items():
            if k not in st["calling_prefs"]:
                continue
            if k in ("quiet_hours_start", "quiet_hours_end", "max_daily_proactive", "rejected_cooldown_sec"):
                st["calling_prefs"][k] = int(val)
            else:
                st["calling_prefs"][k] = bool(val)

    if "auto_adapt" in patch and patch.get("auto_adapt"):
        mode = st.get("personality_mode", "EVERYDAY")
        if st["wardrobe"].get("wardrobe_autonomy") in ("AUTOMATIC", "INDEPENDENT"):
            if mode == "WORK_FOCUS":
                st["wardrobe"]["current_outfit"] = "Technical Field Jacket"
            elif mode in ("WARM_COMPANION", "AFFECTION", "ROMANTIC"):
                st["wardrobe"]["current_outfit"] = "Minimal Evening Charcoal"
            elif mode == "THEATRICAL":
                st["wardrobe"]["current_outfit"] = "Creative Studio Knit"
            else:
                st["wardrobe"]["current_outfit"] = "Basalt Tailored Blazer"
        if not st.get("environment", {}).get("environment_locked", False) and st.get("environment", {}).get("environment_autonomy") in ("PROACTIVE", "CREATIVE"):
            target_env = "Deep Focus Study" if mode == "WORK_FOCUS" else ("Evening Amber Lounge" if mode in ("WARM_COMPANION", "AFFECTION", "ROMANTIC") else "Central Residence")
            matched_env = next((e for e in ENVIRONMENT_CATALOG if e["name"] == target_env), None)
            if matched_env:
                st["environment"]["current_environment"] = matched_env["name"]
                st["environment"]["lighting"] = matched_env["lighting"]
                st["environment"]["accent_hex"] = matched_env["accent_hex"]

    return _save_state(st, db_path)


def handle_call_action(
    action: str,
    reason: str = "",
    now_hour: Optional[int] = None,
    db_path: Path = DEFAULT_EMBODIMENT_DB,
) -> Dict[str, Any]:
    st = load_embodiment_state(db_path)
    act = (action or "").strip().lower()
    prefs = st["calling_prefs"]
    tracker = st["proactive_tracker"]
    now_ts = time.time()
    hour = datetime.datetime.now().hour if now_hour is None else int(now_hour) % 24

    if act == "start":
        if not prefs.get("user_can_call", True):
            return {"ok": False, "error": "User calling is disabled in Calling Control Panel", "state": st}
        st["active_call"] = {
            "call_id": str(uuid.uuid4())[:8],
            "status": "IN_CALL",
            "initiator": "user",
            "reason": reason or "User initiated voice call",
            "started_at": now_ts,
        }
        st["neurochem_100"]["dopamine_sim"] = _clamp100(st["neurochem_100"]["dopamine_sim"] + 8.0)
        st = _save_state(st, db_path)
        return {"ok": True, "call": st["active_call"], "state": st}

    if act == "trigger_proactive":
        if prefs.get("quiet_mode", False) or st.get("personality_mode") == "QUIET":
            return {"ok": False, "error": "Blocked by Quiet Mode", "state": st}
        if not prefs.get("aadya_can_initiate", False):
            return {"ok": False, "error": "AADYA proactive calling is OFF", "state": st}
        if prefs.get("quiet_hours_enabled", True) and _is_in_quiet_hours(
            hour,
            int(prefs.get("quiet_hours_start", 22)),
            int(prefs.get("quiet_hours_end", 7)),
        ):
            return {"ok": False, "error": "Blocked by Quiet Hours", "state": st}
        today = _today_str()
        if tracker.get("day") != today:
            tracker["day"] = today
            tracker["calls_today"] = 0
        if int(tracker.get("calls_today", 0)) >= int(prefs.get("max_daily_proactive", 1)):
            return {"ok": False, "error": "Daily proactive call limit reached", "state": st}
        cooldown = int(prefs.get("rejected_cooldown_sec", 3600))
        last_rej = float(tracker.get("last_rejected_at", 0.0))
        if last_rej > 0 and (now_ts - last_rej) < cooldown:
            return {"ok": False, "error": "Blocked by rejected-call cooldown", "state": st}

        tracker["calls_today"] = int(tracker.get("calls_today", 0)) + 1
        st["active_call"] = {
            "call_id": str(uuid.uuid4())[:8],
            "status": "RINGING",
            "initiator": "AZ-001",
            "reason": reason or "AADYA check-in",
            "started_at": now_ts,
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

    if act in ("reject", "decline"):
        prev = st["active_call"]
        _record_call_history(
            prev.get("call_id", "") or str(uuid.uuid4())[:8],
            prev.get("initiator", "AZ-001"),
            "REJECTED",
            prev.get("reason", reason or "Declined by user"),
            float(prev.get("started_at", now_ts)),
            now_ts,
            db_path=db_path,
        )
        st["proactive_tracker"]["last_rejected_at"] = now_ts
        st["active_call"] = {"call_id": "", "status": "IDLE", "initiator": "", "reason": "", "started_at": 0.0}
        st = _save_state(st, db_path)
        return {"ok": True, "call": st["active_call"], "state": st}

    if act == "end":
        prev = st["active_call"]
        started_at = float(prev.get("started_at", 0.0))
        _record_call_history(
            prev.get("call_id", ""),
            prev.get("initiator", "user"),
            "COMPLETED",
            prev.get("reason", ""),
            started_at,
            now_ts,
            db_path=db_path,
        )
        if started_at > 0:
            dur_s = max(0, int(now_ts - started_at))
            reason_txt = (prev.get("reason") or "voice session").strip()
            store_user_memory(
                f"Call completed ({dur_s}s, mode={st.get('personality_mode', 'EVERYDAY')}): {reason_txt}",
                category="call_summary",
                db_path=db_path,
            )
        st["active_call"] = {"call_id": "", "status": "IDLE", "initiator": "", "reason": "", "started_at": 0.0}
        st = _save_state(st, db_path)
        return {"ok": True, "call": st["active_call"], "state": st}

    return {"ok": False, "error": f"Unknown call action '{act}'", "state": st}


def apply_neuro_decay(
    dt_sec: float,
    half_life_sec: float = 1800.0,
    db_path: Path = DEFAULT_EMBODIMENT_DB,
) -> Dict[str, Any]:
    """Gradually decays simulated neurochemistry toward baseline defaults over elapsed time."""
    st = load_embodiment_state(db_path)
    if dt_sec <= 0 or half_life_sec <= 0:
        return st
    alpha = 1.0 - (0.5 ** (dt_sec / half_life_sec))
    n100 = st.setdefault("neurochem_100", dict(DEFAULT_NEUROCHEM_100))
    for key, base in DEFAULT_NEUROCHEM_100.items():
        if key in ("excitement", "emotional_stability", "intimacy_drive"):
            continue
        cur = float(n100.get(key, base))
        n100[key] = _clamp100(cur + (base - cur) * alpha)
    return _save_state(st, db_path)


def get_personality_state(limit: int = 20, db_path: Path = DEFAULT_EMBODIMENT_DB) -> Dict[str, Any]:
    st = load_embodiment_state(db_path)
    history: List[Dict[str, Any]] = []
    if db_path.exists():
        conn = _ensure_db(db_path)
        try:
            rows = conn.execute(
                "SELECT id, trait, old_val, new_val, reason, source, created_at FROM aadya_personality_history ORDER BY id DESC LIMIT ?",
                (max(1, min(limit, 100)),),
            ).fetchall()
            history = [
                {
                    "id": r[0],
                    "trait": r[1],
                    "old_val": r[2],
                    "new_val": r[3],
                    "reason": r[4],
                    "source": r[5],
                    "created_at": r[6],
                }
                for r in rows
            ]
        finally:
            conn.close()
    return {
        "traits": st.get("personality_traits", dict(DEFAULT_PERSONALITY_TRAITS)),
        "history": history,
    }


def evolve_personality_trait(
    trait: str,
    delta: float,
    reason: str,
    source: str = "interaction",
    db_path: Path = DEFAULT_EMBODIMENT_DB,
) -> Dict[str, Any]:
    """Gradually evolves a personality trait (clamped +/-5 per event) with full provenance."""
    key = (trait or "").strip().lower()
    if key not in DEFAULT_PERSONALITY_TRAITS:
        return {"ok": False, "error": f"Unknown personality trait '{trait}'"}
    clean_reason = (reason or "").strip()[:200]
    if not clean_reason:
        return {"ok": False, "error": "Evolution reason is required for provenance"}

    st = load_embodiment_state(db_path)
    traits = st.setdefault("personality_traits", dict(DEFAULT_PERSONALITY_TRAITS))
    old_val = float(traits.get(key, DEFAULT_PERSONALITY_TRAITS[key]))
    bounded_delta = max(-5.0, min(5.0, float(delta)))
    new_val = _clamp100(old_val + bounded_delta)
    traits[key] = new_val
    _save_state(st, db_path)

    conn = _ensure_db(db_path)
    try:
        cur = conn.execute(
            """
            INSERT INTO aadya_personality_history (trait, old_val, new_val, reason, source, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (key, old_val, new_val, clean_reason, (source or "interaction")[:40], time.time()),
        )
        conn.commit()
        hid = cur.lastrowid
    finally:
        conn.close()

    return {"ok": True, "history_id": hid, "trait": key, "old_val": old_val, "new_val": new_val, "reason": clean_reason}


def rollback_personality_trait(history_id: int, db_path: Path = DEFAULT_EMBODIMENT_DB) -> Dict[str, Any]:
    if not db_path.exists():
        return {"ok": False, "error": "No personality history found"}
    conn = _ensure_db(db_path)
    try:
        row = conn.execute(
            "SELECT trait, old_val FROM aadya_personality_history WHERE id = ?",
            (int(history_id),),
        ).fetchone()
    finally:
        conn.close()
    if not row:
        return {"ok": False, "error": f"History entry #{history_id} not found"}
    trait, old_val = row[0], float(row[1])
    st = load_embodiment_state(db_path)
    st.setdefault("personality_traits", dict(DEFAULT_PERSONALITY_TRAITS))[trait] = old_val
    _save_state(st, db_path)
    return {"ok": True, "trait": trait, "restored_val": old_val, "rolled_back_id": int(history_id)}


def reset_personality_traits(db_path: Path = DEFAULT_EMBODIMENT_DB) -> Dict[str, Any]:
    st = load_embodiment_state(db_path)
    st["personality_traits"] = dict(DEFAULT_PERSONALITY_TRAITS)
    _save_state(st, db_path)
    return {"ok": True, "traits": st["personality_traits"]}


def schedule_communication(
    kind: str,
    message: str,
    delay_sec: int = 0,
    db_path: Path = DEFAULT_EMBODIMENT_DB,
) -> Dict[str, Any]:
    k = (kind or "MESSAGE").strip().upper()
    if k not in ("MESSAGE", "CALL"):
        return {"ok": False, "error": "kind must be MESSAGE or CALL"}
    msg = (message or "").strip()[:240]
    if not msg:
        return {"ok": False, "error": "message is required"}
    now_ts = time.time()
    due_at = now_ts + max(0, int(delay_sec))
    conn = _ensure_db(db_path)
    try:
        cur = conn.execute(
            "INSERT INTO aadya_scheduled_comms (kind, message, due_at, status, created_at) VALUES (?, ?, ?, 'PENDING', ?)",
            (k, msg, due_at, now_ts),
        )
        conn.commit()
        return {"ok": True, "id": cur.lastrowid, "kind": k, "message": msg, "due_at": due_at, "status": "PENDING"}
    finally:
        conn.close()


def list_scheduled_comms(limit: int = 20, db_path: Path = DEFAULT_EMBODIMENT_DB) -> List[Dict[str, Any]]:
    if not db_path.exists():
        return []
    conn = _ensure_db(db_path)
    try:
        rows = conn.execute(
            "SELECT id, kind, message, due_at, status, created_at FROM aadya_scheduled_comms ORDER BY id DESC LIMIT ?",
            (max(1, min(limit, 50)),),
        ).fetchall()
        return [
            {"id": r[0], "kind": r[1], "message": r[2], "due_at": r[3], "status": r[4], "created_at": r[5]}
            for r in rows
        ]
    finally:
        conn.close()


def evaluate_due_communications(
    now_ts: Optional[float] = None,
    now_hour: Optional[int] = None,
    db_path: Path = DEFAULT_EMBODIMENT_DB,
) -> Dict[str, Any]:
    """Processes due scheduled messages & proactive calls while enforcing quiet hours and caps."""
    if not db_path.exists():
        return {"processed": 0, "dispatched": []}
    ts = time.time() if now_ts is None else float(now_ts)
    hour = datetime.datetime.now().hour if now_hour is None else int(now_hour) % 24
    st = load_embodiment_state(db_path)
    prefs = st["calling_prefs"]

    conn = _ensure_db(db_path)
    dispatched: List[Dict[str, Any]] = []
    try:
        rows = conn.execute(
            "SELECT id, kind, message FROM aadya_scheduled_comms WHERE status = 'PENDING' AND due_at <= ? ORDER BY id ASC LIMIT 10",
            (ts,),
        ).fetchall()
        for cid, kind, msg in rows:
            if kind == "CALL":
                res = handle_call_action("trigger_proactive", reason=msg, now_hour=hour, db_path=db_path)
                new_status = "DISPATCHED" if res.get("ok") else "BLOCKED"
            else:
                quiet = prefs.get("quiet_mode", False) or st.get("personality_mode") == "QUIET"
                in_qh = prefs.get("quiet_hours_enabled", True) and _is_in_quiet_hours(
                    hour, int(prefs.get("quiet_hours_start", 22)), int(prefs.get("quiet_hours_end", 7))
                )
                new_status = "BLOCKED" if (quiet or in_qh) else "DISPATCHED"
            conn.execute("UPDATE aadya_scheduled_comms SET status = ? WHERE id = ?", (new_status, cid))
            dispatched.append({"id": cid, "kind": kind, "message": msg, "status": new_status})
        conn.commit()
    finally:
        conn.close()
    return {"processed": len(dispatched), "dispatched": dispatched}


def create_routine(
    title: str,
    kind: str = "REMINDER",
    interval_minutes: int = 60,
    db_path: Path = DEFAULT_EMBODIMENT_DB,
) -> Dict[str, Any]:
    clean_title = (title or "").strip()[:160]
    if not clean_title:
        return {"ok": False, "error": "Routine title required"}
    k = (kind or "REMINDER").strip().upper()
    if k not in ("REMINDER", "BRIEFING", "CHECKIN"):
        k = "REMINDER"
    interval = max(1, min(int(interval_minutes or 60), 10080))
    now = time.time()
    next_run = now + interval * 60.0
    conn = _ensure_db(db_path)
    try:
        cur = conn.execute(
            "INSERT INTO aadya_routines (title, kind, interval_minutes, enabled, last_run_at, next_run_at, created_at) "
            "VALUES (?, ?, ?, 1, 0.0, ?, ?)",
            (clean_title, k, interval, next_run, now),
        )
        conn.commit()
        return {
            "ok": True,
            "id": cur.lastrowid,
            "title": clean_title,
            "kind": k,
            "interval_minutes": interval,
            "enabled": True,
            "next_run_at": next_run,
        }
    finally:
        conn.close()


def list_routines(limit: int = 25, db_path: Path = DEFAULT_EMBODIMENT_DB) -> List[Dict[str, Any]]:
    if not db_path.exists():
        return []
    conn = _ensure_db(db_path)
    try:
        rows = conn.execute(
            "SELECT id, title, kind, interval_minutes, enabled, last_run_at, next_run_at, created_at "
            "FROM aadya_routines ORDER BY id DESC LIMIT ?",
            (max(1, min(limit, 50)),),
        ).fetchall()
        return [
            {
                "id": r[0],
                "title": r[1],
                "kind": r[2],
                "interval_minutes": r[3],
                "enabled": bool(r[4]),
                "last_run_at": r[5],
                "next_run_at": r[6],
                "created_at": r[7],
            }
            for r in rows
        ]
    finally:
        conn.close()


def toggle_routine(
    routine_id: int,
    enabled: bool,
    db_path: Path = DEFAULT_EMBODIMENT_DB,
) -> Dict[str, Any]:
    conn = _ensure_db(db_path)
    try:
        cur = conn.execute(
            "UPDATE aadya_routines SET enabled = ? WHERE id = ?",
            (1 if enabled else 0, int(routine_id)),
        )
        conn.commit()
        return {"ok": cur.rowcount > 0, "id": int(routine_id), "enabled": bool(enabled)}
    finally:
        conn.close()


def delete_routine(routine_id: int, db_path: Path = DEFAULT_EMBODIMENT_DB) -> Dict[str, Any]:
    conn = _ensure_db(db_path)
    try:
        cur = conn.execute("DELETE FROM aadya_routines WHERE id = ?", (int(routine_id),))
        conn.commit()
        return {"ok": cur.rowcount > 0, "id": int(routine_id)}
    finally:
        conn.close()


def evaluate_due_routines(
    now_ts: Optional[float] = None,
    db_path: Path = DEFAULT_EMBODIMENT_DB,
) -> Dict[str, Any]:
    """Triggers enabled due routines by enqueueing proactive messages and advancing next_run_at."""
    if not db_path.exists():
        return {"triggered": 0, "routines": []}
    ts = time.time() if now_ts is None else float(now_ts)
    conn = _ensure_db(db_path)
    triggered: List[Dict[str, Any]] = []
    try:
        rows = conn.execute(
            "SELECT id, title, kind, interval_minutes FROM aadya_routines "
            "WHERE enabled = 1 AND next_run_at <= ? ORDER BY id ASC LIMIT 10",
            (ts,),
        ).fetchall()
        for rid, title, kind, interval in rows:
            next_run = ts + max(1, int(interval)) * 60.0
            conn.execute(
                "UPDATE aadya_routines SET last_run_at = ?, next_run_at = ? WHERE id = ?",
                (ts, next_run, rid),
            )
            triggered.append({"id": rid, "title": title, "kind": kind})
        conn.commit()
    finally:
        conn.close()

    for item in triggered:
        schedule_communication(
            kind="MESSAGE",
            message=f"[{item['kind']}] {item['title']}",
            delay_sec=0,
            db_path=db_path,
        )
    return {"triggered": len(triggered), "routines": triggered}


def create_aadya_backup(
    db_path: Path = DEFAULT_EMBODIMENT_DB,
    backup_dir: Path = DEFAULT_BACKUP_DIR,
) -> Dict[str, Any]:
    """Creates a verifiable JSON state snapshot with SHA-256 digest on POCO."""
    backup_dir.mkdir(parents=True, exist_ok=True)
    ts = time.time()
    stamp = datetime.datetime.fromtimestamp(ts).strftime("%Y%m%d_%H%M%S")
    payload = {
        "schema_version": 1,
        "agent_id": "AZ-001",
        "created_at": ts,
        "embodiment": load_embodiment_state(db_path),
        "personality": get_personality_state(db_path=db_path),
        "call_history": list_call_history(limit=50, db_path=db_path),
        "scheduled_comms": list_scheduled_comms(limit=50, db_path=db_path),
        "routines": list_routines(limit=50, db_path=db_path),
    }
    raw = json.dumps(payload, indent=2, sort_keys=True).encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()
    filename = f"aadya_backup_{stamp}_{digest[:8]}.json"
    out_path = backup_dir / filename
    out_path.write_bytes(raw)

    # Keep only the 10 most recent snapshots
    existing = sorted(backup_dir.glob("aadya_backup_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    for stale in existing[10:]:
        stale.unlink(missing_ok=True)

    return {
        "ok": True,
        "filename": filename,
        "size_bytes": len(raw),
        "sha256": digest,
        "created_at": ts,
    }


def list_aadya_backups(
    limit: int = 10,
    backup_dir: Path = DEFAULT_BACKUP_DIR,
) -> List[Dict[str, Any]]:
    if not backup_dir.exists():
        return []
    files = sorted(backup_dir.glob("aadya_backup_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    items: List[Dict[str, Any]] = []
    for p in files[: max(1, min(limit, 20))]:
        raw = p.read_bytes()
        items.append(
            {
                "filename": p.name,
                "size_bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "created_at": p.stat().st_mtime,
            }
        )
    return items


def restore_aadya_backup(
    filename: str,
    expected_sha256: str = "",
    db_path: Path = DEFAULT_EMBODIMENT_DB,
    backup_dir: Path = DEFAULT_BACKUP_DIR,
) -> Dict[str, Any]:
    """Fail-closed SHA-256 verified restore of AADYA embodiment & personality state."""
    safe_name = Path(filename or "").name
    if not safe_name.startswith("aadya_backup_") or not safe_name.endswith(".json"):
        return {"ok": False, "error": "Invalid backup filename"}
    target = (backup_dir / safe_name).resolve()
    try:
        target.relative_to(backup_dir.resolve())
    except ValueError:
        return {"ok": False, "error": "Path traversal rejected"}
    if not target.exists():
        return {"ok": False, "error": "Backup file not found"}

    raw = target.read_bytes()
    actual_sha = hashlib.sha256(raw).hexdigest()
    if expected_sha256 and actual_sha != expected_sha256.strip().lower():
        return {"ok": False, "error": "SHA-256 verification failed"}

    data = json.loads(raw.decode("utf-8"))
    emb = data.get("embodiment")
    if not isinstance(emb, dict):
        return {"ok": False, "error": "Invalid backup payload"}

    # Always restore into safe EVERYDAY non-intimate state
    emb["personality_mode"] = "EVERYDAY" if emb.get("personality_mode") in SENSITIVE_MODES else emb.get("personality_mode", "EVERYDAY")
    emb["intimate_mode_enabled"] = False
    emb.setdefault("mode_controls", {})["session_expires_at"] = 0.0
    if isinstance(data.get("personality", {}).get("traits"), dict):
        emb["personality_traits"] = {
            k: _clamp100(v) for k, v in data["personality"]["traits"].items()
            if k in DEFAULT_PERSONALITY_TRAITS
        }
    _save_state(emb, db_path)
    return {"ok": True, "filename": safe_name, "sha256": actual_sha}


def store_user_memory(
    content: str,
    category: str = "user_memory",
    db_path: Path = DEFAULT_EMBODIMENT_DB,
) -> Dict[str, Any]:
    clean = (content or "").strip()[:500]
    if not clean:
        return {"ok": False, "error": "Memory content required"}
    conn = _ensure_db(db_path)
    try:
        now = time.time()
        cat = (category or "user_memory")[:40]
        cur = conn.execute(
            "INSERT INTO aadya_memories (category, content, created_at) VALUES (?, ?, ?)",
            (cat, clean, now),
        )
        try:
            conn.execute(
                "INSERT INTO aadya_memories_fts (rowid, content, category) VALUES (?, ?, ?)",
                (cur.lastrowid, clean, cat),
            )
        except sqlite3.OperationalError:
            pass
        conn.commit()
        return {"ok": True, "id": cur.lastrowid, "content": clean, "created_at": now}
    finally:
        conn.close()


def delete_user_memory(memory_id: int, db_path: Path = DEFAULT_EMBODIMENT_DB) -> Dict[str, Any]:
    conn = _ensure_db(db_path)
    try:
        cur = conn.execute("DELETE FROM aadya_memories WHERE id = ?", (int(memory_id),))
        try:
            conn.execute("DELETE FROM aadya_memories_fts WHERE rowid = ?", (int(memory_id),))
        except sqlite3.OperationalError:
            pass
        conn.commit()
        return {"ok": cur.rowcount > 0, "id": int(memory_id)}
    finally:
        conn.close()


def _trigram_cosine(a: str, b: str) -> float:
    sa = (a or "").lower()
    sb = (b or "").lower()
    if len(sa) < 3 or len(sb) < 3:
        return 0.0
    va = {sa[i : i + 3] for i in range(len(sa) - 2)}
    vb = {sb[i : i + 3] for i in range(len(sb) - 2)}
    if not va or not vb:
        return 0.0
    inter = len(va & vb)
    return inter / ((len(va) * len(vb)) ** 0.5)


def recall_user_memories(
    query: str = "",
    limit: int = 3,
    db_path: Path = DEFAULT_EMBODIMENT_DB,
) -> List[Dict[str, Any]]:
    if not db_path.exists():
        return []
    tokens = ["".join(ch for ch in t.lower() if ch.isalnum()) for t in (query or "").split()]
    tokens = [t for t in tokens if len(t) >= 3][:4]
    conn = _ensure_db(db_path)
    try:
        rows: List[Any] = []
        if tokens:
            try:
                fts_query = " OR ".join(f"{t}*" for t in tokens)
                rows = conn.execute(
                    "SELECT m.id, m.category, m.content, m.created_at "
                    "FROM aadya_memories_fts f JOIN aadya_memories m ON m.id = f.rowid "
                    "WHERE aadya_memories_fts MATCH ? ORDER BY rank LIMIT ?",
                    (fts_query, max(1, min(limit * 3, 20))),
                ).fetchall()
            except sqlite3.OperationalError:
                rows = []
            if not rows:
                all_rows = conn.execute(
                    "SELECT id, category, content, created_at FROM aadya_memories ORDER BY id DESC LIMIT 100"
                ).fetchall()
                scored = sorted(
                    ((_trigram_cosine(query, r[2]), r) for r in all_rows),
                    key=lambda x: x[0],
                    reverse=True,
                )
                rows = [r for sc, r in scored if sc >= 0.12][: max(1, min(limit, 10))]
        if not rows:
            rows = conn.execute(
                "SELECT id, category, content, created_at FROM aadya_memories ORDER BY id DESC LIMIT ?",
                (max(1, min(limit, 10)),),
            ).fetchall()
        elif query.strip():
            rows = sorted(rows, key=lambda r: _trigram_cosine(query, r[2]), reverse=True)[: max(1, min(limit, 10))]
        return [
            {"id": r[0], "category": r[1], "content": r[2], "created_at": r[3]}
            for r in rows[: max(1, min(limit, 10))]
        ]
    finally:
        conn.close()


def enrich_prompt_with_living_context(
    user_text: str,
    privacy_scope: str = "PUBLIC_SAFE",
    db_path: Path = DEFAULT_EMBODIMENT_DB,
) -> str:
    """Prepends AADYA's live embodiment state and recalled memories to LLM prompts."""
    st = load_embodiment_state(db_path)
    ctx_parts = [
        f"mode={st.get('personality_mode', 'EVERYDAY')}",
        f"mood={st.get('mood_label', 'CALM')}",
        f"outfit={st.get('wardrobe', {}).get('current_outfit', 'Basalt Tailored Blazer')}",
        f"env={st.get('environment', {}).get('current_environment', 'Central Residence')}",
    ]
    recalled_snippets: List[str] = []
    if (privacy_scope or "").upper() != "RESTRICTED":
        for m in recall_user_memories(user_text, limit=3, db_path=db_path):
            recalled_snippets.append(m["content"][:100])
    header = "[AADYA CONTEXT: " + ", ".join(ctx_parts)
    if recalled_snippets:
        header += " | MEMORIES: " + " ; ".join(recalled_snippets)
    header += "]"
    return f"{header}\n{user_text}"
