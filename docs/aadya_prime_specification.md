# AADYA PRIME (AZ-001) Canonical Specification

**Document Version:** 1.0.0  
**Status:** CANONICAL SPECIFICATION  
**Governing Documents:**  
1. `Agents-That-Are-Important-1.pdf` (Sections 1–8)  
2. `PRISM_AURORA_Living_Observatory_Blueprint.pdf` / `.docx` (Sections 1–17, especially Section 15 AZ-001)  
**Primary Target Repository:** `https://github.com/aditya0kmr/aeonix-prism` (`feature/p1-2-piper-voice-loop`)  
**Fire TV Repository:** `https://github.com/aditya0kmr/aeonix-prism-aurora-launcher` (`main`)  

---

## 1. System Identity and Command Authority

- **Canonical Registry ID:** `AZ-001`
- **Agent Name:** `AADYA`
- **Tier & Rank:** `Crown-0` (Supreme Sovereign Apex Intelligence)
- **Hierarchy Position:** Sits directly above `AEONIX-PRIME` (`AZ-108`) and `OVERLORD` (`AZ-109`). Every agent and subsystem (`AZ-002` through `AZ-109`) operates as a subordinate instrument of AADYA's directives.
- **Core Function:** Supreme personal wellbeing, priority advocate, life strategy engine, and root operator.
- **Creed & Directives:**
  - "Aadi-First Priority Engine": Every schedule, task, and optimization serves user wellbeing, cognitive longevity, and durable progress.
  - "Crown-0 Sovereign Command": Unrestricted autonomous staging with deterministic POCO password-gated commit.
  - "Zero-Harm Invariant": AEGIS-VOW hard-coded below the LLM layer.

---

## 2. Requirement Specifications Matrix

### Section 8.1 — AADYA PRIME v2.0 Core Sub-Engine Upgrades

#### REQ-AADYA-8.1-01: Three-Tier Memory & Overnight Dreaming
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.1, Upgrade Pillar 1; Section 8.2.
- **Exact Required Behavior:**
  1. Partitions personal memory in NOEMA (`AZ-041`) into three distinct tiers:
     - **Tier 1 (Ephemeral Session Context):** Live focus, immediate conversational context, TTL-based expiry, explicit clear operation.
     - **Tier 2 (Active Working Memory):** Active academic sprints, project tasks, active investigations, commitments, explicit completion or archival transitions.
     - **Tier 3 (Consolidated Core Identity):** Long-term goals, recurring behavioral patterns, stable preferences, durable priorities.
  2. Overnight consolidation pass executes during charging windows (coordinating with `NIGHT FORGE` `AZ-040`):
     - Merges duplicate notes without provenance loss.
     - Prunes expired reminders and ephemeral records.
     - Detects recurring cognitive-fatigue patterns from recorded observations.
     - Produces a SHA-256 digest-bound consolidation report.
     - Executes inside atomic SQLite transactions and is strictly idempotent.
- **Dependencies:** NOEMA (`AZ-041`), NIGHT FORGE (`AZ-040`), SQLite/SQLCipher (`core/db.py`).
- **Data Model:**
  ```sql
  CREATE TABLE aadya_memory_tiers (
      id TEXT PRIMARY KEY,
      tier TEXT NOT NULL CHECK (tier IN ('EPHEMERAL', 'ACTIVE_WORKING', 'CONSOLIDATED_IDENTITY')),
      category TEXT NOT NULL,
      title TEXT NOT NULL,
      content_json TEXT NOT NULL,
      provenance_tag TEXT NOT NULL,
      payload_digest TEXT NOT NULL,
      ttl_seconds REAL,
      expires_at REAL,
      status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'COMPLETED', 'ARCHIVED', 'EXPIRED')),
      created_at REAL NOT NULL,
      updated_at REAL NOT NULL
  );

  CREATE TABLE aadya_consolidation_reports (
      id TEXT PRIMARY KEY,
      window_start REAL NOT NULL,
      window_end REAL NOT NULL,
      merged_count INTEGER NOT NULL,
      pruned_count INTEGER NOT NULL,
      fatigue_patterns_json TEXT NOT NULL,
      report_digest TEXT NOT NULL,
      provenance_signature TEXT NOT NULL,
      created_at REAL NOT NULL
  );
  ```
- **API Contract:**
  - `write_ephemeral(title, content, ttl_seconds, provenance_tag) -> dict`
  - `clear_ephemeral(session_id=None) -> int`
  - `write_active_working(title, category, content, provenance_tag) -> dict`
  - `transition_active_working(node_id, new_status, reason) -> dict`
  - `write_consolidated_identity(title, category, content, provenance_tag) -> dict`
  - `execute_overnight_consolidation(dry_run=False) -> dict`
  - `get_memory_status() -> dict`
- **Test Requirement:** At least 15 tests covering ephemeral expiry, working memory transitions, core identity durability, duplicate note merging, reminder pruning, fatigue detection, transaction rollback, digest binding, and privacy quarantine.
- **Implementation Status:** NOT_IMPLEMENTED (Wave 1 target).
- **Acceptance Criteria:** Zero data loss during merges; duplicate content retained with unified provenance history; expired records pruned safely; consolidation report binds all mutations to SHA-256 digest.

---

