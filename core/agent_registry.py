"""
Canonical 111-Agent Registry (AZ-001 through AZ-111) — Lavender & POCO Edition.
Aligned with ALL-IN-ONE Master Architecture & Build Bible + Agents That Are Important.
Collision resolutions:
- AZ-057 = SIGNAL
- AZ-072 = RECON-X (QUOTA alias)
- AZ-075 = SHADOW-WATCH (DAEMON alias)
- AZ-076 = GEO-EYE (VOLT alias)
Surface remapping:
- AZ-004 (AETHER), AZ-033 (LUMEN), AZ-039 (NEXUS ROOM), AZ-049 (PRISM),
  AZ-088 (PUPPETEER-X), AZ-106 (WORLDVIEW-3D) -> Lavender touch/voice/Filament.
"""

from typing import Any, Dict, List, Optional

# Tuple: (agent_id, name, role, surface, risk_tier, aliases)
_CANONICAL_ROWS = [
    ("AZ-001", "AADYA", "Sovereign Crown-0 personal wellbeing and apex operator", "lavender", "R1", ()),
    ("AZ-002", "AEONIX CORE", "POCO Termux master runtime kernel and process lifecycle", "poco", "R2", ("AEONIX_CORE",)),
    ("AZ-003", "ÆONIX PRISM", "Umbrella two-device sovereign experience orchestrator", "both", "R1", ("AEONIX_PRISM",)),
    ("AZ-004", "AETHER", "Lavender Jetpack Compose & Filament spatial runtime foundation", "lavender", "R1", ()),
    ("AZ-005", "ANALYST", "Evidence evaluation and cross-examination specialist", "poco", "R1", ()),
    ("AZ-006", "ARCHIVIST", "SQLite FTS5 knowledge retention and indexing engine", "poco", "R1", ()),
    ("AZ-007", "ARGUS", "Iterative lawful OSINT scout across permitted public leads", "poco", "R3", ()),
    ("AZ-008", "ATLAS", "Geospatial context engine for saved markers and regions", "poco", "R1", ()),
    ("AZ-009", "ATLAS WATCH", "POCO <16 proc / <500 MB RAM self-healing supervisor", "poco", "R2", ("ATLAS_WATCH",)),
    ("AZ-010", "AURA", "Consent-based personal profile and speaker intermediary", "both", "R2", ()),
    ("AZ-011", "AURIS", "Local acoustic event classifier for push-to-talk frames", "poco", "R1", ()),
    ("AZ-012", "AUTOPSY", "Post-mortem stack trace and crash dump analyzer", "poco", "R1", ()),
    ("AZ-013", "AXIOM", "Advisory trust evaluator across T0-T4 consent tiers", "poco", "R2", ()),
    ("AZ-014", "BLACK BOX", "Immutable SHA-256 hash-chained flight recorder", "poco", "R1", ("BLACK_BOX",)),
    ("AZ-015", "CHRONOS", "APScheduler temporal engine and routine timeline", "poco", "R1", ()),
    ("AZ-016", "CHRONOSCOPE", "Historical diff visualizer and state replay engine", "both", "R1", ()),
    ("AZ-017", "COLLECTOR", "Allowlisted public data collector without credentials", "poco", "R2", ()),
    ("AZ-018", "DEEP THREAD", "Multi-stage investigative provenance lineage coordinator", "poco", "R2", ()),
    ("AZ-019", "DEFENDER", "Incident assessment and containment planner", "poco", "R3", ()),
    ("AZ-020", "DREAMCATCHER", "Idea incubation synthesizer for fleeting voice notes", "poco", "R1", ()),
    ("AZ-021", "ECHO", "Inspectable transparent preference matrix learner", "poco", "R1", ()),
    ("AZ-022", "FORENSICATOR", "Digital evidence SHA-256/BLAKE3 chain-of-custody guard", "poco", "R2", ()),
    ("AZ-023", "FORGE", "Sandboxed local workflow and script builder", "poco", "R3", ()),
    ("AZ-024", "FORGE MIND", "Candidate tool manifest proposer (Sentinel-gated)", "poco", "R3", ()),
    ("AZ-025", "GATEWAY", "Network ingress/egress controller enforcing TLS and auth", "poco", "R2", ()),
    ("AZ-026", "GHOST", "Offline digital twin shadow sandbox simulator", "poco", "R1", ()),
    ("AZ-027", "GUARDIAN", "Passive LAN device inventory and defensive monitor", "poco", "R2", ()),
    ("AZ-028", "HALO", "Ambient smart-room lighting and environment integrator", "both", "R2", ()),
    ("AZ-029", "HISTORIAN", "Institutional precedent and decision ledger adviser", "poco", "R0", ()),
    ("AZ-030", "IDENTITY", "Public entity resolution and disambiguation engine", "poco", "R2", ()),
    ("AZ-031", "JUDGE", "Council verdict synthesizer recording majority and dissent", "poco", "R1", ()),
    ("AZ-032", "KAIROS", "Opportunistic idle-window scheduler for heavy POCO jobs", "poco", "R1", ()),
    ("AZ-033", "LUMEN", "Lavender spatial & 2D context ranking engine", "lavender", "R1", ()),
    ("AZ-034", "MESH", "Authenticated two-device POCO-Lavender transport coordinator", "both", "R2", ()),
    ("AZ-035", "MIMIC", "User-approved repetitive workflow recorder", "poco", "R3", ()),
    ("AZ-036", "MORPH", "Adaptive self-correction engine for failed missions", "poco", "R3", ()),
    ("AZ-037", "NAVIGATOR", "Mission planner and step router (plan only, no exec)", "poco", "R1", ()),
    ("AZ-038", "NEXUS", "Cross-domain entity graph and link store", "poco", "R1", ()),
    ("AZ-039", "NEXUS ROOM", "Lavender touch/voice/Filament interactive spatial entity graph", "lavender", "R1", ("NEXUS_ROOM",)),
    ("AZ-040", "NIGHT FORGE", "Off-peak batch processor for FTS5 indexing and WAL maintenance", "poco", "R2", ()),
    ("AZ-041", "NOEMA", "Encrypted SQLCipher long-term memory and context kernel", "poco", "R2", ()),
    ("AZ-042", "NOVA", "Burst-only local Qwen2.5 GGUF cognitive inference engine", "poco", "R1", ()),
    ("AZ-043", "NUNTIA", "Notification triage, deduplication, and priority scorer", "both", "R1", ()),
    ("AZ-044", "OMNIA", "Cross-subsystem state aggregator for POCO Core", "poco", "R1", ()),
    ("AZ-045", "ORACLE", "Permitted public-source research and forecast synthesizer", "poco", "R1", ()),
    ("AZ-046", "ORACLE'S COUNCIL", "Multi-perspective advisory deliberation council", "poco", "R1", ("ORACLES_COUNCIL",)),
    ("AZ-047", "PANOPTES", "Lawful investigative intelligence director (consent-gated)", "poco", "R3", ()),
    ("AZ-048", "PARADOX", "Counterfactual what-if scenario simulator", "poco", "R1", ()),
    ("AZ-049", "PRISM", "Lavender mobile touch/voice/Filament spatial experience layer", "lavender", "R1", ()),
    ("AZ-050", "PRIVACY GATE", "Outbound PII and credential redaction filter", "poco", "R2", ("PRIVACY_GATE",)),
    ("AZ-051", "RECOVERY VAULT", "AES-256 encrypted SQLite backup and restore verifier", "poco", "R4", ("RECOVERY_VAULT",)),
    ("AZ-052", "RED TEAM", "Adversarial policy stress-tester for Sentinel rules", "poco", "R2", ()),
    ("AZ-053", "REPORTER", "Structured Markdown/HTML evidence report compiler", "poco", "R1", ()),
    ("AZ-054", "RESILIENT ROUTER", "WebSocket-to-HTTP transport failover switcher", "both", "R1", ()),
    ("AZ-055", "SANCTUARY", "Quiet focus and privacy-lock operational mode", "both", "R1", ()),
    ("AZ-056", "SENTINEL", "Deterministic R0-R5 authorization gate (Argon2id + nonce on POCO)", "poco", "R5", ()),
    ("AZ-057", "SIGNAL", "Time-series telemetry anomaly and latency spike detector", "poco", "R1", ()),
    ("AZ-058", "SKEPTIC", "Adversarial quality auditor flagging unverified claims", "poco", "R1", ()),
    ("AZ-059", "SOVEREIGN NEURAL", "Privacy-gated multi-engine AI router (local-first)", "poco", "R2", ()),
    ("AZ-060", "SPECTRA", "Sub-50ms RapidFuzz fast-path intent router", "poco", "R0", ()),
    ("AZ-061", "STRATEGIST", "Multi-week milestone and critical-path synthesizer", "poco", "R1", ()),
    ("AZ-062", "TERRA", "Local weather, AQI, and physical environment tracker", "both", "R0", ()),
    ("AZ-063", "TRUST & CONTROL", "Capability lock and permission governance surface", "poco", "R3", ()),
    ("AZ-064", "VERITAS", "Forensic case intake and classification subsystem", "poco", "R2", ()),
    ("AZ-065", "VISIA", "Local-first OCR, EXIF, and visual document analyzer", "poco", "R2", ()),
    ("AZ-066", "VISIONARY", "Creative architecture and workflow extension proposer", "poco", "R1", ()),
    ("AZ-067", "VOX", "Push-to-talk sherpa-onnx ASR and Piper TTS voice loop", "both", "R1", ()),
    ("AZ-068", "OMNI-HAND", "Sandboxed multi-step tool execution coordinator", "poco", "R3", ()),
    ("AZ-069", "HYPERLOOP", "High-throughput local async task queue dispatcher", "poco", "R2", ()),
    ("AZ-070", "PHANTOM", "Ephemeral isolated worker process guard", "poco", "R2", ()),
    ("AZ-071", "SANDBOX-ZERO", "Restricted unprivileged execution container", "poco", "R3", ()),
    ("AZ-072", "RECON-X", "Quota-aware public reconnaissance & footprint scanner", "poco", "R3", ("QUOTA",)),
    ("AZ-073", "DOPPELGANGER", "Persona/behavioral simulation sandbox for dry-runs", "poco", "R2", ("DOPPELGÄNGER",)),
    ("AZ-074", "DEEP-DIG", "Deep archive and document cross-reference miner", "poco", "R2", ()),
    ("AZ-075", "SHADOW-WATCH", "Continuous self-OSINT & credential leak daemon", "poco", "R2", ("DAEMON",)),
    ("AZ-076", "GEO-EYE", "Geospatial & power-telemetry situational observer", "poco", "R2", ("VOLT",)),
    ("AZ-077", "SCHOLAR-CORE", "Academic/arXiv and technical paper synthesizer", "poco", "R1", ()),
    ("AZ-078", "VERITY-PULSE", "Fact-checking and source-provenance verifier", "poco", "R1", ()),
    ("AZ-079", "TITAN-RELAY", "Optional Ubuntu GCP VM (AADYA-EXOCORTEX) offload relay", "poco", "R3", ()),
    ("AZ-080", "LEDGER-HOUND", "Read-only personal expense/ledger anomaly auditor", "poco", "R4", ()),
    ("AZ-081", "SPECTRUM-EYE", "RF/Wi-Fi local spectrum and channel quality observer", "poco", "R2", ()),
    ("AZ-082", "CHRONO-TRACE", "Causal timeline reconstructor across audit events", "poco", "R1", ()),
    ("AZ-083", "DISSECTOR", "Binary/APK/log structural inspector (read-only)", "poco", "R2", ()),
    ("AZ-084", "WIRE-SNIFFER", "Local interface packet/header metadata auditor (gated)", "poco", "R4", ()),
    ("AZ-085", "PIXEL-PROBE", "UI layout and visual regression frame inspector", "both", "R1", ()),
    ("AZ-086", "SYNTH-BRIDGE", "Cross-protocol schema adapter and normalizer", "poco", "R1", ()),
    ("AZ-087", "HIVE-MIND", "Coordinated multi-agent DAG consensus tracker", "poco", "R2", ()),
    ("AZ-088", "PUPPETEER-X", "Lavender touch/voice/Filament UI automation & choreography driver", "lavender", "R2", ()),
    ("AZ-089", "WARGAME", "Red-vs-Blue resilience drill simulator", "poco", "R2", ()),
    ("AZ-090", "GENESIS-FORGE", "New skill/agent template scaffolder (Sentinel-gated)", "poco", "R4", ()),
    ("AZ-091", "CASSANDRA", "Monte-Carlo mission risk and failure-mode forecaster", "poco", "R1", ()),
    ("AZ-092", "AXIOM-PRIME", "Core constitutional invariant verifier", "poco", "R2", ()),
    ("AZ-093", "OMNISCIENCE", "Unified cross-vault semantic search aggregator", "poco", "R2", ()),
    ("AZ-094", "SOVEREIGN-COMMAND", "POCO operator command-line and escalation authority", "poco", "R4", ()),
    ("AZ-095", "MIRROR-MIND", "Self-reflection and decision-shadowing auditor", "poco", "R1", ()),
    ("AZ-096", "SYMBIOTE", "POCO-Lavender adaptive workload balancer", "both", "R1", ()),
    ("AZ-097", "OCULUS-LIVE", "Real-time camera/visual context feed processor (opt-in)", "both", "R3", ()),
    ("AZ-098", "LABYRINTH", "Multi-hop dependency and deadlock resolver", "poco", "R1", ()),
    ("AZ-099", "ARCHITECTON", "System topology and schema integrity guardian", "poco", "R2", ()),
    ("AZ-100", "REPO-SCOUT", "GitHub open-source repository evaluator", "poco", "R1", ()),
    ("AZ-101", "AUTO-INSTALLER", "Checksum-verified dependency installer (Sentinel-gated)", "poco", "R4", ()),
    ("AZ-102", "MCP-WEAVER", "MCP tool binding and capability composer", "poco", "R3", ()),
    ("AZ-103", "CODEACT-X", "Sandboxed Python/Kotlin code action executor", "poco", "R4", ()),
    ("AZ-104", "BROWSER-USE-X", "Allowlisted headless web action runner", "poco", "R3", ()),
    ("AZ-105", "OSINT-ARMORY", "Lawful public OSINT toolset coordinator", "poco", "R3", ()),
    ("AZ-106", "WORLDVIEW-3D", "Lavender touch/voice/Filament 3D spatial scene & habitat director", "lavender", "R1", ()),
    ("AZ-107", "HERMES-MEMORY", "Cross-session episodic memory compactor", "poco", "R1", ()),
    ("AZ-108", "AEONIX-PRIME", "Heavy workstation/Exocortex RPC offload coordinator", "poco", "R3", ("AEONIX_PRIME",)),
    ("AZ-109", "OVERLORD", "Fleet DAG orchestrator coordinating AZ-002..AZ-111", "poco", "R2", ()),
    ("AZ-110", "EMPATH-PULSE", "Affective cadence, stress-awareness, and AADYA empathy modulator", "both", "R1", ()),
    ("AZ-111", "CONCIERGE-FLOW", "Proactive daily routine, briefing, and spatial zone concierge", "both", "R1", ()),
]

