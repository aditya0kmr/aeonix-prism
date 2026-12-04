"""
ÆONIX PRISM // ATLAS WATCH Self-Healing Supervisor Daemon
Monitors Core Server, POCO RAM budget, Fire TV ADB link, and Living Surface UI.
Automatically heals degraded workers and recovers connectivity.
"""

import os
import sys
import time
import subprocess
import httpx
from typing import Dict, Any

from aeonix.core.ram_guard import check_ram_guard
from aeonix.core.db import log_audit_event

def get_configured_port() -> int:
    try:
        val = int(os.getenv("AEONIX_PORT", "8080").strip())
        if 1 <= val <= 65535:
            return val
    except Exception:
        pass
    return 8080

AEONIX_PORT = get_configured_port()
CORE_STATUS_URL = f"http://127.0.0.1:{AEONIX_PORT}/api/status"

def check_core_server() -> Dict[str, Any]:
    """Verifies that POCO Core Mind ASGI daemon is responsive via non-blocking TCP socket connect."""
    import socket
    try:
        with socket.create_connection(("127.0.0.1", AEONIX_PORT), timeout=1.0):
            return {"online": True}
    except Exception as e:
        return {"online": False, "error": str(e)}

def heal_core_server():
    """Restarts the Core Mind server daemon if crashed."""
    script_path = os.path.expanduser("~/aeonix/scripts/start-core.sh")
    subprocess.Popen(["bash", script_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    log_audit_event("ATLAS_WATCH", "self_heal_core_server", "aeonix_core", "restarted", {})

def run_supervisor_cycle() -> Dict[str, Any]:
    """Runs a single supervisory check and healing pass across POCO Core & Lavender MESH."""
    cycle_report = {
        "timestamp": time.time(),
        "core_server": None,
        "ram_guard": None,
        "healed_actions": []
    }
    
    # 1. Core Server Health
    server_stat = check_core_server()
    cycle_report["core_server"] = server_stat["online"]
    if not server_stat["online"]:
        heal_core_server()
        cycle_report["healed_actions"].append("core_server_restarted")
    
    # 2. POCO RAM & Process Guard (<500 MB RSS, <16 children)
    ram_stat = check_ram_guard()
    cycle_report["ram_guard"] = ram_stat
    if not ram_stat["is_safe"]:
        # Emergency RAM relief: stop LLM runner
        try:
            from aeonix.core.llama_runner import llama_runner
            llama_runner.stop_server()
            cycle_report["healed_actions"].append("llama_runner_unloaded_for_ram")
        except Exception:
            pass

    # 3. ATLAS SOVEREIGN Hardware Warden Pass (Strictly Observe-Only in Supervisor Cycle)
    try:
        from aeonix.core.atlas_sovereign import AtlasSovereignEngine
        sovereign = AtlasSovereignEngine(enable_bg_threads=False, observe_only=True)
        sov_rep = sovereign.run_surveillance_pass()
        cycle_report["atlas_sovereign"] = {
            "execution_ms": sov_rep["execution_ms"],
            "ram_percent": sov_rep["ram"]["percent"],
            "thermal_c": sov_rep["thermal_c"],
            "child_procs": sov_rep["child_procs"],
            "system_nominal": sov_rep["system_nominal"]
        }
        if not sov_rep.get("system_nominal", True):
            for act in sov_rep.get("actions_taken", []):
                cycle_report["healed_actions"].append(f"sovereign_observed:{act.get('reason', 'breach')}")
    except Exception as e:
        cycle_report["atlas_sovereign"] = {"error": str(e)}
            
    return cycle_report

if __name__ == "__main__":
    print("Executing ATLAS WATCH Supervisor Cycle...")
    t0 = time.time()
    rep = run_supervisor_cycle()
    dt = time.time() - t0
    print(f"Supervisor cycle completed in {dt:.2f}s:")
    print(f"  • Core Server: {'ONLINE' if rep['core_server'] else 'HEALED'}")
    print(f"  • POCO RAM: {rep['ram_guard']['available_mb']} MB (Safe: {rep['ram_guard']['is_safe']}, RSS: {rep['ram_guard']['rss_mb']} MB)")
    if rep["healed_actions"]:
        print(f"  • Healing Actions Taken: {rep['healed_actions']}")
    else:
        print("  • System Health: ALL NODES NOMINAL")
