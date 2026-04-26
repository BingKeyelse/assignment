"""
llm_service.py — LangChain + Ollama integration for the Skill Graph System.

Pipeline:
  Stage 1 — Intent Parsing:
      User query → LLM (JSON prompt) → { intent_type, target_role_id, ... }
      Fallback: simple keyword matching if Ollama unreachable.

  Stage 2 — Response (streaming):
      Graph result → LLM → streamed friendly NL text (generator)

Both stages use the same ChatOllama LLM instance.
"""

import json
from typing import List, Optional, Generator
from graph_manager import SkillGraph
from utils import get_name

# ---------------------------------------------------------------------------
# LangChain imports
# ---------------------------------------------------------------------------
try:
    from langchain_ollama import ChatOllama
    from langchain_core.messages import HumanMessage, SystemMessage
    _LANGCHAIN_AVAILABLE = True
except ImportError:
    _LANGCHAIN_AVAILABLE = False

_ECONOMIES = ["Digital", "Care", "Green"]


# ---------------------------------------------------------------------------
# Stage 1 — Intent parsing
# ---------------------------------------------------------------------------

def _make_intent_prompt(user_query: str, sg: SkillGraph) -> str:
    roles = "\n".join(f"  {r['id']}: {r['name']}" for r in sg.all_roles())
    skills = "\n".join(f"  {s['id']}: {s['name']}" for s in sg.all_skills())
    return f"""You are a career advisor AI. Extract intent from the user's query.

Respond ONLY with valid JSON (no explanation, no markdown). Example:
{{"intent_type":"learning_path","target_role_id":"ROL-01","current_skill_ids":["SKL-01"],"economy_source":null,"economy_target":null}}

intent_type must be one of:
  learning_path, gap_analysis, transferable_skills,
  role_requirements, course_recommendations, general

Valid Job Roles:
{roles}

Valid Skill IDs:
{skills}

Economies: Digital, Care, Green

User query: {user_query}"""


def _parse_intent_with_llm(llm, user_query: str, sg: SkillGraph) -> Optional[dict]:
    """Call LLM to get intent JSON. Returns dict or None on failure."""
    try:
        prompt = _make_intent_prompt(user_query, sg)
        response = llm.invoke([HumanMessage(content=prompt)])
        text = response.content.strip()
        # Extract the JSON block (sometimes model adds extra text)
        start = text.find("{")
        end = text.rfind("}") + 1
        if start >= 0 and end > start:
            return json.loads(text[start:end])
    except Exception:
        pass
    return None


# ---------------------------------------------------------------------------
# Fallback — simple keyword matching (Ollama offline only)
# ---------------------------------------------------------------------------

_INTENT_KEYWORDS = {
    "learning_path":          ["path", "fastest", "become", "steps", "roadmap", "journey"],
    "gap_analysis":           ["gap", "missing", "lack", "transition", "switch"],
    "transferable_skills":    ["transfer", "transferable", "between", "overlap"],
    "role_requirements":      ["skills", "need", "require", "necessary"],
    "course_recommendations": ["course", "courses", "learn", "training", "recommend"],
}


def _fallback_intent(user_query: str, sg: SkillGraph) -> dict:
    q = user_query.lower()
    intent = "general"
    for itype, kws in _INTENT_KEYWORDS.items():
        if any(k in q for k in kws):
            intent = itype
            break

    # Simple role substring matching
    role_id = None
    for role in sg.all_roles():
        if any(w in q for w in role["name"].lower().split() if len(w) > 3):
            role_id = role["id"]
            break

    # Simple skill matching
    skill_ids = [
        s["id"] for s in sg.all_skills()
        if any(w in q for w in s["name"].lower().split() if len(w) > 4)
    ]

    economies = [e for e in _ECONOMIES if e.lower() in q]
    return {
        "intent_type":       intent,
        "target_role_id":    role_id,
        "current_skill_ids": skill_ids[:3],
        "economy_source":    economies[0] if len(economies) > 0 else "Digital",
        "economy_target":    economies[1] if len(economies) > 1 else "Green",
    }


