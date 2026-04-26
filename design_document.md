# Design Document — Mini Skill & Competency Graph System

## 1. Graph Schema Design Choices

### Why a Directed Graph (DiGraph)?
The domain has inherently **directional relationships**: a prerequisite skill must be learned *before* another, a course *teaches* a skill, a skill *is required by* a role. A directed graph captures these semantics naturally and allows algorithms like topological sort to produce deterministic, ordered learning paths.

### Node Types

| Node Type  | ID Prefix | Key Attributes |
|------------|-----------|----------------|
| Sector     | SEC-      | name, economy (Digital/Care/Green) |
| SkillTrack | TRK-      | name, sector_id |
| Skill      | SKL-      | name, difficulty, transferability, economy |
| JobRole    | ROL-      | name, economy, required_skills |
| Course     | CRS-      | name, provider, hours, sfc_funded, skills_taught |

### Edge Types

| Edge             | Direction          | Meaning |
|------------------|--------------------|---------|
| HAS_TRACK        | Sector → SkillTrack | Organisational grouping |
| CONTAINS_SKILL   | SkillTrack → Skill | Curriculum membership |
| REQUIRED_BY      | Skill → JobRole    | Role competency requirement |
| PREREQUISITE_OF  | Skill → Skill      | Learning dependency (DAG) |
| TEACHES_SKILL    | Course → Skill     | Course coverage |

### Design Rationale
- **Flat node IDs** (e.g. `SKL-01`, `ROL-02`) allow O(1) lookup without string parsing.
- **Skill attributes on nodes** (difficulty, transferability) avoid separate lookup tables and simplify algorithm traversal.
- **`importance` stored on REQUIRED_BY edges** (Core vs Supporting) rather than on the skill node — the same skill can be Core for one role and Supporting for another.

---

## 2. Algorithm Design

### Learning Path — Topological Sort
```
1. Identify required skills for target role that the learner does NOT already have.
2. Build a subgraph of those skill nodes + their PREREQUISITE_OF edges.
3. Run Kahn's algorithm (topological sort) on the subgraph.
4. Return the ordered list → learner should acquire skills in this sequence.
```
**Why topological sort?** It respects all prerequisite chains simultaneously, guaranteeing no skill appears in the plan before its dependencies. Time complexity: O(V + E) on the prerequisite subgraph.

### Gap Analysis — Priority Ranking
```
1. Set difference: required_skills − current_skills = gaps.
2. For each gap skill, retrieve courses via TEACHES_SKILL edges.
3. Sort gaps: Core skills first, then by difficulty (Foundation → Advanced).
4. Aggregate total training hours.
```
This design separates *what to learn* (graph query) from *how to learn it* (course lookup), making each step independently testable.

---

## 3. Trade-offs Considered

| Decision | Chosen | Alternative | Reason |
|----------|--------|-------------|--------|
| Graph library | **NetworkX** | Neo4j, ArangoDB | Zero infrastructure, pure Python, sufficient for dataset size; easy to swap for graph DB if needed at scale |
| LLM framework | **LangChain + Ollama** | Direct HTTP calls, OpenAI API | LangChain provides a clean chain abstraction; Ollama enables fully local, offline-capable inference with data privacy |
| Intent parsing | **JSON prompt + `json.loads()`** | Pydantic `with_structured_output` | More reliable across different Ollama model versions; degrades gracefully if JSON is malformed |
| Fallback strategy | **Keyword matching** | No fallback | System remains usable even when LLM server is unreachable |
| Frontend | **Streamlit** | Flask/FastAPI + React | Rapid prototyping; `st.write_stream` natively supports token streaming |
| Graph visualisation | **Pyvis** | D3.js, Gephi | Produces self-contained HTML with physics simulation; no JavaScript expertise required |

---

## 4. Scalability to Full SkillsFuture Framework

The assignment dataset contains ~52 skills, 18 roles, and 8 sectors. The full SkillsFuture framework includes **119+ job roles, 80+ skills, and 38 sectors**.

### What scales well as-is
- **Graph algorithms**: topological sort and gap analysis are O(V + E) — linear in the graph size. Doubling node count has negligible performance impact.
- **Pyvis visualisation**: the `max_nodes` slider already supports filtering; partial rendering keeps the UI fast.
- **LLM intent parsing**: the JSON prompt dynamically injects all valid IDs from the live graph, so adding new roles/skills requires **zero code changes**.

### What would need to change at full scale
| Concern | Current Approach | At-Scale Solution |
|---------|-----------------|-------------------|
| Graph storage | In-memory NetworkX | Neo4j / Amazon Neptune for persistence and concurrent access |
| Query latency | Full graph loaded at startup | Indexed subgraph queries; caching frequent paths |
| Concurrent users | Single-process Streamlit | FastAPI backend + async LLM calls; horizontal scaling |
| LLM prompt size | Full ID list injected per query | Vector-search pre-filter to pass only top-K relevant IDs to LLM |
| Dataset updates | Re-run ingestion script | Event-driven ingestion pipeline (e.g., Apache Kafka → graph DB) |

### Assumptions Made
1. The `skillsfuture_dataset.json` schema (sectors → tracks → skills → roles → courses) is stable and well-formed.
2. Prerequisite relationships form a **DAG** (no circular learning dependencies). The system raises an error if a cycle is detected.
3. Ollama is accessible on the local network; if unavailable, the system degrades to keyword-based intent matching.