AGENT_REGISTRY: Dict[str, Dict[str, Any]] = {
    row[0]: {
        "agent_id": row[0],
        "name": row[1],
        "role": row[2],
        "surface": row[3],
        "risk_tier": row[4],
        "aliases": list(row[5]),
    }
    for row in _CANONICAL_ROWS
}


def get_agent(agent_id: str) -> Optional[Dict[str, Any]]:
    """Return canonical agent metadata by AZ-xxx ID (case-insensitive)."""
    if not agent_id:
        return None
    return AGENT_REGISTRY.get(agent_id.strip().upper())


def list_agents(surface: Optional[str] = None) -> List[Dict[str, Any]]:
    """Return ordered list of all 111 agents, optionally filtered by surface."""
    agents = [AGENT_REGISTRY[f"AZ-{i:03d}"] for i in range(1, 112)]
    if surface:
        target = surface.strip().lower()
        return [a for a in agents if a["surface"] == target or a["surface"] == "both"]
    return agents


def search_agents(query: str) -> List[Dict[str, Any]]:
    """Case-insensitive substring search across agent_id, name, role, and aliases."""
    q = (query or "").strip().lower()
    if not q:
        return list_agents()
    results = []
    for agent in list_agents():
        haystack = " ".join(
            [agent["agent_id"], agent["name"], agent["role"], *agent["aliases"]]
        ).lower()
        if q in haystack:
            results.append(agent)
    return results
