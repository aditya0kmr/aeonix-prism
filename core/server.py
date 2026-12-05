import sys
import os
# Resolve imports from the canonical aeonix-prism repo, never the archived `aeonix` copy.
_PRISM_ROOT = "/data/data/com.termux/files/home/aeonix-prism"
if os.path.isdir(_PRISM_ROOT) and _PRISM_ROOT not in sys.path:
    sys.path.insert(0, _PRISM_ROOT)
import json
import time
import asyncio
import base64
from typing import List, Set, Tuple, Dict, Any, Optional
from starlette.applications import Starlette
from starlette.responses import JSONResponse, HTMLResponse
from starlette.routing import Route, WebSocketRoute
from starlette.websockets import WebSocket, WebSocketDisconnect
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware

from aeonix.core.db import (
    init_database,
    get_connection,
    log_audit_event,
    queue_sentinel_request,
    resolve_sentinel_request,
    compute_action_digest
)
from aeonix.core.operator_console import verify_operator_secret
from aeonix.core.auth import (
    verify_token,
    issue_device_token,
    ROLE_POCO_CORE,
    ROLE_FIRETV_GLASS,
    ROLE_LAVENDER_CLIENT,
    ROLE_AGENT_EXECUTOR,
    ROLE_PTT_OPERATOR,
    exchange_bootstrap_secret,
    generate_bootstrap_secret,
    POCO_CORE_TOKEN,
    FIRETV_GLASS_TOKEN
)
from aeonix.core.trust import trust
from aeonix.core.ram_guard import check_ram_guard
from aeonix.core.discovery import AeonixDiscoveryService
from aeonix.core.llama_runner import llama_runner
from aeonix.core.fast_path import match_fast_path, execute_fast_path
from aeonix.core.memory import store_memory, recall_memories, generate_daily_briefing
from aeonix.core.stt import transcribe_pcm
from aeonix.core.panoptes import (
    run_passive_osint, get_entity_graph, request_active_probe,
    ingest_markdown_note, query_notes_by_topic, list_monitored_topics, verify_note_evidence
)
from aeonix.core.veritas import create_case, ingest_evidence, verify_evidence, generate_case_manifest
from aeonix.core.guardian import get_network_inventory, async_get_network_inventory, get_bounded_network_telemetry
from aeonix.core.atlas_watch import run_supervisor_cycle
from aeonix.core.spectra import get_channel_catalog, get_current_playback, set_playback_state, find_channel_by_query
from aeonix.core.sanctuary import engage_sanctuary, release_sanctuary, get_sanctuary_status, is_sanctuary_active
from aeonix.core.forge import draft_command_from_prompt, execute_sandboxed_command, execute_typed_operation, get_git_telemetry
from aeonix.core.visia import analyze_visual_artifact
from aeonix.core.backup import create_vault_backup, list_backups, verify_backup, generate_emergency_recovery_key
from aeonix.core.morph import get_pending_proposals, generate_optimization_proposal
from aeonix.core.council import convene_council_session
from aeonix.core.ptt import PocoPttController
from aeonix.ui.ptt_console import get_ptt_console_html
from aeonix.core.voice_pipeline import process_voice_pipeline, get_queue_manager

_ptt_controller = PocoPttController(db_path=os.environ.get("AEONIX_DB_PATH"))
_ptt_start_history: List[float] = []

def get_request_identity(request) -> Tuple[str, str]:
    """
    Derives identity from cryptographically verified bearer token.
    Returns (role: str, device_id: str).
    """
    if hasattr(request, "state"):
        role = getattr(request.state, "auth_role", None)
        device_id = getattr(request.state, "device_id", None)
        if role and device_id:
            return role, device_id

    auth_header = request.headers.get("Authorization", "") or request.headers.get("authorization", "")
    token = ""
    if auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()

    if token:
        payload = verify_token(token)
        if payload:
            return payload.get("role", "UNKNOWN"), payload.get("device_id", "anonymous")

    return "UNAUTHENTICATED", "untrusted"

# Connected Fire TV and client WebSockets with authenticated identity metadata
active_connections: Set[WebSocket] = set()

# Reflex lane: only these surface targets may be pushed to the TV as UI_COMMAND.
_UI_COMMAND_TABS = {
    "home": "HOME", "directory": "DIRECTORY", "aadya": "AADYA",
    "apps": "APPLICATIONS", "media": "MEDIA", "oracle": "ORACLE",
    "forge": "FORGE", "sentinel": "SENTINEL", "noema": "NOEMA",
    "system": "SYSTEM",
}
active_terminals: Dict[WebSocket, Dict[str, Any]] = {}

# PTT Voice Response concurrency and ownership manager (enforces strict one-response-at-a-time execution)
from aeonix.core.voice_pipeline import VoiceResponseOwnership, VoiceResponseSession
_voice_response_ownership = VoiceResponseOwnership()

def get_voice_response_ownership() -> VoiceResponseOwnership:
    return _voice_response_ownership

def get_ptt_voice_response_lock() -> VoiceResponseOwnership:
    """Compatibility interface returning the ownership manager which provides .locked()."""
    return _voice_response_ownership

def get_authorized_firetv_websocket() -> Tuple[Optional[WebSocket], Optional[Dict[str, Any]]]:
    """
    Returns the active WebSocket and metadata for an authenticated Fire TV Glass device.
    Reconciles configured device identities ('firetv_glass', 'firetv_stick_glass')
    with verified role ROLE_FIRETV_GLASS.
    """
    for ws, meta in list(active_terminals.items()):
        if meta.get("role") == ROLE_FIRETV_GLASS and meta.get("device_id") in ("firetv_glass", "firetv_stick_glass"):
            return ws, meta
    return None, None

def get_configured_port() -> int:
    raw = os.getenv("AEONIX_PORT", "8080").strip()
    try:
        val = int(raw)
        if not (1 <= val <= 65535):
            raise ValueError(f"Port {val} is outside valid range [1, 65535]")
        return val
    except ValueError as e:
        raise ValueError(f"Invalid AEONIX_PORT '{raw}': {e}") from None

AEONIX_PORT = get_configured_port()
discovery_service = AeonixDiscoveryService(port=AEONIX_PORT)

from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: Starlette):
    init_database()
    log_audit_event("SYSTEM", "daemon_start", "aeonix_core", "ok", {"port": AEONIX_PORT})
    try:
        from aeonix.core.governed_mission import governor
        reconciled = governor.reconcile_interrupted_missions()
        if reconciled:
            print(f"[MISSION RECONCILER]: Recovered {len(reconciled)} interrupted missions into NEEDS_RECONCILIATION")
    except Exception as re:
        print(f"[MISSION RECONCILER ERROR]: {re}")
    discovery_service.start()

    async def _scheduled_comms_loop():
        from aeonix.core.aadya_embodiment import evaluate_due_communications, evaluate_due_routines
        from aeonix.core.mesh_protocol import MESH_STORE, MeshRuntimeState
        while True:
            try:
                await asyncio.sleep(30.0)
                evaluate_due_routines()
                res = evaluate_due_communications()
                for item in res.get("dispatched", []):
                    if item.get("status") == "DISPATCHED":
                        st = MeshRuntimeState.RUNNING if item.get("kind") == "CALL" else MeshRuntimeState.AVAILABLE
                        evt = MESH_STORE.record_command(
                            "",
                            st,
                            "AZ-001",
                            {"proactive_kind": item.get("kind"), "reply": item.get("message", "")},
                        )
                        await broadcast_message(evt)
            except asyncio.CancelledError:
                break
            except Exception:
                pass

    async def _handle_uds_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        try:
            raw = await asyncio.wait_for(reader.readline(), timeout=2.0)
            req = json.loads(raw.decode("utf-8")) if raw else {}
            op = str(req.get("op") or "status").lower()
            from aeonix.core.ram_guard import check_ram_guard
            from aeonix.core.mesh_protocol import MESH_STORE
            if op == "ram":
                resp = check_ram_guard()
            else:
                resp = {"ok": True, "mesh": MESH_STORE.current_state(), "ram": check_ram_guard()}
            writer.write((json.dumps(resp) + "\n").encode("utf-8"))
            await writer.drain()
        except Exception:
            pass
        finally:
            writer.close()

    from pathlib import Path
    uds_path = Path(os.environ.get("AEONIX_UDS_PATH", "/tmp/aeonix_core.sock"))
    uds_server = None
    try:
        if uds_path.exists():
            uds_path.unlink()
        uds_server = await asyncio.start_unix_server(_handle_uds_client, path=str(uds_path))
        os.chmod(uds_path, 0o600)
    except Exception:
        uds_server = None

    comms_task = asyncio.create_task(_scheduled_comms_loop())
    yield
    comms_task.cancel()
    try:
        await comms_task
    except asyncio.CancelledError:
        pass
    if uds_server is not None:
        uds_server.close()
        await uds_server.wait_closed()
        if uds_path.exists():
            uds_path.unlink()
    discovery_service.stop()
    log_audit_event("SYSTEM", "daemon_stop", "aeonix_core", "ok", {})

async def get_status(request):
    """
    Public minimal liveness endpoint.
    Strictly leaks zero usernames, device counts, or resources/RAM.
    """
    return JSONResponse({
        "status": "online",
        "system": "ÆONIX PRISM Core Mind v2.0",
        "timestamp": time.time()
    })

async def get_system_status(request):
    """
    Authenticated system telemetry and operational status.
    Requires ROLE_POCO_CORE.
    """
    ram = check_ram_guard()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT count(*) as count FROM sentinel_requests WHERE status = 'pending';")
    pending_count = cur.fetchone()["count"]
    conn.close()

    return JSONResponse({
        "status": "online",
        "system": "ÆONIX PRISM Core Mind v2.0",
        "sovereign_user": "Aadi",
        "timestamp": time.time(),
        "ram": ram,
        "sentinel_pending": pending_count,
        "connected_glass_clients": len(active_connections)
    })

async def list_sentinel_pending(request):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT * FROM sentinel_requests 
        WHERE status = 'pending' AND expires_at > ?
        ORDER BY created_at ASC;
    """, (time.time(),))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return JSONResponse({"pending": rows, "requests": rows})

async def resolve_sentinel(request):
    try:
        body = await request.json()
        req_id = body.get("request_id")
        approved = body.get("approved")
        
        if not req_id:
            return JSONResponse({"error": "Missing request_id"}, status_code=400)

        if not isinstance(approved, bool):
            return JSONResponse({"error": "Field 'approved' must be a strict boolean (true/false)"}, status_code=400)

        auth_role, actor = get_request_identity(request)
        if auth_role == "UNAUTHENTICATED":
            return JSONResponse({"error": "Missing or invalid authorization header"}, status_code=401)

        passphrase_verified = False
        expected_action_digest = body.get("action_digest")

        if approved is True:
            if auth_role != ROLE_POCO_CORE:
                return JSONResponse({
                    "error": "POCO_AUTHORITY_REQUIRED: Approval of consequential actions is restricted strictly to POCO Core Mind"
                }, status_code=403)

            operator_passphrase = body.get("operator_passphrase") or request.headers.get("X-Operator-Passphrase")
            if not operator_passphrase:
                return JSONResponse({
                    "error": "OPERATOR_PASSPHRASE_REQUIRED: Approval of consequential actions strictly requires operator passphrase verification"
                }, status_code=403)

            is_valid, msg = verify_operator_secret(operator_passphrase)
            if not is_valid:
                return JSONResponse({
                    "error": f"OPERATOR_AUTH_FAILED: {msg}"
                }, status_code=403)

            if not expected_action_digest or not str(expected_action_digest).strip():
                return JSONResponse({
                    "error": "ACTION_DIGEST_REQUIRED: Approval of consequential actions strictly requires reviewed action_digest in request payload"
                }, status_code=400)

            passphrase_verified = True

        ok, status_reason = resolve_sentinel_request(
            req_id, 
            approved, 
            resolver=actor, 
            resolver_role=auth_role,
            passphrase_verified=passphrase_verified,
            expected_action_digest=expected_action_digest
        )
        if ok:
            # Broadcast resolution event to TV over WebSocket
            await broadcast_message({
                "type": "sentinel_resolved",
                "request_id": req_id,
                "status": status_reason
            })
            return JSONResponse({"success": True, "request_id": req_id, "status": status_reason})
        else:
            return JSONResponse({"error": status_reason}, status_code=400)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def create_sentinel(request):
    """Generates a Sentinel Request and broadcasts the approval card to Fire TV."""
    try:
        body = await request.json()
        agent = body.get("agent", "SYSTEM")
        action_class = body.get("action_class", "consequential")
        action_type = body.get("action_type", "unspecified")
        target = body.get("target", "system")
        scope = body.get("scope", {})
        risk_level = body.get("risk_level", "R3")
        ttl = int(body.get("ttl_seconds", 300))

        req_id = queue_sentinel_request(agent, action_class, action_type, target, scope, risk_level, ttl)
        action_digest = compute_action_digest(req_id, agent, action_type, target, scope)
        await broadcast_message({
            "type": "sentinel_card",
            "request_id": req_id,
            "agent": agent,
            "action_type": action_type,
            "target": target,
            "risk_level": risk_level,
            "scope": scope,
            "action_digest": action_digest
        })
        return JSONResponse({"success": True, "request_id": req_id, "risk_level": risk_level, "action_digest": action_digest})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_memory(request):
    try:
        body = await request.json()
        title = body.get("title", "").strip()
        content = body.get("content", "").strip()
        category = body.get("category", "observation")
        tags = body.get("tags", [])
        if not title or not content:
            return JSONResponse({"error": "Title and content required"}, status_code=400)
        mem_id = store_memory(title, content, category, tags=tags)
        return JSONResponse({"success": True, "memory_id": mem_id})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_memories(request):
    try:
        q = request.query_params.get("q")
        cat = request.query_params.get("category")
        rows = recall_memories(query=q, category=cat)
        return JSONResponse({"memories": rows})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_briefing(request):
    try:
        briefing = generate_daily_briefing()
        await broadcast_message({
            "type": "layout_update",
            "screen": "living_surface",
            "surface_data": {
                "title": "AADYA // DAILY BRIEFING",
                "greeting": briefing["date_str"],
                "mode": "Sovereign Briefing Active"
            }
        })
        return JSONResponse(briefing)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

import secrets
from concurrent.futures import ThreadPoolExecutor

heavy_executor = ThreadPoolExecutor(max_workers=3, thread_name_prefix="aeonix_worker")
llm_inference_lock = asyncio.Lock()

_SERVER_SEQUENCE = 0
_SERVER_EVENT_RING_BUFFER: List[Dict[str, Any]] = []
_MAX_RING_BUFFER_SIZE = 128

def _next_server_sequence() -> int:
    global _SERVER_SEQUENCE
    _SERVER_SEQUENCE += 1
    return _SERVER_SEQUENCE

def _record_server_event(event: dict):
    global _SERVER_EVENT_RING_BUFFER
    _SERVER_EVENT_RING_BUFFER.append(event)
    if len(_SERVER_EVENT_RING_BUFFER) > _MAX_RING_BUFFER_SIZE:
        _SERVER_EVENT_RING_BUFFER.pop(0)

def get_events_since(last_seq: int) -> List[dict]:
    return [ev for ev in _SERVER_EVENT_RING_BUFFER if ev.get("server_sequence", 0) > last_seq]

async def broadcast_message(message: dict):
    seq = _next_server_sequence()
    message["server_sequence"] = seq
    _record_server_event(dict(message))
    payload = json.dumps(message)
    dead_connections = set()
    for ws in list(active_connections):
        try:
            await ws.send_text(payload)
        except Exception:
            dead_connections.add(ws)
    for dead in dead_connections:
        active_connections.discard(dead)
        active_terminals.pop(dead, None)

async def process_intent_pipeline(
    user_query: str, 
    actor: str = "Aadi", 
    actor_role: str = ROLE_POCO_CORE,
    correlation_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Unified Request Pipeline for REST and Voice:
    - Normalizes incoming queries.
    - Tier 0: Fast-Path match (<0.01s).
    - Tier 1: Local LLM generation offloaded to heavy_executor guarded by llm_inference_lock.
    - Synchronizes Living Surface HUD broadcasts across all connected glass terminals.
    """
    t0 = time.perf_counter()
    if not correlation_id:
        correlation_id = f"req_{int(time.time()*1000)}_{secrets.token_hex(3)}"

    clean_query = user_query.strip()
    if not clean_query:
        return {"success": False, "error": "Empty query", "correlation_id": correlation_id}

    # Tier 0: Fast-Path Match
    fast_match = match_fast_path(clean_query)
    if fast_match:
        action_name, confidence = fast_match
        intent_result = execute_fast_path(action_name, actor=actor)
        intent_result["confidence"] = confidence
        intent_result["tier"] = "Tier 0 (Fast-Path)"
        intent_result["correlation_id"] = correlation_id
        intent_result["query"] = clean_query
        intent_result["latency_ms"] = round((time.perf_counter() - t0) * 1000, 2)

        # Broadcast UI layout events to all connected Glass terminals
        if "media_play" in intent_result:
            await broadcast_message({
                "type": "media_play",
                **intent_result["media_play"]
            })
        elif "sanctuary" in intent_result:
            await broadcast_message({
                "type": "sanctuary_mode",
                "active": intent_result["sanctuary"]["is_active"]
            })
        elif intent_result.get("action", "").startswith("media_"):
            cmd = intent_result["action"].replace("media_", "")
            await broadcast_message({
                "type": "media_control",
                "command": cmd
            })
        elif "layout_intent" in intent_result:
            await broadcast_message({
                "type": "layout_intent",
                "action": intent_result.get("action", ""),
                "speech": intent_result.get("speech", ""),
                **intent_result["layout_intent"]
            })

        # Reflex UI lane: surface-only commands, never consequential actions.
        ui_cmd = intent_result.get("ui_command")
        if not ui_cmd and action_name.startswith("mode_"):
            mode = action_name[len("mode_"):]
            if mode in ("workspace", "entertainment"):
                ui_cmd = {"command": "display", "mode": mode}
            elif mode in _UI_COMMAND_TABS:
                ui_cmd = {"command": "navigate", "tab": _UI_COMMAND_TABS[mode]}
        if ui_cmd:
            await broadcast_message({"type": "ui_command", **ui_cmd})

        return intent_result

    # Tier 1: Dispatch through Sovereign Hybrid Router
    loop = asyncio.get_event_loop()
    try:
        async with llm_inference_lock:
            def _run_router():
                try:
                    from aeonix.core.router import route_query
                except ImportError:
                    from core.router import route_query
                return route_query(clean_query, actor=actor, allow_external=False, model_tier="fast")

            router_res = await loop.run_in_executor(heavy_executor, _run_router)
    except Exception as e:
        router_res = {
            "success": False,
            "error": str(e),
            "speech": "I am standing by for your directive, Aadi.",
            "tier": "tier_1_fallback"
        }

    llm_text = router_res.get("speech") or "I am standing by for your directive, Aadi."

    intent_result = {
        "success": router_res.get("success", True),
        "tier": router_res.get("tier", "Tier 1 (Qwen2.5 Micro-Prompt)"),
        "provider": router_res.get("provider", "qwen2.5_fast"),
        "action": "aadya_dialogue",
        "speech": llm_text,
        "query": clean_query,
        "correlation_id": correlation_id,
        "latency_ms": round((time.perf_counter() - t0) * 1000, 2),
        "layout_intent": {
            "screen": "living_surface",
            "theme": "obsidian_cyan",
            "cards": [{"title": "AADYA", "content": llm_text, "type": "dialogue"}]
        }
    }

    await broadcast_message({
        "type": "layout_intent",
        "action": "aadya_dialogue",
        "speech": llm_text,
        **intent_result["layout_intent"]
    })

    return intent_result

