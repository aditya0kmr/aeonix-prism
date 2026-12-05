# Gap Audit: `aeonix-prism` & `aadya_3d_models` vs. Lavender & POCO Living Intelligence Spec

**Date:** 2026-12-04  
**Branch:** `feature/p1-2-piper-voice-loop` (HEAD `5a138ce`)  
**Scope:** POCO M4 Pro 5G (Termux, `<500 MB` RAM, `<16` processes) + Redmi Note 7S / Lavender (Kotlin + Compose + Filament `1.81.0`, `<=50k` tris, `<=1024px` textures). `lumina_hub` and `aether-launcher` excluded.

---

## 1. `unittest` Baseline (POCO)

Ran `python3 -m unittest <file>` (8s per-file timeout) across all 71 `tests/test_*.py` files:
- **TOTAL:** 71 test files
- **PASSED:** 35
- **FAILED:** 2
  - `tests/test_gate3_transport_and_sync.py` (3 failures, 1 error in 2.58s)
  - `tests/test_stage3_disaster_recovery.py` (1 failure in 0.21s)
- **IMPORT_ERR:** 0
- **TIMEOUT (>8s):** 34 (e.g. `test_aadya_stage3.py`..`test_aadya_stage6.py`, `test_aadya_stage10.py`..`test_aadya_stage15.py` — likely slow integration/DB/server loops)
- **Environment packages:** `starlette`, `uvicorn`, `websockets`, `httpx`, `psutil`, `unittest` are installed. `pytest` and `argon2` (`argon2-cffi`) are **missing**.

---

## 2. Subsystem Gap Audit

### 2.1 Existing RAM & Process Watchdogs (`core/ram_guard.py`, `core/atlas_watch.py`, `core/atlas_sovereign.py`)
- **What exists:**
  - `core/ram_guard.py`: `check_ram_guard()` reads `/proc/meminfo` (`MemAvailable >= 800MB`) and counts child processes (`ps -eo pid,ppid`).
  - `core/atlas_watch.py`: `run_supervisor_cycle()` checks core server TCP port, `check_ram_guard()`, and Fire TV ADB.
  - `core/atlas_sovereign.py`: Sovereign supervisor module.
- **Gaps vs. Spec:**
  1. `core/ram_guard.py:76,114` enforces `child_count < 24`, **not `< 16`**.
  2. `core/ram_guard.py` does **not** enforce current process RSS `< 500 MB` (`psutil.Process().memory_info().rss`).
  3. `core/atlas_watch.py:28-104` has hardcoded Fire TV ADB (`DEFAULT_FIRETV_ADB_TARGET = "10.116.23.179:5555"`, `com.aether.launcher`) and must be decoupled from Fire TV.
  - **Action (Task 4):** Extend `core/ram_guard.py` + `core/atlas_watch.py` directly (do NOT create a duplicate watchdog module).

### 2.2 MESH Event Contract (`core/server.py`, `core/aadya_surface.py`)
- **What exists:**
  - `core/server.py:1090`: `/ws` WebSocket rejects query-param tokens (`4401`) and enforces `Authorization: Bearer <token>` via `verify_token()`.
  - `core/server.py:506`: `POST /api/glass/ui_command` broadcasts `ui_command` envelopes.
  - `core/server.py:1143`: Sends Fire TV-oriented `layout_update` (`Sovereign Glass Terminal`).
- **Gaps vs. Spec:**
  1. Missing canonical **14 backend runtime states** (`UNKNOWN`, `STALE`, `ROADMAP`, `REGISTERED`, `AVAILABLE`, `QUEUED`, `RUNNING`, `WAITING_FOR_INPUT`, `APPROVAL_REQUIRED`, `VERIFYING`, `COMPLETED`, `FAILED`, `BLOCKED`, `DISCONNECTED`) mapped cleanly to the **11 ANHMS character states**.
  2. Missing dedicated authenticated `/ws/mesh`, `GET /api/mesh/state`, `GET /api/mesh/agents`, and `POST /api/mesh/command` endpoints with `ROLE_LAVENDER_CLIENT`.
  - **Action (Task 3):** Add `core/mesh_protocol.py` + wire `/ws/mesh` and `/api/mesh/*` into `core/server.py` (keeping Starlette).

