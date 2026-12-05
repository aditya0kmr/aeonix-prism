# Lavender & POCO Living Intelligence — Gated Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Gap-audit `aeonix-prism` on POCO M4 Pro 5G and deliver a verified two-device vertical slice: authenticated 13-state MESH + SENTINEL R4/R5 backend on POCO, and a compiled debug APK (`client-lavender`) with a 2D Jetpack Compose shell + Filament 1.81.0 3D AADYA viewport ready for tomorrow's OTG deploy.

**Architecture:** POCO M4 Pro 5G (Termux, Python + Starlette/Uvicorn single worker, SQLite WAL) is the sole Trusted Core that owns state, SENTINEL (AZ-056) R0–R5 authorization, ATLAS WATCH resource guards, and the canonical 111-agent registry. Redmi Note 7S (`client-lavender`, Kotlin + Jetpack Compose + Google Filament `1.81.0`) is a thin spatial client that renders verified MESH events, falls back to 2D Compose if 3D fails, and never executes or authorizes consequential actions.

**Tech Stack:** Python 3, Starlette, Uvicorn, WebSockets, SQLite WAL, `argon2-cffi`, `unittest`/`pytest`, `psutil` (POCO); Kotlin, Jetpack Compose, OkHttp, Google Filament `1.81.0`, Gradle `-Xmx1536m`, JDK 17, Android SDK at `/data/data/com.termux/files/home/Android/Sdk` (Lavender).

**Specs:**
- `ALL-IN-ONE Master Architecture & Build Bible — Lavender & POCO Edition` (Google Drive `Lavender Living Intelligence Workspace`)
- `Living_Intelligence_Design_Blueprint_v1.0.docx` (Google Drive `Lavender Living Intelligence Workspace`)
- `Agents That Are Important (AZ-001 to AZ-109).pdf` + `AZ-110` / `AZ-111` overrides

## Global Constraints

- **Strict hardware target (ZERO Fire TV):** POCO M4 Pro 5G (Termux, `<500 MB` RAM, `<16` child processes) + Redmi Note 7S / Lavender (Kotlin + Compose + Filament `1.81.0`, 30 FPS target, 1 active 3D character + 1 active 3-zone habitat, mandatory 2D Compose fallback). No Fire TV, Leanback UI, D-pad navigation, or `aether-launcher`.
- **Do not touch `lumina_hub`:** Leave `/data/data/com.termux/files/home/lumina_hub` completely untouched.
- **Canonical agent registry (`AZ-001`..`AZ-111`):** `AZ-001` AADYA through `AZ-111` CONCIERGE-FLOW (including `AZ-110` EMPATH-PULSE, `AZ-111` CONCIERGE-FLOW). Collision resolutions: `AZ-072=RECON-X`, `AZ-075=SHADOW-WATCH`, `AZ-076=GEO-EYE`. Former TV agents (`AZ-004` AETHER, `AZ-033` LUMEN, `AZ-039` NEXUS ROOM, `AZ-049` PRISM, `AZ-106` WORLDVIEW-3D) remapped to Lavender touch/voice/Filament.
- **Trust boundary:** POCO decides and executes; SENTINEL (`AZ-056`) enforces R0–R5 (R4/R5 require Argon2id password + single-use nonce on POCO only); Lavender only renders and sends commands; animations strictly reflect verified MESH events (never fake progress).
- **13 canonical MESH states:** `IDLE`, `LISTENING`, `SPEAKING`, `QUEUED`, `RUNNING`, `WAITING_FOR_INPUT`, `APPROVAL_REQUIRED`, `VERIFYING`, `COMPLETED`, `FAILED`, `BLOCKED`, `DISCONNECTED` (plus `ERROR`/`RECONNECTING` mapped cleanly if encountered, never replacing canonical states).
- **Gradle & OTG constraints:** Gradle JVM capped at `-Xmx1536m`. No live ADB device checks today — verify POCO via local unit/integration tests and compile `client-lavender` debug APK for tomorrow's OTG deploy.

## Review Focus

