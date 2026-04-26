from utils import load_dataset
from graph_manager import SkillGraph

# 1. Load JSON
data = load_dataset('skillsfuture_dataset.json')
print('✅ Dataset loaded')
print(f'   Sectors: {len(data["sectors"])}')
print(f'   Tracks: {len(data["skill_tracks"])}')
print(f'   Skills: {len(data["skills"])}')
print(f'   Courses: {len(data["courses"])}')
print(f'   Roles: {len(data["job_roles"])}')

# 2. Build graph
sg = SkillGraph(data)
g = sg.graph
print()
print('✅ Graph built')
print(f'   Total nodes: {g.number_of_nodes()}')
print(f'   Total edges: {g.number_of_edges()}')

# 3. Count nodes by type
from collections import Counter
type_count = Counter(d['node_type'] for _, d in g.nodes(data=True))
print()
print('📊 Node breakdown:')
for ntype, count in sorted(type_count.items()):
    print(f'   {ntype}: {count}')

# 4. Count edges by relationship
rel_count = Counter(d.get('rel','?') for _, _, d in g.edges(data=True))
print()
print('🔗 Edge breakdown:')
for rel, count in sorted(rel_count.items()):
    print(f'   {rel}: {count}')

# 5. Export interactive Pyvis HTML
print()
print('🌐 Generating graph HTML...')
from pyvis.network import Network
import webbrowser, os

NODE_COLORS = {
    "Sector":     "#f59e0b",   # amber
    "SkillTrack": "#8b5cf6",   # violet
    "Skill":      "#3b82f6",   # blue
    "JobRole":    "#10b981",   # green
    "Course":     "#f43f5e",   # rose
}
EDGE_COLORS = {
    "HAS_TRACK":      "#f59e0b",
    "CONTAINS_SKILL": "#8b5cf6",
    "REQUIRED_BY":    "#10b981",
    "PREREQUISITE_OF":"#3b82f6",
    "TEACHES_SKILL":  "#f43f5e",
}
NODE_SIZES = {"Sector": 30, "SkillTrack": 22, "Skill": 16, "JobRole": 22, "Course": 14}

net = Network(
    height="820px", width="100%",
    directed=True,
    bgcolor="#13111f",
    font_color="#e8e8f0",
    notebook=False,
)
net.barnes_hut(
    gravity=-6000,
    central_gravity=0.35,
    spring_length=140,
    spring_strength=0.05,
    damping=0.09,
)

for nid, attrs in g.nodes(data=True):
    ntype = attrs.get("node_type", "Skill")
    color = NODE_COLORS.get(ntype, "#888")
    size  = NODE_SIZES.get(ntype, 14)
    label = attrs.get("name", nid)
    if len(label) > 28:
        label = label[:25] + "…"
    economy = attrs.get("economy", "")
    diff    = attrs.get("difficulty", "")
    transfer = attrs.get("transferability", "")
    title = (
        f"<b>{attrs.get('name', nid)}</b><br>"
        f"<i>Type:</i> {ntype}<br>"
        + (f"<i>Economy:</i> {economy}<br>" if economy else "")
        + (f"<i>Difficulty:</i> {diff}<br>" if diff else "")
        + (f"<i>Transferability:</i> {transfer}" if transfer else "")
    )
    net.add_node(
        nid,
        label=label,
        title=title,
        color=color,
        size=size,
        font={"size": 11, "color": "#ffffff"},
        borderWidth=2,
        borderWidthSelected=4,
    )

for u, v, attrs in g.edges(data=True):
    rel   = attrs.get("rel", "")
    color = EDGE_COLORS.get(rel, "#555555")
    note  = attrs.get("note", rel)
    net.add_edge(u, v, color=color, title=note, arrows="to", width=1.5)

# Build HTML with legend injected
legend_html = """
<div id="legend" style="
    position:fixed; top:16px; right:16px; z-index:9999;
    background:rgba(20,18,40,0.92); border:1px solid rgba(255,255,255,0.12);
    border-radius:12px; padding:14px 18px; font-family:Inter,sans-serif;
    backdrop-filter:blur(10px); min-width:190px;">
  <div style="font-weight:700; color:#c4b5fd; margin-bottom:10px; font-size:13px;">
    🧠 Graph Legend
  </div>
  <div style="font-size:12px; margin-bottom:8px; color:#aaa; font-weight:600;">NODES</div>
"""
for ntype, color in NODE_COLORS.items():
    legend_html += (
        f'<div style="margin:4px 0; color:#e8e8f0; font-size:12px;">'
        f'<span style="display:inline-block;width:12px;height:12px;'
        f'border-radius:50%;background:{color};margin-right:8px;vertical-align:middle;"></span>'
        f'{ntype}</div>'
    )
legend_html += '<div style="font-size:12px; margin:10px 0 6px; color:#aaa; font-weight:600;">EDGES</div>'
for rel, color in EDGE_COLORS.items():
    legend_html += (
        f'<div style="margin:4px 0; color:#e8e8f0; font-size:12px;">'
        f'<span style="display:inline-block;width:20px;height:3px;'
        f'background:{color};margin-right:8px;vertical-align:middle;border-radius:2px;"></span>'
        f'{rel}</div>'
    )
legend_html += "</div>"

out_path = "skill_graph.html"
net.save_graph(out_path)

# Inject legend + Google Fonts into the saved HTML
with open(out_path, "r", encoding="utf-8") as f:
    html = f.read()

html = html.replace(
    "<head>",
    '<head>\n<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">',
)
html = html.replace("</body>", legend_html + "\n</body>")

with open(out_path, "w", encoding="utf-8") as f:
    f.write(html)

abs_path = os.path.abspath(out_path)
print(f'✅ Saved: {abs_path}')
print('🚀 Opening in browser...')
webbrowser.open(f"file:///{abs_path.replace(chr(92), '/')}")