async def post_intent(request):
    """Processes natural language intent via the unified request pipeline."""
    try:
        auth_role, caller = get_request_identity(request)
        body = await request.json()
        user_query = body.get("query", "").strip()
        actor = body.get("actor", caller)

        if not user_query:
            return JSONResponse({"error": "Empty query"}, status_code=400)

        result = await process_intent_pipeline(user_query, actor=actor, actor_role=auth_role)
        return JSONResponse(result)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_glass_ui_command(request):
    """Reflex lane: broadcasts a native UI command directly to all connected Glass terminals (<50ms)."""
    try:
        auth_role, caller = get_request_identity(request)
        if auth_role not in (ROLE_POCO_CORE, ROLE_FIRETV_GLASS):
            return JSONResponse({"error": "Unauthorized"}, status_code=401)
        body = await request.json()
        payload = body.get("payload") if isinstance(body.get("payload"), dict) else body
        command = body.get("command") or payload.get("action") or payload.get("command")
        if not command:
            return JSONResponse({"error": "Missing command or payload.action"}, status_code=400)
        ui_msg = dict(body)
        if "type" not in ui_msg:
            ui_msg["type"] = "ui_command"
        if "command" not in ui_msg:
            ui_msg["command"] = command
        await broadcast_message(ui_msg)
        return JSONResponse({"success": True, "dispatched": ui_msg})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_voice_transcribe(request):
    """Processes uploaded raw PCM or WAV audio and returns offline transcription via async worker."""
    try:
        body = await request.body()
        if not body:
            return JSONResponse({"error": "Empty audio payload"}, status_code=400)
        lang = request.query_params.get("lang") or request.headers.get("X-Whisper-Lang")
        model = request.query_params.get("model") or request.headers.get("X-Whisper-Model")
        loop = asyncio.get_event_loop()
        text = await loop.run_in_executor(heavy_executor, lambda: transcribe_pcm(body, model_path=model, lang=lang))
        log_audit_event("REST_API", "voice_transcribed", "whisper", "ok", {"query": text, "lang": lang or "auto"})
        return JSONResponse({"success": True, "transcription": text, "lang": lang or "auto"})
    except ValueError as ve:
        return JSONResponse({"error": str(ve)}, status_code=400)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_voice_pipeline(request):
    """
    Physical POCO Microphone Pipeline:
    POCO mic capture -> local ASR -> deterministic intent -> policy check -> TV feedback.
    1. Validates audio buffer and enforces 15s ceiling.
    2. Runs Voice Activity Detection (VAD).
    3. Runs offline whisper transcription.
    4. Evaluates intent and Sentinel authority boundaries (voice cannot approve consequential actions).
    5. Dispatches layout_intent to Fire TV Living Surface over WebSocket.
    6. Ensures ephemeral audio cleanup.
    """
    try:
        auth_role, caller = get_request_identity(request)
        body = await request.body()
        if not body:
            return JSONResponse({"error": "EMPTY_AUDIO: Audio payload is empty"}, status_code=400)

        from aeonix.core.stt import detect_voice_activity, transcribe_pcm, MAX_AUDIO_BYTES
        if len(body) > MAX_AUDIO_BYTES:
            return JSONResponse({"error": f"AUDIO_PAYLOAD_TOO_LARGE: Audio payload {len(body)} bytes exceeds 15-second safety ceiling ({MAX_AUDIO_BYTES} bytes)"}, status_code=400)

        lang = request.query_params.get("lang") or request.headers.get("X-Whisper-Lang", "en")
        vad = detect_voice_activity(body)
        if vad.get("is_silent"):
            return JSONResponse({
                "success": True,
                "status": "SILENCE_REJECTED",
                "transcription": "",
                "vad": vad,
                "speech": "No voice activity detected."
            })

        loop = asyncio.get_event_loop()
        transcript = await loop.run_in_executor(heavy_executor, lambda: transcribe_pcm(body, lang=lang))
        clean_text = transcript.strip() if transcript else ""

        if not clean_text or clean_text.startswith("[STT Error"):
            await broadcast_message({
                "type": "voice_feedback",
                "transcription": clean_text or "[Unintelligible]",
                "speech": "I could not understand that command, Aadi.",
                "policy_status": "FALLBACK"
            })
            return JSONResponse({
                "success": False,
                "status": "ASR_FALLBACK",
                "transcription": clean_text,
                "fallback_message": "Could not recognize audio. Please repeat command.",
                "speech": "I could not understand that command, Aadi.",
                "tv_feedback_broadcast": True
            })

        # Sentinel Authority Boundary: Voice CANNOT authorize protected actions!
        lower_query = clean_text.lower()
        is_approval_attempt = any(w in lower_query for w in ["approve", "authorize", "confirm", "wipe", "format"])
        policy_verdict = "ALLOW"
        policy_notice = None

        if is_approval_attempt:
            policy_verdict = "DENIED_VOICE_AUTHORIZATION"
            policy_notice = "VOICE_AUTHORIZATION_PROHIBITED: Consequential approvals strictly require physical operator passphrase entry on POCO."
            intent_result = {
                "success": False,
                "action": "sentinel_voice_blocked",
                "query": clean_text,
                "speech": "Voice approval is prohibited. Please enter your operator passphrase on POCO.",
                "policy_status": policy_verdict,
                "policy_notice": policy_notice
            }
        else:
            intent_result = await process_intent_pipeline(clean_text, actor=caller, actor_role=auth_role)
            intent_result["policy_status"] = policy_verdict

        await broadcast_message({
            "type": "voice_feedback",
            "transcription": clean_text,
            "speech": intent_result.get("speech", ""),
            "policy_status": policy_verdict
        })

        return JSONResponse({
            "success": True,
            "transcription": clean_text,
            "vad": vad,
            "intent": intent_result,
            "tv_feedback_broadcast": True
        })
    except ValueError as ve:
        return JSONResponse({"error": str(ve)}, status_code=400)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_voice_model_info_endpoint(request):
    """Returns active and available Whisper model forensic metadata."""
    try:
        from aeonix.core.stt import get_stt_model_info
        return JSONResponse(get_stt_model_info())
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_ui_ptt(request):
    """Serves the sovereign POCO tactile PTT operator console with zero embedded credentials."""
    html_content = get_ptt_console_html(api_token="")
    return HTMLResponse(html_content)

_BOOTSTRAP_RATE_LIMITS: Dict[str, List[float]] = {}
_BOOTSTRAP_GLOBAL_ATTEMPTS: List[float] = []

def _normalize_origin(origin_str: str) -> Optional[Tuple[str, str, int]]:
    """
    Normalizes an origin string into (scheme, hostname, port).
    Scheme must be 'https' (or 'http' strictly under AEONIX_TEST_MODE == '1').
    """
    if not origin_str or origin_str == "null":
        return None
    try:
        from urllib.parse import urlparse
        p = urlparse(origin_str.strip())
        scheme = (p.scheme or "").lower()
        if not scheme or scheme not in ("http", "https"):
            return None
        # Operational mode strictly requires https
        if scheme != "https" and os.getenv("AEONIX_TEST_MODE") != "1":
            return None
        hostname = (p.hostname or "").lower()
        if not hostname:
            return None
        port = p.port
        if port is None:
            port = 443 if scheme == "https" else 80
        return (scheme, hostname, port)
    except Exception:
        return None

def get_allowed_bootstrap_origins() -> Set[Tuple[str, str, int]]:
    """
    Returns the set of explicitly allowed normalized origins for POST /api/ptt/bootstrap.
    In operational mode, requires HTTPS on explicitly configured origins.
    Configured via AEONIX_BOOTSTRAP_ALLOWED_ORIGINS environment variable.
    Test origins are only permitted when AEONIX_TEST_MODE == '1'.
    """
    allowed: Set[Tuple[str, str, int]] = set()
    env_origins = os.getenv("AEONIX_BOOTSTRAP_ALLOWED_ORIGINS")
    if env_origins:
        for orig in env_origins.split(","):
            norm = _normalize_origin(orig.strip())
            if norm:
                allowed.add(norm)

    if os.getenv("AEONIX_TEST_MODE") == "1":
        # Test-only origins permitted strictly during test execution
        test_origins = os.getenv("AEONIX_TEST_ALLOWED_ORIGINS", "http://testserver,https://testserver")
        for orig in test_origins.split(","):
            norm = _normalize_origin(orig.strip())
            if norm:
                allowed.add(norm)
    return allowed

async def post_api_ptt_bootstrap(request):
    """
    Exchanges a single-use 128-bit bootstrap secret for a short-lived ROLE_PTT_OPERATOR session token.
    Defenses:
    - Origin: strict normalized allowlist comparison; reject absent/null/unapproved origins.
    - Content-Type: application/json required.
    - Bounded body reading: streaming with Content-Length pre-check and 1024-byte ceiling.
    - Rate limits: bounded per-IP (5/min) and global (20/min).
    - Format validation: 32 hex chars required.
    - Generic non-reflective 401 on failure; Cache-Control: no-store on response.
    """
    # 1. Origin header check (mandatory, strict allowlist)
    origin = request.headers.get("origin")
    if not origin:
        return JSONResponse({"error": "FORBIDDEN", "detail": "Origin header required"}, status_code=403, headers={"Cache-Control": "no-store"})
    if origin == "null":
        return JSONResponse({"error": "FORBIDDEN", "detail": "Null origin rejected"}, status_code=403, headers={"Cache-Control": "no-store"})

    norm_origin = _normalize_origin(origin)
    if not norm_origin:
        return JSONResponse({"error": "FORBIDDEN", "detail": "Malformed, insecure, or unapproved origin"}, status_code=403, headers={"Cache-Control": "no-store"})

    allowed_origins = get_allowed_bootstrap_origins()
    if norm_origin not in allowed_origins:
        return JSONResponse({"error": "FORBIDDEN", "detail": "Origin not permitted"}, status_code=403, headers={"Cache-Control": "no-store"})

    # 2. Content-Type check
    ct = request.headers.get("content-type", "").lower()
    if not ct.startswith("application/json"):
        return JSONResponse({"error": "BAD_REQUEST", "detail": "Content-Type must be application/json"}, status_code=400, headers={"Cache-Control": "no-store"})

    # 3. Rate limiting (using request.client.host, not spoofable X-Forwarded-For)
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()

    global _BOOTSTRAP_GLOBAL_ATTEMPTS, _BOOTSTRAP_RATE_LIMITS
    client_attempts = [t for t in _BOOTSTRAP_RATE_LIMITS.get(client_ip, []) if now - t < 60.0]
    if len(client_attempts) >= 5:
        return JSONResponse(
            {"error": "RATE_LIMIT_EXCEEDED", "detail": "Too many bootstrap attempts. Try again later."},
            status_code=429,
            headers={"Cache-Control": "no-store"}
        )
    client_attempts.append(now)
    _BOOTSTRAP_RATE_LIMITS[client_ip] = client_attempts

    _BOOTSTRAP_GLOBAL_ATTEMPTS = [t for t in _BOOTSTRAP_GLOBAL_ATTEMPTS if now - t < 60.0]
    if len(_BOOTSTRAP_GLOBAL_ATTEMPTS) >= 20:
        return JSONResponse(
            {"error": "RATE_LIMIT_EXCEEDED", "detail": "Service busy. Try again later."},
            status_code=429,
            headers={"Cache-Control": "no-store"}
        )
    _BOOTSTRAP_GLOBAL_ATTEMPTS.append(now)

    if len(_BOOTSTRAP_RATE_LIMITS) > 100:
        _BOOTSTRAP_RATE_LIMITS = {k: v for k, v in _BOOTSTRAP_RATE_LIMITS.items() if any(now - t < 60.0 for t in v)}

    # 4. Incremental bounded body reading (max 1024 bytes)
    cl_header = request.headers.get("content-length")
    if cl_header:
        try:
            cl = int(cl_header.strip())
            if cl > 1024:
                return JSONResponse({"error": "PAYLOAD_TOO_LARGE", "detail": "Payload exceeds 1024 bytes"}, status_code=413, headers={"Cache-Control": "no-store"})
        except ValueError:
            return JSONResponse({"error": "BAD_REQUEST", "detail": "Malformed Content-Length"}, status_code=400, headers={"Cache-Control": "no-store"})

    chunks = []
    total_bytes = 0
    max_bytes = 1024
    async for chunk in request.stream():
        total_bytes += len(chunk)
        if total_bytes > max_bytes:
            chunks.clear()
            return JSONResponse({"error": "PAYLOAD_TOO_LARGE", "detail": "Payload exceeds 1024 bytes"}, status_code=413, headers={"Cache-Control": "no-store"})
        chunks.append(chunk)

    raw_body = b"".join(chunks)
    chunks.clear()

    try:
        body = json.loads(raw_body.decode("utf-8")) if raw_body else {}
    except Exception:
        return JSONResponse({"error": "BAD_REQUEST", "detail": "Invalid JSON"}, status_code=400, headers={"Cache-Control": "no-store"})

    secret = str(body.get("secret", "") or body.get("code", "")).strip()
    # Format validation: 128-bit hex string (exactly 32 hex chars)
    if not secret or len(secret) != 32 or not all(c in "0123456789abcdefABCDEF" for c in secret):
        return JSONResponse(
            {"error": "UNAUTHENTICATED", "detail": "Invalid or expired bootstrap secret"},
            status_code=401,
            headers={"Cache-Control": "no-store"}
        )

    # 5. Atomic exchange using shared vault path
    from aeonix.core.db import get_db_path
    from aeonix.core.auth import get_secrets_dir
    d_path = os.environ.get("AEONIX_DB_PATH") or get_db_path()
    s_dir = os.environ.get("AEONIX_SECRETS_DIR") or get_secrets_dir()
    token = exchange_bootstrap_secret(secret, db_path=d_path, secrets_dir=s_dir)
    if not token:
        return JSONResponse(
            {"error": "UNAUTHENTICATED", "detail": "Invalid or expired bootstrap secret"},
            status_code=401,
            headers={"Cache-Control": "no-store"}
        )

    return JSONResponse(
        {
            "token": token,
            "role": ROLE_PTT_OPERATOR,
            "expires_in": 900,
            "token_type": "Bearer"
        },
        headers={"Cache-Control": "no-store"}
    )

