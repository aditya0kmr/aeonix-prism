# Phase 0 (Antigravity Rules & Skills) + Phase 1 (Tasks 7–10) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Configure native Antigravity `.agents/rules/` and `.agents/skills/` within budget, then complete all remaining pre-OTG software work (3-zone specialist habitats, live MESH command/PTT voice/TTS loop, mobile `.glb` decimation staging, live loopback E2E test, final debug APK, and one-command OTG qualification kit).

**Architecture:** POCO M4 Pro 5G (`aeonix-prism`, Starlette + SQLite WAL + `unittest`) remains the sole Trusted Core; `client-lavender` (Kotlin + Compose + Filament `1.56.0`) renders 1 active character + 1 active 3-zone habitat from verified MESH events and JSON manifests, with zero Fire TV/Leanback/D-pad code and `aether-launcher` / `lumina_hub` untouched.

---

## Phase 0 — Antigravity-Native Rules & Skills Setup

1. **Modular Rules (`.agents/rules/`):**
   - `.agents/rules/00-core-invariants.md` (`trigger: always_on`, `<300` words): POCO + Lavender hardware boundary, zero Fire TV/Leanback/D-pad, `aether-launcher`/`lumina_hub` untouched, fail-closed Argon2id SENTINEL R4/R5 on POCO only, 14-state → 11-ANHMS MESH-driven animations.
   - `.agents/rules/10-poco-backend.md` (`trigger: glob`, `globs: ["aeonix-prism/**"]`): Starlette + `unittest`, `ram_guard.py` `<500 MB` RSS & `<16` child processes, `Authorization: Bearer` (`?token=` → `4401`), `AZ-001`–`AZ-111` canonical IDs.
   - `.agents/rules/20-lavender-android.md` (`trigger: glob`, `globs: ["client-lavender/**"]`): Filament `1.56.0` (`Engine.Backend.OPENGL`, NO `filamat-android`), `android.aapt2FromMavenOverride=/data/data/com.termux/files/usr/bin/aapt2`, `-Xmx1536m`, 30 FPS + 50ms/5s auto-2D fallback, external `.glb` guard (`<=15 MB`, `<=50,000` tris, `<=1024px` JPEG/PNG, NO WebP).

2. **Focused Workspace Skills (`.agents/skills/`):**
   - `.agents/skills/lavender-habitat-builder/SKILL.md`: 3-zone JSON habitat manifest + Filament zone preset + Compose work panel checklist (with negative trigger).
   - `.agents/skills/poco-sentinel-audit/SKILL.md`: Stepwise `unittest` + Argon2id fail-closed + Lavender `403` R4/R5 block + `<500 MB` / `<16` proc audit checklist (with negative trigger).
   - `.agents/skills/lavender-otg-qualify/SKILL.md`: OTG deploy & qualification runbook wrapping `~/lavender-deploy/otg_deploy_and_qualify.sh --help` (with negative trigger).

---

## Phase 1 — Pre-OTG Software Tasks (Tasks 7–10)

### Task 7: Reusable 3-Zone Habitat Engine + 3 Pilot Specialists
- **POCO (`aeonix-prism/core/server.py` + `core/habitats.py`):**
  - Add read-only endpoints (allowed for `ROLE_LAVENDER_CLIENT` in `CentralAuthMiddleware`):
    - `GET /api/mesh/habitat/{agent_id}` (for `AZ-001`, `AZ-005`, `AZ-006`, `AZ-023`)
    - `GET /api/mesh/analyst/evidence` (queries `cases` + `evidence` tables in SQLite; returns `UNKNOWN` for unavailable metrics)
    - `GET /api/mesh/archivist/search?q=...` (queries `memories` table in SQLite)
    - `GET /api/mesh/forge/status` (reads real `git status -sb` + `git log -n 3 --oneline` on `aeonix-prism`, `UNKNOWN` if unavailable)
  - Unit tests in `aeonix-prism/tests/test_habitats_and_specialists.py`.
