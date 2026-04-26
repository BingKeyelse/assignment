"""
graph_manager.py — SkillGraph class using NetworkX.
Handles ingestion of skillsfuture_dataset.json and all graph algorithms.
"""

import networkx as nx
from utils import build_lookup


class SkillGraph:
    """
    Directed graph representing the full skill & competency landscape.

    Node types (stored as node attribute 'node_type'):
        Sector, SkillTrack, Skill, JobRole, Course

    Edge types (stored as edge attribute 'rel'):
        HAS_TRACK, CONTAINS_SKILL, REQUIRED_BY, PREREQUISITE_OF, TEACHES_SKILL
    """

    def __init__(self, data: dict):
        self.data = data
        self.lookups = build_lookup(data)
        self.graph = nx.DiGraph()
        self._ingest()

    # ------------------------------------------------------------------
    # Ingestion
    # ------------------------------------------------------------------

    def _ingest(self):
        """Parse the dataset and populate the NetworkX graph."""
        data = self.data

        # ---- Nodes ----
        for s in data["sectors"]:
            self.graph.add_node(s["id"], node_type="Sector", **s)

        for t in data["skill_tracks"]:
            self.graph.add_node(t["id"], node_type="SkillTrack", **t)

        for sk in data["skills"]:
            self.graph.add_node(sk["id"], node_type="Skill", **sk)

        for r in data["job_roles"]:
            self.graph.add_node(r["id"], node_type="JobRole", **r)

        for c in data["courses"]:
            self.graph.add_node(c["id"], node_type="Course", **c)

        # ---- Edges from explicit edge arrays ----
        for e in data["edges"]["sector_has_track"]:
            self.graph.add_edge(e["source"], e["target"], rel="HAS_TRACK")

        for e in data["edges"]["skill_required_by_role"]:
            self.graph.add_edge(e["source"], e["target"], rel="REQUIRED_BY")

        for e in data["edges"]["skill_prerequisite_of"]:
            self.graph.add_edge(
                e["source"], e["target"],
                rel="PREREQUISITE_OF",
                note=e.get("note", "")
            )

        # ---- Derive: SkillTrack -CONTAINS_SKILL-> Skill ----
        for sk in data["skills"]:
            for tid in sk.get("track_ids", []):
                if self.graph.has_node(tid):
                    self.graph.add_edge(tid, sk["id"], rel="CONTAINS_SKILL")

        # ---- Derive: Course -TEACHES_SKILL-> Skill ----
        for c in data["courses"]:
            for sid in c.get("skill_ids", []):
                if self.graph.has_node(sid):
                    self.graph.add_edge(c["id"], sid, rel="TEACHES_SKILL")

    # ------------------------------------------------------------------
    # Query helpers
    # ------------------------------------------------------------------

    def _rel_neighbors(self, node_id: str, rel: str) -> list:
        """Return list of successor node IDs for a specific relationship type."""
        return [
            v for _, v, d in self.graph.out_edges(node_id, data=True)
            if d.get("rel") == rel
        ]

    def _rel_predecessors(self, node_id: str, rel: str) -> list:
        """Return list of predecessor node IDs for a specific relationship type."""
        return [
            u for u, _, d in self.graph.in_edges(node_id, data=True)
            if d.get("rel") == rel
        ]

    # ------------------------------------------------------------------
    # Algorithm 1: Role requirements
    # ------------------------------------------------------------------

    def get_role_requirements(self, role_id: str) -> dict:
        """
        Return all skills required by a role.

        Returns:
            {
                "role_id": str,
                "role_name": str,
                "required_skills": [{"id": str, "name": str, "difficulty": str,
                                      "importance": "Core"|"Supporting"}]
            }
        """
        if not self.graph.has_node(role_id):
            return {"error": f"Role '{role_id}' not found in graph."}

        role_name = self.graph.nodes[role_id].get("name", role_id)

        # Skills that have a REQUIRED_BY edge to this role
        skill_ids = self._rel_predecessors(role_id, "REQUIRED_BY")

        # Compute overall Core/Supporting based on SDFE priority flag
        required = []
        for sid in skill_ids:
            sk = self.graph.nodes.get(sid, {})
            importance = "Core" if sk.get("sdfe_priority") else "Supporting"
            required.append({
                "id": sid,
                "name": sk.get("name", sid),
                "difficulty": sk.get("difficulty", ""),
                "importance": importance,
            })

        # Sort: Core first, then by difficulty order
        diff_order = {"Foundation": 0, "Intermediate": 1, "Advanced": 2}
        required.sort(key=lambda x: (0 if x["importance"] == "Core" else 1,
                                     diff_order.get(x["difficulty"], 9)))
        return {
            "role_id": role_id,
            "role_name": role_name,
            "required_skills": required,
        }

    # ------------------------------------------------------------------
    # Algorithm 2: Learning path (topological sort)
    # ------------------------------------------------------------------

    def compute_learning_path(self, current_skills: list, role_id: str) -> dict:
        """
        Compute an ordered learning path to fill skill gaps for a target role.

        Returns:
            {
                "role_id": str,
                "role_name": str,
                "already_have": [skill_ids],
                "missing_skills": [skill_ids in learning order],
                "ordered_path": [{"id": str, "name": str, "difficulty": str}],
            }
        """
        req = self.get_role_requirements(role_id)
        if "error" in req:
            return req

        current_set = set(current_skills)
        required_ids = {s["id"] for s in req["required_skills"]}
        missing = required_ids - current_set

        # Build subgraph: include missing skills + their full prereq chain
        prereq_nodes = set(missing)
        frontier = list(missing)
        while frontier:
            node = frontier.pop()
            preds = self._rel_predecessors(node, "PREREQUISITE_OF")
            for p in preds:
                if p not in current_set and p not in prereq_nodes:
                    prereq_nodes.add(p)
                    frontier.append(p)

        sub = self.graph.subgraph(prereq_nodes).copy()
        # Only keep PREREQUISITE_OF edges for ordering
        edges_to_remove = [
            (u, v) for u, v, d in sub.edges(data=True)
            if d.get("rel") != "PREREQUISITE_OF"
        ]
        sub.remove_edges_from(edges_to_remove)

        try:
            ordered = list(nx.topological_sort(sub))
        except nx.NetworkXUnfeasible:
            ordered = list(prereq_nodes)

        diff_order = {"Foundation": 0, "Intermediate": 1, "Advanced": 2}

        ordered_path = []
        for sid in ordered:
            sk = self.graph.nodes.get(sid, {})
            ordered_path.append({
                "id": sid,
                "name": sk.get("name", sid),
                "difficulty": sk.get("difficulty", ""),
            })

        return {
            "role_id": role_id,
            "role_name": req["role_name"],
            "already_have": sorted(list(current_set & required_ids)),
            "missing_skills": sorted(list(missing)),
            "ordered_path": ordered_path,
        }

    # ------------------------------------------------------------------
    # Algorithm 3: Gap analysis with course recommendations
    # ------------------------------------------------------------------

    def gap_analysis(self, current_skills: list, role_id: str) -> dict:
        """
        Identify skill gaps and recommend courses.

        Returns:
            {
                "role_name": str,
                "gaps": [
                    {
                        "skill_id": str, "skill_name": str, "importance": str,
                        "difficulty": str,
                        "courses": [{"id": str, "name": str, "provider": str,
                                     "hours": int, "sfc_funded": bool}]
                    }
                ],
                "total_hours": int,
            }
        """
        path = self.compute_learning_path(current_skills, role_id)
        if "error" in path:
            return path

        req = self.get_role_requirements(role_id)
        importance_map = {s["id"]: s["importance"] for s in req["required_skills"]}

        # Build course → skills lookup (reverse of TEACHES_SKILL)
        skill_to_courses: dict[str, list] = {}
        for nid, attrs in self.graph.nodes(data=True):
            if attrs.get("node_type") == "Course":
                for sid in self._rel_neighbors(nid, "TEACHES_SKILL"):
                    skill_to_courses.setdefault(sid, []).append(nid)

        gaps = []
        total_hours = 0
        for sid in path["missing_skills"]:
            sk = self.graph.nodes.get(sid, {})
            courses_raw = skill_to_courses.get(sid, [])
            courses = []
            for cid in courses_raw:
                c = self.graph.nodes.get(cid, {})
                courses.append({
                    "id": cid,
                    "name": c.get("name", cid),
                    "provider": c.get("provider", ""),
                    "hours": c.get("duration_hours", 0),
                    "sfc_funded": c.get("sfc_funded", False),
                })
                total_hours += c.get("duration_hours", 0)

            gaps.append({
                "skill_id": sid,
                "skill_name": sk.get("name", sid),
                "importance": importance_map.get(sid, "Supporting"),
                "difficulty": sk.get("difficulty", ""),
                "courses": courses,
            })

        # Sort Core gaps first
        gaps.sort(key=lambda x: 0 if x["importance"] == "Core" else 1)

        return {
            "role_name": req["role_name"],
            "gaps": gaps,
            "total_hours": total_hours,
        }

    # ------------------------------------------------------------------
    # Algorithm 4: Transferable skills between economies
    # ------------------------------------------------------------------

    def transferable_skills(self, economy_a: str, economy_b: str) -> dict:
        """
        Find skills that appear in both economies (by transferability and presence).
        """
        def skills_in_economy(economy):
            return {
                nid for nid, d in self.graph.nodes(data=True)
                if d.get("node_type") == "Skill" and d.get("economy") == economy
            }

        skills_a = skills_in_economy(economy_a)
        skills_b = skills_in_economy(economy_b)

        # High-transferability skills present in economy A that are useful for B
        high_transfer = []
        for sid in skills_a:
            sk = self.graph.nodes[sid]
            if sk.get("transferability") == "High":
                high_transfer.append({
                    "id": sid,
                    "name": sk.get("name", sid),
                    "difficulty": sk.get("difficulty", ""),
                    "transferability": "High",
                })

        # Overlapping skills present in both economies
        overlap = []
        for sid in skills_a & skills_b:
            sk = self.graph.nodes[sid]
            overlap.append({
                "id": sid,
                "name": sk.get("name", sid),
                "difficulty": sk.get("difficulty", ""),
            })

        return {
            "economy_a": economy_a,
            "economy_b": economy_b,
            "high_transferability_from_a": high_transfer,
            "overlapping_skills": overlap,
        }

    # ------------------------------------------------------------------
    # Utility: courses for a skill
    # ------------------------------------------------------------------

    def courses_for_skill(self, skill_id: str) -> list:
        """Return all courses that teach a given skill."""
        courses = []
        for nid, attrs in self.graph.nodes(data=True):
            if attrs.get("node_type") == "Course":
                if skill_id in self._rel_neighbors(nid, "TEACHES_SKILL"):
                    courses.append({
                        "id": nid,
                        "name": attrs.get("name", nid),
                        "provider": attrs.get("provider", ""),
                        "hours": attrs.get("duration_hours", 0),
                        "sfc_funded": attrs.get("sfc_funded", False),
                    })
        return courses

    # ------------------------------------------------------------------
    # Utility: all roles
    # ------------------------------------------------------------------

    def all_roles(self) -> list:
        return [
            {"id": nid, "name": d.get("name", nid), "economy": d.get("economy", "")}
            for nid, d in self.graph.nodes(data=True)
            if d.get("node_type") == "JobRole"
        ]

    def all_skills(self) -> list:
        return [
            {"id": nid, "name": d.get("name", nid)}
            for nid, d in self.graph.nodes(data=True)
            if d.get("node_type") == "Skill"
        ]
