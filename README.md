# SkillsFuture Mini Skill & Competency Graph System

A local skill graph system built on Singapore's SkillsFuture dataset — featuring a NetworkX knowledge graph, LangChain + Ollama NL interface, and an interactive Streamlit dashboard.

## Architecture

```
skillsfuture_dataset.json
        │
        ▼
  utils.py (load & format)
        │
        ▼
 graph_manager.py (NetworkX DiGraph)
   ├─ Learning Path (topological sort)
   ├─ Gap Analysis + Course Recommendations
   └─ Transferable Skills Analysis
        │
        ▼
  llm_service.py (LangChain + Ollama)
        │
        ▼
   app.py (Streamlit UI)
   ├─ 💬 Chat tab
   ├─ 🕸️ Graph Explorer (Pyvis)
   └─ 🔍 Gap Analysis tab
```

## Graph Schema

| Node Type  | Example           |
|------------|-------------------|
| Sector     | Infocomm Technology |
| SkillTrack | Data & AI         |
| Skill      | Machine Learning  |
| JobRole    | Data Scientist    |
| Course     | ML Fundamentals   |

| Edge              | Meaning                          |
|-------------------|----------------------------------|
| HAS_TRACK         | Sector → SkillTrack              |
| CONTAINS_SKILL    | SkillTrack → Skill               |
| REQUIRED_BY       | Skill → JobRole                  |
| PREREQUISITE_OF   | Skill → Skill (learning order)   |
| TEACHES_SKILL     | Course → Skill                   |

## Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Ollama
The app supports a **remote Ollama server**. You can set the server URL directly in the sidebar at runtime (no restart needed).

If running Ollama locally:
```bash
ollama pull llama3
ollama serve
```

### 3. Run the app
```bash
streamlit run app.py
```

Open `http://localhost:8501` in your browser.

## Usage

### Chat Tab
Type any natural language question:
- *"What skills does a Data Scientist need?"*
- *"Fastest path to AI Engineer knowing Python and SQL?"*
- *"Which skills transfer from Digital to Green economy?"*
- *"What courses teach Machine Learning?"*

Use **Sample Queries** in the sidebar for instant demos.

### Graph Explorer Tab
Interactive Pyvis visualisation of the full knowledge graph. Filter by node type and economy using the controls panel.

### Gap Analysis Tab
Select a target role and your current skills to see:
- Core vs Supporting skill gaps
- Recommended SkillsFuture courses per gap
- Estimated training hours

**Sample Learner Profiles** (LP-01 / LP-02 / LP-03) can be loaded from the sidebar for instant analysis.

## Dataset Stats

| Entity     | Count |
|------------|-------|
| Sectors    | 8     |
| Skill Tracks | 12  |
| Skills     | 52    |
| Job Roles  | 18    |
| Courses    | 30    |
| Skill Prereq edges | 25 |

## Configuration

All settings are adjustable in the Streamlit sidebar:
| Setting | Default | Notes |
|---------|---------|-------|
| Ollama URL | `http://localhost:11434` | Root URL only — **do NOT append `/api/...`** |
| Model | `gemma3:12b` | Any Ollama-supported model (e.g. `llama3.1:8b`, `mistral:7b`) |
| LLM Polish | On | Toggle off for instant plain results without LLM |

> **Tip — prevent cold-start delay:** set `OLLAMA_KEEP_ALIVE=-1` before starting Ollama to keep the model permanently loaded in VRAM.
>
> ```powershell
> $env:OLLAMA_KEEP_ALIVE = "-1"
> ollama serve
> ```
