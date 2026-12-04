"""
SPECTRA (AZ-060) Sub-50ms RapidFuzz/difflib IPTV M3U Channel Search (Zero LLM Wakeup).
Reads local legal M3U playlists (AEONIX_M3U_PATH or ~/world_channels.m3u).
"""

import difflib
import os
import re
import time
from typing import Any, Dict, List, Optional

_EXTINF_RE = re.compile(r"#EXTINF:[^,]*,(.*)$")


def resolve_m3u_path(custom_path: Optional[str] = None) -> Optional[str]:
    candidates = [
        custom_path,
        os.getenv("AEONIX_M3U_PATH"),
        os.path.expanduser("~/world_channels.m3u"),
    ]
    for p in candidates:
        if p and os.path.isfile(p):
            return p
    return None


def load_m3u_channels(m3u_path: Optional[str] = None, limit: int = 500) -> List[Dict[str, str]]:
    path = resolve_m3u_path(m3u_path)
    if not path:
        return []
    channels: List[Dict[str, str]] = []
    pending_name: Optional[str] = None
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            for raw in f:
                line = raw.strip()
                if not line:
                    continue
                if line.startswith("#EXTINF"):
                    m = _EXTINF_RE.search(line)
                    pending_name = m.group(1).strip() if m else "Unknown Channel"
                elif not line.startswith("#") and (line.startswith("http://") or line.startswith("https://")):
                    channels.append({"name": pending_name or "Stream", "url": line})
                    pending_name = None
                    if len(channels) >= limit:
                        break
    except Exception:
        return []
    return channels


def _fuzzy_score(query: str, target: str) -> float:
    q = query.lower().strip()
    t = target.lower().strip()
    if not q:
        return 100.0
    if q in t:
        return 95.0 + (len(q) / max(1, len(t))) * 5.0
    try:
        from rapidfuzz import fuzz
        return float(fuzz.token_sort_ratio(q, t))
    except ImportError:
        return difflib.SequenceMatcher(None, q, t).ratio() * 100.0


def search_channels(
    query: str,
    m3u_path: Optional[str] = None,
    limit: int = 15,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    channels = load_m3u_channels(m3u_path=m3u_path)
    if not channels:
        return {
            "agent_id": "AZ-060",
            "status": "UNKNOWN",
            "query": query,
            "latency_ms": round((time.perf_counter() - t0) * 1000, 2),
            "channels": [],
        }

    scored = []
    for ch in channels:
        score = _fuzzy_score(query, ch["name"])
        if not query.strip() or score >= 45.0:
            scored.append((score, ch))
    scored.sort(key=lambda x: x[0], reverse=True)
    top = [{**ch, "score": round(sc, 1)} for sc, ch in scored[:limit]]

    return {
        "agent_id": "AZ-060",
        "status": "AVAILABLE",
        "query": query,
        "latency_ms": round((time.perf_counter() - t0) * 1000, 2),
        "channels": top,
    }
