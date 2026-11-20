"""
ÆONIX PRISM // Skills & GitHub Repositories Unified Registry
Indexes all local skills, plugins, and connected GitHub repositories,
and maps capabilities to the 109 Sovereign Agents (AZ-001 - AZ-109).
Zero Cloud Dependencies.
"""

import os
import re
import subprocess
from typing import Dict, Any, List, Optional

HOME = os.path.expanduser("/data/data/com.termux/files/home")

# Primary skill discovery roots
SKILL_ROOTS = [
    os.path.join(HOME, ".agents", "skills"),
    os.path.join(HOME, ".gemini", "config", "plugins", "ui-ux-design-suite", "skills"),
    os.path.join(HOME, ".gemini", "config", "plugins", "gsd-core", "skills"),
    os.path.join(HOME, ".gemini", "config", "plugins", "ponytail", "skills"),
    os.path.join(HOME, ".gemini", "config", "plugins", "ecc", "skills"),
    os.path.join(HOME, ".gemini", "config", "plugins", "superpowers", "skills"),
    os.path.join(HOME, ".gemini", "config", "plugins", "ralph", "skills"),
]

# Tracked GitHub Repositories in the Sovereign Workspace
TRACKED_REPOS = [
    {
        "id": "repo_backend_core",
        "name": "aeonix-prism",
        "path": os.path.join(HOME, "aeonix-prism"),
        "role": "POCO Core Mind & Local Intelligence Hub",
        "owner_agent": "AZ-109 OVERLORD",
    },
    {
        "id": "repo_launcher_glass",
        "name": "aether-launcher",
        "path": os.path.join(HOME, "aether-launcher"),
        "role": "Fire TV Sovereign Glass Terminal",
        "owner_agent": "AZ-001 AADYA",
    },
    {
        "id": "repo_ralph_engine",
        "name": "ralph",
        "path": os.path.join(HOME, ".agents", "ralph"),
        "role": "Autonomous Verification & Iterative Task Loop",
        "owner_agent": "AZ-103 CODEACT-X",
    },
]


def _parse_skill_md(file_path: str) -> Optional[Dict[str, Any]]:
    """Extracts frontmatter and summary from SKILL.md file."""
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read(4096)

        name_match = re.search(r"^name:\s*([^\n\r]+)", content, re.MULTILINE)
        desc_match = re.search(r"^description:\s*(?:>|\|)?\s*\n?([^\n\r]+)", content, re.MULTILINE)

        name = name_match.group(1).strip() if name_match else os.path.basename(os.path.dirname(file_path))
        desc = desc_match.group(1).strip() if desc_match else "Operational agent skill"

        return {
            "name": name,
            "description": desc,
            "path": file_path,
            "category": _categorize_skill(name),
        }
    except Exception:
        return None


def _categorize_skill(name: str) -> str:
    n = name.lower()
    if any(k in n for k in ["ui", "design", "taste", "impeccable", "3d", "animation", "token", "shadcn"]):
        return "UI_UX_DESIGN"
    if any(k in n for k in ["gsd", "phase", "milestone", "plan", "review"]):
        return "GSD_LIFECYCLE"
    if any(k in n for k in ["ponytail", "debt", "gain"]):
        return "PONYTAIL_DISCIPLINE"
    if any(k in n for k in ["rust", "python", "golang", "cpp", "csharp", "kotlin", "node"]):
        return "ENGINEERING_STACK"
    if any(k in n for k in ["security", "audit", "compliance", "hipaa", "auth"]):
        return "DEFENSIVE_SECURITY"
    if any(k in n for k in ["ralph", "codeact", "harness", "loop", "agent"]):
        return "AGENTIC_AUTONOMY"
    return "OPERATIONAL_TOOLS"


