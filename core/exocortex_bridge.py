"""
Optional AADYA-EXOCORTEX Offload Client (AZ-079 / GCP Worker Bridge).
Disabled by default unless AEONIX_ENABLE_EXOCORTEX=1 and EXOCORTEX_URL are set.
Routes EVERY outbound payload through PRIVACY GATE (AZ-050) and FINANCE-LOCK.
Returns honest EXOCORTEX_OFFLINE / UNAVAILABLE when unconfigured or unreachable.
"""

import hashlib
import hmac
import json
import os
from typing import Any, Dict, Optional
import httpx

from aeonix.core.privacy_gate import check_finance_lock, scrub_for_egress

ALLOWED_OFFLOAD_AGENTS = {"ORACLE", "PANOPTES", "ANALYST", "FORGE", "AZ-045", "AZ-047", "AZ-005", "AZ-023"}


def is_exocortex_enabled() -> bool:
    return (
        os.getenv("AEONIX_ENABLE_EXOCORTEX", "0").strip() == "1"
        and bool(os.getenv("EXOCORTEX_URL", "").strip())
    )


async def get_exocortex_status(transport: Optional[httpx.AsyncBaseTransport] = None) -> Dict[str, Any]:
    if not is_exocortex_enabled():
        return {
            "enabled": False,
            "status": "EXOCORTEX_OFFLINE",
            "reason": "Disabled or EXOCORTEX_URL unset",
        }
    url = os.getenv("EXOCORTEX_URL", "").strip().rstrip("/")
    tok = os.getenv("EXOCORTEX_BEARER_TOKEN", "").strip()
    hmac_secret = os.getenv("EXOCORTEX_HMAC_SECRET", "").strip()
    headers = {"Authorization": f"Bearer {tok}"}
    if hmac_secret:
        headers["X-Aeonix-Signature"] = hmac.new(hmac_secret.encode("utf-8"), b"", hashlib.sha256).hexdigest()
    try:
        async with httpx.AsyncClient(timeout=2.0, transport=transport) as client:
            resp = await client.get(f"{url}/health", headers=headers)
            if resp.status_code == 200:
                data = resp.json()
                return {"enabled": True, "status": "ONLINE", "worker": data}
            return {"enabled": True, "status": "UNAVAILABLE", "http_status": resp.status_code}
    except Exception as exc:
        return {"enabled": True, "status": "EXOCORTEX_OFFLINE", "reason": str(exc)}


async def offload_to_exocortex(
    agent: str,
    prompt: str,
    privacy_scope: str = "PUBLIC_SAFE",
    risk_tier: str = "R1",
    job_id: Optional[str] = None,
    transport: Optional[httpx.AsyncBaseTransport] = None,
) -> Dict[str, Any]:
    if str(risk_tier).upper() in ("R4", "R5"):
        return {
            "success": False,
            "status": "FORBIDDEN",
            "reason": "R4/R5 actions are strictly gated on POCO with Argon2id",
        }

    fin_blocked, fin_reason = check_finance_lock(prompt)
    if fin_blocked:
        return {"success": False, "status": "BLOCKED", "reason": fin_reason}

    scrub = scrub_for_egress(prompt, privacy_scope=privacy_scope)
    if not scrub["allowed_cloud"]:
        return {
            "success": False,
            "status": "QUARANTINED_LOCAL_ONLY",
            "reason": f"Privacy scope '{scrub['privacy_scope']}' barred from Exocortex egress",
        }

    norm_agent = str(agent or "ORACLE").upper()
    if norm_agent not in ALLOWED_OFFLOAD_AGENTS:
        return {
            "success": False,
            "status": "FORBIDDEN",
            "reason": f"Agent '{norm_agent}' not allowed for Exocortex R0-R3 offload",
        }

    if not is_exocortex_enabled():
        return {
            "success": False,
            "status": "EXOCORTEX_OFFLINE",
            "redacted": scrub["redacted"],
            "reason": "Exocortex unconfigured; run locally on POCO",
        }

    url = os.getenv("EXOCORTEX_URL", "").strip().rstrip("/")
    tok = os.getenv("EXOCORTEX_BEARER_TOKEN", "").strip()
    hmac_secret = os.getenv("EXOCORTEX_HMAC_SECRET", "").strip()
    body_dict: Dict[str, Any] = {"agent": norm_agent, "prompt": scrub["redacted_text"]}
    if job_id:
        body_dict["job_id"] = job_id
    raw_bytes = json.dumps(body_dict).encode("utf-8")

    headers = {
        "Authorization": f"Bearer {tok}",
        "Content-Type": "application/json",
    }
    if hmac_secret:
        headers["X-Aeonix-Signature"] = hmac.new(
            hmac_secret.encode("utf-8"), raw_bytes, hashlib.sha256
        ).hexdigest()

    try:
        async with httpx.AsyncClient(timeout=4.0, transport=transport) as client:
            resp = await client.post(f"{url}/jobs/submit", headers=headers, content=raw_bytes)
            if resp.status_code == 200:
                job = resp.json()
                return {
                    "success": True,
                    "status": job.get("state", "COMPLETED"),
                    "redacted": scrub["redacted"],
                    "redacted_fields": scrub["redacted_fields"],
                    "job": job,
                }
            return {
                "success": False,
                "status": "UNAVAILABLE",
                "http_status": resp.status_code,
                "redacted": scrub["redacted"],
            }
    except Exception as exc:
        return {
            "success": False,
            "status": "EXOCORTEX_OFFLINE",
            "redacted": scrub["redacted"],
            "reason": str(exc),
        }