1. **Unauthenticated or spoofed MESH frames:** A client sending `COMPLETED` or attempting R4/R5 execution without POCO-issued token + Argon2id + single-use nonce must be rejected (`401`/`403`) and fail closed.
2. **Missing `argon2` library silent downgrade:** `core/aadya_sovereign.py` currently has a fallback comment when `argon2` is missing; R4/R5 verification MUST fail closed if Argon2id verification cannot run.
3. **Agent registry ID drift:** Legacy references like `SHADOW-WATCH (AZ-057)` in `core/aadya_mirror_trace.py` or TV-centric descriptions on `AZ-004/033/039/049/106` must be reconciled to `AZ-001..AZ-111`.
4. **32.3 MB `.glb` OOM/stall on Lavender:** Loading `aadya_3d_models/lara-croft-lara-croft-realistic-3d-model/source/ip-lara-croft__lara-croft__real__sexy.glb` on 4 GB Redmi Note 7S must catch load/memory errors and immediately fall back to the 2D Compose shell without crashing.
5. **POCO Termux resource ceiling:** ATLAS WATCH must enforce `<16` child processes and `<500 MB` RAM guard, returning degraded/queued status rather than spawning unbounded workers.

---

## Step A — POCO Gap-Audit (Read-Only Verification Gate)

### Task 1: Audit `aeonix-prism` Baseline & Test Runner

**Files:**
- Inspect: `aeonix-prism/core/server.py`, `aeonix-prism/core/aadya_sovereign.py`, `aeonix-prism/core/aadya_topology_rewire.py`, `aeonix-prism/core/aadya_mirror_trace.py`
- Create: `aeonix-prism/docs/GAP_AUDIT_LAVENDER_POCO.md`

- [ ] **Step 1: Run existing test suite with `unittest` (since `pytest` is not installed in Termux `python3`)**
  Run: `cd /data/data/com.termux/files/home/aeonix-prism && python3 -m unittest discover -s tests -p "test_*.py" -q`
  Record exact pass/fail/import-error counts.

- [ ] **Step 2: Audit 4 target subsystems against the Lavender Living Intelligence spec**
  Check and document exact file/line gaps in `aeonix-prism/docs/GAP_AUDIT_LAVENDER_POCO.md`:
  1. **MESH Event Contract:** Does `core/server.py` expose all 13 canonical states (`IDLE`, `LISTENING`, `SPEAKING`, `QUEUED`, `RUNNING`, `WAITING_FOR_INPUT`, `APPROVAL_REQUIRED`, `VERIFYING`, `COMPLETED`, `FAILED`, `BLOCKED`, `DISCONNECTED`) with schema version, timestamp, correlation_id, and auth token?
  2. **SENTINEL R4/R5 Gate:** Does `core/aadya_sovereign.py` enforce Argon2id + single-use nonce fail-closed, and reject R4/R5 approval from remote Lavender clients?
  3. **ATLAS WATCH Guard:** Where are `<16` child processes and `<500 MB` RSS enforced before heavy work?
  4. **111-Agent Registry:** Compare current agent definitions against `AZ-001..AZ-111` (fixing `AZ-072=RECON-X`, `AZ-075=SHADOW-WATCH`, `AZ-076=GEO-EYE`, adding `AZ-110 EMPATH-PULSE` & `AZ-111 CONCIERGE-FLOW`, remapping `AZ-004/033/039/049/106` to Lavender).

- [ ] **Step 3: Gate A Check**
  Confirm `GAP_AUDIT_LAVENDER_POCO.md` lists concrete file/line targets with zero assumptions.

---

## Step B1 — POCO `aeonix-prism` MESH, SENTINEL, ATLAS & Registry Upgrade

### Task 2: Canonical 111-Agent Registry (`AZ-001`..`AZ-111`)

**Files:**
- Create: `aeonix-prism/core/agent_registry.py`
- Modify: `aeonix-prism/core/aadya_mirror_trace.py:6` (fix `AZ-057` -> `AZ-075`)
- Test: `aeonix-prism/tests/test_agent_registry_111.py`

**Interfaces:**
- Produces: `AGENT_REGISTRY: dict[str, dict]`, `get_agent(agent_id: str) -> dict | None`, `search_agents(query: str) -> list[dict]`

- [ ] **Step 1: Write failing test (`test_agent_registry_111.py`)**
  Assert:
  - Total count == 111 (`AZ-001` through `AZ-111` with zero gaps).
  - `AZ-001` is `AADYA`, `AZ-056` is `SENTINEL`, `AZ-072` is `RECON-X`, `AZ-075` is `SHADOW-WATCH`, `AZ-076` is `GEO-EYE`, `AZ-110` is `EMPATH-PULSE`, `AZ-111` is `CONCIERGE-FLOW`.
  - Surface agents `AZ-004`, `AZ-033`, `AZ-039`, `AZ-049`, `AZ-106` have `surface="lavender"` (no `"firetv"` or `"leanback"`).