async def post_api_ptt_logout(request):
    """Explicitly revokes the current operator session token."""
    auth_header = request.headers.get("Authorization", "") or request.headers.get("authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()
        payload = verify_token(token)
        if payload and "nonce" in payload:
            from aeonix.core.db import revoke_token, get_db_path
            d_path = os.environ.get("AEONIX_DB_PATH") or get_db_path()
            revoke_token(payload["nonce"], reason="Operator logout", db_path=d_path)
            return JSONResponse({"status": "revoked", "detail": "Session token explicitly revoked"})
    return JSONResponse({"status": "noop", "detail": "No active token found to revoke"})

async def post_api_ptt_start(request):
    """Starts explicit POCO push-to-talk recording with burst rate-limiting."""
    global _ptt_start_history
    now = time.time()
    # Sliding window rate-limiting: max 5 starts per 5 seconds
    _ptt_start_history = [t for t in _ptt_start_history if now - t < 5.0]
    if len(_ptt_start_history) >= 5:
        return JSONResponse({"error": "RATE_LIMIT_EXCEEDED: Maximum 5 PTT activations per 5 seconds"}, status_code=429)
    if _ptt_start_history and (now - _ptt_start_history[-1]) < 0.1:
        return JSONResponse({"error": "RATE_LIMIT_EXCEEDED: PTT activation burst debounced"}, status_code=429)

    _ptt_start_history.append(now)

    auth_role, caller = get_request_identity(request)
    actor = caller if auth_role != "UNAUTHENTICATED" else "Aadi"
    res = _ptt_controller.start_recording(actor=actor)
    return JSONResponse(res)

def validate_browser_wav_payload(payload: bytes) -> Tuple[bool, str, bytes]:
    """
    Validates browser-uploaded WAV audio according to strict contract:
    - Must be valid RIFF WAVE format.
    - Format tag must be 1 (PCM).
    - Channels must be 1 (mono).
    - Bits per sample must be 16.
    - Sample rate must be 16000 Hz.
    - Duration <= 15.0 seconds (<= 480,000 bytes PCM).
    - Payload cannot be empty.
    Returns (is_valid, error_message, pcm_bytes).
    """
    if not payload:
        return False, "EMPTY_AUDIO: Audio payload is empty", b""

    # Hard ceiling: 480,000 bytes PCM + 4096 bytes header margin
    if len(payload) > 480000 + 4096:
        return False, "PAYLOAD_TOO_LARGE: Audio payload exceeds 480,000 bytes limit (15-second ceiling)", b""

    try:
        import io, wave
        with wave.open(io.BytesIO(payload), "rb") as w:
            channels = w.getnchannels()
            sampwidth = w.getsampwidth()
            framerate = w.getframerate()
            nframes = w.getnframes()
            pcm_bytes = w.readframes(nframes)
    except Exception as e:
        return False, f"MALFORMED_WAV_HEADER: {str(e)}", b""

    if channels != 1:
        return False, f"UNSUPPORTED_CHANNELS: Expected mono (1 channel), got {channels}", b""
    if sampwidth != 2:
        return False, f"UNSUPPORTED_BIT_DEPTH: Expected 16-bit PCM (2 bytes), got {sampwidth * 8}-bit", b""
    if framerate != 16000:
        return False, f"UNSUPPORTED_SAMPLE_RATE: Expected 16000 Hz, got {framerate} Hz", b""
    if len(pcm_bytes) == 0:
        return False, "EMPTY_AUDIO: Audio payload contains 0 frames", b""
    if len(pcm_bytes) > 480000:
        return False, f"EXCESSIVE_DURATION: Audio length {len(pcm_bytes)} bytes exceeds 15-second ceiling (480000 bytes)", b""

    return True, "", pcm_bytes

async def post_api_ptt_stop(request):
    """Stops PTT recording, retrieves ephemeral audio, and runs voice intent pipeline."""
    auth_role, caller = get_request_identity(request)
    actor = caller if auth_role != "UNAUTHENTICATED" else "Aadi"

    content_type = request.headers.get("content-type", "").lower()
    reason = request.query_params.get("reason") or request.headers.get("X-Audio-Reason") or "release"
    allow_fallback = (request.query_params.get("allow_fallback", "false").lower() == "true")
    model_tier = request.query_params.get("model_tier") or request.headers.get("X-Model-Tier") or "0.5B"

    audio_bytes = b""
    stop_res: Dict[str, Any] = {}

    if "audio/wav" in content_type or "application/octet-stream" in content_type:
        raw_body = await request.body()
        ok, err, pcm_bytes = validate_browser_wav_payload(raw_body)
        if not ok:
            return JSONResponse({"error": err}, status_code=400)
        
        audio_bytes = pcm_bytes
        stop_res = {
            "status": "stopped",
            "reason": reason,
            "duration_s": round(len(pcm_bytes) / 32000.0, 3),
            "audio_bytes_length": len(pcm_bytes),
            "recording_indicator": False,
            "source": "browser_mic"
        }
    else:
        body = await request.json() if request.headers.get("content-length", "0") != "0" else {}
        reason = body.get("reason", reason)
        allow_fallback = bool(body.get("allow_fallback", allow_fallback))
        model_tier = body.get("model_tier", model_tier)

        stop_res = _ptt_controller.stop_recording(reason=reason, actor=actor)
        audio_bytes = _ptt_controller.get_audio_buffer()
        _ptt_controller.clear_buffer()

    if not audio_bytes:
        return JSONResponse({
            **stop_res,
            "pipeline": {
                "status": "empty_audio",
                "speech": "No audio captured."
            }
        })

    # Dedicated bounded voice response loop for ROLE_PTT_OPERATOR
    if auth_role == ROLE_PTT_OPERATOR:
        ownership = get_voice_response_ownership()
        session = ownership.try_acquire()
        if not session:
            return JSONResponse({
                "status": "busy",
                "error": "VOICE_PIPELINE_BUSY: A voice response is already in progress. Overlapping responses are prohibited.",
                "pipeline": {
                    "success": False,
                    "status": "voice_pipeline_busy"
                }
            }, status_code=409)

        try:
            from aeonix.core.voice_pipeline import orchestrate_ptt_voice_response
            target_ws, target_meta = get_authorized_firetv_websocket()
            orchestration_res = await asyncio.wait_for(
                orchestrate_ptt_voice_response(
                    audio_bytes=audio_bytes,
                    actor=actor,
                    caller_role=auth_role,
                    target_websocket=target_ws,
                    target_device_meta=target_meta,
                    loop_executor=heavy_executor,
                    db_path=os.environ.get("AEONIX_DB_PATH"),
                    ownership_session=session
                ),
                timeout=30.0
            )
            return JSONResponse({
                **stop_res,
                "pipeline": orchestration_res
            })
        except asyncio.TimeoutError:
            session.mark_cancelled()
            return JSONResponse({
                **stop_res,
                "pipeline": {
                    "success": False,
                    "status": "voice_pipeline_timeout",
                    "error": "Inference and delivery exceeded 30.0s execution ceiling"
                }
            }, status_code=504)
        except Exception as e:
            session.mark_cancelled()
            return JSONResponse({
                **stop_res,
                "pipeline": {
                    "success": False,
                    "status": "voice_pipeline_error",
                    "error": str(e)
                }
            }, status_code=500)
        finally:
            audio_bytes = b""
            session.finish_orchestration()

    try:
        pipeline_res = process_voice_pipeline(
            audio_bytes=audio_bytes,
            actor=actor,
            model_tier=model_tier,
            allow_fallback=allow_fallback,
            db_path=os.environ.get("AEONIX_DB_PATH"),
            caller_role=auth_role
        )

        return JSONResponse({
            **stop_res,
            "pipeline": {
                "success": pipeline_res.success,
                "status": pipeline_res.status,
                "speech": pipeline_res.speech,
                "action": pipeline_res.action,
                "tier": pipeline_res.tier,
                "model_used": pipeline_res.model_used,
                "fallback_applied": pipeline_res.fallback_applied,
                "requires_sentinel_approval": pipeline_res.requires_sentinel_approval,
                "latency_ms": pipeline_res.latency_ms
            }
        })
    finally:
        audio_bytes = b""

async def get_api_ptt_status(request):
    """Returns combined status of PTT, model runner, queue, and connected glass terminals."""
    ptt_status = _ptt_controller.get_status()
    q_mgr = get_queue_manager(db_path=os.environ.get("AEONIX_DB_PATH"))
    queue_status = q_mgr.get_status()

    model_info = {
        "is_running": llama_runner.is_running(),
        "active_model": "Qwen2.5-0.5B" if llama_runner.is_running() else "None (Burst Only)"
    }

    sanctuary_info = get_sanctuary_status()
    firetv_connected = len(active_connections) > 0

    return JSONResponse({
        "ptt": ptt_status,
        "queue": queue_status,
        "model": model_info,
        "sanctuary": sanctuary_info,
        "firetv_connected": firetv_connected,
        "active_tv_terminals": len(active_connections)
    })

async def post_reconcile_mission(request):
    """Resolves an interrupted mission in NEEDS_RECONCILIATION state."""
    try:
        body = await request.json() if request.headers.get("content-length", "0") != "0" else {}
        mission_id = body.get("mission_id")
        resolution = body.get("resolution", "ABORT")
        passphrase = body.get("operator_passphrase") or request.headers.get("X-Operator-Passphrase", "")
        if not mission_id:
            return JSONResponse({"error": "mission_id required"}, status_code=400)
        from aeonix.core.governed_mission import governor
        ok, msg = governor.resolve_reconciliation(mission_id=mission_id, resolution=resolution, operator_passphrase=passphrase)
        if not ok:
            return JSONResponse({"error": msg}, status_code=400)
        return JSONResponse({"success": True, "message": msg})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_api_force_multipliers(request):
    """Returns the 10 System-Wide Force Multipliers from GitHub Integration spec."""
    try:
        from core.fleet_superpowers import get_force_multipliers
    except ImportError:
        from aeonix.core.fleet_superpowers import get_force_multipliers
    return JSONResponse({"success": True, "force_multipliers": get_force_multipliers()})

async def get_api_frontier_superpowers(request):
    """Returns the 10 Frontier-Grade Autonomous Superpowers from GitHub Integration spec."""
    try:
        from core.fleet_superpowers import get_frontier_superpowers
    except ImportError:
        from aeonix.core.fleet_superpowers import get_frontier_superpowers
    return JSONResponse({"success": True, "frontier_superpowers": get_frontier_superpowers()})

async def get_api_fleet_matrix(request):
    """Returns unified capability matrix across 109 agents, skills, and fleet superpowers."""
    try:
        from core.fleet_superpowers import get_fleet_matrix
    except ImportError:
        from aeonix.core.fleet_superpowers import get_fleet_matrix
    return JSONResponse(get_fleet_matrix())

async def websocket_endpoint(websocket: WebSocket):
    # Strictly reject query parameter tokens to eliminate URL token exposure
    if "token" in websocket.query_params:
        await websocket.close(
            code=4401, 
            reason="Unauthorized: Tokens in query parameters are strictly forbidden. Use RFC 6455 Authorization header."
        )
        return

    auth_header = websocket.headers.get("authorization", "") or websocket.headers.get("Authorization", "")
    token = ""
    if auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()

    if not token:
        await websocket.close(
            code=4401, 
            reason="Unauthorized: Missing Authorization header in WebSocket handshake"
        )
        return

    payload = verify_token(token)
    if not payload:
        await websocket.close(
            code=4401, 
            reason="Unauthorized: Invalid, expired, or revoked cryptographic bearer token"
        )
        return

    ws_role = payload.get("role", ROLE_FIRETV_GLASS)
    ws_device = payload.get("device_id", "paired_device")

    await websocket.accept()
    active_connections.add(websocket)
    active_terminals[websocket] = {
        "device_id": ws_device,
        "role": ws_role,
        "connected_at": time.time()
    }
    log_audit_event("GLASS_TERMINAL", "connect", "websocket", "ok", {"device": ws_device, "role": ws_role})
    
    # Audio buffer for PTT voice streaming
    audio_buffer = bytearray()
    voice_test_executed = False

    # Send initial Living Surface Layout Intent
    try:
        from core.aadya_surface import get_truthful_voice_stt_status, build_aadya_state_telemetry
    except ImportError:
        from aeonix.core.aadya_surface import get_truthful_voice_stt_status, build_aadya_state_telemetry
    voice_status_info = get_truthful_voice_stt_status()
    is_guest = (ws_role == ROLE_FIRETV_GUEST) if "ROLE_FIRETV_GUEST" in globals() else (ws_role == "guest")

    await websocket.send_text(json.dumps({
        "type": "layout_update",
        "screen": "living_surface",
        "theme": "obsidian_cyan",
        "surface_data": {
            "title": "ÆONIX PRISM",
            "greeting": "Welcome back, Aadi.",
            "mode": "Sovereign Glass Terminal",
            "device": ws_device,
            "role": ws_role,
            "voice_stt": voice_status_info.get("stt_status", "STANDBY")
        }
    }))

    # Send initial genuine AADYA AZ-001 state telemetry snapshot
    try:
        initial_aadya_state = build_aadya_state_telemetry(is_guest=is_guest)
        await websocket.send_text(json.dumps(initial_aadya_state))
    except Exception as state_err:
        print(f"[WS AADYA State Error]: {state_err}")

    # Bounded periodic telemetry refresh task (10s interval, single task per connection)
    telemetry_send_lock = asyncio.Lock()
    async def periodic_aadya_telemetry_loop():
        try:
            while True:
                await asyncio.sleep(10.0)
                try:
                    telemetry_data = build_aadya_state_telemetry(is_guest=is_guest)
                    async with telemetry_send_lock:
                        await websocket.send_text(json.dumps(telemetry_data))
                except Exception as t_err:
                    print(f"[WS Periodic AADYA Telemetry Error]: {t_err}")
        except asyncio.CancelledError:
            pass

    telemetry_task = asyncio.create_task(periodic_aadya_telemetry_loop())

    try:
        while True:
            data = await websocket.receive_text()
            # 32 KiB safety ceiling for control messages (Section 10 of 4 Nov Spec)
            if len(data) > 32768 and '"audio_chunk"' not in data:
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "code": "FRAME_TOO_LARGE",
                    "error": f"Message exceeds 32 KiB safety ceiling ({len(data)} bytes)"
                }))
                continue

            try:
                msg = json.loads(data)
                msg_type = msg.get("type")
                if msg_type == "ping":
                    await websocket.send_text(json.dumps({
                        "type": "pong",
                        "timestamp": time.time(),
                        "server_sequence": _SERVER_SEQUENCE
                    }))
                elif msg_type == "sync_request":
                    last_seq = int(msg.get("last_sequence", 0))
                    missed = get_events_since(last_seq)
                    await websocket.send_text(json.dumps({
                        "type": "sync_response",
                        "server_sequence": _SERVER_SEQUENCE,
                        "replayed_events": missed
                    }))
                elif msg_type == "sentinel_action":
                    req_id = msg.get("request_id")
                    approved = bool(msg.get("approved", False))
                    if approved is True and ws_role != ROLE_POCO_CORE:
                        await websocket.send_text(json.dumps({
                            "type": "sentinel_rejected",
                            "request_id": req_id,
                            "error": "POCO_AUTHORITY_REQUIRED: Approval of consequential actions restricted strictly to POCO Core Mind. TV may only deny/cancel."
                        }))
                    else:
                        ok, status_reason = resolve_sentinel_request(req_id, approved, resolver=ws_device, resolver_role=ws_role)
                        await websocket.send_text(json.dumps({
                            "type": "sentinel_resolved",
                            "request_id": req_id,
                            "status": status_reason
                        }))
                elif msg_type == "audio_start":
                    if is_sanctuary_active():
                        await websocket.send_text(json.dumps({
                            "type": "audio_status",
                            "status": "blocked",
                            "error": "MIC_INGESTION_DISABLED: Sanctuary Privacy Lockdown is ACTIVE"
                        }))
                        audio_buffer = bytearray()
                    else:
                        audio_buffer = bytearray()
                        await websocket.send_text(json.dumps({"type": "audio_status", "status": "recording"}))
                elif msg_type == "audio_chunk":
                    chunk_b64 = msg.get("data", "")
                    if chunk_b64:
                        decoded = base64.b64decode(chunk_b64)
                        # Bound audio buffer size to 1MB max to prevent memory exhaustion attacks
                        MAX_AUDIO_BUFFER_BYTES = 1024 * 1024
                        if len(audio_buffer) + len(decoded) <= MAX_AUDIO_BUFFER_BYTES:
                            audio_buffer.extend(decoded)
                        else:
                            print(f"[WebSocket] Audio buffer reached safety ceiling ({MAX_AUDIO_BUFFER_BYTES} bytes). Chunk dropped.")

                elif msg_type == "audio_end":
                    await websocket.send_text(json.dumps({"type": "audio_status", "status": "processing"}))
                    if audio_buffer:
                        loop = asyncio.get_event_loop()
                        query = await loop.run_in_executor(heavy_executor, transcribe_pcm, bytes(audio_buffer))
                        log_audit_event("GLASS_TERMINAL", "voice_command", "whisper_tiny", "ok", {"query": query})
                        
                        pipeline_res = await process_intent_pipeline(query, actor="Aadi", actor_role=ws_role)
                        reply_text = pipeline_res.get("speech", "")
                        intent_type = pipeline_res.get("action", "aadya_dialogue")
                        
                        await websocket.send_text(json.dumps({
                            "type": "voice_reply",
                            "query": query,
                            "intent": intent_type,
                            "reply": reply_text,
                            "correlation_id": pipeline_res.get("correlation_id", "")
                        }))
                    audio_buffer = bytearray()
                elif msg_type == "trigger_voice_test":
                    if voice_test_executed:
                        await websocket.send_text(json.dumps({
                            "type": "voice_audio_error",
                            "message_id": msg.get("message_id", "err"),
                            "error": "SINGLE_USE_EXCEEDED: Test trigger limited strictly to 1 execution per connection."
                        }))
                    else:
                        voice_test_executed = True
                        from aeonix.core.voice_protocol import stream_voice_audio
                        wav_source = msg.get("wav_source") or os.environ.get("PRISM_VOICE_TEST_WAV")
                        if not wav_source:
                            import io, wave
                            buf = io.BytesIO()
                            with wave.open(buf, "wb") as w:
                                w.setnchannels(1)
                                w.setsampwidth(2)
                                w.setframerate(22050)
                                w.writeframes(b"\x00" * 1000)
                            wav_source = buf.getvalue()
                        msg_id = msg.get("message_id")
                        await stream_voice_audio(websocket, wav_source, message_id=msg_id)
                elif msg_type == "ui_command":
                    await broadcast_message(msg)
            except json.JSONDecodeError:
                pass
            except Exception as loop_err:
                print(f"[WS Loop Error]: {loop_err}")
    except WebSocketDisconnect:
        telemetry_task.cancel()
        try:
            await telemetry_task
        except asyncio.CancelledError:
            pass
        active_connections.discard(websocket)
        active_terminals.pop(websocket, None)
        log_audit_event("GLASS_TERMINAL", "disconnect", "websocket", "ok", {})
    except Exception as ws_err:
        telemetry_task.cancel()
        try:
            await telemetry_task
        except asyncio.CancelledError:
            pass
        print(f"[WS Connection Error]: {ws_err}")
        active_connections.discard(websocket)
        active_terminals.pop(websocket, None)

