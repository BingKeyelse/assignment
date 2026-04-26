"""
utils.py — Data loading and lookup helpers for the Skill Graph System.
"""

import json
from pathlib import Path


def load_dataset(path: str = "skillsfuture_dataset.json") -> dict:
    """Load and return the SkillsFuture dataset from JSON."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Dataset not found at: {path}")
    with open(p, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data


def build_lookup(data: dict) -> dict:
    """Build ID → record lookup tables for all entity types."""
    lookups = {
        "sector": {s["id"]: s for s in data["sectors"]},
        "track":  {t["id"]: t for t in data["skill_tracks"]},
        "skill":  {s["id"]: s for s in data["skills"]},
        "role":   {r["id"]: r for r in data["job_roles"]},
        "course": {c["id"]: c for c in data["courses"]},
    }
    return lookups


def get_name(lookups: dict, entity_type: str, entity_id: str) -> str:
    """Return human-readable name for any entity by type and ID."""
    record = lookups.get(entity_type, {}).get(entity_id)
    if record:
        return record.get("name", entity_id)
    return entity_id


def format_skill_list(skill_ids: list, lookups: dict) -> str:
    """Format a list of skill IDs as a readable bullet list."""
    lines = []
    for sid in skill_ids:
        name = get_name(lookups, "skill", sid)
        skill = lookups["skill"].get(sid, {})
        diff = skill.get("difficulty", "")
        lines.append(f"  • {name} ({diff})" if diff else f"  • {name}")
    return "\n".join(lines) if lines else "  (none)"


def format_course_list(course_ids: list, lookups: dict) -> str:
    """Format a list of course IDs as a readable bullet list."""
    lines = []
    for cid in course_ids:
        course = lookups["course"].get(cid, {})
        name     = course.get("name", cid)
        provider = course.get("provider", "")
        hours    = course.get("duration_hours", "")
        sfc      = "✅ SFC Funded" if course.get("sfc_funded") else ""
        parts    = [p for p in [provider, f"{hours}h", sfc] if p]
        detail   = " | ".join(parts)
        lines.append(f"  • {name} — {detail}" if detail else f"  • {name}")
    return "\n".join(lines) if lines else "  (none)"

if __name__ == "__main__":
    data = load_dataset()
    for key in data:
        print(key)
    # lookups = build_lookup(data)
    # print(format_skill_list(['SKL-02','SKL-51','SKL-20'], lookups))
    # print(format_course_list(['COR-01','COR-02','COR-03'], lookups))    