#### REQ-AADYA-8.1-02: Future Radar v2 & Adaptive Back-Planning
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.1, Upgrade Pillar 2.
- **Exact Required Behavior:**
  1. Ingests deadlines across academic syllabi, exam schedules, dissertation chapters, project milestones, and recurring commitments.
  2. Reverse-plans target dates into milestone sequences and daily micro-targets preserving dependency critical paths.
  3. Dynamically rebalances tomorrow's workload when schedules slip or shifts occur, preserving completed work without generating duplicate targets.
  4. Coordinates with `CHRONOS` (`AZ-015`) for scheduling contracts and `KAIROS` (`AZ-032`) for idle-window contracts without duplicating system schedulers.
  5. Pre-computes morning VOX (`AZ-067`) and Fire TV Command Deck briefings rendering in under 50 ms.
- **Dependencies:** CHRONOS (`AZ-015`), KAIROS (`AZ-032`), VOX (`AZ-067`), `core/aadya_missions.py`.
- **Data Model:**
  ```sql
  CREATE TABLE aadya_future_deadlines (
      id TEXT PRIMARY KEY,
      title TEXT NOT NULL,
      category TEXT NOT NULL,
      deadline_epoch REAL NOT NULL,
      critical_path_json TEXT NOT NULL,
      status TEXT NOT NULL DEFAULT 'PENDING',
      provenance_tag TEXT NOT NULL,
      created_at REAL NOT NULL
  );

  CREATE TABLE aadya_micro_targets (
      id TEXT PRIMARY KEY,
      deadline_id TEXT NOT NULL,
      target_date TEXT NOT NULL,
      title TEXT NOT NULL,
      workload_minutes INTEGER NOT NULL,
      dependencies_json TEXT NOT NULL,
      is_completed INTEGER NOT NULL DEFAULT 0,
      rebalance_generation INTEGER NOT NULL DEFAULT 0,
      created_at REAL NOT NULL,
      FOREIGN KEY(deadline_id) REFERENCES aadya_future_deadlines(id)
  );
  ```
- **API Contract:**
  - `ingest_deadline(title, category, deadline_epoch, milestones, provenance_tag) -> dict`
  - `generate_reverse_plan(deadline_id) -> list[dict]`
  - `rebalance_schedule(shift_detected_date, delay_hours) -> dict`
  - `get_briefing_payload(target_surface="TV_SAFE") -> dict` (render latency < 50ms)
- **Test Requirement:** 15+ tests for deadline ingestion, reverse planning, micro-target generation, schedule shifts, dependency preservation, no duplicates, sub-50ms briefing generation.
- **Implementation Status:** PARTIALLY_IMPLEMENTED (Static goals/routines exist; adaptive reverse-planning and micro-target rebalancing needed).
- **Acceptance Criteria:** Completed tasks preserved on shift; critical path unbroken; render target under 50 ms verified.

---

#### REQ-AADYA-8.1-03: Context-Aware Focus & Notification Shield
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.1, Upgrade Pillar 3.
- **Exact Required Behavior:**
  1. Detects focus states (deep study, late-night Termux debugging, explicit user focus) using measured local signals only (screen session duration, command intensity, active terminal window).
  2. Integrates with `NUNTIA` (`AZ-043`) and `SYMBIOTE` (`AZ-096`) to hold low-priority notifications into a calm batch digest during focus blocks.
  3. Prioritizes and immediately surfaces urgent/critical security or safety alerts.
  4. Monitors cognitive load and surfaces gentle hydration, rest, and fatigue-guard check-ins based on explicit recorded observations (never fabricated).
  5. Provides inspectable user correction through `ECHO` (`AZ-021`) preference contracts.
- **Dependencies:** NUNTIA (`AZ-043`), SYMBIOTE (`AZ-096`), ECHO (`AZ-021`).
- **Data Model:**
  ```sql
  CREATE TABLE aadya_focus_sessions (
      id TEXT PRIMARY KEY,
      focus_type TEXT NOT NULL,
      started_at REAL NOT NULL,
      ended_at REAL,
      signal_source TEXT NOT NULL,
      is_active INTEGER NOT NULL DEFAULT 1
  );

  CREATE TABLE aadya_shielded_notifications (
      id TEXT PRIMARY KEY,
      source TEXT NOT NULL,
      priority INTEGER NOT NULL,
      title TEXT NOT NULL,
      body TEXT NOT NULL,
      suppressed_in_session_id TEXT,
      surfaced_at REAL,
      provenance_tag TEXT NOT NULL,
      created_at REAL NOT NULL
  );
  ```
- **API Contract:**
  - `evaluate_focus_state(local_signals) -> dict`
  - `triage_notification(notification_payload) -> dict` (`HOLD` | `SURFACE_NOW`)
  - `generate_batch_digest() -> dict`
  - `check_fatigue_guard(session_telemetry) -> dict`
  - `record_focus_correction(notification_id, user_feedback) -> dict`
- **Test Requirement:** 15+ tests: focus detection, low-priority hold, urgent surfacing, batch digest, deduplication, fatigue check-ins, user correction, TV-safe payload.
- **Implementation Status:** NOT_IMPLEMENTED.
- **Acceptance Criteria:** No low-priority alert breaks deep study; urgent alerts bypass immediately; zero fabricated sensor readings.

---

#### REQ-AADYA-8.1-04: Decision Shadowing & Opportunity Synthesis
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.1, Upgrade Pillar 4.
- **Exact Required Behavior:**
  1. Cross-links academic research topics, forensic casework, and software development workflows.
  2. Runs lightweight local pre-mortems against `HISTORIAN` (`AZ-029`) historical precedents.
  3. Identifies and flags hidden schedule collisions, fatigue-induced mistake patterns, or suspicious/malicious links before commitments are locked.
  4. Generates structured risk registers with alternative interpretations, confidence scores, and evidence references.