# PANOPTES Endpoints
async def post_panoptes_scan(request):
    try:
        body = await request.json()
        action = body.get("action", "passive_osint")
        if action == "active_probe":
            target = body.get("target", "10.116.23.1")
            ports = body.get("ports", [80, 443])
            res = request_active_probe(target, ports)
            await broadcast_message({
                "type": "sentinel_card",
                "request_id": res["request_id"],
                "agent": "PANOPTES",
                "action_type": "ACTIVE_PORT_SCAN",
                "target": target,
                "risk_level": "R3_HIGH",
                "scope": {"ports": ports}
            })
            return JSONResponse(res)
        else:
            domain = body.get("domain", "example.com")
            loop = asyncio.get_event_loop()
            graph = await loop.run_in_executor(heavy_executor, run_passive_osint, domain)
            return JSONResponse({"success": True, "graph": graph})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_panoptes_graph(request):
    try:
        start_id = request.query_params.get("start_id", "")
        depth = int(request.query_params.get("depth", 2))
        graph = get_entity_graph(start_id, max_depth=depth)
        return JSONResponse({"success": True, "graph": graph})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_panoptes_ingest_note(request):
    try:
        body = await request.json()
        content = body.get("content", "")
        if not content:
            return JSONResponse({"error": "Content required"}, status_code=400)
        source_path = body.get("source_path")
        source_url = body.get("source_url")
        author = body.get("author", "Aadi")
        case_id = body.get("case_id", "case_knowledge_vault")
        res = ingest_markdown_note(
            content=content,
            source_path=source_path,
            source_url=source_url,
            author=author,
            case_id=case_id
        )
        return JSONResponse({"success": True, "note": res})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_panoptes_topics(request):
    try:
        topics = list_monitored_topics()
        return JSONResponse({"success": True, "topics": topics})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_panoptes_topic_notes(request):
    try:
        topic = request.query_params.get("topic", "")
        if not topic:
            return JSONResponse({"error": "Topic parameter required"}, status_code=400)
        notes = query_notes_by_topic(topic)
        return JSONResponse({"success": True, "notes": notes})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

# VERITAS Endpoints
async def list_veritas_cases(request):
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM cases ORDER BY created_at DESC;")
        cases = [dict(r) for r in cur.fetchall()]
        conn.close()
        return JSONResponse({"success": True, "cases": cases})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_veritas_case(request):
    try:
        body = await request.json()
        title = body.get("title", "Forensic Investigation")
        description = body.get("description", "")
        legal_basis = body.get("legal_basis", "Authorized Sovereign Security Audit")
        cid = create_case(title, description, legal_basis)
        return JSONResponse({"success": True, "case_id": cid})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_veritas_evidence(request):
    try:
        body = await request.json()
        case_id = body.get("case_id")
        file_path = body.get("file_path")
        mime_type = body.get("mime_type", "application/octet-stream")
        metadata = body.get("metadata", {})
        if not case_id or not file_path:
            return JSONResponse({"error": "Missing case_id or file_path"}, status_code=400)
        res = ingest_evidence(case_id, file_path, mime_type, metadata)
        return JSONResponse({"success": True, "evidence": res})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_veritas_manifest(request):
    try:
        case_id = request.query_params.get("case_id")
        if not case_id:
            return JSONResponse({"error": "Missing case_id"}, status_code=400)
        manifest = generate_case_manifest(case_id)
        return JSONResponse({"success": True, "manifest": manifest})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

# GUARDIAN & ATLAS WATCH Endpoints
async def get_guardian_network(request):
    try:
        inv = await async_get_network_inventory()
        return JSONResponse({"success": True, "network": inv})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_guardian_telemetry(request):
    try:
        force = request.query_params.get("force", "false").lower() == "true"
        telemetry = get_bounded_network_telemetry(force_refresh=force)
        return JSONResponse({"success": True, "telemetry": telemetry})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_atlas_health(request):
    try:
        rep = run_supervisor_cycle()
        return JSONResponse({"success": True, "supervisor": rep})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

# =========================================================================
# Phase 4: SPECTRA Media, Live IPTV & Sanctuary Mode Endpoints
# =========================================================================

async def get_media_channels(request):
    return JSONResponse({"success": True, "channels": get_channel_catalog()})

async def get_media_current(request):
    return JSONResponse({"success": True, "playback": get_current_playback()})

async def post_media_play(request):
    try:
        body = await request.json()
        channel_id = body.get("channel_id")
        stream_url = body.get("stream_url")
        title = body.get("title")
        category = body.get("category", "Live IPTV")

        if channel_id:
            ch = find_channel_by_query(channel_id)
            if ch:
                stream_url = ch["stream_url"]
                title = ch["name"]
                category = ch["category"]

        if not stream_url:
            return JSONResponse({"error": "Missing stream_url or channel_id"}, status_code=400)

        channel_info = {
            "id": channel_id or "custom",
            "name": title or "Live Stream",
            "stream_url": stream_url,
            "category": category
        }
        set_playback_state(True, channel_info)

        await broadcast_message({
            "type": "media_play",
            "stream_url": stream_url,
            "title": title or "Live Stream",
            "category": category
        })
        return JSONResponse({"success": True, "playing": channel_info})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_media_control(request):
    try:
        body = await request.json()
        command = body.get("command", "pause")
        if command in ("stop", "halt"):
            set_playback_state(False)
        await broadcast_message({
            "type": "media_control",
            "command": command
        })
        return JSONResponse({"success": True, "command": command})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_sanctuary_status_endpoint(request):
    return JSONResponse({"success": True, "sanctuary": get_sanctuary_status()})

async def post_sanctuary_activate(request):
    try:
        auth_role, actor = get_request_identity(request)
        if auth_role == "UNAUTHENTICATED":
            return JSONResponse({"error": "Missing or invalid authorization header"}, status_code=401)
        if auth_role != ROLE_POCO_CORE:
            return JSONResponse({"error": "POCO_AUTHORITY_REQUIRED: Only POCO Core Mind can modify Sanctuary state"}, status_code=403)

        try:
            body = await request.json()
        except Exception:
            body = {}
        actor = body.get("actor", actor)
        reason = body.get("reason", "Operator Command")
        res = engage_sanctuary(actor=actor, reason=reason)
        _ptt_controller.on_sentinel_lockdown(actor=actor)
        await broadcast_message({
            "type": "sanctuary_mode",
            "active": True
        })
        return JSONResponse({"success": True, "sanctuary": res})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_sanctuary_deactivate(request):
    try:
        auth_role, actor = get_request_identity(request)
        if auth_role == "UNAUTHENTICATED":
            return JSONResponse({"error": "Missing or invalid authorization header"}, status_code=401)
        if auth_role != ROLE_POCO_CORE:
            return JSONResponse({"error": "POCO_AUTHORITY_REQUIRED: Only POCO Core Mind can modify Sanctuary state"}, status_code=403)

        try:
            body = await request.json()
        except Exception:
            body = {}
        actor = body.get("actor", actor)
        res = release_sanctuary(actor=actor)
        _ptt_controller.cancel(actor=actor, reason="sanctuary_released")
        await broadcast_message({
            "type": "sanctuary_mode",
            "active": False
        })
        return JSONResponse({"success": True, "sanctuary": res})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

# =========================================================================
# Phase 5: FORGE Developer Engine & VISIA Visual Intel Endpoints
# =========================================================================

async def post_forge_draft(request):
    try:
        body = await request.json()
        prompt = body.get("prompt", "")
        if not prompt:
            return JSONResponse({"error": "Missing prompt"}, status_code=400)
        draft = draft_command_from_prompt(prompt)
        return JSONResponse({"success": True, "draft": draft})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_forge_execute(request):
    try:
        auth_role, actor = get_request_identity(request)
        if auth_role == "UNAUTHENTICATED":
            return JSONResponse({"error": "Missing or invalid authorization header"}, status_code=401)
        if auth_role not in (ROLE_POCO_CORE, ROLE_AGENT_EXECUTOR):
            return JSONResponse({"error": "FORBIDDEN: Execution requires POCO_CORE or AGENT_EXECUTOR role"}, status_code=403)

        body = await request.json()
        op_name = body.get("operation") or body.get("command", "")
        extra_args = body.get("extra_args")
        cwd = body.get("cwd")
        sentinel_req_id = body.get("sentinel_request_id")

        if not op_name:
            return JSONResponse({"error": "Missing 'operation' or 'command' in request"}, status_code=400)

        # Execute typed operation (Zero shell=True)
        res = execute_typed_operation(
            operation_name=op_name,
            extra_args=extra_args,
            cwd=cwd,
            sentinel_request_id=sentinel_req_id,
            actor=actor,
            actor_role=auth_role
        )

        if res.get("status") == "sentinel_gate_hold":
            await broadcast_message({
                "type": "sentinel_card",
                "request_id": res["request_id"],
                "agent": "FORGE",
                "action_type": f"TYPED_OP_{op_name.upper()}",
                "target": op_name,
                "risk_level": "R4_CRITICAL",
                "scope": {"cwd": cwd or "default", "extra_args": extra_args or []}
            })
        return JSONResponse(res)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_forge_git(request):
    try:
        telemetry = get_git_telemetry()
        return JSONResponse({"success": True, "git": telemetry})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_visia_analyze(request):
    try:
        body = await request.json()
        file_path = body.get("file_path")
        case_id = body.get("case_id")
        run_ocr = body.get("run_ocr", True)
        actor = body.get("actor", "Aadi")

        if not file_path or not os.path.exists(file_path):
            return JSONResponse({"error": f"File not found: {file_path}"}, status_code=400)

        loop = asyncio.get_event_loop()
        analysis = await loop.run_in_executor(
            heavy_executor,
            lambda: analyze_visual_artifact(file_path, case_id=case_id, run_ocr=run_ocr, actor=actor)
        )
        return JSONResponse({"success": True, "analysis": analysis})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

# =========================================================================
# Phase 6: Vault Backup, MORPH Evolution & Oracle's Council Endpoints
# =========================================================================

