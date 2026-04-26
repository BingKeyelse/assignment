from utils import load_dataset
from graph_manager import SkillGraph

sg = SkillGraph(load_dataset('skillsfuture_dataset.json'))
result = sg.compute_learning_path(['SKL-02','SKL-51','SKL-20'], 'ROL-01')
print('LP-01 path:', [s['name'] for s in result['ordered_path']])

# Test all from utils import load_dataset

PROFILES = [
    {
        "id":    "LP-01",
        "name":  "Alex (Career Switcher — Marketing → Data Scientist)",
        "skills": ["SKL-02", "SKL-51", "SKL-20"],
        "role":   "ROL-01",
    },
    {
        "id":    "LP-02",
        "name":  "Priya (Developer → AI/ML Engineer)",
        "skills": ["SKL-01", "SKL-03", "SKL-17", "SKL-18", "SKL-19"],
        "role":   "ROL-02",
    },
    {
        "id":    "LP-03",
        "name":  "Wei Ming (Healthcare Analyst → Sustainability Consultant)",
        "skills": ["SKL-02", "SKL-03", "SKL-27", "SKL-29"],
        "role":   "ROL-16",
    },
]

DIFF_ICON = {"Foundation": "🟢", "Intermediate": "🟡", "Advanced": "🔴"}

for p in PROFILES:
    print()
    print("=" * 60)
    print(f"  {p['id']} — {p['name']}")
    print("=" * 60)

    # ── Learning Path ──────────────────────────────────────────
    path_result = sg.compute_learning_path(p["skills"], p["role"])
    role_name   = path_result["role_name"]
    already     = path_result["already_have"]
    ordered     = path_result["ordered_path"]

    print(f"\n🗺️  LEARNING PATH → {role_name}")
    if already:
        names = [sg.graph.nodes[s].get("name", s) for s in already]
        print(f"   ✅ Already have: {', '.join(names)}")
    if not ordered:
        print("   🎉 No additional skills needed!")
    else:
        print("   📚 Recommended order:")
        for i, sk in enumerate(ordered, 1):
            icon = DIFF_ICON.get(sk["difficulty"], "⚪")
            print(f"      {i}. {icon} {sk['name']} ({sk['difficulty']})")

    # ── Gap Analysis ───────────────────────────────────────────
    gap_result  = sg.gap_analysis(p["skills"], p["role"])
    gaps        = gap_result["gaps"]
    total_hours = gap_result["total_hours"]

    print(f"\n🔍  GAP ANALYSIS → {role_name}")
    if not gaps:
        print("   🎉 No skill gaps — ready for this role!")
    else:
        print(f"   {len(gaps)} gap(s) | ~{total_hours}h total training\n")
        for g in gaps:
            badge = "🔴 Core" if g["importance"] == "Core" else "🔵 Supporting"
            icon  = DIFF_ICON.get(g["difficulty"], "⚪")
            print(f"   {badge} | {icon} {g['skill_name']} ({g['difficulty']})")
            if g["courses"]:
                for c in g["courses"]:
                    sfc = "✅" if c["sfc_funded"] else "  "
                    print(f"      {sfc} 📖 {c['name']} — {c['provider']} ({c['hours']}h)")
            else:
                print("         ⚠️  No courses in dataset")
            print()

print()
print("=" * 60)
print("✅  Part B tests complete")
print("=" * 60)