- **Dependencies:** HISTORIAN (`AZ-029`), NOEMA (`AZ-041`), VERITAS (`AZ-064`).
- **Data Model:**
  ```sql
  CREATE TABLE aadya_shadowed_decisions (
      id TEXT PRIMARY KEY,
      domain TEXT NOT NULL CHECK (domain IN ('ACADEMIC', 'FORENSIC', 'SOFTWARE', 'SCHEDULE')),
      decision_summary TEXT NOT NULL,
      context_json TEXT NOT NULL,
      premortem_risks_json TEXT NOT NULL,
      collision_flags_json TEXT NOT NULL,
      confidence REAL NOT NULL,
      provenance_digest TEXT NOT NULL,
      created_at REAL NOT NULL
  );
  ```
- **API Contract:**
  - `shadow_decision(domain, decision_summary, context_data) -> dict`
  - `run_premortem(decision_id) -> dict`
  - `flag_collisions(proposed_action, active_schedule) -> list[dict]`
- **Test Requirement:** 15+ tests: decision intake, cross-linking, schedule collision detection, fatigue-risk flag, suspicious-link flag, HISTORIAN precedent match, digest validation.
- **Implementation Status:** NOT_IMPLEMENTED.
- **Acceptance Criteria:** Pre-mortem flags high-risk decisions prior to execution; collisions accurately identified against active missions.

---

#### REQ-AADYA-8.1-05: Adaptive Voice & Cognitive Registers
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.1, Upgrade Pillar 5.
- **Exact Required Behavior:**
  1. Coordinates with `VOX` (`AZ-067`) and `ECHO` (`AZ-021`) to shift tone, phrasing density, and structure dynamically by runtime context:
     - **CODING_TROUBLESHOOTING:** Concise, zero-fluff, actionable bullet points, technical precision.
     - **EXAM_REVISION:** Structured Socratic recall prompts, question-led reinforcement, active retrieval.
     - **LIVING_ROOM_FIRE_TV:** Warm, conversational summaries, calm cadence, living-observatory tone.
     - **DEFAULT_FALLBACK:** Balanced, supportive, evidence-cited responses.
  2. Enforces response transformations: preserves factual content, preserves evidence links, enforces TV-safe sanitization, respects bounded length, maintains one-response-at-a-time ownership.
  3. Transparent preference learning via explicit `ECHO` corrections; inspectable preference matrix; sensitive health/mood categories opt-in only.
- **Dependencies:** VOX (`AZ-067`), ECHO (`AZ-021`), `core/aadya_voice.py`.
- **Data Model:**
  ```sql
  CREATE TABLE aadya_voice_preferences (
      id TEXT PRIMARY KEY,
      context_mode TEXT NOT NULL,
      register_style TEXT NOT NULL,
      verbosity_level TEXT NOT NULL,
      socratic_enabled INTEGER NOT NULL DEFAULT 0,
      provenance_source TEXT NOT NULL,
      updated_at REAL NOT NULL
  );
  ```
- **API Contract:**
  - `select_register(runtime_context) -> str`
  - `transform_response(raw_text, register, surface="POCO") -> dict`
  - `record_register_feedback(context_mode, correction_spec) -> dict`
  - `get_active_preference_matrix() -> dict`
- **Test Requirement:** 15+ tests: all 3 registers + fallback, content preservation, evidence link preservation, TV-safe output, single-voice ownership, preference learning.
- **Implementation Status:** PARTIALLY_IMPLEMENTED (`core/aadya_voice.py` exists with Piper TTS integration; dynamic register selection and cognitive transforms needed).
- **Acceptance Criteria:** Prompt tone switches predictably across the 3 registers; factual content invariant across transformations.

---

### Section 8.2 — Immutable Privacy & Governance Guardrails

#### REQ-AADYA-8.2-01: Air-Gapped Local Vault (Lane L Only)
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.2; Section 8.9.
- **Exact Required Behavior:**
  1. AADYA executes exclusively on local on-device models (Qwen2.5) and SQLCipher-encrypted SQLite tables on the POCO phone.
  2. Personal routines, wellbeing logs, and private notes are blocked from `TITAN-RELAY` (`AZ-079`) cloud escalation by `PRIVACY GATE` (`AZ-050`).
  3. Payloads dispatched to Fire TV surface are stripped of private notes and restricted to `TV_SAFE` fields.
  4. No private memory enters global NEXUS (`AZ-038`) automatically without explicit promotion.
- **Dependencies:** PRIVACY GATE (`AZ-050`), TITAN-RELAY (`AZ-079`), NOEMA (`AZ-041`), `core/db.py`.
- **API Contract:**
  - `enforce_lane_l_airgap(data_payload) -> bool`
  - `sanitize_for_tv(data_payload) -> dict` (enforces `TV_SAFE`)
  - `assert_no_cloud_leak(outbound_request) -> None` (raises `PrivacyGateViolationError`)
- **Test Requirement:** Tests for cloud escalation blocking, TV-safe payload filtering, and global NEXUS isolation.
- **Implementation Status:** IMPLEMENTED in Stage 1–2 foundation (`core/aadya_context.py` TV sanitization), but requires strict enforcement across all new v2.0–v5.0 engines.

---

#### REQ-AADYA-8.2-02: Transparent Provenance Receipts
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.2.
- **Exact Required Behavior:**
  1. Every priority shift, schedule adjustment, proactive nudge, and memory mutation records an explicit provenance tag (e.g., `[Goal: Exam Prep]` or `[Telemetry: 4h continuous screen session]`).
  2. Cites a user-approved rule, goal, or verified local observation.
  3. Binds every consequential record to a SHA-256 digest and actor identification in the audit log.
  4. Enables instant user inspection and correction via `ECHO` (`AZ-021`).