async def post_backup_create(request):
    try:
        body = await request.json() if request.headers.get("content-length") else {}
        actor = body.get("actor", "Aadi")
        note = body.get("note", "Operator Backup")
        loop = asyncio.get_event_loop()
        res = await loop.run_in_executor(heavy_executor, lambda: create_vault_backup(actor=actor, note=note))
        return JSONResponse({"success": True, "backup": res})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_backup_list(request):
    try:
        backups = list_backups()
        return JSONResponse({"success": True, "backups": backups})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_backup_verify(request):
    try:
        body = await request.json()
        path = body.get("file_path")
        if not path or not os.path.exists(path):
            return JSONResponse({"error": f"Backup file not found: {path}"}, status_code=400)
        loop = asyncio.get_event_loop()
        res = await loop.run_in_executor(heavy_executor, verify_backup, path)
        return JSONResponse(res)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_recovery_key(request):
    try:
        key_data = generate_emergency_recovery_key()
        return JSONResponse({"success": True, "recovery": key_data})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_morph_proposals_endpoint(request):
    try:
        proposals = get_pending_proposals()
        return JSONResponse({"success": True, "proposals": proposals})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_morph_propose(request):
    try:
        body = await request.json() if request.headers.get("content-length") else {}
        actor = body.get("actor", "Aadi")
        res = generate_optimization_proposal(actor=actor)
        if res.get("sentinel_request_id"):
            await broadcast_message({
                "type": "sentinel_card",
                "request_id": res["sentinel_request_id"],
                "agent": "MORPH",
                "action_type": "SYSTEM_OPTIMIZATION",
                "target": res["title"],
                "risk_level": "R1_LOW",
                "scope": {"description": res["description"]}
            })
        return JSONResponse(res)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_oracle_council(request):
    try:
        body = await request.json()
        query = body.get("query", "")
        actor = body.get("actor", "Aadi")
        if not query:
            return JSONResponse({"error": "Missing query"}, status_code=400)
        council_res = convene_council_session(query=query, actor=actor)
        return JSONResponse(council_res)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

# =========================================================================
# Master System Engines: LUMEN, CHRONOS, ORACLE, AADYA, IDENTITY, ATLAS, TRUST & AGENTS
# =========================================================================

async def get_lumen_surface(request):
    try:
        from core.lumen import lumen
        return JSONResponse({"success": True, "lumen": lumen.compute_living_surface_state()})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_chronos_routines(request):
    try:
        from core.chronos import chronos
        return JSONResponse({"success": True, "routines": chronos.list_routines()})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_chronos_trigger(request):
    try:
        body = await request.json()
        routine_id = body.get("routine_id", "")
        from core.chronos import chronos
        return JSONResponse(chronos.trigger_routine(routine_id))
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_oracle_research(request):
    try:
        body = await request.json()
        query = body.get("query", "")
        from core.oracle import oracle
        return JSONResponse({"success": True, "research": oracle.conduct_research(query)})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_aadya_priority(request):
    try:
        body = await request.json()
        proposal = body.get("proposal", "")
        from core.aadya import aadya
        return JSONResponse({"success": True, "evaluation": aadya.evaluate_priority(proposal)})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_aadya_radar(request):
    try:
        from core.aadya import aadya
        return JSONResponse({"success": True, "radar": aadya.scan_future_radar()})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_aadya_protection(request):
    try:
        from core.aadya import aadya
        return JSONResponse({"success": True, "protection": aadya.protection_check()})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_identity_analyze(request):
    try:
        body = await request.json()
        identifier = body.get("identifier", "")
        from core.identity import identity_engine
        return JSONResponse(identity_engine.analyze_public_exposure(identifier))
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_atlas_summary(request):
    try:
        from core.atlas import atlas
        return JSONResponse({"success": True, "atlas": atlas.get_situational_summary()})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_trust_signed_order(request):
    try:
        auth_role, actor = get_request_identity(request)
        if auth_role != ROLE_POCO_CORE:
            return JSONResponse({"error": "POCO_AUTHORITY_REQUIRED: Only POCO Core Mind can issue signed execution orders"}, status_code=403)

        body = await request.json()
        mission = body.get("mission", "general_mission")
        scope = body.get("scope", ["vault_read"])
        target = body.get("target", "local_system")
        model = body.get("model", "NOVA_LOCAL")
        user_verified = bool(body.get("user_verified", False))

        order = trust.generate_signed_order(
            mission_name=mission,
            scope=scope,
            target=target,
            model=model,
            user_verified=user_verified,
            actor_role=auth_role
        )
        return JSONResponse({"success": True, "order": order})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_trust_verify_order(request):
    try:
        body = await request.json()
        order = body.get("order")
        if not order:
            return JSONResponse({"error": "Missing order in request body"}, status_code=400)
        is_valid, reason = trust.verify_order(order)
        return JSONResponse({"success": True, "verified": is_valid, "reason": reason})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_trust_verify_audit_chain(request):
    try:
        from core.db import verify_audit_chain
        res = verify_audit_chain()
        return JSONResponse(res)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_trust_kill_switch(request):
    try:
        auth_role, actor = get_request_identity(request)
        body = await request.json() if request.headers.get("content-length") else {}
        action = body.get("action", "engage")
        rationale = body.get("rationale", "Operator emergency stop")
        
        if action == "engage":
            status = trust.trigger_kill_switch(rationale=rationale, actor_role=auth_role)
            await broadcast_message({
                "type": "kill_switch_alert",
                "state": "ENGAGED",
                "rationale": rationale
            })
            return JSONResponse({"success": True, "status": status})
        else:
            ok, res = trust.reset_kill_switch(actor_role=auth_role)
            if not ok:
                return JSONResponse(res, status_code=403)
            await broadcast_message({
                "type": "kill_switch_alert",
                "state": "DISENGAGED"
            })
            return JSONResponse({"success": True, "status": res})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_agents_roster(request):
    try:
        from agents.orchestrator import orchestrator
        return JSONResponse({"success": True, "roster": orchestrator.list_roster()})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_skills_registry(request):
    try:
        try:
            from core.skills_registry import skills_registry
        except ImportError:
            from aeonix.core.skills_registry import skills_registry
        matrix = skills_registry.get_agent_skill_matrix()
        return JSONResponse({"success": True, "skills": matrix})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_skills_search(request):
    try:
        query = request.query_params.get("q", "")
        try:
            from core.skills_registry import skills_registry
        except ImportError:
            from aeonix.core.skills_registry import skills_registry
        matches = skills_registry.search_skills(query)
        return JSONResponse({"success": True, "query": query, "matches": matches, "count": len(matches)})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_repos_status(request):
    try:
        try:
            from core.skills_registry import skills_registry
        except ImportError:
            from aeonix.core.skills_registry import skills_registry
        repos = skills_registry.get_repo_telemetry()
        return JSONResponse({"success": True, "repositories": repos})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


async def get_github_status(request):
    try:
        try:
            from core.aadya_crown_ops import get_github_live_status
        except ImportError:
            from aeonix.core.aadya_crown_ops import get_github_live_status
        return JSONResponse({"success": True, **get_github_live_status()})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


async def get_mesh_agent_panel(request):
    try:
        agent_id = request.path_params.get("agent_id", "")
        try:
            from core.aadya_crown_ops import get_agent_panel_data
        except ImportError:
            from aeonix.core.aadya_crown_ops import get_agent_panel_data
        panel = get_agent_panel_data(agent_id)
        if not panel:
            return JSONResponse({"error": f"Unknown agent: {agent_id}"}, status_code=404)
        return JSONResponse(panel)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_agents_dispatch(request):
    try:
        body = await request.json()
        objective = body.get("objective", "")
        target = body.get("target", "")
        if not objective:
            return JSONResponse({"error": "Empty objective"}, status_code=400)
        from agents.orchestrator import orchestrator
        loop = asyncio.get_event_loop()
        res = await loop.run_in_executor(heavy_executor, lambda: orchestrator.dispatch_mission(objective, target=target))
        return JSONResponse(res)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

# =========================================================================
# Part 17 Advanced Engines Endpoints
# =========================================================================

async def post_advanced_paradox(request):
    try:
        body = await request.json()
        decision = body.get("decision", "")
        counterfactual = body.get("counterfactual", "")
        from core.paradox import paradox
        return JSONResponse({"success": True, "paradox": paradox.simulate_counterfactual(decision, counterfactual)})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_advanced_ghost(request):
    try:
        from core.ghost import ghost
        return JSONResponse({"success": True, "ghost": ghost.get_digital_twin_state()})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_advanced_chronoscope(request):
    try:
        from core.chronoscope import chronoscope
        return JSONResponse({"success": True, "replay": chronoscope.replay_audit_chain()})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_advanced_dreamcatcher(request):
    try:
        body = await request.json()
        fragment = body.get("fragment", "")
        from core.dreamcatcher import dreamcatcher
        return JSONResponse({"success": True, "dreamcatcher": dreamcatcher.incubate_thought(fragment)})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_advanced_mimic(request):
    try:
        body = await request.json()
        name = body.get("name", "custom_workflow")
        steps = body.get("steps", [])
        from core.mimic import mimic
        return JSONResponse(mimic.clone_workflow(name, steps))
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_advanced_signal(request):
    try:
        try:
            from aeonix.core.signal_detector import signal_detector
        except ImportError:
            from core.signal_detector import signal_detector
        return JSONResponse({"success": True, "signal": signal_detector.scan_for_latent_patterns()})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_advanced_forge_mind(request):
    try:
        body = await request.json()
        tool_name = body.get("tool_name", "")
        purpose = body.get("purpose", "")
        code = body.get("code", "")
        from core.forge_mind import forge_mind
        return JSONResponse(forge_mind.propose_new_tool(tool_name, purpose, code))
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_advanced_nexus_room(request):
    try:
        from core.nexus_room import nexus_room
        return JSONResponse({"success": True, "nexus_room": nexus_room.render_celestial_topology()})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_router_status_endpoint(request):
    try:
        from aeonix.core.router import get_router_status
        return JSONResponse({"success": True, "router": get_router_status()})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_ai_benchmark(request):
    try:
        body = await request.json() if request.headers.get("content-length", "0") != "0" else {}
        mode = body.get("mode", "fast")
        prompt = body.get("prompt", "Explain sovereign computation in one concise sentence.")
        loop = asyncio.get_event_loop()
        async with llm_inference_lock:
            bench = await loop.run_in_executor(
                heavy_executor, 
                lambda: llama_runner.benchmark(model_mode=mode, prompt=prompt)
            )
        return JSONResponse(bench)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_panoptes_report_endpoint(request):
    try:
        domain = request.query_params.get("domain", "example.com")
        from aeonix.core.panoptes import generate_osint_report
        loop = asyncio.get_event_loop()
        rep = await loop.run_in_executor(heavy_executor, generate_osint_report, domain)
        return JSONResponse({"success": True, "report": rep})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_veritas_timeline_endpoint(request):
    try:
        case_id = request.query_params.get("case_id")
        if not case_id:
            return JSONResponse({"error": "case_id query parameter required"}, status_code=400)
        from aeonix.core.veritas import build_case_timeline
        return JSONResponse({"success": True, "case_id": case_id, "timeline": build_case_timeline(case_id)})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_veritas_export_endpoint(request):
    try:
        body = await request.json()
        case_id = body.get("case_id")
        if not case_id:
            return JSONResponse({"error": "case_id required"}, status_code=400)
        from aeonix.core.veritas import export_case_report
        return JSONResponse(export_case_report(case_id))
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_operator_console(request):
    """Serves the Sovereign POCO Operator Console review deck."""
    from aeonix.core.operator_ui import OPERATOR_HTML
    return HTMLResponse(OPERATOR_HTML)

async def get_gateway_weather(request):
    """
    Returns open weather telemetry with cryptographic provenance and honest staleness.
    Allowed for POCO_CORE and FIRETV_GLASS (Master Spec Sections 14 & 19).
    """
    try:
        lat = float(request.query_params.get("lat", 28.6139))
        lon = float(request.query_params.get("lon", 77.2090))
        force = request.query_params.get("force_refresh", "false").lower() == "true"
        from aeonix.core.atlas import atlas
        data = atlas.get_weather_with_provenance(lat=lat, lon=lon, force_refresh=force)
        return JSONResponse({"success": True, "weather": data})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_chronos_timeline(request):
    """
    Returns durable event journal replay with sequence-based pagination and integrity validation.
    """
    try:
        start_seq = int(request.query_params.get("start_sequence", 1))
        limit = min(int(request.query_params.get("limit", 100)), 500)
        from aeonix.core.db import replay_event_journal
        res = replay_event_journal(start_sequence=start_seq, limit=limit)
        return JSONResponse(res)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_events(request):
    """
    Ingests a durable event envelope with strict schema validation and safety bounds.
    """
    try:
        body = await request.json() if request.headers.get("content-length", "0") != "0" else {}
        event_id = body.get("event_id")
        schema_version = body.get("schema_version", "1.0.0")
        observed_at = float(body.get("observed_at", time.time()))
        device_id = body.get("device_id", "unknown_device")
        source = body.get("source", "api")
        event_type = body.get("event_type", "generic")
        subject = body.get("subject", "system")
        payload = body.get("payload", {})
        classification = body.get("classification", "R1")
        evidence_refs = body.get("evidence_refs", [])
        correlation_id = body.get("correlation_id")

        from aeonix.core.db import record_durable_event
        ok, record, msg = record_durable_event(
            event_id=event_id,
            schema_version=schema_version,
            observed_at=observed_at,
            device_id=device_id,
            source=source,
            event_type=event_type,
            subject=subject,
            payload=payload,
            classification=classification,
            evidence_refs=evidence_refs,
            correlation_id=correlation_id
        )
        if not ok:
            status_code = 409 if "DUPLICATE" in msg else 400
            return JSONResponse({"error": msg}, status_code=status_code)
        return JSONResponse({"success": True, "event": record})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_wal_checkpoint(request):
    """
    Triggers controlled SQLite WAL checkpoint (POCO_CORE only).
    """
    try:
        body = await request.json() if request.headers.get("content-length", "0") != "0" else {}
        mode = body.get("mode", "PASSIVE")
        from aeonix.core.db import checkpoint_wal
        res = checkpoint_wal(mode=mode)
        return JSONResponse(res)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def get_missions_list(request):
    """Returns list of recent governed missions."""
    try:
        from aeonix.core.db import query_db
        rows = query_db("SELECT id, objective, target, status, current_phase, total_phases, created_at, updated_at FROM missions ORDER BY created_at DESC LIMIT 50;")
        missions = [dict(r) for r in rows]
        return JSONResponse({"success": True, "missions": missions})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

async def post_create_mission(request):
    """Submits a new governed mission proposal."""
    try:
        body = await request.json() if request.headers.get("content-length", "0") != "0" else {}
        m_type = body.get("mission_type", "storage_diagnostic")
        objective = body.get("objective", "Autonomous storage diagnostic")
        target = body.get("target", "storage_vault")
        scope = body.get("scope", {})
        from aeonix.core.governed_mission import governor
        res = governor.create_mission(mission_type=m_type, objective=objective, target=target, scope=scope)
        return JSONResponse({"success": True, "mission": res})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=400)

async def post_claim_mission(request):
    """Claims and executes an approved governed mission."""
    try:
        body = await request.json() if request.headers.get("content-length", "0") != "0" else {}
        mission_id = body.get("mission_id")
        claimer = body.get("claimer", "POCO_CORE_MIND")
        digest = body.get("action_digest")
        if not mission_id:
            return JSONResponse({"error": "mission_id required"}, status_code=400)
        from aeonix.core.governed_mission import governor
        ok, receipt, msg = governor.claim_and_execute(mission_id=mission_id, claimer=claimer, expected_digest=digest)
        if not ok:
            return JSONResponse({"error": msg}, status_code=400)
        return JSONResponse({"success": True, "receipt": receipt})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

PUBLIC_ENDPOINTS = {
    ("GET", "/api/status"),
    ("GET", "/ui/ptt"),
    ("POST", "/api/ptt/bootstrap"),
    ("POST", "/api/mesh/pair"),
}

PTT_OPERATOR_ALLOWED_ENDPOINTS = {
    ("GET", "/ui/ptt"),
    ("POST", "/api/ptt/start"),
    ("POST", "/api/ptt/stop"),
    ("GET", "/api/ptt/status"),
    ("POST", "/api/ptt/logout"),
}

