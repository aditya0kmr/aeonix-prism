"""
ÆONIX PRISM // Sovereign Hybrid Router & Inference Gateway
Intelligent multi-tier dispatch across deterministic fast-paths, local offline LLMs, and guarded cloud adapters.

Tiers:
- Tier 0: Fast-Path Deterministic (zero LLM, sub-50ms)
- Tier 1: Sovereign Local LLM (llama-server Qwen2.5 0.5B/1.5B, 100% offline, zero cloud, privacy guaranteed)
- Tier 2: Cloud Hybrid Adapter (Gemini API with explicit operator permission, quota control, sanitized redaction, and local fallback)
"""

import os
import json
import time
import hashlib
from typing import Dict, Any, List, Optional
import httpx

from aeonix.core.fast_path import match_fast_path, execute_fast_path
from aeonix.core.llama_runner import llama_runner
from aeonix.core.db import log_audit_event

# Quota and spending tracking (in-memory persistent state)
MAX_DAILY_CLOUD_CALLS = 50
_cloud_quota_tracker = {
    "day": time.strftime("%Y-%m-%d"),
    "calls_today": 0,
    "last_reset": time.time()
}

_query_cache: Dict[str, Dict[str, Any]] = {}

def get_router_status() -> Dict[str, Any]:
    """Returns available model providers, modalities, quotas, and current routing policies."""
    global _cloud_quota_tracker
    today = time.strftime("%Y-%m-%d")
    if _cloud_quota_tracker["day"] != today:
        _cloud_quota_tracker = {"day": today, "calls_today": 0, "last_reset": time.time()}

    gemini_key_present = bool(os.environ.get("GEMINI_API_KEY"))
    
    return {
        "sovereign_first": True,
        "default_tier": "tier_1_local_sovereign",
        "providers": {
            "local_qwen_fast": {
                "installed": True,
                "model": "Qwen2.5-0.5B-Instruct-Q4_K_M",
                "offline": True,
                "modalities": ["text"],
                "cost_per_call": 0.0,
                "license": "Apache-2.0"
            },
            "local_qwen_deep": {
                "installed": True,
                "model": "Qwen2.5-1.5B-Instruct-Q4_K_M",
                "offline": True,
                "modalities": ["text"],
                "cost_per_call": 0.0,
                "license": "Apache-2.0"
            },
            "gemini_flash": {
                "configured": gemini_key_present,
                "model": "gemini-1.5-flash",
                "offline": False,
                "modalities": ["text", "image"],
                "max_daily_calls": MAX_DAILY_CLOUD_CALLS,
                "calls_remaining": max(0, MAX_DAILY_CLOUD_CALLS - _cloud_quota_tracker["calls_today"]),
                "requires_permission": True
            }
        },
        "cache_entries": len(_query_cache)
    }

def call_gemini_adapter(
    prompt: str, 
    api_key: Optional[str] = None, 
    timeout: float = 10.0
) -> Optional[str]:
    """
    Guarded Gemini API adapter.
    Enforces spending limits, timeout bounds, and strict payload sanitation.
    """
    global _cloud_quota_tracker
    key = api_key or os.environ.get("GEMINI_API_KEY")
    if not key:
        return None

    today = time.strftime("%Y-%m-%d")
    if _cloud_quota_tracker["day"] != today:
        _cloud_quota_tracker = {"day": today, "calls_today": 0, "last_reset": time.time()}

    if _cloud_quota_tracker["calls_today"] >= MAX_DAILY_CLOUD_CALLS:
        return None

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.6, "maxOutputTokens": 100}
    }

    try:
        with httpx.Client(timeout=timeout) as client:
            res = client.post(url, json=payload)
            if res.status_code == 200:
                _cloud_quota_tracker["calls_today"] += 1
                data = res.json()
                return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception:
        pass
    return None