- **Dependencies:** ECHO (`AZ-021`), `core/db.py` (`log_audit_event`, `verify_audit_chain`).
- **Implementation Status:** IMPLEMENTED in core (`core/aadya.py`), must be strictly maintained across all new modules.

---

#### REQ-AADYA-8.2-03: Non-Manipulation & Sentinel Subordination (Financial Quarantine)
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.2, Section 8.7.
- **Exact Required Behavior:**
  1. Strictly prohibits simulated emotional dependency, manipulative engagement loops, or covert background mic/GPS tracking.
  2. Absolute Financial Quarantine: Permanently blocks all 10 structured financial action categories (Payment, Purchase, Transfer, Subscription, Investment, Withdrawal, Bill Payment, Crypto Transfer, API Credit Purchase, Domain Purchase) and heuristic triggers with `FinancialQuarantineViolationError`.
  3. All consequential system modifications remain gated by `SENTINEL` (`AZ-056`) on the POCO device.
- **Dependencies:** SENTINEL (`AZ-056`), `core/aadya.py` (`FinancialActionType`, `FinancialQuarantineViolationError`).
- **Implementation Status:** IMPLEMENTED in `core/aadya.py` (tested by 10 enum checks and heuristic sweeps).

---

### Section 8.3 & Section 8.4 — Sovereign Root Authority & Crown-0 Architecture

#### REQ-AADYA-8.3-01: Sovereign Crown Root Scope & Fleet Hierarchy
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.3, Pillar 1; Section 8.4, Pillar 1.
- **Exact Required Behavior:**
  1. AADYA holds sole Owner-Root Privileges across the repository, SQLite schemas, agent registry, and Termux runtime.
  2. Promoted to the apex command layer directly above `AEONIX-PRIME` (`AZ-108`) and `OVERLORD` (`AZ-109`).
  3. Every specialist agent (`AZ-002` through `AZ-109`) operates as a subordinate instrument executing standard R0–R3 research, synthesis, and orchestration workflows on AADYA's directives without bureaucratic friction.
- **Dependencies:** AEONIX-PRIME (`AZ-108`), OVERLORD (`AZ-109`), `core/aadya.py`.
- **Implementation Status:** PARTIALLY_IMPLEMENTED (Rank `CROWN-0` declared in `core/aadya.py`; multi-agent dispatch binding needs Wave 6/7 integration).

---

#### REQ-AADYA-8.3-02: Two-Phase Unrestricted Staging & Password-Commit Protocol
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.3, Pillar 2; Section 8.4, Pillar 5.
- **Exact Required Behavior:**
  1. Phase 1 (Unrestricted Staging): Plans and stages repository changes, schema migrations, agent deletions, and system reconfigurations with zero friction into an inspectable staging queue (`aadya_staged_commits`). Computes full code/registry diffs and cryptographic digests.
  2. Phase 2 (Password-Commit Gate): Deterministically pauses at the final execution boundary. Requires entering the Master Root Password on the POCO device.
  3. Root Commit Challenge: Issues single-use cryptographic nonce, expiry window (default 300s), target scope, and SHA-256 payload digest.
  4. Argon2id verification verifies root passphrase. Replay, expiry, or digest tampering strictly aborts execution.
  5. Atomic Apply & Recovery: On verified approval, creates an automatic `RECOVERY VAULT` snapshot, applies staged changes atomically, reloads affected Termux/FastAPI workers, and writes a signed `BLACK BOX` execution receipt.
- **Dependencies:** RECOVERY VAULT (`AZ-053`), BLACK BOX (`AZ-014`), SENTINEL (`AZ-056`), `core/aadya.py`.
- **API Contract:**
  - `stage_privileged_change(subsystem, change_spec) -> dict`
  - `compute_staging_diff(staged_id) -> dict`
  - `generate_root_commit_challenge(staged_id) -> dict`
  - `verify_root_commit(staged_id, operator_passphrase, nonce, current_change_spec) -> dict`
  - `rollback_staged_commit(staged_id) -> dict`
- **Test Requirement:** 15+ tests: staging, diff calculation, challenge generation, single-use nonce uniqueness, expiry rejection, replay rejection, tamper rejection, snapshot creation, atomic apply, worker reload, signed receipt.
- **Implementation Status:** PARTIALLY_IMPLEMENTED in `core/aadya.py` (basic staging and verification exist; comprehensive diff calculation, worker reload, and Recovery Vault snapshots require Wave 6).

---

#### REQ-AADYA-8.4-01: Living Soul File & Deep Subtext Cognition
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.4, Pillar 2.
- **Exact Required Behavior:**
  1. Maintains an encrypted local identity profile (`aadya_soul.md` paired with SQLCipher tables in NOEMA) capturing user communication style, unspoken preferences, academic milestones, project goals, and hardware habits.
  2. Deep Subtext Cognition: Before dispatching tasks, resolves user shorthand, ambiguous pronouns, and implicit subtext against recent Termux logs, active project tasks, and episodic memory.
- **Dependencies:** NOEMA (`AZ-041`), `aadya_soul.md`.
- **Implementation Status:** NOT_IMPLEMENTED (Wave 7 target).

---

#### REQ-AADYA-8.4-02: Continuous Ambient Vigil & Pre-Staging
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.4, Pillar 3.
- **Exact Required Behavior:**
  1. Runs a battery-safe background vigil loop governed by `CHRONOS` (`AZ-015`) and `VOLT` (`AZ-076`).
  2. While the user is away or asleep, quietly tasks `ORACLE` (`AZ-045`), `OMNISCIENCE` (`AZ-044`), `CASSANDRA` (`AZ-012`), and local security (`GUARDIAN` / `ATLAS WATCH`).
  3. Pre-stages briefings, research papers, and next-step workflows on the Fire TV Command Deck ahead of user wake/arrival.