FIRETV_ALLOWED_ENDPOINTS = {
    ("GET", "/api/status"),
    ("GET", "/api/sentinel/pending"),
    ("POST", "/api/sentinel/resolve"),
    ("POST", "/api/intent"),
    ("POST", "/api/glass/ui_command"),
    ("POST", "/api/voice/transcribe"),
    ("GET", "/api/voice/model"),
    ("GET", "/api/lumen/surface"),
    ("GET", "/api/briefing"),
    ("GET", "/api/media/channels"),
    ("GET", "/api/media/current"),
    ("POST", "/api/media/play"),
    ("POST", "/api/media/control"),
    ("GET", "/api/sanctuary/status"),
    ("GET", "/gateway/weather"),
    ("GET", "/api/gateway/weather"),
    ("GET", "/chronos/timeline"),
    ("GET", "/api/chronos/timeline"),
    ("GET", "/missions"),
    ("GET", "/api/missions"),
    ("GET", "/api/fleet/force-multipliers"),
    ("GET", "/api/fleet/superpowers"),
    ("GET", "/api/fleet/matrix"),
}

AGENT_ALLOWED_ENDPOINTS = {
    ("GET", "/api/status"),
    ("POST", "/api/sentinel/create"),
    ("POST", "/api/agents/dispatch"),
    ("POST", "/api/memory/remember"),
    ("GET", "/api/memory/recall"),
    ("POST", "/events"),
    ("POST", "/api/events"),
}

class CentralAuthMiddleware(BaseHTTPMiddleware):
    """
    Central Authentication and Sovereign RBAC Role Enforcement Middleware.
    Enforces:
    - Zero unauthenticated access outside PUBLIC_ENDPOINTS allowlist.
    - Bearer token authentication via RFC 6750 Authorization header only.
    - Rejection of expired, forged, or revoked tokens with 401.
    - Strict role segregation (POCO_CORE, FIRETV_GLASS, AGENT_EXECUTOR) with 403.
    """
    async def dispatch(self, request, call_next):
        if request.method == "OPTIONS":
            return await call_next(request)

        clean_path = request.url.path.rstrip("/") if request.url.path != "/" else "/"
        endpoint_key = (request.method, clean_path)

        # 1. Public Allowlist (Minimal liveness only)
        if endpoint_key in PUBLIC_ENDPOINTS:
            return await call_next(request)

        # Check disaster recovery maintenance mode lock
        try:
            from aeonix.core.backup import is_maintenance_mode
            if is_maintenance_mode() and not clean_path.startswith("/api/backup"):
                return JSONResponse(
                    {
                        "error": "MAINTENANCE_LOCKED", 
                        "detail": "Disaster recovery vault restore in progress. Database operations locked."
                    }, 
                    status_code=503
                )
        except Exception:
            pass

        # 2. Extract Bearer token strictly from Authorization header
        auth_header = request.headers.get("Authorization", "") or request.headers.get("authorization", "")
        token = ""
        if auth_header.startswith("Bearer "):
            token = auth_header[7:].strip()

        if not token:
            return JSONResponse(
                {
                    "error": "UNAUTHENTICATED: Cryptographic Bearer token required in authorization header", 
                    "detail": "Missing Authorization header"
                }, 
                status_code=401
            )

        payload = verify_token(token)
        if not payload:
            return JSONResponse(
                {
                    "error": "UNAUTHENTICATED: Invalid, expired, or revoked cryptographic token in authorization header", 
                    "detail": "Invalid, expired, or revoked token"
                }, 
                status_code=401
            )

        role = payload.get("role", "UNKNOWN")
        device_id = payload.get("device_id", "unknown")
        request.state.auth_role = role
        request.state.device_id = device_id

        # 3. RBAC Role Matrix Enforcement
        if role == ROLE_POCO_CORE:
            return await call_next(request)
        elif role == ROLE_PTT_OPERATOR:
            if endpoint_key in PTT_OPERATOR_ALLOWED_ENDPOINTS:
                return await call_next(request)
            return JSONResponse(
                {
                    "error": "FORBIDDEN",
                    "detail": f"Role '{role}' is not authorized to access {request.method} {clean_path}"
                },
                status_code=403
            )
        elif role == ROLE_LAVENDER_CLIENT:
            if (
                endpoint_key in {
                    ("GET", "/api/status"),
                    ("GET", "/api/mesh/state"),
                    ("GET", "/api/mesh/agents"),
                    ("POST", "/api/mesh/command"),
                    ("POST", "/api/mesh/voice/ptt"),
                    ("GET", "/api/mesh/router/health"),
                    ("GET", "/api/sentinel/pending"),
                    ("GET", "/api/mesh/analyst/evidence"),
                    ("GET", "/api/mesh/archivist/search"),
                    ("GET", "/api/mesh/forge/status"),
                    ("GET", "/api/mesh/sentinel/chamber"),
                    ("GET", "/api/mesh/navigator/missions"),
                    ("GET", "/api/mesh/missions"),
                    ("GET", "/api/mesh/aadya/embodiment"),
                    ("POST", "/api/mesh/aadya/embodiment"),
                    ("POST", "/api/mesh/aadya/call"),
                    ("GET", "/api/mesh/aadya/calls/history"),
                    ("DELETE", "/api/mesh/aadya/calls/history"),
                    ("GET", "/api/mesh/aadya/personality"),
                    ("POST", "/api/mesh/aadya/personality"),
                    ("GET", "/api/mesh/aadya/schedule"),
                    ("POST", "/api/mesh/aadya/schedule"),
                    ("GET", "/api/mesh/aadya/routines"),
                    ("POST", "/api/mesh/aadya/routines"),
                    ("GET", "/api/mesh/aadya/backups"),
                    ("POST", "/api/mesh/aadya/backups"),
                    ("POST", "/api/mesh/aadya/backups/restore"),
                    ("GET", "/api/mesh/aadya/memories"),
                    ("POST", "/api/mesh/aadya/memories"),
                    ("DELETE", "/api/mesh/aadya/memories"),
                    ("GET", "/api/mesh/chronos/timeline"),
                    ("GET", "/api/mesh/spectra/channels"),
                    ("POST", "/api/mesh/spectra/search"),
                    ("GET", "/api/mesh/exocortex/status"),
                    ("POST", "/api/mesh/exocortex/offload"),
                }
                or (request.method == "GET" and clean_path.startswith("/api/mesh/habitat/"))
            ):
                return await call_next(request)
            return JSONResponse(
                {
                    "error": "FORBIDDEN",
                    "detail": f"Role '{role}' is not authorized to access {request.method} {clean_path}"
                },
                status_code=403
            )
        elif role == ROLE_FIRETV_GLASS:
            if endpoint_key in FIRETV_ALLOWED_ENDPOINTS:
                return await call_next(request)
            return JSONResponse(
                {
                    "error": "FORBIDDEN", 
                    "detail": f"Role '{role}' is not authorized to access {request.method} {clean_path}"
                }, 
                status_code=403
            )
        elif role == ROLE_AGENT_EXECUTOR:
            if endpoint_key in AGENT_ALLOWED_ENDPOINTS:
                return await call_next(request)
            return JSONResponse(
                {
                    "error": "FORBIDDEN", 
                    "detail": f"Role '{role}' is not authorized to access {request.method} {clean_path}"
                }, 
                status_code=403
            )
        else:
            return JSONResponse(
                {
                    "error": "FORBIDDEN", 
                    "detail": f"Unrecognized sovereign role: '{role}'"
                }, 
                status_code=403
            )

middleware = [
    Middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    ),
    Middleware(CentralAuthMiddleware),
]

async def post_mesh_pair(request):
    """Exchanges a single-use 4-digit PIN (issued on POCO) for a ROLE_LAVENDER_CLIENT Bearer token."""
    body = await request.json()
    pin = str(body.get("pin") or "").strip()
    device_id = str(body.get("device_id") or "redmi_lavender").strip()
    from aeonix.core.mesh_protocol import PAIRING_PINS
    ok, reason = PAIRING_PINS.verify_and_consume(pin)
    if not ok:
        code = 429 if reason == "TOO_MANY_ATTEMPTS" else 401
        return JSONResponse({"error": reason}, status_code=code)
    token = issue_device_token(device_id, ROLE_LAVENDER_CLIENT)
    return JSONResponse({"success": True, "token": token, "role": ROLE_LAVENDER_CLIENT, "device_id": device_id})


async def post_mesh_pair_pin(request):
    """POCO-only endpoint to issue a fresh 4-digit pairing PIN."""
    auth_role, _ = get_request_identity(request)
    if auth_role != ROLE_POCO_CORE:
        return JSONResponse({"error": "FORBIDDEN: PIN generation allowed on POCO only"}, status_code=403)
    from aeonix.core.mesh_protocol import PAIRING_PINS
    pin = PAIRING_PINS.create_pin()
    return JSONResponse({"success": True, "pin": pin, "ttl_seconds": 300})


async def get_mesh_state(request):
    """Returns current canonical 14-state MESH snapshot + ANHMS character state."""
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    from aeonix.core.mesh_protocol import MESH_STORE
    return JSONResponse(MESH_STORE.current_state())


async def get_mesh_agents(request):
    """Returns searchable canonical 111-agent registry (AZ-001..AZ-111)."""
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    from aeonix.core.agent_registry import search_agents
    q = request.query_params.get("q", "")
    agents = search_agents(q)
    return JSONResponse({"count": len(agents), "agents": agents})


async def post_mesh_command(request):
    """Executes R0-R3 commands on POCO and emits monotonic MESH state transitions; hard-blocks R4/R5 from Lavender."""
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    body = await request.json()
    risk_tier = str(body.get("risk_tier", "R1")).upper()
    action = str(body.get("action", "")).strip()
    if auth_role != ROLE_POCO_CORE and (risk_tier in ("R4", "R5") or "approve" in action.lower()):
        return JSONResponse({"error": "FORBIDDEN: R4/R5 approvals allowed on POCO only"}, status_code=403)

    from aeonix.core.mesh_protocol import MESH_STORE, MeshRuntimeState
    from aeonix.core.privacy_gate import check_finance_lock
    from aeonix.core.ram_guard import check_ram_guard
    from aeonix.core.habitats import get_forge_status, get_analyst_evidence, search_archivist_memories
    from aeonix.core.router import resilient_route_async

    cmd_id = str(body.get("command_id") or "")
    agent_id = str(body.get("agent_id") or "AZ-001")
    privacy_scope = str(body.get("privacy_scope") or "PUBLIC_SAFE")

    # (a) Hard-coded FINANCE-LOCK check -> immediate BLOCKED event
    fin_blocked, fin_reason = check_finance_lock(action)
    if fin_blocked:
        evt_blk = MESH_STORE.record_command(
            cmd_id,
            MeshRuntimeState.BLOCKED,
            "AZ-056",
            {"action": action, "reply": fin_reason, "route_used": "finance_lock", "redacted": False},
        )
        await broadcast_message(evt_blk)
        return JSONResponse({"success": False, "blocked": True, "event": evt_blk}, status_code=403)

    # Idempotent fast return if command_id already recorded
    evt_q = MESH_STORE.record_command(cmd_id, MeshRuntimeState.QUEUED, agent_id, {"action": action, "risk_tier": risk_tier})
    await broadcast_message(evt_q)

    # If this is a fresh command (seq == latest), execute fast-path or cognitive lane
    if evt_q["seq"] == MESH_STORE.current_state()["seq"]:
        lowered = action.lower()
        if risk_tier in ("R4", "R5"):
            evt_fin = MESH_STORE.record_command("", MeshRuntimeState.APPROVAL_REQUIRED, "AZ-056", {"action": action, "risk_tier": risk_tier})
            await broadcast_message(evt_fin)
            return JSONResponse({"success": True, "event": evt_fin, "transitions": [evt_q["seq"], evt_fin["seq"]]})

        evt_run = MESH_STORE.record_command("", MeshRuntimeState.RUNNING, agent_id, {"action": action})
        await broadcast_message(evt_run)

        result_payload: Dict[str, Any] = {"action": action, "reply": f"Executed {action}", "route_used": "fast_path", "redacted": False}
        from aeonix.core.aadya_crown_ops import handle_crown_command
        crown_res = handle_crown_command(action, risk_tier=risk_tier)
        if crown_res is not None:
            result_payload = crown_res
        elif "forge" in lowered or "git" in lowered:
            fg = get_forge_status()
            result_payload["reply"] = f"FORGE {fg.get('branch', 'UNKNOWN')} (dirty={fg.get('dirty_files', 'UNKNOWN')})"
            result_payload["data"] = fg
        elif "evidence" in lowered or "analyst" in lowered:
            ev = get_analyst_evidence()
            result_payload["reply"] = f"ANALYST cases={ev.get('case_count', 'UNKNOWN')}, evidence={ev.get('evidence_count', 'UNKNOWN')}"
            result_payload["data"] = ev
        elif "search" in lowered or "memory" in lowered or "archivist" in lowered:
            ar = search_archivist_memories(action)
            result_payload["reply"] = f"ARCHIVIST memories={ar.get('count', 'UNKNOWN')}"
            result_payload["data"] = ar
        elif "status" in lowered or "health" in lowered or "ram" in lowered or "briefing" in lowered:
            ram = check_ram_guard()
            result_payload["reply"] = f"POCO RSS={ram.get('rss_mb')}MB, procs={ram.get('child_processes')}/16, safe={ram.get('is_safe')}"
            result_payload["data"] = ram
        elif lowered.startswith("remember "):
            from aeonix.core.aadya_embodiment import store_user_memory
            mem_text = action[9:].strip()
            mem_res = store_user_memory(mem_text)
            result_payload["route_used"] = "aadya_memory"
            result_payload["reply"] = f"Remembered: {mem_res.get('content', mem_text)}" if mem_res.get("ok") else mem_res.get("error", "Unable to store memory")
            result_payload["data"] = mem_res
        elif lowered.startswith("play "):
            from aeonix.core.spectra_mesh import search_channels
            ch_query = action[5:].strip()
            sp = search_channels(ch_query, limit=1)
            if sp["channels"]:
                ch = sp["channels"][0]
                result_payload["route_used"] = "spectra_fast_path"
                result_payload["reply"] = f"Playing {ch['name']}"
                result_payload["stream_url"] = ch["url"]
                result_payload["channel"] = ch
            else:
                result_payload["route_used"] = "spectra_fast_path"
                result_payload["reply"] = f"No channel matched '{ch_query}'"
        else:
            from aeonix.core.aadya_embodiment import enrich_prompt_with_living_context
            enriched_action = enrich_prompt_with_living_context(action, privacy_scope=privacy_scope)
            routed = await resilient_route_async(enriched_action, privacy_scope=privacy_scope)
            result_payload["reply"] = routed.get("reply", "")
            result_payload["route_used"] = routed.get("route_used", "local_deterministic_fallback")
            result_payload["redacted"] = routed.get("redacted", False)

        evt_ver = MESH_STORE.record_command("", MeshRuntimeState.VERIFYING, agent_id, {"action": action})
        await broadcast_message(evt_ver)
        evt_done = MESH_STORE.record_command("", MeshRuntimeState.COMPLETED, agent_id, result_payload)
        await broadcast_message(evt_done)
        return JSONResponse({"success": True, "event": evt_done, "transitions": [evt_q["seq"], evt_run["seq"], evt_ver["seq"], evt_done["seq"]]})

    return JSONResponse({"success": True, "event": evt_q})


async def get_mesh_missions(request):
    """Read-only AADYA Crown-0 mission queue for Lavender Missions UI."""
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    from aeonix.core.aadya_crown_ops import list_missions
    items = list_missions(limit=25)
    return JSONResponse({"count": len(items), "missions": items})


async def get_aadya_embodiment(request):
    """Returns AADYA simulated neurochemistry, personality mode, wardrobe, environment & calling prefs."""
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    from aeonix.core.aadya_embodiment import load_embodiment_state
    return JSONResponse(load_embodiment_state())


async def post_aadya_embodiment(request):
    """Updates AADYA wardrobe, environment, personality mode, or calling preferences."""
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    body = await request.json()
    from aeonix.core.aadya_embodiment import update_embodiment_state
    updated = update_embodiment_state(body if isinstance(body, dict) else {}, actor="user")
    return JSONResponse(updated)


