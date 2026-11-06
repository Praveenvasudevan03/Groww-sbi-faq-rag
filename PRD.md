# Product Requirements Document

## Product
Groww SBI Mutual Fund Facts-Only FAQ Assistant — a small retrieval-augmented generation demonstration.

## Goal and users
Answer factual scheme questions for retail users and support/content teams. This is not an investment-advice product.

## Scope
Only the five exact Groww URLs in `ProblemStatement.txt`. No internal-link crawling, third-party blogs, or other URLs.

## Functional requirements
- Fetch only the five allowlisted pages; do not follow redirects.
- Save each successful page separately with title, exact source URL, and UTC fetch timestamp.
- Record success/failure for all five URLs in a manifest.
- Load saved raw files as documents and preserve source metadata.
- Persist loaded documents separately before chunking.
- Later phases: content-informed chunking, all-MiniLM-L6-v2 embeddings, ChromaDB, retrieval, configurable LLM, and minimal UI.
- Factual responses: at most three sentences and one clear source link.
- Refuse advice/portfolio requests; no return calculations/comparisons.
- Do not collect or store PAN, Aadhaar, account numbers, OTPs, emails, or phone numbers.
- Show “Last updated from sources: [date]” and “Facts-only. No investment advice.”

## Non-functional requirements
Traceability, reproducibility, transparent failures, strict source boundary, privacy, and abstention when evidence is missing.

## Acceptance criteria for Phase 1
- Exactly five URL entries appear in the manifest.
- The scraper never crawls links or follows redirects.
- Every successful raw file contains title, source URL, timestamp, and extracted page text.
- Loaded documents are persisted as inspectable JSONL with content and metadata.
- A source-list CSV records the five approved URLs and their statuses.
- Failed or blocked pages are reported, not fabricated or silently skipped.

## Configuration
`config/config.yaml` stores non-secret model and database choices for future phases. API keys belong only in `.env`, never in source control. Verify the requested Groq model ID before use.