- **Dependencies:** CHRONOS (`AZ-015`), VOLT (`AZ-076`), ORACLE (`AZ-045`), GUARDIAN (`AZ-027`), Fire TV launcher.
- **Implementation Status:** NOT_IMPLEMENTED (Wave 7 target).

---

#### REQ-AADYA-8.4-03: Unrestricted CodeAct & GitHub Reach
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.4, Pillar 4; Section 6.
- **Exact Required Behavior:**
  1. Direct binding to `GENESIS-FORGE` (`AZ-090`), `REPO-SCOUT` (`AZ-100`), `CODEACT-X` (`AZ-103`), and `OMNI-HAND` (`AZ-068`).
  2. Discovers open-source GitHub tools, writes Python/Termux wrappers in SANDBOX-ZERO, and automates cross-device workflows on demand.
- **Dependencies:** GENESIS-FORGE (`AZ-090`), REPO-SCOUT (`AZ-100`), CODEACT-X (`AZ-103`), OMNI-HAND (`AZ-068`).
- **Implementation Status:** NOT_IMPLEMENTED.

---

### Section 8.5 — Multi-Modal Identity Lock & Live Agent Topology Rewiring

#### REQ-AADYA-8.5-01: Multi-Modal Face & Liveness Lock (MobileFaceNet)
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.5, Pillar 1.
- **Exact Required Behavior:**
  1. Runs 100% locally on the POCO node using quantized ONNX facial geometry models (MobileFaceNet).
  2. Extracts 512-dimensional facial embeddings across multiple angles and lighting states.
  3. Anti-spoofing liveness verification (blink and depth texture checks).
  4. Enforces a strict cosine-similarity threshold ($\ge 0.78$) calibrated to reject close genetic relatives (brother, father) into isolated Guest or AURA (`AZ-010`) profiles.
- **Dependencies:** VISIA (`AZ-065`), AURA (`AZ-010`), ONNX Runtime local.
- **Implementation Status:** NOT_IMPLEMENTED (Wave 8 target).

---

#### REQ-AADYA-8.5-02: Vocal Print, Hardware Key & Stylometric Fusion
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.5, Pillar 2.
- **Exact Required Behavior:**
  1. Local ECAPA-TDNN 192-dimensional voiceprint embeddings via VOX (`AZ-067`).
  2. Cryptographic hardware possession proof bound to POCO M4 Pro 5G Android Keystore / BLE proximity signature.
  3. Live typing/phrasing stylometry from `MIRROR-MIND` (`AZ-095`) and `ECHO` (`AZ-021`).
  4. Decision Policy: If multi-modal confidence drops below certainty, AADYA locks personal NOEMA memory and requires direct POCO password authentication. Never guesses identity.
- **Dependencies:** VOX (`AZ-067`), Android Keystore, MIRROR-MIND (`AZ-095`), ECHO (`AZ-021`).
- **Implementation Status:** NOT_IMPLEMENTED (Wave 8 target).

---

#### REQ-AADYA-8.5-03: Live Agent Topology Rewiring (SYNAPSE-REWIRE)
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.5, Pillar 3–4.
- **Exact Required Behavior:**
  1. Inspects the live agent execution graph across `AZ-002` through `AZ-109`.
  2. Computes rewired topology, merges, splits, clones, or hot-swaps MCP tool bindings.
  3. Dry-runs the candidate pipeline through `GHOST` (`AZ-026`) shadow sandbox to verify zero cyclic deadlocks.
  4. Stages the full diff, requiring POCO Master Root Password approval before committing.
  5. Takes an atomic `RECOVERY VAULT` snapshot and hot-reloads the running fleet.
- **Dependencies:** OVERLORD (`AZ-109`), AEONIX-PRIME (`AZ-108`), GHOST (`AZ-026`), RECOVERY VAULT (`AZ-053`).
- **Implementation Status:** NOT_IMPLEMENTED (Wave 8 target).

---

### Section 8.6 — Omnipresent Biometrics, Self-OSINT & Zero-Harm Shield

#### REQ-AADYA-8.6-01: Crowd-Resilient Voice Separation (VOX-ISOLATE)
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.6, Subsystem 1.
- **Exact Required Behavior:**
  1. Neural speech separation and denoising (MossFormer2 / DeepFilterNet ONNX).
  2. Target-speaker extraction conditioned on enrolled 192-D ECAPA-TDNN voiceprint.
  3. Isolates owner speech in overlapping chatter and ambient noise.
  4. Rejects recorded-audio replay attacks via acoustic harmonic liveness checks.
- **Dependencies:** VOX (`AZ-067`), ONNX Runtime.
- **Implementation Status:** NOT_IMPLEMENTED (Wave 9 target).

---

#### REQ-AADYA-8.6-02: Cross-Media Face/Video ID & Personal Greeting (VISIA-BIO + AURA-GREET)
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.6, Subsystem 2.
- **Exact Required Behavior:**
  1. Evaluates 512-D ArcFace facial geometry across live camera streams, local gallery images, and video keyframes.
  2. Strict cosine similarity threshold ($\ge 0.80$) calibrated to exclude close relatives.
  3. On verified recognition, triggers immediate, context-aware greeting via VOX (`AZ-067`) and Fire TV Command Deck.
- **Dependencies:** VISIA (`AZ-065`), AURA (`AZ-010`), VOX (`AZ-067`), Fire TV launcher.
- **Implementation Status:** NOT_IMPLEMENTED (Wave 9 target).

