
# Architecture

## Project
Groww SBI Mutual Fund Facts-Only FAQ Assistant

## Current milestone: Phase 2 — Semantic Retrieval and Chatbot

The project implements an end-to-end RAG pipeline using approved Groww mutual fund sources. It retrieves factual information using semantic vector search and generates answers using Groq.

## 1. Data Loading and Ingestion

1. Read the hard-coded five-URL allowlist.
2. Validate each URL against the exact allowlist.
3. Request each URL sequentially with redirects disabled.
4. Parse the response HTML and extract readable text.
5. Save successful page text to `data/raw/`.
6. Save one result per approved URL to `data/raw/manifest.json`.
7. Load raw text into LangChain `Document` objects.
8. Persist content and metadata to `data/processed/loaded_documents.jsonl`.
9. Write `data/processed/source_list.csv`.

## 2. Chunking

1. Read the loaded documents.
2. Split document content into FAQ-oriented chunks.
3. Preserve source metadata with each chunk.
4. Save the resulting chunks to `data/processed/faq_chunks.jsonl`.

## 3. Embedding Generation

1. Use FastEmbed with the model `sentence-transformers/all-MiniLM-L6-v2`.
2. Generate 384-dimensional embeddings for each FAQ chunk.
3. Store the embedding model name, dimension, timestamp, content, and metadata.
4. Save embeddings to `data/processed/faq_embeddings.jsonl`.

## 4. Vector Database

- Provider: Qdrant Cloud.
- Collection: Configurable through `config/config.yaml`.
- Current collection: `sbi_mutual_funds_minilm_384`.
- Similarity metric: Cosine.
- Vector dimension: 384.
- Upload FAQ embeddings and metadata to Qdrant.
- Verify collection dimensions and uploaded record counts.

## 5. Retrieval

1. Receive the user's question.
2. Detect the relevant SBI mutual fund scheme and fact type.
3. Generate a query embedding using the same FastEmbed model.
4. Search Qdrant using semantic vector similarity.
5. Apply scheme and fact-type filters when detected.
6. Retrieve the most relevant FAQ chunks.
7. Pass retrieved content and metadata to the answer-generation component.

## 6. LLM and Answer Generation

- Provider: Groq.
- Model: Configurable through `config/config.yaml`.
- API key: Read from `.env`.
- Generate answers using retrieved approved-source content.
- Provide source URLs and the last-updated date.
- Abstain when sufficient approved information is unavailable.

## 7. Chatbot and User Interface

- Welcome message and three sample questions.
- Facts-only disclaimer.
- Support up to three questions in one message.
- Process each question separately.
- Display a separate answer and source link for each question.
- Include the last-updated date.
- Provide an exit option in terminal mode.

## 8. Safety and Guardrails

- No investment advice or buy/sell recommendations.
- No fund performance claims or return calculations.
- Detect and refuse messages containing sensitive personal information.
- Use only the five approved Groww source URLs.
- Do not invent unsupported facts.
- Abstain when relevant information is unavailable.
- Limit multi-question messages to three questions.

## 9. Deployment

- Backend: FastAPI.
- Serverless deployment: Vercel.
- Vector database: Qdrant Cloud.
- LLM provider: Groq.
- Embedding model: FastEmbed.
- Configuration: `config/config.yaml`.
- Secrets: Environment variables.

Deployment compatibility and production behaviour must be verified after changes to the embedding and retrieval components.