### 2.3 SENTINEL (`AZ-056`) R4/R5 Gate (`core/aadya_sovereign.py`)
- **What exists:**
  - `core/aadya_sovereign.py:430-460`: `verify_root_password()` and `verify_and_commit()` implement staged transactions + single-use nonce + payload digest binding.
- **Critical Security Gap:**
  1. `core/aadya_sovereign.py:448-451`: When `argon2` is not installed (`ImportError`), it **silently downgrades** to `return len(pwd_str) >= 16`!
  2. `core/aadya_sovereign.py:454-460`: Falls back to SHA-256 or plain length check when `stored_hash` is not `$argon2id$`.
  3. No explicit rejection of R4/R5 approval attempts originating from `ROLE_LAVENDER_CLIENT`.
  - **Action (Task 4):** Fail closed on R4/R5 whenever `argon2` or valid `$argon2id$` hash is unavailable, and enforce POCO-only R4/R5 approval in `core/server.py`.

### 2.4 Canonical 111-Agent Registry (`AZ-001`..`AZ-111`)
- **What exists:**
  - `core/aadya_topology_rewire.py:50-64` lists only 13 baseline nodes (`CANONICAL_BASELINE_NODES`).
  - **Collisions & Drift found:**
    - `core/aadya_topology_rewire.py:61`: `AZ-076` is mapped to `VOLT` (must be `GEO-EYE`).
    - `core/aadya_mirror_trace.py:6`: `SHADOW-WATCH (AZ-057)` (must be `SHADOW-WATCH = AZ-075`, `SIGNAL = AZ-057`).
    - Missing `AZ-110 EMPATH-PULSE` and `AZ-111 CONCIERGE-FLOW`.
    - Former TV surface agents (`AZ-004` AETHER, `AZ-033` LUMEN, `AZ-039` NEXUS ROOM, `AZ-049` PRISM, `AZ-106` WORLDVIEW-3D) still carry TV/Glass descriptions.
  - **Action (Task 2):** Create `core/agent_registry.py` (`AZ-001`..`AZ-111`, collisions resolved: `AZ-072=RECON-X`, `AZ-075=SHADOW-WATCH`, `AZ-076=GEO-EYE`), fix `core/aadya_mirror_trace.py:6` and `core/aadya_topology_rewire.py:61`.

---

## 3. 3D Asset Budget Audit (`aadya_3d_models/`)

Inspected all 4 `.glb` files and their `textures/*.png` against Redmi Note 7S / Adreno 512 budgets (`<= 50,000` tris, `<= 1024px` textures):

| Asset | File Size | Triangles | Skins / Joints / Morphs / Anims | Texture Size | Status Tag |
|---|---|---|---|---|---|
| `lara-croft-lara-croft-realistic-3d-model` | 30.82 MB | 928,938 | 0 / 0 / 0 / 0 | 2048×2048 | `PROTOTYPE_PLACEHOLDER` |
| `lara-croft-lara-croft-t-pose-3d-model` | 33.66 MB | 948,684 | 0 / 0 / 0 / 0 | 2048×2048 | `PROTOTYPE_PLACEHOLDER` |
| `panam-palmer-cyberpunk-2077-t-pose-3d-model` | 35.26 MB | 995,698 | 0 / 0 / 0 / 0 | 2048×2048 | `PROTOTYPE_PLACEHOLDER` |
| `spider-gwen-spider-man-realistic-3d-model` | 31.50 MB | 979,606 | 0 / 0 / 0 / 0 | 2048×2048 | `PROTOTYPE_PLACEHOLDER` |

**Findings:**
- Every `.glb` is **~19× over** the 50k triangle budget (`929k–996k` tris), **2× over** texture dimensions (`2048×2048` vs `1024×1024`), and **unrigged** (0 skeleton joints, 0 morph targets, 0 animations).
- **Action (Task 6):** Tag all 4 as `PROTOTYPE_PLACEHOLDER` in `client-lavender` asset manifest; wrap Filament `1.81.0` `AssetLoader` in strict memory/error guards with immediate fallback to the 2D Compose shell on Redmi Note 7S.