async def post_aadya_call(request):
    """Controls two-way AADYA call session (start, mute, unmute, end, trigger_proactive) and broadcasts MESH state."""
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    body = await request.json()
    action = str((body or {}).get("action", "")).strip()
    reason = str((body or {}).get("reason", "")).strip()
    from aeonix.core.aadya_embodiment import handle_call_action
    from aeonix.core.mesh_protocol import MESH_STORE, MeshRuntimeState
    res = handle_call_action(action, reason=reason)
    if not res.get("ok"):
        return JSONResponse(res, status_code=409)
    call_status = res["call"]["status"]
    mesh_state = (
        MeshRuntimeState.WAITING_FOR_INPUT if call_status == "IN_CALL"
        else MeshRuntimeState.RUNNING if call_status == "RINGING"
        else MeshRuntimeState.AVAILABLE
    )
    evt = MESH_STORE.record_command("", mesh_state, "AZ-001", {"call_status": call_status, "reason": reason})
    await broadcast_message(evt)
    return JSONResponse({"ok": True, "call": res["call"], "state": res["state"], "event": evt})


async def get_aadya_call_history(request):
    """Returns persisted AADYA call history for Lavender."""
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    from aeonix.core.aadya_embodiment import list_call_history
    items = list_call_history(limit=25)
    return JSONResponse({"count": len(items), "history": items})


async def delete_aadya_call_history(request):
    """Clears AADYA call history (explicit user retention control)."""
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    from aeonix.core.aadya_embodiment import clear_call_history
    deleted = clear_call_history()
    return JSONResponse({"ok": True, "deleted": deleted})


async def get_aadya_personality(request):
    """Returns AZ-001 personality traits and evolution provenance history."""
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    from aeonix.core.aadya_embodiment import get_personality_state
    return JSONResponse(get_personality_state())


async def post_aadya_personality(request):
    """Evolves, rolls back, or resets AZ-001 personality traits with provenance."""
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    body = await request.json() or {}
    from aeonix.core.aadya_embodiment import (
        evolve_personality_trait,
        reset_personality_traits,
        rollback_personality_trait,
    )
    if body.get("reset"):
        return JSONResponse(reset_personality_traits())
    if "rollback_id" in body:
        res = rollback_personality_trait(int(body["rollback_id"]))
        return JSONResponse(res, status_code=200 if res.get("ok") else 404)
    res = evolve_personality_trait(
        trait=str(body.get("trait", "")),
        delta=float(body.get("delta", 0.0)),
        reason=str(body.get("reason", "")),
        source=str(body.get("source", "user")),
    )
    return JSONResponse(res, status_code=200 if res.get("ok") else 400)


async def get_aadya_schedule(request):
    """Lists scheduled AADYA proactive calls & messages."""
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    from aeonix.core.aadya_embodiment import list_scheduled_comms
    items = list_scheduled_comms()
    return JSONResponse({"count": len(items), "scheduled": items})


async def post_aadya_schedule(request):
    """Schedules a proactive call/message or evaluates due communications."""
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    body = await request.json() or {}
    from aeonix.core.aadya_embodiment import evaluate_due_communications, schedule_communication
    if body.get("evaluate_due"):
        res = evaluate_due_communications()
        return JSONResponse(res)
    res = schedule_communication(
        kind=str(body.get("kind", "MESSAGE")),
        message=str(body.get("message", "")),
        delay_sec=int(body.get("delay_sec", 0)),
    )
    return JSONResponse(res, status_code=200 if res.get("ok") else 400)


async def get_aadya_routines(request):
    """Lists AADYA recurring routines & reminders."""
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    from aeonix.core.aadya_embodiment import list_routines
    items = list_routines()
    return JSONResponse({"count": len(items), "routines": items})


async def post_aadya_routines(request):
    """Creates, toggles, or deletes an AADYA routine/reminder."""
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    body = await request.json() or {}
    from aeonix.core.aadya_embodiment import create_routine, delete_routine, toggle_routine
    action = str(body.get("action") or "create").strip().lower()
    if action == "toggle":
        res = toggle_routine(int(body.get("id", 0)), bool(body.get("enabled", True)))
        return JSONResponse(res, status_code=200 if res.get("ok") else 404)
    if action == "delete":
        res = delete_routine(int(body.get("id", 0)))
        return JSONResponse(res, status_code=200 if res.get("ok") else 404)
    res = create_routine(
        title=str(body.get("title", "")),
        kind=str(body.get("kind", "REMINDER")),
        interval_minutes=int(body.get("interval_minutes", 60)),
    )
    return JSONResponse(res, status_code=200 if res.get("ok") else 400)


async def get_aadya_backups(request):
    """Lists verified POCO AADYA state snapshot backups."""
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    from aeonix.core.aadya_embodiment import list_aadya_backups
    items = list_aadya_backups()
    return JSONResponse({"count": len(items), "backups": items})


async def post_aadya_backups(request):
    """Creates a verifiable SHA-256 JSON snapshot of AADYA state on POCO."""
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    from aeonix.core.aadya_embodiment import create_aadya_backup
    res = create_aadya_backup()
    return JSONResponse(res, status_code=200 if res.get("ok") else 500)


async def post_aadya_backups_restore(request):
    """Restores a SHA-256 verified POCO AADYA state snapshot."""
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    body = await request.json() or {}
    from aeonix.core.aadya_embodiment import restore_aadya_backup
    res = restore_aadya_backup(
        filename=str(body.get("filename", "")),
        expected_sha256=str(body.get("sha256", "")),
    )
    return JSONResponse(res, status_code=200 if res.get("ok") else 400)


async def get_aadya_memories(request):
    """Lists or searches AADYA's stored user & call-summary memories."""
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    from aeonix.core.aadya_embodiment import recall_user_memories
    q = request.query_params.get("q", "")
    items = recall_user_memories(query=q, limit=25)
    return JSONResponse({"count": len(items), "memories": items})


async def post_aadya_memories(request):
    """Stores a new AADYA memory entry."""
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    body = await request.json() or {}
    from aeonix.core.aadya_embodiment import store_user_memory
    res = store_user_memory(
        content=str(body.get("content", "")),
        category=str(body.get("category", "user_memory")),
    )
    return JSONResponse(res, status_code=200 if res.get("ok") else 400)


async def delete_aadya_memories(request):
    """Deletes a specific AADYA memory entry by id."""
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    mid = request.query_params.get("id")
    if not mid:
        try:
            body = await request.json() or {}
            mid = body.get("id")
        except Exception:
            mid = None
    if not mid:
        return JSONResponse({"error": "Missing memory id"}, status_code=400)
    from aeonix.core.aadya_embodiment import delete_user_memory
    res = delete_user_memory(int(mid))
    return JSONResponse(res, status_code=200 if res.get("ok") else 404)


async def get_mesh_router_health(request):
    """Read-only router & soul-file health (Bearer auth, never leaks API keys)."""
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    from aeonix.core.router import get_resilient_router_health
    return JSONResponse(get_resilient_router_health())


_VOX_PTT_LOCK = asyncio.Lock()
MAX_PTT_PCM_BYTES = 480_000  # 15s @ 16kHz, 16-bit mono


async def post_mesh_voice_ptt(request):
    """
    100% Offline VOX Audio Loop:
    Bounded 16kHz 16-bit mono PCM/WAV (<= 15s / 480 KB raw PCM) -> serialized STT ->
    Step 2 Router (FINANCE-LOCK -> fast-path -> PRIVACY GATE -> RESILIENT ROUTER) -> local TTS.
    """
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)

    content_type = (request.headers.get("content-type") or "").lower()
    command_id = request.headers.get("x-command-id") or ""
    agent_id = request.headers.get("x-agent-id") or "AZ-001"
    risk_tier = (request.headers.get("x-risk-tier") or "R1").upper()
    privacy_scope = request.headers.get("x-privacy-scope") or "PUBLIC_SAFE"

    if "application/json" in content_type:
        body = await request.json()
        command_id = str(body.get("command_id") or command_id)
        agent_id = str(body.get("agent_id") or agent_id)
        risk_tier = str(body.get("risk_tier") or risk_tier).upper()
        privacy_scope = str(body.get("privacy_scope") or privacy_scope)
        audio_b64 = body.get("audio_b64") or ""
        try:
            raw_audio = base64.b64decode(audio_b64) if audio_b64 else b""
        except Exception:
            return JSONResponse({"error": "Invalid base64 audio payload"}, status_code=400)
    else:
        raw_audio = await request.body()

    if not raw_audio:
        return JSONResponse({"error": "Empty audio payload"}, status_code=400)

    is_wav = raw_audio[:4] == b"RIFF" and raw_audio[8:12] == b"WAVE"
    max_allowed = MAX_PTT_PCM_BYTES + (44 if is_wav else 0)
    if len(raw_audio) > max_allowed:
        return JSONResponse({"error": "PAYLOAD_TOO_LARGE: max 15s (480 KB) 16kHz mono PCM"}, status_code=413)

    if auth_role != ROLE_POCO_CORE and risk_tier in ("R4", "R5"):
        return JSONResponse({"error": "FORBIDDEN: R4/R5 approvals allowed on POCO only"}, status_code=403)

    from aeonix.core.mesh_protocol import MESH_STORE, MeshRuntimeState
    from aeonix.core.privacy_gate import check_finance_lock
    from aeonix.core.ram_guard import check_ram_guard
    from aeonix.core.habitats import get_forge_status, get_analyst_evidence, search_archivist_memories
    from aeonix.core.router import resilient_route_async
    from aeonix.core.stt import transcribe_pcm
    from aeonix.core.tts import synthesize_speech_smart

    evt_q = MESH_STORE.record_command(command_id, MeshRuntimeState.QUEUED, agent_id, {"action": "voice_ptt"})
    await broadcast_message(evt_q)

    async with _VOX_PTT_LOCK:
        evt_run = MESH_STORE.record_command("", MeshRuntimeState.RUNNING, agent_id, {"action": "voice_ptt_stt"})
        await broadcast_message(evt_run)

        stt_status = "OK"
        stt_engine = "whisper.cpp"
        transcript = ""
        try:
            loop = asyncio.get_running_loop()
            groq_key = os.environ.get("GROQ_API_KEY", "").strip()
            cloud_enabled = os.environ.get("AEONIX_ENABLE_CLOUD_FALLBACK", "0") == "1"
            if cloud_enabled and groq_key and raw_audio:
                def _groq_stt() -> str:
                    import io as _io
                    import wave as _wave
                    import httpx as _httpx
                    buf = _io.BytesIO()
                    with _wave.open(buf, "wb") as wf:
                        wf.setnchannels(1)
                        wf.setsampwidth(2)
                        wf.setframerate(16000)
                        wf.writeframes(raw_audio)
                    buf.seek(0)
                    r = _httpx.post(
                        "https://api.groq.com/openai/v1/audio/transcriptions",
                        headers={"Authorization": f"Bearer {groq_key}"},
                        data={"model": "whisper-large-v3-turbo"},
                        files={"file": ("ptt.wav", buf.getvalue(), "audio/wav")},
                        timeout=4.0,
                    )
                    if r.status_code == 200:
                        return (r.json().get("text") or "").strip()
                    return ""
                cloud_tx = await loop.run_in_executor(None, _groq_stt)
                if cloud_tx:
                    transcript = cloud_tx
                    stt_engine = "groq_whisper_turbo"
            if not transcript:
                transcript = (await loop.run_in_executor(None, lambda: transcribe_pcm(raw_audio))).strip()
                stt_engine = "whisper.cpp"
            if not transcript:
                stt_status = "UNAVAILABLE"
        except Exception:
            stt_status = "UNAVAILABLE"
            transcript = ""

        if stt_status != "OK":
            evt_fail = MESH_STORE.record_command(
                "",
                MeshRuntimeState.COMPLETED,
                agent_id,
                {
                    "stt_status": "UNAVAILABLE",
                    "stt_engine": stt_engine,
                    "route_used": "none",
                    "tts_engine": "unavailable",
                    "transcript": "",
                    "reply_text": "Local STT engine unavailable; please use text command dock.",
                    "audio_wav_b64": None,
                },
            )
            await broadcast_message(evt_fail)
            return JSONResponse({"success": True, "event": evt_fail})

        # FINANCE-LOCK check on transcript
        fin_blocked, fin_reason = check_finance_lock(transcript)
        if fin_blocked:
            evt_blk = MESH_STORE.record_command(
                "",
                MeshRuntimeState.BLOCKED,
                "AZ-056",
                {
                    "stt_status": "OK",
                    "stt_engine": stt_engine,
                    "route_used": "finance_lock",
                    "tts_engine": "blocked",
                    "transcript": transcript,
                    "reply_text": fin_reason,
                    "audio_wav_b64": None,
                },
            )
            await broadcast_message(evt_blk)
            return JSONResponse({"success": False, "blocked": True, "event": evt_blk}, status_code=403)

        # Route transcript (fast-path or cognitive lane)
        lowered = transcript.lower()
        route_used = "fast_path"
        if "forge" in lowered or "git" in lowered:
            fg = get_forge_status()
            reply_text = f"FORGE {fg.get('branch', 'UNKNOWN')} (dirty={fg.get('dirty_files', 'UNKNOWN')})"
        elif "evidence" in lowered or "analyst" in lowered:
            ev = get_analyst_evidence()
            reply_text = f"ANALYST cases={ev.get('case_count', 'UNKNOWN')}, evidence={ev.get('evidence_count', 'UNKNOWN')}"
        elif "search" in lowered or "memory" in lowered or "archivist" in lowered:
            ar = search_archivist_memories(transcript)
            reply_text = f"ARCHIVIST memories={ar.get('count', 'UNKNOWN')}"
        elif "status" in lowered or "health" in lowered or "ram" in lowered or "briefing" in lowered:
            ram = check_ram_guard()
            reply_text = f"POCO RSS={ram.get('rss_mb')}MB, procs={ram.get('child_processes')}/16, safe={ram.get('is_safe')}"
        elif lowered.startswith("remember "):
            from aeonix.core.aadya_embodiment import store_user_memory
            mem_res = store_user_memory(transcript[9:].strip())
            reply_text = f"Remembered: {mem_res.get('content', '')}" if mem_res.get("ok") else mem_res.get("error", "Unable to store memory")
        else:
            from aeonix.core.aadya_embodiment import enrich_prompt_with_living_context
            enriched_transcript = enrich_prompt_with_living_context(transcript, privacy_scope=privacy_scope)
            routed = await resilient_route_async(enriched_transcript, privacy_scope=privacy_scope)
            reply_text = routed.get("reply", "")
            route_used = routed.get("route_used", "local_deterministic_fallback")

        evt_ver = MESH_STORE.record_command("", MeshRuntimeState.VERIFYING, agent_id, {"transcript": transcript})
        await broadcast_message(evt_ver)

        # Two-tier TTS synthesis (Sarvam Bulbul -> local piper_sherpa_onnx)
        tts_ok, _tts_err, wav_bytes, tts_metrics = synthesize_speech_smart(reply_text)
        tts_engine = tts_metrics.get("tts_engine", "piper_sherpa_onnx") if (tts_ok and wav_bytes) else "UNAVAILABLE"
        audio_wav_b64 = base64.b64encode(wav_bytes).decode("ascii") if (tts_ok and wav_bytes) else None

        evt_done = MESH_STORE.record_command(
            "",
            MeshRuntimeState.COMPLETED,
            agent_id,
            {
                "stt_status": "OK",
                "stt_engine": stt_engine,
                "route_used": route_used,
                "tts_engine": tts_engine,
                "transcript": transcript,
                "reply_text": reply_text,
                "reply": reply_text,
                "audio_wav_b64": audio_wav_b64,
            },
        )
        await broadcast_message(evt_done)
        return JSONResponse({"success": True, "event": evt_done})


