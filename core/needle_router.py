"""
Cactus Needle 3 Ultra-Fast Tool Router (<80 MB Peak RAM, ~260 tok/s on Dimensity 810).

Provides grammar-constrained JSON tool routing for AADYA / Lavender natural-language
commands (delegate_agent, check_github_status, switch_habitat) without spawning 4B LLMs.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any, Dict, Optional

CACTUS_BIN = Path.home() / "aeonix" / "cactus" / "android-arm64" / "cactus"
NEEDLE3_WEIGHTS = Path.home() / "aeonix" / "cactus" / "needle3.cact"
NEEDLE3_TOOLS = Path.home() / "aeonix" / "cactus" / "lavender_tools.json"


def is_needle3_ready() -> bool:
    return CACTUS_BIN.is_file() and NEEDLE3_WEIGHTS.is_file() and NEEDLE3_TOOLS.is_file()


def route_tool_with_needle3(query: str, min_confidence: float = 0.25) -> Optional[Dict[str, Any]]:
    """Run Needle 3 tool routing; returns top function call dict or None if unavailable/low confidence."""
    if not query or not is_needle3_ready():
        return None
    try:
        proc = subprocess.run(
            [
                str(CACTUS_BIN),
                "--model",
                str(NEEDLE3_WEIGHTS),
                "--tools",
                str(NEEDLE3_TOOLS),
                "--prompt",
                query.strip()[:300],
            ],
            capture_output=True,
            text=True,
            timeout=2.5,
            check=False,
        )
        if proc.returncode != 0:
            return None
        for line in reversed(proc.stdout.splitlines()):
            line = line.strip()
            if line.startswith("{") and '"function_calls"' in line:
                data = json.loads(line)
                calls = data.get("function_calls") or []
                conf = float(data.get("confidence", 0.0))
                if data.get("success") and calls and conf >= min_confidence:
                    return {
                        "name": calls[0]["name"],
                        "arguments": calls[0].get("arguments") or {},
                        "confidence": conf,
                        "decode_tps": data.get("decode_tps"),
                        "peak_ram_mb": data.get("peak_ram_mb"),
                    }
    except Exception:
        return None
    return None