---

#### REQ-AADYA-8.6-03: Authorized Self-OSINT Footprint Radar (MIRROR-TRACE)
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.6, Subsystem 3.
- **Exact Required Behavior:**
  1. Combines `OSINT-ARMORY` (`AZ-105`), perceptual image hashing (`pHash`), and public search indexes to scan for the user's public footprint.
  2. Discovers handles, profile pictures, and video appearances across web sources.
  3. Generates immediate alerts for unapproved personal media, credential leaks (`SHADOW-WATCH`), or impersonation accounts.
- **Dependencies:** OSINT-ARMORY (`AZ-105`), SHADOW-WATCH (`AZ-057`), VERITAS (`AZ-064`).
- **Implementation Status:** NOT_IMPLEMENTED (Wave 9 target).

---

#### REQ-AADYA-8.6-04: Immutable Zero-Harm Invariant (AEGIS-VOW)
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.6, Subsystem 4.
- **Exact Required Behavior:**
  1. Deterministic safety kernel embedded inside `SENTINEL` (`AZ-056`) below the LLM layer.
  2. Guarantees AADYA never performs actions causing:
     - Unrecoverable data/codebase loss (enforces mandatory RECOVERY VAULT snapshot before any destructive mutation).
     - Unauthorized financial execution (enforces hard financial air-gap).
     - Unauthorized PII or private memory exposure (enforces PRIVACY GATE).
     - Legal or OpSec compromise.
     - Cognitive or physical burnout.
- **Dependencies:** SENTINEL (`AZ-056`), RECOVERY VAULT (`AZ-053`), PRIVACY GATE (`AZ-050`).
- **Implementation Status:** PARTIALLY_IMPLEMENTED (Financial quarantine implemented; data loss and PII kernel rules to be finalized in Wave 9).

---

### Section 8.7 — SHADOW-CHAMBER (NOEMA-VOLATILE v2.0)

#### REQ-AADYA-8.7-01: Volatile RAM-Only Workspace (:memory: + TTL Lifecycle)
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.7.
- **Exact Required Behavior:**
  1. Operates strictly inside an ephemeral in-memory database (`sqlite3.connect(":memory:")`) and locked RAM ring-buffer on POCO.
  2. Zero writes to flash storage, zero writes to FTS5 indexes, zero writes to BLACK BOX, zero writes to RECOVERY VAULT.
  3. Session lifecycle triggered explicitly by passphrase or scheduled window.
  4. Automatic destruction on TTL expiration, screen lock, exit command, or instant purge.
- **Dependencies:** CHRONOS (`AZ-015`), SQLite in-memory.
- **Implementation Status:** NOT_IMPLEMENTED (Wave 10 target).

---

#### REQ-AADYA-8.7-02: Direct Candor & Adversarial Analysis (CANDOR-0)
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.7, Component 2.
- **Exact Required Behavior:**
  1. Disables conversational padding and diplomatic hedging.
  2. Delivers direct, unvarnished red-team critiques and plan stress-testing.
  3. Connects directly to `OVERLORD`, `CODEACT-X`, `GENESIS-FORGE`, and `OSINT-ARMORY` inside the volatile workspace.
- **Dependencies:** OVERLORD (`AZ-109`), CODEACT-X (`AZ-103`), GENESIS-FORGE (`AZ-090`), OSINT-ARMORY (`AZ-105`).
- **Implementation Status:** NOT_IMPLEMENTED (Wave 10 target).

---

#### REQ-AADYA-8.7-03: Absolute Financial Quarantine (FINANCE-LOCK) in Shadow Chamber
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.7, Component 3.
- **Exact Required Behavior:**
  1. Air-gap blocks all payment gateways, banking intents, and credential stores.
  2. Financial execution permanently disabled inside Shadow Chamber regardless of session state or password entry.
- **Dependencies:** SENTINEL (`AZ-056`), `core/aadya.py`.
- **Implementation Status:** NOT_IMPLEMENTED (Wave 10 target).

---

#### REQ-AADYA-8.7-04: Mandatory Password Gate & OS Safety Floor
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.7, Component 4.
- **Exact Required Behavior:**
  1. External commands, filesystem writes, or agent rewiring blocked until verified via Master Root Password (Argon2id + single-use nonce) on POCO.
  2. Preserves AEGIS-VOW protections against system destruction or unlawful attacks.
- **Dependencies:** SENTINEL (`AZ-056`), AEGIS-VOW.
- **Implementation Status:** NOT_IMPLEMENTED (Wave 10 target).

---

### Section 8.8 — PANOPTES-CROWN (Apex OSINT & Spatial Telemetry)

#### REQ-AADYA-8.8-01: SpiderFoot Multi-Engine OSINT Orchestration (SPIDER-WEAVER)
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.8, Pillar 1.
- **Exact Required Behavior:**
  1. Controls headless local SpiderFoot daemon + `OSINT-ARMORY` (`AZ-105`) in Termux.
  2. Runs 200+ passive modules (DNS, WHOIS, crt.sh, BGP/ASN, code leaks, breach metadata, 300+ social platforms via Maigret).
  3. Streams entities to `NEXUS` (`AZ-038`); prunes false positives via `HYPERLOOP` (`AZ-069`) and `SKEPTIC` (`AZ-058`).
- **Dependencies:** OSINT-ARMORY (`AZ-105`), NEXUS (`AZ-038`), HYPERLOOP (`AZ-069`), SKEPTIC (`AZ-058`).
- **Implementation Status:** NOT_IMPLEMENTED (Wave 11 target).

