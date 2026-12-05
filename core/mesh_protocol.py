"""
Canonical 14-State MESH Event Protocol (AZ-034) mapped to 11 ANHMS Character States.
Enforces monotonic seq cursor, idempotent command_id deduplication, and schema validation.
"""

import base64
import hashlib
import json
import os
import secrets
import threading
import time
import uuid
from collections import OrderedDict
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

_ED25519_KEY_PATH = Path.home() / ".aeonix" / "mesh_ed25519.key"
_ED25519_PRIV = None
_ED25519_PUB_B64 = ""


def _get_ed25519_signer():
    global _ED25519_PRIV, _ED25519_PUB_B64
    if _ED25519_PRIV is not None:
        return _ED25519_PRIV, _ED25519_PUB_B64
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from cryptography.hazmat.primitives import serialization

        _ED25519_KEY_PATH.parent.mkdir(parents=True, exist_ok=True)
        if _ED25519_KEY_PATH.exists():
            raw = _ED25519_KEY_PATH.read_bytes()
            priv = Ed25519PrivateKey.from_private_bytes(raw)
        else:
            priv = Ed25519PrivateKey.generate()
            raw = priv.private_bytes(
                encoding=serialization.Encoding.Raw,
                format=serialization.PrivateFormat.Raw,
                encryption_algorithm=serialization.NoEncryption(),
            )
            _ED25519_KEY_PATH.write_bytes(raw)
            os.chmod(_ED25519_KEY_PATH, 0o600)
        pub_raw = priv.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        _ED25519_PRIV = priv
        _ED25519_PUB_B64 = base64.b64encode(pub_raw).decode("ascii")
        return _ED25519_PRIV, _ED25519_PUB_B64
    except Exception:
        return None, ""


class MeshRuntimeState(str, Enum):
    UNKNOWN = "UNKNOWN"
    STALE = "STALE"
    ROADMAP = "ROADMAP"
    REGISTERED = "REGISTERED"
    AVAILABLE = "AVAILABLE"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    WAITING_FOR_INPUT = "WAITING_FOR_INPUT"
    APPROVAL_REQUIRED = "APPROVAL_REQUIRED"
    VERIFYING = "VERIFYING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    BLOCKED = "BLOCKED"
    DISCONNECTED = "DISCONNECTED"


class ANHMSCharacterState(str, Enum):
    DORMANT = "DORMANT"
    IDLE = "IDLE"
    ATTENTIVE = "ATTENTIVE"
    THINKING = "THINKING"
    WORKING = "WORKING"
    SPEAKING = "SPEAKING"
    AWAITING_USER = "AWAITING_USER"
    GUARDED = "GUARDED"
    CELEBRATING = "CELEBRATING"
    RECOVERING = "RECOVERING"
    OFFLINE = "OFFLINE"


RUNTIME_TO_ANHMS_STATE: Dict[MeshRuntimeState, ANHMSCharacterState] = {
    MeshRuntimeState.UNKNOWN: ANHMSCharacterState.DORMANT,
    MeshRuntimeState.STALE: ANHMSCharacterState.RECOVERING,
    MeshRuntimeState.ROADMAP: ANHMSCharacterState.DORMANT,
    MeshRuntimeState.REGISTERED: ANHMSCharacterState.IDLE,
    MeshRuntimeState.AVAILABLE: ANHMSCharacterState.ATTENTIVE,
    MeshRuntimeState.QUEUED: ANHMSCharacterState.THINKING,
    MeshRuntimeState.RUNNING: ANHMSCharacterState.WORKING,
    MeshRuntimeState.WAITING_FOR_INPUT: ANHMSCharacterState.AWAITING_USER,
    MeshRuntimeState.APPROVAL_REQUIRED: ANHMSCharacterState.GUARDED,
    MeshRuntimeState.VERIFYING: ANHMSCharacterState.SPEAKING,
    MeshRuntimeState.COMPLETED: ANHMSCharacterState.CELEBRATING,
    MeshRuntimeState.FAILED: ANHMSCharacterState.RECOVERING,
    MeshRuntimeState.BLOCKED: ANHMSCharacterState.GUARDED,
    MeshRuntimeState.DISCONNECTED: ANHMSCharacterState.OFFLINE,
}

_SEQ_LOCK = threading.Lock()
_GLOBAL_SEQ = 0


def _next_seq() -> int:
    global _GLOBAL_SEQ
    with _SEQ_LOCK:
        _GLOBAL_SEQ += 1
        return _GLOBAL_SEQ


def parse_runtime_state(state: Union[MeshRuntimeState, str]) -> MeshRuntimeState:
    if isinstance(state, MeshRuntimeState):
        return state
    try:
        return MeshRuntimeState(str(state).strip().upper())
    except ValueError as exc:
        raise ValueError(f"Invalid MESH runtime state: {state}") from exc


