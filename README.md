# P46: Scientific Dataset Discovery Assistant

**Course:** Conversational AI (`S1-26_AIMLCZG521`) — BITS Pilani WILP  
**Assessment:** Assignment 1 — Phase I (System Design & Core Implementation)  
**Repository:** [https://github.com/kirtisrivastava/ConvoAI_Assignment-Group-107](https://github.com/kirtisrivastava/ConvoAI_Assignment-Group-107)  
**Release Tag:** `assignment-1`

---

## 1. Project Purpose & Mandatory Allotment

**P46: Scientific Dataset Discovery Assistant** is a multi-turn, context-aware conversational AI application that helps researchers, faculty, and students locate open-access scientific datasets using natural language. Instead of relying on rigid keyword search, the system combines dense semantic retrieval (`sentence-transformers` + `FAISS`) with persistent conversational session memory (`SQLite`) so users can iteratively refine constraints—such as data modality, maximum file size in GB, and commercial licensing—across turns without repeating their research topic.

### Mandatory Project Allotment Calculation (Appendix A)
Per Appendix A of the Assignment 1 guidelines, the project number is deterministically derived from the last four numerical digits of the four group members' BITS IDs:
* **Member 1 (Pratik Roy):** `2025AB05187` $\rightarrow A = 5187$
* **Member 2 (Shafaqath Fatima):** `2025AB05122` $\rightarrow B = 5122$
* **Member 3 (Harshvardhan):** `2025AC05604` $\rightarrow C = 5604$
* **Member 4 (Kirti Srivastava):** `2025AA05532` $\rightarrow D = 5532$

$$\text{Project Number} = ((5187 + 5122 + 5604 + 5532) \bmod 50) + 1 = (21445 \bmod 50) + 1 = 45 + 1 = \mathbf{46 \rightarrow P46}$$

---

## 2. System Architecture & Syllabus Alignment (L1–L8)

The implementation aligns strictly with Phase I syllabus boundaries (**L1–L3**, **L5**, and **L6**):
* **L1–L3 (Core Conversational Workflow & Controlled Outputs):** Input sanitization (`validate_input`), rule-based constraint/intent slot extraction (`parse_turn`), goal-directed dialogue routing, and citation-grounded response formatting with zero hallucinated URLs or licenses.
* **L5 (Conversational Memory — Selected Capability 1):** Relational `SQLite` state persistence (`SessionMemoryManager`) tracking `active_topic`, `modality`, `max_size_gb`, `license_filter`, `last_shown_ids`, and a rolling 10-turn conversation window per `session_id`.
* **L6 (Semantic Retrieval — Selected Capability 2):** Dense 384-dimensional vector indexing of dataset metadata and abstracts using `all-MiniLM-L6-v2` and `FAISS` (`IndexFlatIP` over L2-normalized embeddings), paired with deterministic metadata filtering.

### Architecture Flow
```text
+-------------------+       +---------------------------------------------------+
|   User Interface  |       |           Orchestrator & Dialogue Manager         |
|  (Streamlit / CLI)| ----> |  1. Input Sanitizer & Intent/Slot Parser (L1-L3)  |
+-------------------+       |  2. Session Memory Controller (L5)                |
         ^                  |  3. Hybrid Semantic + Metadata Retriever (L6)     |
         |                  |  4. Grounded Response Generator & Fallback (L3)  |
         |                  +---------------------------------------------------+
         |                              |                           |
         |                     [Read / Write State]        [Vector + Filter Query]
         |                              v                           v
         |                  +-----------------------+   +-----------------------+
         |                  |   SQLite State Store  |   |   FAISS Vector Index  |
         +------------------|  - Active Filters     |   |  (all-MiniLM-L6-v2)   |
        Validated Output    |  - Last Shown IDs     |   |          +            |
        + Active Filter Bar |  - Turn History       |   |  Dataset Catalog JSON |
                            +-----------------------+   +-----------------------+




Repository Structure:--------------------


ConvoAI_Assignment-Group-107/
├── README.md                  # Project documentation & reproduction guide
├── requirements.txt           # Python dependencies
├── .env.example               # Safe environment configuration template
├── CONTRIBUTIONS.md           # Four-member ownership & commit breakdown
├── STREAM_LINK.txt            # Institutional Microsoft Stream demo link
├── data/
│   └── datasets_catalog.json  # Curated scientific dataset metadata catalog
├── src/
│   ├── __init__.py
│   ├── memory_manager.py      # L5 SQLite session & filter persistence
│   ├── retriever.py           # L6 FAISS & sentence-transformers search engine
│   ├── nlp_parser.py          # L1–L3 input validation & slot/intent parser
│   ├── orchestrator.py        # Core dialogue loop, grounded cards & fallbacks
│   └── app.py                 # Streamlit Web UI & CLI entrypoint
├── tests/
│   └── test_scenarios.py      # Automated D4 functional & negative test suite
└── evidence/                  # Execution transcripts & UI/test screenshots


SET UP INSTRUCTIONS :----------

# 1. Clone the repository and checkout the Phase I release tag
git clone [https://github.com/kirtisrivastava/ConvoAI_Assignment-Group-107.git](https://github.com/kirtisrivastava/ConvoAI_Assignment-Group-107.git)
cd ConvoAI_Assignment-Group-107
git checkout assignment-1

# 2. Create and activate a virtual environment
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows (PowerShell / CMD):
.venv\Scripts\activate

# 3. Install required packages
pip install -r requirements.txt



Running the Application
Option A: Interactive Streamlit Web UI (Recommended)
Launches the chat interface alongside a real-time L5 Session Memory State inspector in the sidebar:

streamlit run src/app.py



Option B: Command-Line Interface (CLI Mode)
Runs the interactive terminal loop for quick testing and transcript capture:

python -m src.app --cli


Expected Input & Output (Multi-Turn Walkthrough)
Turn 1 — Broad Semantic Discovery (UC-01)
User Input: I need datasets for detecting diabetic retinopathy from retinal scans.

System Behavior: Embeds query via all-MiniLM-L6-v2, retrieves top-3 matching datasets from FAISS, and saves active_topic and modality="image" to SQLite.

Expected Output: Ranked cards for [DS-003] IDRiD (4.1 GB, CC-BY), [DS-001] EyePACS (35.2 GB, CC-BY-NC), and [DS-002] APTOS 2019 (9.8 GB, CC-BY).

Turn 2 — Multi-Turn Constraint Refinement (UC-02)
User Input: Only show ones under 15 GB with a CC-BY license.

System Behavior: Reads retained active_topic from SQLite (L5), applies max_size_gb=15.0 and license_filter="CC-BY", and excludes [DS-001].

Expected Output: Displays active filter banner and returns only [DS-003] and [DS-002].

Turn 3 — Filter Reset & Domain Switch (UC-03)
User Input: Clear filters. Find climate time-series datasets in tabular format.

System Behavior: Clears previous size/license filters in SQLite, sets modality="tabular", and retrieves climate datasets ([DS-005] ERA5 and [DS-004] NOAA GHCN-D).

Turn 4 — Follow-Up Comparison (UC-04)
User Input: Compare the size and commercial usage rights of the first two datasets.

System Behavior: Reads last_shown_ids[0:2] from session memory and renders a deterministic markdown comparison table grounded strictly in catalog metadata.

Turn 5 — Over-Constrained Graceful Fallback (UC-05)
User Input: Find quantum physics audio datasets under 0.01 GB.

System Behavior: Detects zero hits under combined constraints, explains the conflict, and surfaces the closest unfiltered semantic match ([DS-008] QM9 Quantum Chemistry Molecular Properties Dataset).


Running Automated Tests (D4)
Execute the 7-case pytest suite covering all 5 functional use cases plus 2 negative/edge-case tests (empty/symbolic input sanitization and out-of-domain rejection):

pytest -v -s