class SkillsRegistry:
    def __init__(self):
        self._skills_cache: Optional[Dict[str, Dict[str, Any]]] = None

    def discover_skills(self, refresh: bool = False) -> Dict[str, Dict[str, Any]]:
        """Scans filesystem to discover and index all installed skills."""
        if self._skills_cache is not None and not refresh:
            return self._skills_cache

        discovered: Dict[str, Dict[str, Any]] = {}
        for root_dir in SKILL_ROOTS:
            if not os.path.exists(root_dir):
                continue
            for item in os.listdir(root_dir):
                full_path = os.path.join(root_dir, item)
                skill_md = os.path.join(full_path, "SKILL.md")
                if os.path.isfile(skill_md):
                    parsed = _parse_skill_md(skill_md)
                    if parsed:
                        discovered[parsed["name"]] = parsed

        self._skills_cache = discovered
        return discovered

    def search_skills(self, query: str) -> List[Dict[str, Any]]:
        """Searches skills by keyword or domain."""
        all_skills = self.discover_skills()
        q = query.lower().strip()
        results = []
        for name, data in all_skills.items():
            if q in name.lower() or q in data.get("description", "").lower() or q in data.get("category", "").lower():
                results.append(data)
        return results

    def get_repo_telemetry(self) -> List[Dict[str, Any]]:
        """Inspects all tracked local repositories and returns live Git telemetry."""
        results = []
        for repo in TRACKED_REPOS:
            p = repo["path"]
            entry = {
                "id": repo["id"],
                "name": repo["name"],
                "path": p,
                "role": repo["role"],
                "owner_agent": repo["owner_agent"],
                "exists": os.path.exists(p),
                "is_git": os.path.exists(os.path.join(p, ".git")),
            }
            if entry["is_git"]:
                try:
                    branch = subprocess.check_output(
                        ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                        cwd=p, text=True, stderr=subprocess.DEVNULL
                    ).strip()
                    commit = subprocess.check_output(
                        ["git", "rev-parse", "--short", "HEAD"],
                        cwd=p, text=True, stderr=subprocess.DEVNULL
                    ).strip()
                    status_out = subprocess.check_output(
                        ["git", "status", "--porcelain"],
                        cwd=p, text=True, stderr=subprocess.DEVNULL
                    ).strip()
                    modified_files = len(status_out.splitlines()) if status_out else 0

                    entry["branch"] = branch
                    entry["commit"] = commit
                    entry["modified_files"] = modified_files
                    entry["is_clean"] = (modified_files == 0)
                except Exception as e:
                    entry["git_error"] = str(e)
            results.append(entry)
        return results

    def get_agent_skill_matrix(self) -> Dict[str, Any]:
        """Maps sovereign agent archetypes to their available skills and tools."""
        skills = self.discover_skills()
        by_category: Dict[str, List[str]] = {}
        for sname, sdata in skills.items():
            cat = sdata.get("category", "OPERATIONAL_TOOLS")
            by_category.setdefault(cat, []).append(sname)

        return {
            "total_skills": len(skills),
            "categories": {cat: len(items) for cat, items in by_category.items()},
            "archetype_bindings": {
                "AZ-001 AADYA": by_category.get("UI_UX_DESIGN", []) + ["prd", "brand"],
                "AZ-002 NOEMA": ["knowledge-ops", "iterative-retrieval", "unified-memory"],
                "AZ-003 SENTINEL": by_category.get("DEFENSIVE_SECURITY", []),
                "AZ-100 REPO-SCOUT": ["repo-scan", "api-connector-builder", "skill-scout"],
                "AZ-101 AUTO-INSTALLER": ["terminal-ops", "bun-runtime"],
                "AZ-102 MCP-WEAVER": ["mcp-server-patterns", "mcp-dependency-review"],
                "AZ-103 CODEACT-X": ["python-patterns", "executing-plans", "systematic-debugging"],
                "AZ-106 WORLDVIEW-3D": ["3d-antigravity-expert", "dashboard-builder"],
                "AZ-107 HERMES-MEMORY": ["writing-skills", "hermes-imports"],
                "AZ-108 AEONIX-PRIME": by_category.get("GSD_LIFECYCLE", []),
                "AZ-109 OVERLORD": by_category.get("PONYTAIL_DISCIPLINE", []) + ["cost-tracking", "context-budget"],
            }
        }


# Global singleton instance
skills_registry = SkillsRegistry()