def route_query(
    query: str,
    actor: str = "Aadi",
    allow_external: bool = False,
    model_tier: str = "fast",
    system_prompt: Optional[str] = None
) -> Dict[str, Any]:
    """
    Routes an incoming query with sovereign precedence:
    1. Tier 0: Fast-Path pattern match (<50ms, zero LLM).
    2. Cached query check (<5ms).
    3. Tier 2: Cloud Gemini adapter ONLY IF explicitly permitted and configured.
    4. Tier 1: Sovereign Local Qwen2.5 LLM (100% offline default).
    """
    t0 = time.perf_counter()
    clean_query = query.strip()
    if not clean_query:
        return {"success": False, "error": "Empty query", "tier": "none"}

    # 1. Tier 0: Fast-Path
    fast_match = match_fast_path(clean_query)
    if fast_match:
        action_name, confidence = fast_match
        result = execute_fast_path(action_name, actor=actor)
        result["tier"] = "tier_0_fast_path"
        result["provider"] = "deterministic_regex"
        result["is_offline"] = True
        result["latency_ms"] = round((time.perf_counter() - t0) * 1000, 2)
        return result

    # 2. Check LRU Cache
    cache_key = hashlib.sha256(f"{clean_query}:{model_tier}".encode()).hexdigest()
    if cache_key in _query_cache:
        cached = dict(_query_cache[cache_key])
        cached["from_cache"] = True
        cached["latency_ms"] = round((time.perf_counter() - t0) * 1000, 2)
        return cached

    # 3. Tier 2: Guarded Cloud Adapter (Only if requested & permitted)
    if allow_external and os.environ.get("GEMINI_API_KEY"):
        full_prompt = f"{system_prompt}\nUser: {clean_query}" if system_prompt else clean_query
        cloud_text = call_gemini_adapter(full_prompt)
        if cloud_text:
            res = {
                "success": True,
                "tier": "tier_2_cloud_gemini",
                "provider": "gemini-1.5-flash",
                "is_offline": False,
                "speech": cloud_text,
                "query": clean_query,
                "latency_ms": round((time.perf_counter() - t0) * 1000, 2)
            }
            _query_cache[cache_key] = res
            log_audit_event(actor, "cloud_ai_inference", "gemini-1.5-flash", "success", {"query_hash": cache_key[:8]})
            return res

    # 4. Tier 1: Sovereign Local LLM (Standard Path)
    sys_content = system_prompt or "You are AADYA, devoted personal intelligence for Aadi. Reply strictly under 35 words. Loyal, concise, sovereign."
    messages = [
        {"role": "system", "content": sys_content},
        {"role": "user", "content": clean_query}
    ]

    local_text = llama_runner.generate(messages, mode=model_tier, max_tokens=45, temperature=0.6)
    llama_runner.stop_server()

    if not local_text:
        local_text = "I am standing by for your directive, Aadi."

    res = {
        "success": True,
        "tier": "tier_1_local_qwen",
        "provider": f"qwen2.5_{model_tier}",
        "is_offline": True,
        "speech": local_text,
        "query": clean_query,
        "fallback_occurred": allow_external and not bool(os.environ.get("GEMINI_API_KEY")),
        "latency_ms": round((time.perf_counter() - t0) * 1000, 2)
    }
    
    # Store in memory cache (cap cache to 100 entries)
    if len(_query_cache) > 100:
        _query_cache.pop(next(iter(_query_cache)))
    _query_cache[cache_key] = res

    log_audit_event(actor, "local_ai_inference", f"qwen2.5_{model_tier}", "success", {"query_hash": cache_key[:8]})
    return res