async def websocket_mesh_endpoint(websocket: WebSocket):
    """Authenticated MESH WebSocket stream rejecting ?token= query params (4401)."""
    if "token" in websocket.query_params:
        await websocket.close(code=4401, reason="Unauthorized: Query parameter tokens forbidden")
        return
    auth_header = websocket.headers.get("authorization", "") or websocket.headers.get("Authorization", "")
    token = auth_header[7:].strip() if auth_header.startswith("Bearer ") else ""
    payload = verify_token(token) if token else None
    if not payload:
        await websocket.close(code=4401, reason="Unauthorized: Invalid or missing Bearer token")
        return
    await websocket.accept()
    active_connections.add(websocket)
    try:
        from aeonix.core.mesh_protocol import MESH_STORE
        await websocket.send_text(json.dumps(MESH_STORE.current_state()))
        try:
            after_seq = int(websocket.query_params.get("after_seq") or 0)
        except ValueError:
            after_seq = 0
        if after_seq > 0:
            for missed in MESH_STORE.since_seq(after_seq):
                await websocket.send_text(json.dumps(missed))
        while True:
            raw = await websocket.receive_text()
            msg = json.loads(raw)
            if msg.get("type") == "ping":
                await websocket.send_text(json.dumps({"type": "pong", "seq": MESH_STORE.current_state()["seq"]}))
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        active_connections.discard(websocket)


async def get_mesh_habitat(request):
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    from aeonix.core.habitats import get_habitat_spec
    agent_id = request.path_params.get("agent_id", "")
    spec = get_habitat_spec(agent_id)
    if not spec:
        return JSONResponse({"error": f"Unknown pilot habitat: {agent_id}"}, status_code=404)
    return JSONResponse(spec)


async def get_mesh_analyst_evidence(request):
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    from aeonix.core.habitats import get_analyst_evidence
    return JSONResponse(get_analyst_evidence())


async def get_mesh_archivist_search(request):
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    from aeonix.core.habitats import search_archivist_memories
    q = request.query_params.get("q", "")
    return JSONResponse(search_archivist_memories(q))


async def get_mesh_forge_status(request):
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    from aeonix.core.habitats import get_forge_status
    return JSONResponse(get_forge_status())


async def get_mesh_sentinel_chamber(request):
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    from aeonix.core.habitats import get_sentinel_chamber
    return JSONResponse(get_sentinel_chamber())


async def get_mesh_navigator_missions(request):
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    from aeonix.core.habitats import get_navigator_missions
    return JSONResponse(get_navigator_missions())


async def get_mesh_chronos_timeline(request):
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    from aeonix.core.habitats import get_chronos_timeline
    return JSONResponse(get_chronos_timeline())


async def get_mesh_spectra_channels(request):
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    from aeonix.core.spectra_mesh import search_channels
    q = request.query_params.get("q", "")
    return JSONResponse(search_channels(q, limit=25))


async def post_mesh_spectra_search(request):
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    from aeonix.core.spectra_mesh import search_channels
    body = await request.json()
    q = str(body.get("query") or "")
    return JSONResponse(search_channels(q, limit=15))


async def get_mesh_exocortex_status(request):
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    from aeonix.core.exocortex_bridge import get_exocortex_status
    return JSONResponse(await get_exocortex_status())


async def post_mesh_exocortex_offload(request):
    auth_role, _ = get_request_identity(request)
    if auth_role not in (ROLE_POCO_CORE, ROLE_LAVENDER_CLIENT, ROLE_FIRETV_GLASS):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    from aeonix.core.exocortex_bridge import offload_to_exocortex
    body = await request.json()
    res = await offload_to_exocortex(
        agent=str(body.get("agent") or "ORACLE"),
        prompt=str(body.get("prompt") or ""),
        privacy_scope=str(body.get("privacy_scope") or "PUBLIC_SAFE"),
        risk_tier=str(body.get("risk_tier") or "R1"),
        job_id=body.get("job_id"),
    )
    status_code = 403 if res.get("status") in ("BLOCKED", "FORBIDDEN", "QUARANTINED_LOCAL_ONLY") else 200
    return JSONResponse(res, status_code=status_code)


app = Starlette(
    routes=[
        Route("/operator", get_operator_console, methods=["GET"]),
        Route("/console", get_operator_console, methods=["GET"]),
        Route("/api/status", get_status, methods=["GET"]),
        Route("/api/system/status", get_system_status, methods=["GET"]),
        Route("/api/router/status", get_router_status_endpoint, methods=["GET"]),
        Route("/api/ai/benchmark", post_ai_benchmark, methods=["POST"]),
        Route("/api/panoptes/report", get_panoptes_report_endpoint, methods=["GET"]),
        Route("/api/veritas/timeline", get_veritas_timeline_endpoint, methods=["GET"]),
        Route("/api/veritas/export", post_veritas_export_endpoint, methods=["POST"]),
        Route("/api/sentinel/pending", list_sentinel_pending, methods=["GET"]),

        Route("/api/sentinel/create", create_sentinel, methods=["POST"]),
        Route("/api/sentinel/resolve", resolve_sentinel, methods=["POST"]),
        Route("/api/memory/remember", post_memory, methods=["POST"]),
        Route("/api/memory/recall", get_memories, methods=["GET"]),
        Route("/api/briefing", get_briefing, methods=["GET"]),
        Route("/api/intent", post_intent, methods=["POST"]),
        Route("/api/glass/ui_command", post_glass_ui_command, methods=["POST"]),
        Route("/api/voice/transcribe", post_voice_transcribe, methods=["POST"]),
        Route("/api/voice/pipeline", post_voice_pipeline, methods=["POST"]),
        Route("/api/voice/process", post_voice_pipeline, methods=["POST"]),
        Route("/api/panoptes/scan", post_panoptes_scan, methods=["POST"]),
        Route("/api/panoptes/graph", get_panoptes_graph, methods=["GET"]),
        Route("/api/panoptes/ingest-note", post_panoptes_ingest_note, methods=["POST"]),
        Route("/api/panoptes/topics", get_panoptes_topics, methods=["GET"]),
        Route("/api/panoptes/topics/notes", get_panoptes_topic_notes, methods=["GET"]),
        Route("/api/veritas/cases", list_veritas_cases, methods=["GET"]),
        Route("/api/veritas/cases", post_veritas_case, methods=["POST"]),
        Route("/api/veritas/evidence", post_veritas_evidence, methods=["POST"]),
        Route("/api/veritas/manifest", get_veritas_manifest, methods=["GET"]),
        Route("/api/guardian/network", get_guardian_network, methods=["GET"]),
        Route("/api/guardian/telemetry", get_guardian_telemetry, methods=["GET"]),
        Route("/api/atlas/health", get_atlas_health, methods=["GET"]),
        Route("/api/media/channels", get_media_channels, methods=["GET"]),
        Route("/api/media/current", get_media_current, methods=["GET"]),
        Route("/api/media/play", post_media_play, methods=["POST"]),
        Route("/api/media/control", post_media_control, methods=["POST"]),
        Route("/api/sanctuary/status", get_sanctuary_status_endpoint, methods=["GET"]),
        Route("/api/sanctuary/activate", post_sanctuary_activate, methods=["POST"]),
        Route("/api/sanctuary/deactivate", post_sanctuary_deactivate, methods=["POST"]),
        Route("/api/forge/draft", post_forge_draft, methods=["POST"]),
        Route("/api/forge/execute", post_forge_execute, methods=["POST"]),
        Route("/api/forge/git", get_forge_git, methods=["GET"]),
        Route("/api/visia/analyze", post_visia_analyze, methods=["POST"]),
        Route("/api/backup/create", post_backup_create, methods=["POST"]),
        Route("/api/backup/list", get_backup_list, methods=["GET"]),
        Route("/api/backup/verify", post_backup_verify, methods=["POST"]),
        Route("/api/backup/recovery-key", get_recovery_key, methods=["GET"]),
        Route("/api/morph/proposals", get_morph_proposals_endpoint, methods=["GET"]),
        Route("/api/morph/propose", post_morph_propose, methods=["POST"]),
        Route("/api/oracle/council", post_oracle_council, methods=["POST"]),
        Route("/api/lumen/surface", get_lumen_surface, methods=["GET"]),
        Route("/api/chronos/routines", get_chronos_routines, methods=["GET"]),
        Route("/api/chronos/trigger", post_chronos_trigger, methods=["POST"]),
        Route("/api/oracle/research", post_oracle_research, methods=["POST"]),
        Route("/api/aadya/priority", post_aadya_priority, methods=["POST"]),
        Route("/api/aadya/radar", get_aadya_radar, methods=["GET"]),
        Route("/api/aadya/protection", get_aadya_protection, methods=["GET"]),
        Route("/api/identity/analyze", post_identity_analyze, methods=["POST"]),
        Route("/api/atlas/summary", get_atlas_summary, methods=["GET"]),
        Route("/api/trust/signed-order", post_trust_signed_order, methods=["POST"]),
        Route("/api/trust/verify-order", post_trust_verify_order, methods=["POST"]),
        Route("/api/trust/verify-audit-chain", get_trust_verify_audit_chain, methods=["GET"]),
        Route("/api/trust/kill-switch", post_trust_kill_switch, methods=["POST"]),
        Route("/api/agents/roster", get_agents_roster, methods=["GET"]),
        Route("/api/agents/dispatch", post_agents_dispatch, methods=["POST"]),
        Route("/api/skills/registry", get_skills_registry, methods=["GET"]),
        Route("/api/skills/search", get_skills_search, methods=["GET"]),
        Route("/api/repos/status", get_repos_status, methods=["GET"]),
        Route("/api/github/status", get_github_status, methods=["GET"]),
        Route("/api/mesh/agent/{agent_id}/panel", get_mesh_agent_panel, methods=["GET"]),
        Route("/api/advanced/paradox", post_advanced_paradox, methods=["POST"]),
        Route("/api/advanced/ghost", get_advanced_ghost, methods=["GET"]),
        Route("/api/advanced/chronoscope", get_advanced_chronoscope, methods=["GET"]),
        Route("/api/advanced/dreamcatcher", post_advanced_dreamcatcher, methods=["POST"]),
        Route("/api/advanced/mimic", post_advanced_mimic, methods=["POST"]),
        Route("/api/advanced/signal", get_advanced_signal, methods=["GET"]),
        Route("/api/advanced/forge-mind", post_advanced_forge_mind, methods=["POST"]),
        Route("/api/advanced/nexus-room", get_advanced_nexus_room, methods=["GET"]),
        Route("/gateway/weather", get_gateway_weather, methods=["GET"]),
        Route("/api/gateway/weather", get_gateway_weather, methods=["GET"]),
        Route("/chronos/timeline", get_chronos_timeline, methods=["GET"]),
        Route("/api/chronos/timeline", get_chronos_timeline, methods=["GET"]),
        Route("/events", post_events, methods=["POST"]),
        Route("/api/events", post_events, methods=["POST"]),
        Route("/system/wal-checkpoint", post_wal_checkpoint, methods=["POST"]),
        Route("/api/system/wal-checkpoint", post_wal_checkpoint, methods=["POST"]),
        Route("/missions", get_missions_list, methods=["GET"]),
        Route("/api/missions", get_missions_list, methods=["GET"]),
        Route("/missions", post_create_mission, methods=["POST"]),
        Route("/api/missions", post_create_mission, methods=["POST"]),
        Route("/missions/claim", post_claim_mission, methods=["POST"]),
        Route("/api/missions/claim", post_claim_mission, methods=["POST"]),
        Route("/api/missions/reconcile", post_reconcile_mission, methods=["POST"]),
        Route("/api/voice/model", get_voice_model_info_endpoint, methods=["GET"]),
        Route("/ui/ptt", get_ui_ptt, methods=["GET"]),
        Route("/api/ptt/bootstrap", post_api_ptt_bootstrap, methods=["POST"]),
        Route("/api/ptt/logout", post_api_ptt_logout, methods=["POST"]),
        Route("/api/ptt/start", post_api_ptt_start, methods=["POST"]),
        Route("/api/ptt/stop", post_api_ptt_stop, methods=["POST"]),
        Route("/api/ptt/status", get_api_ptt_status, methods=["GET"]),
        Route("/api/fleet/force-multipliers", get_api_force_multipliers, methods=["GET"]),
        Route("/api/fleet/superpowers", get_api_frontier_superpowers, methods=["GET"]),
        Route("/api/fleet/matrix", get_api_fleet_matrix, methods=["GET"]),
        Route("/api/mesh/pair", post_mesh_pair, methods=["POST"]),
        Route("/api/mesh/pair/pin", post_mesh_pair_pin, methods=["POST"]),
        Route("/api/mesh/state", get_mesh_state, methods=["GET"]),
        Route("/api/mesh/agents", get_mesh_agents, methods=["GET"]),
        Route("/api/mesh/command", post_mesh_command, methods=["POST"]),
        Route("/api/mesh/voice/ptt", post_mesh_voice_ptt, methods=["POST"]),
        Route("/api/mesh/router/health", get_mesh_router_health, methods=["GET"]),
        Route("/api/mesh/habitat/{agent_id}", get_mesh_habitat, methods=["GET"]),
        Route("/api/mesh/analyst/evidence", get_mesh_analyst_evidence, methods=["GET"]),
        Route("/api/mesh/archivist/search", get_mesh_archivist_search, methods=["GET"]),
        Route("/api/mesh/forge/status", get_mesh_forge_status, methods=["GET"]),
        Route("/api/mesh/sentinel/chamber", get_mesh_sentinel_chamber, methods=["GET"]),
        Route("/api/mesh/navigator/missions", get_mesh_navigator_missions, methods=["GET"]),
        Route("/api/mesh/missions", get_mesh_missions, methods=["GET"]),
        Route("/api/mesh/aadya/embodiment", get_aadya_embodiment, methods=["GET"]),
        Route("/api/mesh/aadya/embodiment", post_aadya_embodiment, methods=["POST"]),
        Route("/api/mesh/aadya/call", post_aadya_call, methods=["POST"]),
        Route("/api/mesh/aadya/calls/history", get_aadya_call_history, methods=["GET"]),
        Route("/api/mesh/aadya/calls/history", delete_aadya_call_history, methods=["DELETE"]),
        Route("/api/mesh/aadya/personality", get_aadya_personality, methods=["GET"]),
        Route("/api/mesh/aadya/personality", post_aadya_personality, methods=["POST"]),
        Route("/api/mesh/aadya/schedule", get_aadya_schedule, methods=["GET"]),
        Route("/api/mesh/aadya/schedule", post_aadya_schedule, methods=["POST"]),
        Route("/api/mesh/aadya/routines", get_aadya_routines, methods=["GET"]),
        Route("/api/mesh/aadya/routines", post_aadya_routines, methods=["POST"]),
        Route("/api/mesh/aadya/backups", get_aadya_backups, methods=["GET"]),
        Route("/api/mesh/aadya/backups", post_aadya_backups, methods=["POST"]),
        Route("/api/mesh/aadya/backups/restore", post_aadya_backups_restore, methods=["POST"]),
        Route("/api/mesh/aadya/memories", get_aadya_memories, methods=["GET"]),
        Route("/api/mesh/aadya/memories", post_aadya_memories, methods=["POST"]),
        Route("/api/mesh/aadya/memories", delete_aadya_memories, methods=["DELETE"]),
        Route("/api/mesh/chronos/timeline", get_mesh_chronos_timeline, methods=["GET"]),
        Route("/api/mesh/spectra/channels", get_mesh_spectra_channels, methods=["GET"]),
        Route("/api/mesh/spectra/search", post_mesh_spectra_search, methods=["POST"]),
        Route("/api/mesh/exocortex/status", get_mesh_exocortex_status, methods=["GET"]),
        Route("/api/mesh/exocortex/offload", post_mesh_exocortex_offload, methods=["POST"]),
        WebSocketRoute("/ws", websocket_endpoint),
        WebSocketRoute("/ws/mesh", websocket_mesh_endpoint),
    ],
    middleware=middleware,
    lifespan=lifespan
)
