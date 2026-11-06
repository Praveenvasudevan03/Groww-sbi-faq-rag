# Implementation Plan

## Phase 1 — Data Loading (current; do not proceed without user confirmation)

### Setup in VS Code on macOS
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Run
```bash
python -m src.ingestion.scraper
python -m src.ingestion.loader
```

### Expected artifacts
- `data/raw/*.txt`: one file for each successfully scraped page.
- `data/raw/manifest.json`: exactly five result records, including failures.
- `data/processed/loaded_documents.jsonl`: loaded content and metadata.
- `data/processed/source_list.csv`: approved URLs and statuses.

### Verify before marking complete
1. Confirm the manifest contains exactly five records.
2. Confirm all requests were to the five approved URLs only.
3. Confirm redirects were not followed and links were not crawled.
4. Inspect raw text files for meaningful extracted content.
5. Inspect JSONL and confirm source URL and fetch timestamp metadata.
6. Check CSV statuses. If a page failed, report it; do not bypass restrictions or invent content.
7. Stop and ask the user to confirm before Phase 2.

## Phase 2 — Data Chunking (not started)
Inspect loaded documents, select and explain a suitable chunking strategy, save chunks explicitly, then ask for confirmation.

## Phase 3 — Embedding (not started)
Use sentence-transformers/all-MiniLM-L6-v2 and save inspectable embedding-stage metadata/artifacts.

## Phase 4 — Vector DB (not started)
Use ChromaDB; verify vector count against chunk count.

## Phase 5 — Retrieval (not started)
Use the same embedding model and ChromaDB configuration as ingestion. Persist retrieved chunks and source metadata for demonstration.

## Phase 6 — LLM (not started)
Groq initially; model/provider configured outside code. Verify `qwen/qwen3.8-27b` is a valid available model ID. Keep API key only in `.env`.

## Phase 7 — UI and guardrails (not started)
Three example questions, welcome line, facts-only disclaimer, <=3 sentence answers, one source link, last-updated date, polite refusal, PII protection.

## Phase 8 — Testing and delivery (not started)
Test factual questions, missing evidence, advice refusal, prompt injection, citation presence, PII handling, and secret hygiene. Provide README, source list, sample Q&A, and demo/prototype link.