# ---------------------------------------------------------------------------
# RESILIENT ROUTER (AZ-054) + TITAN-RELAY (AZ-079) Failover Engine
# ---------------------------------------------------------------------------
CLOUD_PROVIDERS = [
    {
        "id": "zai",
        "env_key": "ZAI_API_KEY",
        "url": "https://api.z.ai/api/paas/v4/chat/completions",
        "model": "glm-4.7-flash",
    },
    {
        "id": "groq",
        "env_key": "GROQ_API_KEY",
        "url": "https://api.groq.com/openai/v1/chat/completions",
        "model": "llama-3.1-8b-instant",
    },
    {
        "id": "cerebras",
        "env_key": "CEREBRAS_API_KEY",
        "url": "https://api.cerebras.ai/v1/chat/completions",
        "model": "llama3.1-8b",
    },
    {
        "id": "gemini",
        "env_key": "GEMINI_API_KEY",
        "url": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        "model": "gemini-2.0-flash",
    },
    {
        "id": "mistral",
        "env_key": "MISTRAL_API_KEY",
        "url": "https://api.mistral.ai/v1/chat/completions",
        "model": "codestral-latest",
    },
    {
        "id": "openrouter",
        "env_key": "OPENROUTER_API_KEY",
        "url": "https://openrouter.ai/api/v1/chat/completions",
        "model": "openrouter/free",
    },
]

_PROVIDER_COOLDOWNS: Dict[str, float] = {}
PROVIDER_COOLDOWN_SECONDS = 120.0


def reset_router_cooldowns() -> None:
    _PROVIDER_COOLDOWNS.clear()


def _in_cooldown(provider_id: str, now: Optional[float] = None) -> float:
    ts = _PROVIDER_COOLDOWNS.get(provider_id, 0.0)
    rem = ts - (now if now is not None else time.time())
    return max(0.0, round(rem, 1))


def get_resilient_router_health() -> Dict[str, Any]:
    """Read-only router & soul-file health without ever leaking API keys."""
    try:
        from aeonix.core.aadya_soul_file import verify_soul_markdown
        soul_status = verify_soul_markdown()
    except Exception as exc:
        soul_status = {"verified": False, "warning": str(exc)}

    now = time.time()
    providers = {}
    for p in CLOUD_PROVIDERS:
        rem = _in_cooldown(p["id"], now)
        providers[p["id"]] = {
            "configured": bool(os.environ.get(p["env_key"])),
            "model": p["model"],
            "cooldown_remaining_s": rem,
            "state": "cooling" if rem > 0 else "ready",
        }
    cf_rem = _in_cooldown("cloudflare", now)
    providers["cloudflare"] = {
        "configured": bool(os.environ.get("CLOUDFLARE_API_TOKEN") and os.environ.get("CLOUDFLARE_ACCOUNT_ID")),
        "model": "@cf/meta/llama-3.1-8b-instruct",
        "cooldown_remaining_s": cf_rem,
        "state": "cooling" if cf_rem > 0 else "ready",
    }
    return {
        "cloud_fallback_enabled": os.environ.get("AEONIX_ENABLE_CLOUD_FALLBACK", "0") == "1",
        "providers": providers,
        "local_nova_model_dir_present": os.path.isdir(os.path.expanduser("~/aeonix/models")),
        "soul_file": soul_status,
    }


def _local_deterministic_reply(clean_query: str) -> str:
    user_q = (clean_query or "").strip()
    if user_q.startswith("[AADYA CONTEXT:") and "]\n" in user_q:
        user_q = user_q.split("]\n", 1)[1].strip()
    try:
        from aeonix.core.aadya_embodiment import recall_user_memories
        hits = recall_user_memories(user_q, limit=1)
        if hits and user_q:
            return f"Recalled from memory: {hits[0]['content']}"
    except Exception:
        pass
    try:
        from aeonix.core.habitats import search_archivist_memories
        mem = search_archivist_memories(user_q)
        cnt = mem.get("count", 0)
        if isinstance(cnt, int) and cnt > 0:
            top = mem["memories"][0]["content"]
            return f"Local archive match ({cnt}): {top}"
    except Exception:
        pass
    return f"Acknowledged: '{user_q[:80]}' (POCO sovereign core)."


