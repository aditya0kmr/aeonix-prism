# Pre-OTG Readiness Checklist (POCO M4 Pro 5G + Redmi Note 7S / Lavender)

**Date:** 2026-12-04  
**Status:** READY FOR PHYSICAL OTG QUALIFICATION

---

## 1. Verified Repository Commits
- **`aeonix-prism` (`feature/p1-2-piper-voice-loop`):** `d4378c7`
- **`client-lavender` (`main`):** `719b152`
- **`exocortex-gcp` (`main`):** `1ffe73a`
- **Untouched:** `aether-launcher` and `lumina_hub` (port `8080`) remain completely untouched.

---

## 2. Test & Resource Verification
- **POCO `unittest` (11 suites — 34/34 PASSED in `21.808s`):**
  - `tests/test_gate3_transport_and_sync.py`
  - `tests/test_stage3_disaster_recovery.py`
  - `tests/test_agent_registry_111.py` (`AZ-001`..`AZ-111`)
  - `tests/test_mesh_protocol.py` (14 runtime → 11 ANHMS states, `/ws/mesh`, `/api/mesh/*`)
  - `tests/test_sentinel_atlas_gate.py` (fail-closed Argon2id, Lavender `403` R4/R5 block, `<16` proc / `<500 MB` RSS)
  - `tests/test_habitats_and_specialists.py` (`AZ-001`, `AZ-005`, `AZ-006`, `AZ-023`)
  - `tests/test_pre_otg_e2e.py` (live Uvicorn loopback E2E)
  - `tests/test_intelligence_privacy_shadow.py` (`RESILIENT ROUTER`, `PRIVACY GATE`, `aadya_soul.md`, `SHADOW-CHAMBER`, `FINANCE-LOCK`)
  - `tests/test_vox_lavender_loop.py` (`/api/mesh/voice/ptt`, `480 KB` / `413` cap, honest `UNAVAILABLE` degradation)
  - `tests/test_habitats_wave2_and_spectra.py` (`AZ-056`, `AZ-037`, `AZ-015`, `SPECTRA` M3U fast-path)
  - `tests/test_exocortex_bridge.py` (`exocortex_daemon.py`, HMAC, `PRIVACY GATE`, `FINANCE-LOCK`, idle watchdog)
- **`ram_guard` Live Check:** `rss_mb=13.6` (`< 500 MB`), `child_processes=1` (`< 16`), `available_mb=3091.6`.
- **Lavender Android Unit Tests (12/12 PASSED):**
  - `HabitatRepositoryTest` (2/2 — all 7 habitats), `MeshModelsTest` (3/3), `SpatialSceneControllerTest` (3/3), `SpectraPlaybackPolicyTest` (1/1), `VoiceLoopControllerTest` (3/3).

---

## 3. Staged OTG Artifacts
- **Debug APK:** `~/lavender-deploy/lavender-debug.apk` (**47 MB**, Filament `1.56.0`, no `filamat-android`, Media3 `1.4.1`, `network_security_config.xml`).
- **OTG Deploy & Qualify Script:** `~/lavender-deploy/otg_deploy_and_qualify.sh` (supports `--help`, `adb reverse tcp:8443 tcp:8443`, MIUI `/sdcard/Download/` fallback, `.glb` push, token generation, `gfxinfo`/`meminfo`/battery capture).
- **3D Prototype & GCP Decimator:**
  - Bundled fallback: `client-lavender/app/src/main/assets/models/aadya_residence_prototype.glb` (`8,440` bytes, `72` tris, `PROTOTYPE_PLACEHOLDER`).
  - GCP VM decimator: `~/lavender-deploy/decimate_on_gcp.sh` (`<=35,000` tris, `<=1024px` PNG/JPEG, NO WebP, `<=15 MB`, prints `scp` command back to `~/lavender-deploy/models/aadya_mobile_test.glb`).

---

## 4. Tomorrow's 2-Terminal OTG Launch Sequence

**Terminal 1 (POCO Core on port `8443`, leaving `8080` / `lumina_hub` untouched):**
```bash
cd ~/aeonix-prism && AEONIX_PORT=8443 AEONIX_DISABLE_MDNS=1 python3 -m uvicorn core.server:app --host 127.0.0.1 --port 8443
```

**Terminal 2 (USB-OTG Deploy & Hardware Qualification on Redmi Note 7S):**
```bash
AEONIX_PORT=8443 ~/lavender-deploy/otg_deploy_and_qualify.sh
```