# ---------------------------------------------------------------------------
# Graph result formatters
# ---------------------------------------------------------------------------

def _fmt_role_requirements(res: dict) -> str:
    role = res.get("role_name", "?")
    skills = res.get("required_skills", [])
    core = [s for s in skills if s["importance"] == "Core"]
    supp = [s for s in skills if s["importance"] == "Supporting"]
    lines = [f"## 🎯 Skills for: {role}\n", "### Core Skills"]
    for s in core:
        lines.append(f"  • **{s['name']}** _{s['difficulty']}_")
    lines.append("\n### Supporting Skills")
    for s in supp:
        lines.append(f"  • {s['name']} _{s['difficulty']}_")
    return "\n".join(lines)


def _fmt_learning_path(res: dict, lookups: dict) -> str:
    role = res.get("role_name", "?")
    path = res.get("ordered_path", [])
    have = res.get("already_have", [])
    icons = {"Foundation": "🟢", "Intermediate": "🟡", "Advanced": "🔴"}
    lines = [f"## 🗺️ Learning Path → {role}\n"]
    if have:
        names = [get_name(lookups, "skill", s) for s in have]
        lines.append(f"✅ **Already have:** {', '.join(names)}\n")
    if not path:
        lines.append("🎉 You already have all required skills!")
    else:
        lines.append("**Recommended learning order:**")
        for i, sk in enumerate(path, 1):
            lines.append(f"  {i}. {icons.get(sk['difficulty'],'⚪')} **{sk['name']}** _{sk['difficulty']}_")
    return "\n".join(lines)


def _fmt_gap_analysis(res: dict) -> str:
    role = res.get("role_name", "?")
    gaps = res.get("gaps", [])
    total = res.get("total_hours", 0)
    lines = [f"## 🔍 Gap Analysis → {role}\n"]
    if not gaps:
        lines.append("🎉 No skill gaps — you're ready!")
        return "\n".join(lines)
    for g in gaps:
        badge = "🔴 Core" if g["importance"] == "Core" else "🔵 Supporting"
        lines.append(f"### {badge}: {g['skill_name']} _{g['difficulty']}_")
        for c in g["courses"]:
            sfc = "✅" if c["sfc_funded"] else ""
            lines.append(f"  📚 {c['name']} — {c['provider']} | {c['hours']}h {sfc}")
        if not g["courses"]:
            lines.append("  _(no courses in dataset)_")
        lines.append("")
    lines.append(f"**Total estimated training: {total}h**")
    return "\n".join(lines)


def _fmt_transferable(res: dict) -> str:
    ea = res.get("economy_a", "")
    eb = res.get("economy_b", "")
    high = res.get("high_transferability_from_a", [])
    overlap = res.get("overlapping_skills", [])
    lines = [f"## 🔄 Transferable Skills: {ea} → {eb}\n",
             f"### High-Transferability from {ea}"]
    for s in high:
        lines.append(f"  • **{s['name']}** _{s['difficulty']}_")
    if not high:
        lines.append("  _(none)_")
    lines.append("\n### Overlapping Skills (in both economies)")
    for s in overlap:
        lines.append(f"  • {s['name']}")
    if not overlap:
        lines.append("  _(none)_")
    return "\n".join(lines)


def _fmt_courses(skill_id: str, courses: list) -> str:
    lines = ["## 📚 Recommended Courses\n"]
    for c in courses:
        sfc = "✅ SFC Funded" if c["sfc_funded"] else ""
        lines.append(f"  • **{c['name']}** — {c['provider']} | {c['hours']}h {sfc}")
    if not courses:
        lines.append("  _(no courses found)_")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Stage 2 — Streaming response polish
# ---------------------------------------------------------------------------

_POLISH_SYSTEM = (
    "You are a warm and encouraging career advisor for Singapore's SkillsFuture platform. "
    "Rewrite the structured data below into a clear, friendly advisory message. "
    "Preserve all names, IDs, and hours exactly. Respond in the same language the user used."
)


