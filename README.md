# Groww SBI Mutual Fund Facts-Only FAQ Assistant

A phased RAG demo using only five approved Groww pages. No internal-link crawling and no third-party sources.

## Current status
**Phase 1 — Data Loading only.** Chunking, embeddings, ChromaDB, retrieval, LLM, and UI have not been implemented yet.

## Setup (macOS / VS Code)
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Run Phase 1
```bash
python -m src.ingestion.scraper
python -m src.ingestion.loader
```

## Phase 1 output
- `data/raw/*.txt`
- `data/raw/manifest.json`
- `data/processed/loaded_documents.jsonl`
- `data/processed/source_list.csv`

The scraper disables redirects and never follows links. A blocked, redirected, JavaScript-rendered, or low-text page is reported as failed rather than bypassed or fabricated.

## Scope and known limits
The only authorized sources are the five exact URLs listed in `ProblemStatement.txt`. The source CSV therefore lists those five sources, not an invented 15–25 URLs. Some page content may be client-rendered and unavailable to a simple HTTP parser. No investment advice; no performance calculations; no PII collection.

See `implementation.md` for the phase gates. Do not begin Phase 2 until Phase 1 has been reviewed and confirmed.