- [ ] **Step 2: Run test to verify it fails**
  Run: `cd /data/data/com.termux/files/home/aeonix-prism && python3 -m unittest tests/test_agent_registry_111.py`
  Expected: FAIL (`ModuleNotFoundError: No module named 'core.agent_registry'`).

- [ ] **Step 3: Implement `core/agent_registry.py` and fix `aadya_mirror_trace.py`**
  Use `Agents That Are Important (AZ-001 to AZ-109).pdf` + overrides (`AZ-072`, `AZ-075`, `AZ-076`, `AZ-110`, `AZ-111`, Lavender surface remapping).

- [ ] **Step 4: Run test to verify pass & commit**
  Run: `cd /data/data/com.termux/files/home/aeonix-prism && python3 -m unittest tests/test_agent_registry_111.py`

---

### Task 3: Canonical 13-State MESH Event Contract + Authenticated WS/REST Stream

**Files:**
- Create: `aeonix-prism/core/mesh_protocol.py`
- Modify: `aeonix-prism/core/server.py` (add `/api/mesh/state`, `/api/mesh/agents`, `/api/mesh/command`, and authenticated `/ws/mesh` emitting canonical envelopes)
- Test: `aeonix-prism/tests/test_mesh_protocol.py`

**Interfaces:**
- Produces: `MeshState` (Enum of all 13 states: `IDLE`, `LISTENING`, `SPEAKING`, `QUEUED`, `RUNNING`, `WAITING_FOR_INPUT`, `APPROVAL_REQUIRED`, `VERIFYING`, `COMPLETED`, `FAILED`, `BLOCKED`, `DISCONNECTED`), `build_mesh_event(...) -> dict`, `validate_mesh_event(evt: dict) -> bool`

- [ ] **Step 1: Write failing test (`test_mesh_protocol.py`)**
  Test:
  - All 13 canonical states are valid; unknown state raises `ValueError`.
  - Unauthenticated `GET /api/mesh/state` or `/ws/mesh` returns `401`.
  - Authenticated `POST /api/mesh/command` transitions state and broadcasts valid MESH envelope (`schema_version`, `event_id`, `state`, `agent_id`, `timestamp`, `correlation_id`, `payload`).
  - `GET /api/mesh/agents?q=EMPATH` returns `AZ-110`.

- [ ] **Step 2: Run test to verify it fails**
  Run: `cd /data/data/com.termux/files/home/aeonix-prism && python3 -m unittest tests/test_mesh_protocol.py`

- [ ] **Step 3: Implement `core/mesh_protocol.py` and wire routes in `core/server.py`**
  Use Starlette `TestClient` / `httpx` for in-process verification. Keep single-worker Uvicorn compatibility.

- [ ] **Step 4: Run test to verify pass & commit**

---

### Task 4: SENTINEL (`AZ-056`) Fail-Closed R4/R5 Gate & ATLAS WATCH Guard

**Files:**
- Modify: `aeonix-prism/core/aadya_sovereign.py` (ensure Argon2id + single-use nonce fails closed on R4/R5; reject R4/R5 approvals originating from Lavender client role)
- Create: `aeonix-prism/core/atlas_watch.py` (checks `psutil.Process().memory_info().rss < 500MB` and child process count `< 16`)
- Modify: `aeonix-prism/core/server.py` (wire `/api/sentinel/pending`, `/api/sentinel/approve` with POCO-only R4/R5 enforcement + `/api/atlas/health`)
- Test: `aeonix-prism/tests/test_sentinel_atlas_gate.py`

- [ ] **Step 1: Write failing test (`test_sentinel_atlas_gate.py`)**
  Test:
  - R4/R5 approval from `ROLE_LAVENDER_CLIENT` is rejected (`403 Forbidden`).
  - R4/R5 approval on POCO with replayed nonce is rejected.
  - R4/R5 approval when Argon2id verifier is unavailable fails closed (`False`).
  - `atlas_watch.check_budget()` returns `allowed=False` when mocked RSS >= 500 MB or child count >= 16.

- [ ] **Step 2: Run test to verify it fails**
  Run: `cd /data/data/com.termux/files/home/aeonix-prism && python3 -m unittest tests/test_sentinel_atlas_gate.py`

- [ ] **Step 3: Implement `atlas_watch.py`, harden `aadya_sovereign.py`, wire endpoints in `server.py`**

- [ ] **Step 4: Run full POCO test suite (`unittest`) to verify pass & commit**
  Expected: All new tests pass; zero regressions in existing tests.

---

## Step B2 — Scaffold `client-lavender` (2D Compose Shell First)