def stream_response(
    user_query: str,
    sg: SkillGraph,
    base_url: str = "http://192.168.1.25:11434",
    model: str = "gemma3:12b",
    use_llm: bool = True,
) -> Generator[str, None, None]:
    """
    Generator that yields text chunks for Streamlit st.write_stream().

    Stage 1: Parse intent (LLM JSON or keyword fallback).
    Stage 2: Stream polished response token-by-token.
    """
    from utils import build_lookup
    lookups = sg.lookups if hasattr(sg, "lookups") else build_lookup(sg.data)

    # ── Stage 1: intent parsing ──────────────────────────────────────────
    llm = None
    intent_data = None

    if use_llm and _LANGCHAIN_AVAILABLE:
        try:
            llm = ChatOllama(model=model, base_url=base_url, temperature=0)
            intent_data = _parse_intent_with_llm(llm, user_query, sg)
        except Exception:
            llm = None  # will stream plain text from fallback

    if intent_data is None:
        intent_data = _fallback_intent(user_query, sg)

    intent         = intent_data.get("intent_type", "general")
    role_id        = intent_data.get("target_role_id")
    current_skills = intent_data.get("current_skill_ids") or []
    eco_src        = intent_data.get("economy_source") or "Digital"
    eco_tgt        = intent_data.get("economy_target") or "Green"

    # ── Execute graph query ──────────────────────────────────────────────
    if intent == "role_requirements":
        plain = (
            _fmt_role_requirements(sg.get_role_requirements(role_id))
            if role_id
            else "Please specify a role. E.g. 'What skills does a Data Scientist need?'"
        )
    elif intent == "learning_path":
        plain = (
            _fmt_learning_path(sg.compute_learning_path(current_skills, role_id), lookups)
            if role_id
            else "Please specify a target role. E.g. 'How to become an AI Engineer?'"
        )
    elif intent == "gap_analysis":
        plain = (
            _fmt_gap_analysis(sg.gap_analysis(current_skills, role_id))
            if role_id
            else "Please specify a target role for gap analysis."
        )
    elif intent == "transferable_skills":
        plain = _fmt_transferable(sg.transferable_skills(eco_src, eco_tgt))
    elif intent == "course_recommendations":
        all_courses, seen = [], set()
        for sid in current_skills:
            for c in sg.courses_for_skill(sid):
                if c["id"] not in seen:
                    seen.add(c["id"])
                    all_courses.append(c)
        if not all_courses and role_id:
            for g in sg.gap_analysis([], role_id)["gaps"]:
                for c in g["courses"]:
                    if c["id"] not in seen:
                        seen.add(c["id"])
                        all_courses.append(c)
        plain = _fmt_courses(current_skills[0] if current_skills else "", all_courses)
    else:
        plain = (
            _fmt_role_requirements(sg.get_role_requirements(role_id))
            if role_id
            else (
                "I can help with:\n"
                "• **Skills for a role** — 'What skills does a Data Scientist need?'\n"
                "• **Learning path** — 'Path to AI Engineer knowing Python'\n"
                "• **Gap analysis** — 'What gaps do I have for Sustainability Consultant?'\n"
                "• **Transferable skills** — 'Skills from Digital to Green economy'\n"
                "• **Courses** — 'What courses teach Machine Learning?'"
            )
        )

    # ── Stage 2: stream polished response ───────────────────────────────
    if use_llm and llm is not None:
        try:
            prompt = f"[Career Data]\n{plain}\n\n[Task] {user_query}\n\nRewrite as a friendly advisor message."
            for chunk in llm.stream([
                SystemMessage(content=_POLISH_SYSTEM),
                HumanMessage(content=prompt),
            ]):
                yield chunk.content
            return
        except Exception:
            pass

    # Fallback: yield plain text directly (no LLM)
    yield plain


# ---------------------------------------------------------------------------
# Backward-compatible non-streaming API (used by test scripts)
# ---------------------------------------------------------------------------

def parse_query(
    user_query: str,
    sg: SkillGraph,
    base_url: str = "http://192.168.1.25:11434",
    model: str = "gemma3:12b",
    use_llm: bool = True,
) -> str:
    """Non-streaming version — collects all chunks and returns full string."""
    return "".join(stream_response(user_query, sg, base_url, model, use_llm))
