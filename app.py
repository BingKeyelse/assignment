"""
app.py — Streamlit entry point for the Mini Skill & Competency Graph System.
Two tabs:
  1. 💬 Chat     — NL query interface powered by LangChain + Ollama
  2. 🕸️ Graph    — Interactive Pyvis graph visualisation
"""

import os
import json
import tempfile
import streamlit as st
from pathlib import Path

# ------------------------------------------------------------------
# Page config (must be first Streamlit call)
# ------------------------------------------------------------------
st.set_page_config(
    page_title="SkillsFuture Graph System",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------------
# Custom CSS
# ------------------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* Main background */
.stApp {
    background: linear-gradient(135deg, #0f0c29, #302b63, #24243e);
    color: #e8e8f0;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: rgba(15, 12, 41, 0.95);
    border-right: 1px solid rgba(255,255,255,0.08);
}

/* Chat message bubbles */
.user-bubble {
    background: linear-gradient(135deg, #667eea, #764ba2);
    color: white;
    padding: 12px 18px;
    border-radius: 18px 18px 4px 18px;
    margin: 8px 0;
    max-width: 80%;
    margin-left: auto;
    box-shadow: 0 4px 15px rgba(102,126,234,0.3);
}

.bot-bubble {
    background: rgba(255,255,255,0.07);
    border: 1px solid rgba(255,255,255,0.12);
    color: #e8e8f0;
    padding: 14px 20px;
    border-radius: 4px 18px 18px 18px;
    margin: 8px 0;
    max-width: 90%;
    backdrop-filter: blur(10px);
}

/* Metric cards */
.metric-card {
    background: rgba(255,255,255,0.06);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 12px;
    padding: 16px 20px;
    text-align: center;
    backdrop-filter: blur(5px);
}

.metric-card .value {
    font-size: 2rem;
    font-weight: 700;
    background: linear-gradient(135deg, #667eea, #a78bfa);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.metric-card .label {
    font-size: 0.8rem;
    color: #a0a0b8;
    margin-top: 4px;
}

/* Section headers */
.section-header {
    font-size: 1.3rem;
    font-weight: 600;
    color: #c4b5fd;
    margin: 20px 0 10px 0;
    padding-bottom: 8px;
    border-bottom: 1px solid rgba(196,181,253,0.2);
}

/* Profile card */
.profile-card {
    background: linear-gradient(135deg, rgba(102,126,234,0.15), rgba(167,139,250,0.1));
    border: 1px solid rgba(102,126,234,0.3);
    border-radius: 12px;
    padding: 16px 20px;
    margin: 10px 0;
}

/* Tab styling */
.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    background: rgba(255,255,255,0.03);
    padding: 8px;
    border-radius: 12px;
}

.stTabs [data-baseweb="tab"] {
    padding: 10px 24px;
    border-radius: 8px;
    color: #a0a0b8;
    font-weight: 500;
}

.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, #667eea, #764ba2) !important;
    color: white !important;
}

/* Input box */
.stTextInput input, .stSelectbox select {
    background: rgba(255,255,255,0.06) !important;
    border: 1px solid rgba(255,255,255,0.15) !important;
    color: #e8e8f0 !important;
    border-radius: 10px !important;
}

/* Buttons */
.stButton > button {
    background: linear-gradient(135deg, #667eea, #764ba2);
    color: white;
    border: none;
    border-radius: 10px;
    font-weight: 600;
    padding: 10px 24px;
    transition: all 0.2s ease;
}
.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 25px rgba(102,126,234,0.4);
}

/* Gap card */
.gap-core {
    border-left: 4px solid #f87171;
    padding-left: 12px;
    margin: 8px 0;
}
.gap-supporting {
    border-left: 4px solid #60a5fa;
    padding-left: 12px;
    margin: 8px 0;
}

/* Status badge */
.badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 0.75rem;
    font-weight: 600;
    margin: 2px;
}
.badge-core { background: rgba(248,113,113,0.2); color: #f87171; border: 1px solid #f87171; }
.badge-supporting { background: rgba(96,165,250,0.2); color: #60a5fa; border: 1px solid #60a5fa; }
.badge-sfc { background: rgba(52,211,153,0.2); color: #34d399; border: 1px solid #34d399; }
.badge-foundation { background: rgba(167,243,208,0.15); color: #6ee7b7; }
.badge-intermediate { background: rgba(253,230,138,0.15); color: #fbbf24; }
.badge-advanced { background: rgba(252,165,165,0.15); color: #f87171; }
</style>
""", unsafe_allow_html=True)

# ------------------------------------------------------------------
# Load graph (cached)
# ------------------------------------------------------------------
@st.cache_resource
def load_graph():
    from utils import load_dataset
    from graph_manager import SkillGraph
    data = load_dataset(
        str(Path(__file__).parent / "skillsfuture_dataset.json")
    )
    sg = SkillGraph(data)
    return sg, data


# ------------------------------------------------------------------
# Sidebar
# ------------------------------------------------------------------
with st.sidebar:
    st.markdown("""
    <div style='text-align:center; padding: 20px 0;'>
        <div style='font-size:2.5rem;'>🧠</div>
        <div style='font-size:1.1rem; font-weight:700; color:#c4b5fd;'>SkillsFuture</div>
        <div style='font-size:0.85rem; color:#6b7280;'>Competency Graph System</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### ⚙️ Ollama Settings")
    ollama_url = st.text_input(
        "Ollama Server URL",
        value=st.session_state.get("ollama_url", "http://192.168.1.25:11434"),
        placeholder="http://your-server:11434",
        key="ollama_url_input",
        help="URL of your self-hosted Ollama instance",
    )
    ollama_model = st.text_input(
        "Model",
        value=st.session_state.get("ollama_model", "gemma3:12b"),
        key="ollama_model_input",
        help="E.g. llama3, mistral, gemma3",
    )
    use_llm = st.toggle("Enable LLM Polish", value=True,
                        help="Wraps graph output through LLM for natural language. Disable for instant plain results.")

    st.markdown("---")
    st.markdown("### 👤 Sample Learner Profiles")

    profiles = {
        "LP-01 — Alex (Career Switcher)": {
            "name": "Alex",
            "current_skills": ["SKL-02", "SKL-51", "SKL-20"],
            "target_role": "ROL-01",
            "desc": "Marketing → Data Scientist",
        },
        "LP-02 — Priya (Upskilling)": {
            "name": "Priya",
            "current_skills": ["SKL-01", "SKL-03", "SKL-17", "SKL-18", "SKL-19"],
            "target_role": "ROL-02",
            "desc": "Developer → AI/ML Engineer",
        },
        "LP-03 — Wei Ming (Cross-Sector)": {
            "name": "Wei Ming",
            "current_skills": ["SKL-02", "SKL-03", "SKL-27", "SKL-29"],
            "target_role": "ROL-16",
            "desc": "Healthcare Analyst → Sustainability Consultant",
        },
    }

    selected_profile = st.selectbox("Load Profile", ["(none)"] + list(profiles.keys()))

    if selected_profile != "(none)":
        p = profiles[selected_profile]
        st.session_state["active_profile"] = p
        st.markdown(f"""
        <div class='profile-card'>
            <b>{p['name']}</b><br>
            <span style='color:#a0a0b8; font-size:0.85rem;'>{p['desc']}</span>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### 💡 Sample Queries")
    sample_queries = [
        "What skills does a Data Scientist need?",
        "I know Python and SQL. Fastest path to AI Engineer?",
        "Which skills transfer between Digital and Green economies?",
        "I'm a healthcare analyst. Gap analysis for Sustainability Consultant?",
        "What courses teach Machine Learning?",
    ]
    for q in sample_queries:
        if st.button(q, key=f"sq_{q[:20]}"):
            st.session_state["prefill_query"] = q


# ------------------------------------------------------------------
# Load data
# ------------------------------------------------------------------
sg, data = load_graph()

# ------------------------------------------------------------------
# Header
# ------------------------------------------------------------------
st.markdown("""
<div style='text-align:center; padding: 30px 0 20px 0;'>
    <h1 style='font-size:2.2rem; font-weight:700; 
       background:linear-gradient(135deg,#667eea,#a78bfa,#f472b6);
       -webkit-background-clip:text; -webkit-text-fill-color:transparent;
       margin:0;'>
        Mini Skill & Competency Graph System
    </h1>
    <p style='color:#6b7280; margin-top:6px;'>
        Powered by SkillsFuture Dataset • NetworkX • LangChain • Ollama
    </p>
</div>
""", unsafe_allow_html=True)

# Stats row
g = sg.graph
col1, col2, col3, col4, col5 = st.columns(5)
stats = [
    (g.number_of_nodes(), "Total Nodes"),
    (g.number_of_edges(), "Total Edges"),
    (len(data["sectors"]), "Sectors"),
    (len(data["skills"]), "Skills"),
    (len(data["courses"]), "Courses"),
]
for col, (val, label) in zip([col1, col2, col3, col4, col5], stats):
    with col:
        st.markdown(f"""
        <div class='metric-card'>
            <div class='value'>{val}</div>
            <div class='label'>{label}</div>
        </div>""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ------------------------------------------------------------------
# Tabs
# ------------------------------------------------------------------
tab_chat, tab_graph, tab_gap = st.tabs(["💬 Chat", "🕸️ Graph Explorer", "🔍 Gap Analysis"])


# ================================================================
# TAB 1: Chat
# ================================================================
with tab_chat:
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Welcome message when empty
    if not st.session_state.messages:
        st.markdown("""
        <div style='text-align:center; padding:60px 20px; color:#4b4b6b;'>
            <div style='font-size:3rem;'>💬</div>
            <p style='font-size:1rem;'>
                Ask about skills, learning paths, career transitions, or SkillsFuture courses.<br>
                Try a <b>Sample Query</b> from the sidebar to get started.
            </p>
        </div>
        """, unsafe_allow_html=True)

    # Render previous messages
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Input: check for sidebar prefill first
    prefill = st.session_state.pop("prefill_query", "")
    user_input = st.chat_input(
        "Ask anything about skills, paths, or courses…",
        key="chat_input",
    )
    # Allow sidebar sample query buttons to inject a message
    if prefill and not user_input:
        user_input = prefill

    if user_input:
        # Show user message immediately
        with st.chat_message("user"):
            st.markdown(user_input)
        st.session_state.messages.append({"role": "user", "content": user_input})

        # Stream assistant response
        with st.chat_message("assistant"):
            from llm_service import stream_response
            safe_url = ollama_url.split("/api/")[0].strip("/")
            full_answer = st.write_stream(
                stream_response(
                    user_query=user_input,
                    sg=sg,
                    base_url=safe_url,
                    model=ollama_model,
                    use_llm=use_llm,
                )
            )
        st.session_state.messages.append({"role": "assistant", "content": full_answer})
        st.rerun()   # commit history → re-render full conversation cleanly



# ================================================================
# TAB 2: Graph Explorer
# ================================================================
with tab_graph:
    try:
        from pyvis.network import Network

        col_ctrl, col_view = st.columns([1, 3])

        with col_ctrl:
            st.markdown("#### 🎛️ Filters")
            node_types = st.multiselect(
                "Node Types",
                ["Sector", "SkillTrack", "Skill", "JobRole", "Course"],
                default=["Sector", "SkillTrack", "Skill", "JobRole"],
            )
            economies = st.multiselect(
                "Economy",
                ["Digital", "Care", "Green"],
                default=["Digital", "Care", "Green"],
            )
            max_nodes = st.slider("Max nodes to display", 20, 200, 80)

        with col_view:
            # Build filtered subgraph
            node_color_map = {
                "Sector":    "#f59e0b",
                "SkillTrack": "#8b5cf6",
                "Skill":     "#3b82f6",
                "JobRole":   "#10b981",
                "Course":    "#f43f5e",
            }

            net = Network(height="600px", width="100%", directed=True,
                          bgcolor="#13111f", font_color="#e8e8f0")
            net.barnes_hut(gravity=-8000, central_gravity=0.3,
                           spring_length=120, spring_strength=0.04)

            count = 0
            included_nodes = set()
            for nid, attrs in sg.graph.nodes(data=True):
                if count >= max_nodes:
                    break
                ntype = attrs.get("node_type", "")
                if ntype not in node_types:
                    continue
                economy = attrs.get("economy", "")
                if economy and economy not in economies:
                    continue
                color = node_color_map.get(ntype, "#888")
                label = attrs.get("name", nid)
                if len(label) > 25:
                    label = label[:22] + "…"
                title = (
                    f"<b>{attrs.get('name', nid)}</b><br>"
                    f"Type: {ntype}<br>"
                    f"Economy: {economy}<br>"
                    f"Difficulty: {attrs.get('difficulty','')}<br>"
                    f"Transferability: {attrs.get('transferability','')}"
                )
                net.add_node(
                    nid, label=label, title=title,
                    color=color, size=18 if ntype == "Sector" else 12,
                    font={"size": 11, "color": "#e8e8f0"},
                )
                included_nodes.add(nid)
                count += 1

            edge_color_map = {
                "HAS_TRACK":      "#f59e0b",
                "CONTAINS_SKILL": "#8b5cf6",
                "REQUIRED_BY":    "#10b981",
                "PREREQUISITE_OF":"#3b82f6",
                "TEACHES_SKILL":  "#f43f5e",
            }
            for u, v, d in sg.graph.edges(data=True):
                if u in included_nodes and v in included_nodes:
                    rel = d.get("rel", "")
                    net.add_edge(u, v, color=edge_color_map.get(rel, "#555"),
                                 title=rel, arrows="to", width=1.5)

            # Legend
            legend_html = "".join([
                f"<span style='color:{c}; margin-right:12px;'>■ {t}</span>"
                for t, c in node_color_map.items()
                if t in node_types
            ])

            # Save to temp file and display
            with tempfile.NamedTemporaryFile(
                delete=False, suffix=".html", mode="w", encoding="utf-8"
            ) as f:
                net.save_graph(f.name)
                html_content = open(f.name, "r", encoding="utf-8").read()

            st.markdown(
                f"<div style='font-size:0.8rem; margin-bottom:8px;'>{legend_html}</div>",
                unsafe_allow_html=True,
            )
            st.components.v1.html(html_content, height=620, scrolling=False)
            st.caption(f"Showing {count} nodes | Drag to explore | Scroll to zoom")

    except ImportError:
        st.error("Pyvis not installed. Run `pip install pyvis` to enable the graph view.")


# ================================================================
# TAB 3: Gap Analysis (Visual)
# ================================================================
with tab_gap:
    st.markdown("#### 🔍 Visual Gap Analysis")

    roles_list = sg.all_roles()
    role_options = {f"{r['name']} ({r['economy']})": r["id"] for r in roles_list}
    skills_list = sg.all_skills()
    skill_options = {s["name"]: s["id"] for s in skills_list}

    col_L, col_R = st.columns([1, 2])

    with col_L:
        # Pre-fill from sidebar profile
        ap = st.session_state.get("active_profile")
        default_role_key = None
        if ap:
            for k, v in role_options.items():
                if v == ap["target_role"]:
                    default_role_key = k
                    break

        selected_role_label = st.selectbox(
            "Target Role",
            list(role_options.keys()),
            index=list(role_options.keys()).index(default_role_key)
            if default_role_key else 0,
        )
        target_role_id = role_options[selected_role_label]

        default_skills = []
        if ap:
            default_skills = [
                n for n, i in skill_options.items() if i in ap["current_skills"]
            ]

        current_skill_names = st.multiselect(
            "Your Current Skills",
            list(skill_options.keys()),
            default=default_skills,
        )
        current_skill_ids = [skill_options[n] for n in current_skill_names]

        run_gap = st.button("🚀 Run Analysis", use_container_width=True)

    with col_R:
        if run_gap or (ap and "gap_result" not in st.session_state):
            if ap and not run_gap:
                current_skill_ids = ap["current_skills"]
                target_role_id = ap["target_role"]

            result = sg.gap_analysis(current_skill_ids, target_role_id)
            st.session_state["gap_result"] = result

        if "gap_result" in st.session_state:
            res = st.session_state["gap_result"]
            role_name = res.get("role_name", "")
            gaps = res.get("gaps", [])
            total_hours = res.get("total_hours", 0)

            st.markdown(f"### Gap Analysis: **{role_name}**")
            if not gaps:
                st.success("🎉 You have all the required skills for this role!")
            else:
                st.markdown(
                    f"**{len(gaps)} skill gap(s)** identified | "
                    f"**~{total_hours}h** of recommended training"
                )
                for g in gaps:
                    badge_cls = "gap-core" if g["importance"] == "Core" else "gap-supporting"
                    imp_badge = (
                        "<span class='badge badge-core'>Core</span>"
                        if g["importance"] == "Core"
                        else "<span class='badge badge-supporting'>Supporting</span>"
                    )
                    diff_badge_cls = {
                        "Foundation": "badge-foundation",
                        "Intermediate": "badge-intermediate",
                        "Advanced": "badge-advanced",
                    }.get(g["difficulty"], "")
                    diff_badge = f"<span class='badge {diff_badge_cls}'>{g['difficulty']}</span>"

                    with st.expander(
                        f"{g['skill_name']}  {'🔴' if g['importance'] == 'Core' else '🔵'}",
                        expanded=g["importance"] == "Core",
                    ):
                        st.markdown(
                            f"{imp_badge} {diff_badge}", unsafe_allow_html=True
                        )
                        if g["courses"]:
                            for c in g["courses"]:
                                sfc = "<span class='badge badge-sfc'>✅ SFC Funded</span>" if c["sfc_funded"] else ""
                                st.markdown(
                                    f"📚 **{c['name']}** — {c['provider']} | "
                                    f"{c['hours']}h {sfc}",
                                    unsafe_allow_html=True,
                                )
                        else:
                            st.caption("No courses in dataset for this skill.")
        else:
            st.info("Select a role and your current skills, then click **Run Analysis**.")