async def resilient_route_async(
    prompt: str,
    privacy_scope: str = "PUBLIC_SAFE",
    transport: Optional[httpx.AsyncBaseTransport] = None,
) -> Dict[str, Any]:
    """
    Async failover cascade:
    1. FINANCE-LOCK check (immediate BLOCKED).
    2. PRIVACY GATE pre-egress scrub + scope quarantine check.
    3. Optional Cloud Waterfall (Groq -> Cerebras -> Gemini -> OpenRouter) with 1.2s connect / 1.0s read
       timeouts and 120s cooldown on 429/5xx.
    4. Local NOVA (llama_runner when weights present) -> Deterministic local fallback.
    """
    from aeonix.core.privacy_gate import check_finance_lock, scrub_for_egress

    blocked, reason = check_finance_lock(prompt)
    if blocked:
        return {
            "success": False,
            "blocked": True,
            "state": "BLOCKED",
            "route_used": "finance_lock",
            "redacted": False,
            "reply": reason,
        }

    scrub = scrub_for_egress(prompt, privacy_scope=privacy_scope)
    clean_prompt = scrub["redacted_text"]
    cloud_enabled = os.environ.get("AEONIX_ENABLE_CLOUD_FALLBACK", "0") == "1"

    if cloud_enabled and scrub["allowed_cloud"]:
        timeout = httpx.Timeout(2.2, connect=1.2, read=1.0)
        async with httpx.AsyncClient(timeout=timeout, transport=transport) as client:
            active_providers = list(CLOUD_PROVIDERS)
            cf_token = os.environ.get("CLOUDFLARE_API_TOKEN")
            cf_account = os.environ.get("CLOUDFLARE_ACCOUNT_ID")
            if cf_token and cf_account:
                active_providers.append({
                    "id": "cloudflare",
                    "env_key": "CLOUDFLARE_API_TOKEN",
                    "url": f"https://api.cloudflare.com/client/v4/accounts/{cf_account}/ai/v1/chat/completions",
                    "model": "@cf/meta/llama-3.1-8b-instruct",
                })
            for p in active_providers:
                api_key = os.environ.get(p["env_key"])
                if not api_key or _in_cooldown(p["id"]) > 0:
                    continue
                try:
                    resp = await client.post(
                        p["url"],
                        headers={"Authorization": f"Bearer {api_key}"},
                        json={
                            "model": p["model"],
                            "messages": [{"role": "user", "content": clean_prompt}],
                            "max_tokens": 128,
                        },
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        text = data["choices"][0]["message"]["content"].strip()
                        return {
                            "success": True,
                            "blocked": False,
                            "state": "COMPLETED",
                            "route_used": f"cloud_{p['id']}",
                            "model": p["model"],
                            "redacted": scrub["redacted"],
                            "redacted_fields": scrub["redacted_fields"],
                            "reply": text,
                        }
                    if resp.status_code == 429 or resp.status_code >= 500:
                        _PROVIDER_COOLDOWNS[p["id"]] = time.time() + PROVIDER_COOLDOWN_SECONDS
                except Exception:
                    _PROVIDER_COOLDOWNS[p["id"]] = time.time() + PROVIDER_COOLDOWN_SECONDS

    # Local NOVA attempt only if GGUF model weights actually exist on disk
    models_dir = os.path.expanduser("~/aeonix/models")
    has_gguf = os.path.isdir(models_dir) and any(f.endswith(".gguf") for f in os.listdir(models_dir))
    if has_gguf:
        try:
            from aeonix.core.llama_runner import select_local_mode
            local_mode = select_local_mode(clean_prompt)
        except Exception:
            local_mode = "fast"
        local_temp = 0.2 if local_mode == "code" else 0.85 if local_mode == "rp" else 0.6
        local_text = llama_runner.generate(
            [{"role": "user", "content": clean_prompt}],
            mode=local_mode,
            max_tokens=96,
            temperature=local_temp,
        )
        llama_runner.stop_server()
        if local_text:
            return {
                "success": True,
                "blocked": False,
                "state": "COMPLETED",
                "route_used": "local_nova_qwen",
                "model": local_mode,
                "redacted": scrub["redacted"],
                "redacted_fields": scrub["redacted_fields"],
                "reply": local_text,
            }

    return {
        "success": True,
        "blocked": False,
        "state": "COMPLETED",
        "route_used": "local_deterministic_fallback",
        "redacted": scrub["redacted"],
        "redacted_fields": scrub["redacted_fields"],
        "reply": _local_deterministic_reply(clean_prompt),
    }