### Task 5: Scaffold `client-lavender` Android Project + 2D Compose Shell

**Files:**
- Create: `/data/data/com.termux/files/home/client-lavender/settings.gradle.kts`
- Create: `/data/data/com.termux/files/home/client-lavender/build.gradle.kts`
- Create: `/data/data/com.termux/files/home/client-lavender/gradle.properties` (`org.gradle.jvmargs=-Xmx1536m`)
- Create: `/data/data/com.termux/files/home/client-lavender/local.properties` (`sdk.dir=/data/data/com.termux/files/home/Android/Sdk`)
- Create: `/data/data/com.termux/files/home/client-lavender/app/build.gradle.kts` (Kotlin + Jetpack Compose + OkHttp + Filament `1.81.0` dependencies)
- Create: `/data/data/com.termux/files/home/client-lavender/app/src/main/java/com/lavender/client/mesh/MeshModels.kt` (13 canonical states, agent DTO, approval DTO)
- Create: `/data/data/com.termux/files/home/client-lavender/app/src/main/java/com/lavender/client/mesh/MeshClient.kt` (OkHttp WebSocket + REST client to POCO)
- Create: `/data/data/com.termux/files/home/client-lavender/app/src/main/java/com/lavender/client/ui/LavenderShellScreen.kt` (2D Compose shell: MESH connection badge, AADYA conversation + command dock, searchable 111-agent directory, SENTINEL read-only approval payload viewer with "Approve on POCO" notice for R4/R5)
- Create: `/data/data/com.termux/files/home/client-lavender/app/src/test/java/com/lavender/client/MeshModelsTest.kt`

- [ ] **Step 1: Write unit test (`MeshModelsTest.kt`)**
  Verify all 13 canonical MESH state strings deserialize cleanly and unknown states map safely to `DISCONNECTED`/`FAILED` without crashing.

- [ ] **Step 2: Scaffold Gradle project, `MeshClient`, and `LavenderShellScreen`**
  Ensure zero Fire TV / Leanback / D-pad dependencies. Enforce touch/voice mobile layout.

- [ ] **Step 3: Run Gradle unit tests (`./gradlew testDebugUnitTest`)**
  Expected: `BUILD SUCCESSFUL` within `-Xmx1536m`.

---

## Step B3 — Filament `1.81.0` 3D Viewport + Debug APK Build

### Task 6: Filament `1.81.0` 3-Zone Residence & AADYA glTF Viewport + Mandatory 2D Fallback

**Files:**
- Create: `/data/data/com.termux/files/home/client-lavender/app/src/main/java/com/lavender/client/spatial/FilamentViewport.kt`
- Copy/Asset: `/data/data/com.termux/files/home/aadya_3d_models/lara-croft-lara-croft-realistic-3d-model/source/ip-lara-croft__lara-croft__real__sexy.glb` -> `client-lavender/app/src/main/assets/models/aadya_base.glb` (or load via asset/external path with graceful fallback if asset size exceeds APK budget)
- Modify: `/data/data/com.termux/files/home/client-lavender/app/src/main/java/com/lavender/client/ui/LavenderShellScreen.kt` (embed `FilamentViewport` with 3-zone camera presets: Command Zone, Observatory Zone, Sanctuary Zone; drive character animation/state indicator strictly from verified `MeshState`; catch any Filament/glTF load error and switch to 2D Compose fallback)

- [ ] **Step 1: Implement `FilamentViewport.kt` using `com.google.android.filament:filament-android:1.81.0` & `gltfio-android:1.81.0`**
  - Cap render loop at 30 FPS (`Choreographer` frame-pacing).
  - 1 active 3D character + 1 active 3-zone habitat lighting/camera rig.
  - Strict MESH-driven state binding (no fake progress loops).
  - `try/catch` around `Engine.create()` and `AssetLoader.createAsset()` triggering `onFallbackTo2D(reason)`.

- [ ] **Step 2: Build Debug APK (`./gradlew assembleDebug`)**
  Run: `cd /data/data/com.termux/files/home/client-lavender && ./gradlew assembleDebug`
  Expected: `BUILD SUCCESSFUL`, APK produced at `app/build/outputs/apk/debug/app-debug.apk`.

- [ ] **Step 3: Gate B/C Verification**
  - POCO `unittest` suite passes locally.
  - `client-lavender` `testDebugUnitTest` and `assembleDebug` pass locally.
  - Ready for tomorrow's OTG cable `adb install -r app/build/outputs/apk/debug/app-debug.apk` on Redmi Note 7S.