def build_mesh_event(
    state: Union[MeshRuntimeState, str],
    agent_id: str = "AZ-001",
    correlation_id: Optional[str] = None,
    payload: Optional[Dict[str, Any]] = None,
    seq: Optional[int] = None,
) -> Dict[str, Any]:
    rt_state = parse_runtime_state(state)
    anhms_state = RUNTIME_TO_ANHMS_STATE[rt_state]
    safe_payload = payload or {}
    evt = {
        "type": "mesh_event",
        "schema_version": "2.0",
        "event_id": str(uuid.uuid4()),
        "seq": seq if seq is not None else _next_seq(),
        "state": rt_state.value,
        "anhms_state": anhms_state.value,
        "agent_id": agent_id,
        "correlation_id": correlation_id or str(uuid.uuid4()),
        "timestamp": time.time(),
        "freshness_ttl_ms": 5000,
        "security_level": str(safe_payload.get("risk_tier") or "R1"),
        "payload": safe_payload,
    }
    canonical = json.dumps(evt, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    evt_hash = hashlib.sha256(canonical).hexdigest()
    evt["hash"] = evt_hash
    priv, pub_b64 = _get_ed25519_signer()
    if priv is not None:
        evt["signature"] = base64.b64encode(priv.sign(evt_hash.encode("ascii"))).decode("ascii")
        evt["pub_key_b64"] = pub_b64
    return evt


class MeshStateStore:
    """Thread-safe monotonic MESH state store with bounded idempotent command_id cache."""

    def __init__(self, max_history: int = 256) -> None:
        self._lock = threading.Lock()
        self._seq = 0
        self._max_history = max_history
        self._commands: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()
        self._events: List[Dict[str, Any]] = []
        self._current: Dict[str, Any] = self._emit_locked(
            MeshRuntimeState.AVAILABLE, "AZ-001", "boot", {"status": "ready"}
        )

    def _emit_locked(
        self,
        state: MeshRuntimeState,
        agent_id: str,
        correlation_id: Optional[str],
        payload: Optional[Dict[str, Any]],
    ) -> Dict[str, Any]:
        self._seq += 1
        evt = build_mesh_event(
            state=state,
            agent_id=agent_id,
            correlation_id=correlation_id,
            payload=payload,
            seq=self._seq,
        )
        self._current = evt
        self._events.append(evt)
        if len(self._events) > self._max_history:
            self._events.pop(0)
        return evt

    def current_state(self) -> Dict[str, Any]:
        with self._lock:
            return dict(self._current)

    def since_seq(self, after_seq: int) -> List[Dict[str, Any]]:
        with self._lock:
            return [e for e in self._events if e["seq"] > after_seq]

    def record_command(
        self,
        command_id: str,
        state: Union[MeshRuntimeState, str],
        agent_id: str = "AZ-001",
        payload: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        rt_state = parse_runtime_state(state)
        with self._lock:
            if command_id and command_id in self._commands:
                return dict(self._commands[command_id])
            evt = self._emit_locked(rt_state, agent_id, command_id, payload)
            if command_id:
                self._commands[command_id] = evt
                if len(self._commands) > self._max_history:
                    self._commands.popitem(last=False)
            return dict(evt)


MESH_STORE = MeshStateStore()


class PairingPinManager:
    """Single-use, 5-minute TTL, rate-limited 4-digit PIN -> Bearer token exchange."""

    def __init__(self, ttl_seconds: int = 300, max_attempts: int = 5) -> None:
        self._lock = threading.Lock()
        self._ttl = ttl_seconds
        self._max_attempts = max_attempts
        self._pins: Dict[str, Dict[str, Any]] = {}
        self._failed_attempts = 0

    def create_pin(self, fixed_pin: Optional[str] = None) -> str:
        pin = fixed_pin or f"{secrets.randbelow(10000):04d}"
        with self._lock:
            self._failed_attempts = 0
            self._pins[pin] = {"expires_at": time.time() + self._ttl, "used": False}
        return pin

    def verify_and_consume(self, pin: str) -> Tuple[bool, str]:
        clean = (pin or "").strip()
        with self._lock:
            if self._failed_attempts >= self._max_attempts:
                return False, "TOO_MANY_ATTEMPTS"
            rec = self._pins.get(clean)
            if not rec or rec["used"] or time.time() > rec["expires_at"]:
                self._failed_attempts += 1
                return False, "INVALID_OR_EXPIRED_PIN"
            rec["used"] = True
            self._failed_attempts = 0
            return True, "OK"


PAIRING_PINS = PairingPinManager()