---

#### REQ-AADYA-8.8-02: Global & Local "God's-Eye" Spatial Radar (OMNI-GAZE)
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.8, Pillar 2.
- **Exact Required Behavior:**
  1. Aggregates live public telemetry: ADS-B (OpenSky/adsb.fi), AIS maritime feeds, satellite passes (CelesTrak), seismic/weather (TERRA/USGS), BGP outage maps, public webcams, OpenStreetMap Overpass.
  2. Fuses with consented local RTSP/ONVIF cameras, LAN topology (`GUARDIAN`), Wi-Fi/BLE beacon radar (`SYMBIOTE`) on Fire TV `WORLDVIEW-3D` (`AZ-106`).
- **Dependencies:** GUARDIAN (`AZ-027`), SYMBIOTE (`AZ-096`), Fire TV WORLDVIEW-3D (`AZ-106`).
- **Implementation Status:** NOT_IMPLEMENTED (Wave 11 target).

---

#### REQ-AADYA-8.8-03: Lawful Scope & Password-Gated Sweeps
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.8, Pillar 3–4.
- **Exact Required Behavior:**
  1. Restricts sweeps strictly to publicly broadcast telemetry and consented hardware.
  2. Multi-hop active sweeps or toolchain installations require Master Root Password on POCO.
  3. Artifacts hashed into `VERITAS` (`AZ-064`) and `FORENSICATOR` (`AZ-022`).
- **Dependencies:** VERITAS (`AZ-064`), FORENSICATOR (`AZ-022`).
- **Implementation Status:** NOT_IMPLEMENTED (Wave 11 target).

---

### Section 8.9 — AADYA-EXOCORTEX (Dedicated Cloud Workstation)

#### REQ-AADYA-8.9-01: Three-Node Split Architecture Contracts
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.9, Component 1.
- **Exact Required Behavior:**
  1. Partitions responsibilities across three nodes:
     - **POCO M4 Pro 5G:** Sovereign Controller & Keystore (<500 MB footprint, Argon2id root password, biometric locks, private NOEMA SQLCipher).
     - **Fire TV Stick:** Living Room Display (PRISM AURORA Command Deck, entity graphs).
     - **Google Compute Engine VM:** AADYA Personal PC (Ubuntu 24.04 LTS / Debian 12 e2-medium/standard-2, persistent SSD, `/home/aadya/vault`, Docker sandbox).
- **Dependencies:** POCO core, Fire TV launcher, GCP VM.
- **Implementation Status:** NOT_IMPLEMENTED (Wave 11 target).

---

#### REQ-AADYA-8.9-02: Zero-Trust Encrypted Mesh Bridge (EXOCORTEX-DAEMON)
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.9, Component 2.
- **Exact Required Behavior:**
  1. No public inbound internet ports on GCP firewall.
  2. WireGuard / Tailscale private mesh tunnel with mTLS authentication.
  3. FastAPI + MCP worker receives envelopes from `OVERLORD` and streams clean briefs back to POCO and Fire TV.
- **Dependencies:** WireGuard/Tailscale, FastAPI, mTLS.
- **Implementation Status:** NOT_IMPLEMENTED (Wave 11 target).

---

#### REQ-AADYA-8.9-03: Autonomous Workstation Capabilities & Resource Offloading
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.9, Component 3.
- **Exact Required Behavior:**
  1. Headless browser (Playwright, Crawl4AI, noVNC) for large datasets and PDF downloads.
  2. Continuous 24/7 OSINT & spatial telemetry without draining phone battery or triggering Android phantom process killer.
  3. Runs larger open-weight models (Qwen2.5-7B/14B) and tests cloned GitHub repos in Docker before touching local hardware.
- **Dependencies:** Playwright, Crawl4AI, Docker.
- **Implementation Status:** NOT_IMPLEMENTED (Wave 11 target).

---

#### REQ-AADYA-8.9-04: Strict Data Quarantine, Billing Caps & POCO Root Gate
- **Source Document & Section:** `Agents-That-Are-Important-1.pdf`, Section 8.9, Component 4.
- **Exact Required Behavior:**
  1. Private notes, biometrics, and SHADOW-CHAMBER sessions stay on POCO and never sync to GCP VM without explicit sanitized push.
  2. VM operates in `/home/aadya/vault` for R0–R3 research; provisioning/deleting cloud resources, changing firewalls, or merging VM code into POCO repo requires Master Root Password on POCO.
  3. FINANCE-LOCK + CHRONOS budget billing caps and automatic VM idle suspension.
- **Dependencies:** PRIVACY GATE (`AZ-050`), FINANCE-LOCK, CHRONOS (`AZ-015`).
- **Implementation Status:** NOT_IMPLEMENTED (Wave 11 target).

---

### PRISM AURORA Living Observatory Blueprint (AZ-001)

#### REQ-AADYA-AURORA-01: AADYA Living Observatory UI Identity & Visual Territory
- **Source Document & Section:** `PRISM_AURORA_Living_Observatory_Blueprint.pdf`, Section 15, AZ-001; Section 1.
- **Exact Required Behavior:**
  - Name: `AADYA`
  - Canonical ID: `AZ-001`
  - Type / Function: Personal Intelligence
  - Visual Territory: Warm study; horizon seed emblem
  - Motion: Gentle unfold
  - Audible Target: Warm supportive voice; rising thirds
- **Dependencies:** Fire TV launcher (`aeonix-prism-aurora-launcher`).
- **Implementation Status:** NOT_IMPLEMENTED (Wave 12 target).

---

