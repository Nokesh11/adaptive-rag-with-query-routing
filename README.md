# Adaptive RAG with Query Routing

A production-grade Retrieval-Augmented Generation system that intelligently routes queries to the optimal retrieval strategy using LangGraph. Built as a portfolio project for Gen AI engineering roles.

## Architecture

```
User Query
    ↓
Query Classifier (LLM structured output)
    ↓
┌─────────────────────────────────────────────┐
│  vectorstore  → ChromaDB semantic search    │
│  web_search   → Tavily real-time search     │
│  direct_llm   → No retrieval (general Q&A) │
│  hybrid       → Both + cross-encoder rerank │
└─────────────────────────────────────────────┘
    ↓
Answer Generator
    ↓
Self-RAG Validator (faithfulness check → retry loop)
    ↓
Answer + Citations + Route trace
```

## Tech Stack

| Layer | Technology |
|---|---|
| Orchestration | LangGraph (stateful graph) |
| LLM | Groq (Llama 3.1) / OpenAI GPT-4o-mini |
| Embeddings | OpenAI text-embedding-3-small |
| Vector DB | ChromaDB (local persistent) |
| Reranker | cross-encoder/ms-marco-MiniLM-L-6-v2 |
| Web Search | Tavily API |
| Backend | FastAPI + Uvicorn |
| Frontend | React + TypeScript + TailwindCSS |
| Evaluation | RAGAS (faithfulness, relevancy, recall, precision) |
| Deployment | Docker Compose |

## Key Features

- **4-strategy adaptive routing** — classifier picks the best retrieval path per query
- **Self-RAG loop** — post-generation faithfulness validation with automatic retry and query refinement
- **MMR retrieval** — Maximal Marginal Relevance reduces redundancy in vector results
- **Cross-encoder reranking** — hybrid results scored by a bi-encoder → cross-encoder pipeline
- **Async parallel retrieval** — hybrid mode fetches vector + web simultaneously
- **Route visualizer UI** — live trace showing which path each query took
- **RAGAS evaluation** — quantified metrics vs baseline (always-vectorstore) for resume impact

## Setup

### 1. Clone and configure

```bash
git clone <repo>
cd adaptive-rag
cp .env.example .env
# Fill in your API keys in .env
```

### 2. Get API keys (all have free tiers)

- **Groq**: https://console.groq.com — free, fast Llama 3
- **OpenAI**: https://platform.openai.com — needed for embeddings (~$0.02/1M tokens)
- **Tavily**: https://tavily.com — 1000 free searches/month

### 3. Backend

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt

# Run the API server
PYTHONPATH=. uvicorn backend.main:app --reload
```

### 4. Frontend

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open http://localhost:5173

### 5. Docker (full stack)

```bash
cp .env.example .env  # fill in keys
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API docs: http://localhost:8000/docs

## API Reference

| Endpoint | Method | Description |
|---|---|---|
| `/api/chat` | POST | Main query endpoint |
| `/api/ingest/file` | POST | Upload PDF/txt/md |
| `/api/ingest/url` | POST | Ingest from URL |
| `/api/documents` | GET | List indexed docs |
| `/api/documents` | DELETE | Remove a document |
| `/api/route-logs` | GET | Routing decision history |
| `/api/health` | GET | Health check |

## Evaluation

```bash
# Run RAGAS evaluation on test dataset
PYTHONPATH=. python -c "
from backend.evaluation.evaluator import run_evaluation
results = run_evaluation('data/sample_eval_dataset.json')
print(results)
"
```

Metrics: Faithfulness · Answer Relevancy · Context Recall · Context Precision

## Project Structure

```
adaptive-rag/
├── backend/
│   ├── core/           # Config, logging
│   ├── ingestion/      # Document loading, chunking, vector store
│   ├── retrieval/      # Vector, web, hybrid, reranker
│   ├── routing/        # LLM-based query classifier
│   ├── generation/     # Answer generation + Self-RAG validator
│   ├── evaluation/     # RAGAS evaluation runner
│   └── api/            # LangGraph orchestration + FastAPI routes
├── frontend/
│   └── src/
│       ├── components/ # Chat, Documents, RouteVisualizer panels
│       └── api/        # API client
├── data/
│   └── sample_eval_dataset.json
└── docker-compose.yml
```
