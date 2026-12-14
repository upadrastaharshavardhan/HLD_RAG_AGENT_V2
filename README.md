# HLD Knowledge Agent **v2**

**Agentic RAG system for High-Level Design documents**  
Search • Understand • Impact Analysis • Effort Estimation

---

## What’s New in v2

| Area | v1 | **v2** |
|------|----|--------|
| Retrieval | Pure vector | **Hybrid (Vector + BM25)** with tunable alpha |
| Metadata | Filename heuristics only | Heuristics **+ optional LLM enrichment** (interfaces, impact/effort signals) |
| Agent tools | search + impact + stats | **search + impact + dedicated estimate_effort + stats** |
| Chunking | Generic | Section-aware separators (`##`, `###`) for technical docs |
| Sample data | 3 HLDs | **4 HLDs** (added Inventory Service v4.0) |
| Chat context | Basic | Longer history window + better source extraction |
| Config | Basic | `HYBRID_ALPHA`, `ENABLE_LLM_METADATA`, improved defaults |
| Observability | Minimal | Version tags on responses + richer stats |

---

## Core Capabilities

Ask questions like:

- *“Find SOA Ordering v11.2 and summarize its architecture”*
- *“What is the impact of changing the payment gateway?”*
- *“How much effort would it take to add a new alternative payment method?”*
- *“List outbound interfaces from the Ordering service and their downstream consumers”*
- *“Compare the impact of changes in Customer Onboarding vs Inventory reservation logic”*

The agent returns:

- Clear impact level (Low / Medium / High / Critical)
- Affected systems & interfaces
- Risks and considerations
- Rough effort range (person-days / weeks) with assumptions
- Source document citations

---

## Architecture

```
User (Streamlit / API)
        │
        ▼
   FastAPI (/query)
        │
        ▼
 LangGraph Agent (v2)
   ├── search_hld_documents   (hybrid retrieval)
   ├── analyze_impact
   ├── estimate_effort
   └── get_knowledge_base_stats
        │
        ▼
 Hybrid Retriever
   ├── Chroma (vector)
   └── BM25 (keyword)
        ▲
        │
 Ingestion Pipeline
   load → heuristic + LLM metadata → section-aware chunk → embed + BM25 index
```

**Stack:** LangGraph • LangChain • Chroma • rank-bm25 • FastAPI • Streamlit • OpenAI-compatible models

---

## Quick Start

### 1. Setup

```bash
cd hld-knowledge-agent-v2
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Set OPENAI_API_KEY=sk-...
```

### 2. Add documents

Place HLD files (PDF / DOCX / MD / TXT) into:

```
data/hld_docs/
```

Sample documents are already included.

### 3. Ingest

```bash
python scripts/ingest.py --reset
```

(LLM metadata enrichment runs by default. Set `ENABLE_LLM_METADATA=false` for faster pure-heuristic ingestion.)

### 4. Run

```bash
# Terminal 1 – API
uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2 – UI
streamlit run app/ui/streamlit_app.py
```

- UI: http://localhost:8501  
- API docs: http://localhost:8000/docs  

### Docker

```bash
cp .env.example .env   # set key
docker-compose up --build -d
```

---

## Configuration Highlights

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | – | Required |
| `LLM_MODEL` | `gpt-4o-mini` | Chat model |
| `EMBEDDING_MODEL` | `text-embedding-3-small` | Embeddings |
| `USE_LOCAL_EMBEDDINGS` | `false` | HuggingFace local embeddings |
| `HYBRID_ALPHA` | `0.65` | 1.0 = pure vector, 0.0 = pure BM25 |
| `ENABLE_LLM_METADATA` | `true` | LLM pass during ingestion |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | 1000 / 250 | Chunking |
| `TOP_K` | 10 | Retrieval depth |
| `TEMPERATURE` | 0.1 | LLM creativity |

---

## API

### `POST /query`
```json
{
  "query": "What is the impact of changing the payment gateway?",
  "chat_history": []
}
```

### `POST /ingest?reset=false`
Re-index all documents in `data/hld_docs`.

### `POST /upload`
Multipart upload of new files (then call `/ingest`).

### `GET /stats`
Collection statistics (includes hybrid alpha and version).

### `GET /health`
Health + version.

---

## Project Layout

```
hld-knowledge-agent-v2/
├── app/
│   ├── agents/hld_agent.py      # LangGraph agent + 4 tools
│   ├── api/main.py              # FastAPI
│   ├── core/                    # LLM & embeddings factories
│   ├── services/
│   │   ├── document_loader.py   # Heuristic + LLM metadata
│   │   ├── ingestion.py
│   │   └── vectorstore.py       # Hybrid search (Chroma + BM25)
│   └── ui/streamlit_app.py
├── config/settings.py
├── data/hld_docs/               # Your HLD files
├── scripts/ingest.py
├── Dockerfile
├── docker-compose.yml
├── Makefile
├── requirements.txt
├── .env.example
└── README.md
```

---

## Example Queries & Expected Behavior

**Locate + summarize**  
> Find SOA Ordering v11.2  

Returns architecture overview, key components, interfaces, version, sources.

**Impact analysis**  
> What is the impact of changing the payment gateway?  

Returns Impact Level (High), affected systems (Ordering, Billing, Reconciliation), key interfaces, risks, effort guidance, citations.

**Effort estimation**  
> How much effort to add a new alternative payment method?  

Returns person-day range drawn from HLD effort signals + assumptions (UI work, fraud rules, accounting mapping, etc.).

**Cross-document**  
> How does Inventory reservation affect Ordering and Payment capture timing?  

Agent retrieves from both Inventory and Ordering HLDs and reasons about the dependency chain.

---

## Production Tips

- Use a stronger model (`gpt-4o`) for complex multi-document impact reasoning.
- Turn on LangSmith for tracing.
- For large corpora, consider metadata filtering or hierarchical indexes.
- Schedule re-ingestion on document repository changes.
- Add authentication middleware before exposing the API externally.
- Tune `HYBRID_ALPHA` based on your document style (more keyword-heavy HLDs → lower alpha).

---

## Migration from v1

1. Copy your `data/hld_docs` folder into the v2 project.
2. Copy your `.env` (most variables are compatible; new ones have sensible defaults).
3. Run `python scripts/ingest.py --reset`.
4. Point your clients at the same ports.

---

## License

MIT

---

**HLD Knowledge Agent v2** – built for teams that need reliable, grounded answers about design impact and effort across large libraries of High-Level Design documents.