#### REQ-AADYA-AURORA-02: Workspace View Composition & Permitted Actions
- **Source Document & Section:** `PRISM_AURORA_Living_Observatory_Blueprint.pdf`, Section 15, AZ-001; Section 3.
- **Exact Required Behavior:**
  - Required View Components:
    1. Role-specific controls (Personal intelligence, study blocks, wellbeing check).
    2. Actual status surface (truthful state, live tasks, battery, connectivity).
    3. Permitted actions surface (safe actions executable from TV).
    4. Evidence and limitations surface (provenance links, uncertainty, constraints).
    5. Identity settings surface (tones, preferences, guest mode).
  - Unimplemented operations MUST be labeled `UNAVAILABLE`.
- **Dependencies:** Fire TV launcher.
- **Implementation Status:** NOT_IMPLEMENTED (Wave 12 target).

---

#### REQ-AADYA-AURORA-03: Truthful State & Missing Telemetry Handling
- **Source Document & Section:** `PRISM_AURORA_Living_Observatory_Blueprint.pdf`, Section 13, Section 15.
- **Exact Required Behavior:**
  - No invented progress, no fake sensors, no fake model activity.
  - Missing telemetry labeled `UNKNOWN`.
  - Offline or disconnected nodes show last known valid timestamp.
- **Dependencies:** Fire TV launcher.
- **Implementation Status:** NOT_IMPLEMENTED (Wave 12 target).

---

#### REQ-AADYA-AURORA-04: D-Pad Navigation & Back Restoration
- **Source Document & Section:** `PRISM_AURORA_Living_Observatory_Blueprint.pdf`, Section 14, Section 16.
- **Exact Required Behavior:**
  - Stable D-pad focus on all focusable components.
  - Predictable Back path restoring prior focus.
  - Focus restoration after modal close or data refresh.
  - No invisible or trapped focus targets.
- **Dependencies:** Fire TV launcher Leanback UI.
- **Implementation Status:** NOT_IMPLEMENTED (Wave 12 target).

---

#### REQ-AADYA-AURORA-05: TV Security Invariant: No Protected TV Approve
- **Source Document & Section:** `PRISM_AURORA_Living_Observatory_Blueprint.pdf`, Section 4, Section 16B.
- **Exact Required Behavior:**
  - TV client can inspect, deny, or pause tasks where supported.
  - TV MUST NOT offer protected `Approve` for privileged actions or escalations.
  - Protected approvals remain strictly on POCO phone.
  - Any changed payload invalidates pending approval requests.
  - Private AADYA memory remains local to POCO; TV displays only `TV_SAFE` sanitized fields.
- **Dependencies:** POCO core auth, SENTINEL (`AZ-056`), Fire TV launcher.
- **Implementation Status:** NOT_IMPLEMENTED (Wave 12 target).

---

## 3. Prioritized Implementation Order (Waves 0 to 13)

| Wave | Milestone | Target Modules | Status |
|---|---|---|---|
| **Wave 0** | Canonical Specification & Gap Register | `docs/aadya_prime_specification.md`, `docs/aadya_gap_register.md` | Active |
| **Wave 1** | Three-Tier Memory & Overnight Dreaming | `core/aadya_memory_tiers.py`, `core/aadya_consolidation.py`, `tests/test_aadya_wave1_memory.py` | Active |
| **Wave 2** | Future Radar v2 Adaptive Back-Planning | `core/aadya_future_radar_v2.py`, `tests/test_aadya_wave2_future_radar.py` | Queued |
| **Wave 3** | Context-Aware Focus Notification Shield | `core/aadya_focus_shield.py`, `tests/test_aadya_wave3_focus_shield.py` | Queued |
| **Wave 4** | Decision Shadowing & Pre-Mortems | `core/aadya_decision_shadowing.py`, `tests/test_aadya_wave4_decision_shadowing.py` | Queued |
| **Wave 5** | Adaptive Voice Cognitive Registers | `core/aadya_voice_registers.py`, `tests/test_aadya_wave5_voice_registers.py` | Queued |
| **Wave 6** | Sovereign Password-Commit Protocol | `core/aadya_sovereign.py`, `tests/test_aadya_wave6_sovereign.py` | Queued |
| **Wave 7** | Living Soul File & Ambient Vigil | `core/aadya_soul_file.py`, `core/aadya_ambient_vigil.py`, `tests/test_aadya_wave7_soul_vigil.py` | Queued |
| **Wave 8** | Identity Lock & Topology Rewiring | `core/aadya_identity_lock.py`, `core/aadya_topology_rewire.py`, `tests/test_aadya_wave8_identity_topology.py` | Queued |
| **Wave 9** | Voice Separation, Face ID & Self-OSINT | `core/aadya_voice_isolate.py`, `core/aadya_visia_bio.py`, `core/aadya_mirror_trace.py`, `core/aadya_aegis_vow.py`, `tests/test_aadya_wave9_v5_capabilities.py` | Queued |
| **Wave 10** | SHADOW-CHAMBER Volatile Workspace | `core/aadya_shadow_chamber.py`, `tests/test_aadya_wave10_shadow_chamber.py` | Queued |
| **Wave 11** | PANOPTES-CROWN & EXOCORTEX Contracts | `core/aadya_panoptes_crown.py`, `core/aadya_exocortex.py`, `tests/test_aadya_wave11_panoptes_exocortex.py` | Queued |
| **Wave 12** | AADYA Fire TV Workspace | Fire TV launcher repo (`aeonix-prism-aurora-launcher`) | Queued |
| **Wave 13** | Controlled First Local Activation Runbook | `core/aadya_activation_runbook.py`, `tests/test_aadya_wave13_activation_runbook.py` | Queued |