- **Lavender (`client-lavender/app/src/main/`):**
  - Create JSON manifests in `assets/habitats/` for `AZ-001` (Central Intelligence Residence), `AZ-005` (Evidence Laboratory), `AZ-006` (Memory Archive), and `AZ-023` (Engineering Workshop).
  - Add `HabitatRepository.kt` to load manifests + fetch live read-only POCO work panels.
  - Wire tapping `AZ-001`, `AZ-005`, `AZ-006`, or `AZ-023` in the 111-agent directory to switch the active 3-zone habitat and display its live work panel.
  - Verify with `unittest` + `./gradlew testDebugUnitTest --no-daemon`, commit per repo.

### Task 8: Live Command, Push-to-Talk Voice & Caption Loop
- **POCO (`aeonix-prism/core/server.py` + `core/mesh_protocol.py`):**
  - Upgrade `POST /api/mesh/command` to execute real R0–R3 commands (`status`/`health`, `archivist`/`search`, `forge`/`git`, `agent`/`route`) and broadcast genuine monotonic `/ws/mesh` transitions (`QUEUED` → `RUNNING` → `VERIFYING` → `COMPLETED`, or `FAILED`, or `APPROVAL_REQUIRED` for R4/R5).
  - Add unit tests verifying live state transition sequence & monotonic `seq`.
- **Lavender (`client-lavender`):**
  - Add `VoiceLoopController.kt` using Android `SpeechRecognizer` (with `RECORD_AUDIO` permission check + instant fallback to text dock if denied/unavailable) and `TextToSpeech` playback toggle (`UtteranceProgressListener` sets `SPEAKING` state **only** while audio is actively playing).
  - Render a visible transcript/captions banner in `LavenderShellScreen.kt`.
  - Verify with `./gradlew testDebugUnitTest --no-daemon`, commit cleanly.

### Task 9: Mobile-Safe Decimated `.glb` Staging
- Create `/data/data/com.termux/files/home/lavender-deploy/models/`.
- Check whether native Python (`trimesh`/`open3d`/`pygltflib`) or Node (`gltf-transform`) decimation works on Termux ARM64 to compress one `.glb` from `aadya_3d_models/` to `<=35,000` tris, `<=1024px` JPEG/PNG (NO WebP), `<=15 MB` at `~/lavender-deploy/models/aadya_mobile_test.glb`.
- If ARM64 native dependencies fail in Termux, generate `~/lavender-deploy/decimate_on_gcp.sh` for your Ubuntu GCP VM and keep `aadya_residence_prototype.glb` (`8.4 KB`, `72` tris) as the verified fallback.

### Task 10: Live POCO Loopback E2E Test, Final APK & One-Command OTG Kit
- Run `poco-sentinel-audit` and add `aeonix-prism/tests/test_pre_otg_e2e.py` against a live local Uvicorn instance on `127.0.0.1` verifying:
  - Bearer auth + `?token=` `4401` rejection on `/ws/mesh`
  - All 4 pilot habitats (`/api/mesh/habitat/{agent_id}` + analyst/archivist/forge endpoints)
  - Live `/ws/mesh` state transitions (`QUEUED` → `RUNNING` → `VERIFYING` → `COMPLETED`)
  - Lavender R4 `403` denial + POCO Argon2id fail-closed verification
  - Live `ram_guard` `<500 MB` RSS & `<16` child process limits
- Rebuild final debug APK (`./gradlew testDebugUnitTest assembleDebug --no-daemon`, Filament `1.56.0`) and copy to `~/lavender-deploy/lavender-debug.apk`.
- Create executable `~/lavender-deploy/otg_deploy_and_qualify.sh` (supporting `--help`) that:
  1. Verifies `lavender` / `sdm660` / `SurfaceFlinger`
  2. Runs `adb reverse tcp:8443 tcp:8443`
  3. Installs `lavender-debug.apk` (with fallback push to `/sdcard/Download/lavender-debug.apk` on MIUI `INSTALL_FAILED_USER_RESTRICTED`)
  4. Pushes staged `.glb` files to `/sdcard/Android/data/com.lavender.client/files/models/`
  5. Generates a fresh `ROLE_LAVENDER_CLIENT` pairing token
  6. Launches `MainActivity` and captures `gfxinfo`, `meminfo`, and battery temperature into `aeonix-prism/docs/OTG_QUALIFICATION_REPORT.md`.
