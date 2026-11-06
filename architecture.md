# Architecture

## Current milestone: Phase 1 — Data Loading
Only ingestion and loading are implemented in this milestone. Chunking, embedding, ChromaDB, retrieval, LLM, and UI are intentionally deferred.

## Phase 1 flow
1. Read the hard-coded five-URL allowlist.
2. Validate each URL against that exact allowlist.
3. Request each URL sequentially with redirects disabled.
4. Parse the response HTML and extract readable text. Do not extract or request links.
5. Save successful page text to `data/raw/<slug>.txt`.
6. Save one result per approved URL to `data/raw/manifest.json`.
7. Load raw text into LangChain `Document` objects.
8. Persist content and metadata to `data/processed/loaded_documents.jsonl`.
9. Write `data/processed/source_list.csv`.

## Metadata carried forward
- title
- source (exact URL)
- fetched_at (UTC ISO timestamp)
- source_file

## Future architecture
- Chunking: choose a content-informed strategy after inspecting page text.
- Embedding: sentence-transformers/all-MiniLM-L6-v2.
- Vector DB: ChromaDB; configurable collection and persistence path.
- Retrieval: same embedding model and vector-store configuration used for ingestion.
- LLM: provider/model configurable; Groq initially. API key read from `.env`.
- UI: welcome text, three sample questions, facts-only disclaimer, answer citation, last-updated date.

## Safety
No advice, return calculations/comparisons, PII collection, third-party sources, or unsupported claims. Refuse or abstain when appropriate.
