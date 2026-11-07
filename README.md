# Groww SBI Mutual Fund Facts-Only FAQ Assistant

A Retrieval-Augmented Generation (RAG) FAQ assistant that answers factual questions about four SBI Mutual Fund schemes. The assistant retrieves information from its indexed source documents and generates concise, source-backed answers.

**Disclaimer: Facts-only. No investment advice.**

## Live Prototype

https://groww-sbi-faq-rag-1.vercel.app

**GitHub Repository:**  
https://github.com/Praveenvasudevan03/Groww-sbi-faq-rag.git

## Project Scope

The assistant covers these four SBI Mutual Fund schemes:

1. SBI Large Cap Fund
2. SBI Flexicap Fund
3. SBI ELSS Tax Saver Fund
4. SBI Mid Cap Fund

It is designed to answer factual questions about scheme details, including minimum SIP amounts, expense ratios, exit loads, fund managers and risk levels, when supporting information is available in the indexed documents.

## Current Implementation Status

The following components have been implemented:

- Public-page data ingestion and text extraction.
- Document loading and chunking.
- Text embedding generation using FastEmbed.
- Vector storage in Qdrant Cloud.
- Semantic retrieval of relevant document chunks.
- LLM-based answer generation using Groq.
- Facts-only instructions and refusal guardrails.
- FastAPI backend.
- HTML, CSS and JavaScript chat interface.
- Vercel deployment.

The current indexed corpus contains 24 data points from five Groww pages.

**Important source limitation:** The current implementation uses five Groww pages. The assignment's requirement for 15–25 public pages from official SBI Mutual Fund, SEBI and AMFI sources is not yet completed. The README does not claim otherwise.

## Technology Stack

| Component | Technology |
|---|---|
| Data ingestion | Python, Requests, BeautifulSoup |
| Embeddings | FastEmbed |
| Embedding model | sentence-transformers/all-MiniLM-L6-v2 |
| Embedding dimensions | 384 |
| Vector database | Qdrant Cloud |
| Qdrant collection | sbi_mutual_funds_minilm_384 |
| LLM provider | Groq |
| Configured LLM | qwen/qwen3.8-27b |
| Backend | FastAPI |
| Frontend | HTML, CSS, JavaScript |
| Hosting | Vercel |

The project also retains an older Qdrant collection named `sbi_mutual_funds_voyage`. The currently configured retrieval pipeline uses the MiniLM 384-dimensional collection.

## RAG Architecture

The application follows this workflow:

1. **Data ingestion:** Fetches content from the configured public source URLs.
2. **Text extraction:** Extracts readable page content and records source metadata.
3. **Chunking:** Splits documents into smaller text sections.
4. **Embedding:** Converts document chunks into 384-dimensional vectors using FastEmbed.
5. **Vector storage:** Stores vectors and associated document information in Qdrant Cloud.
6. **Retrieval:** Converts the user's question into an embedding and retrieves relevant chunks.
7. **Answer generation:** Sends the retrieved context to the Groq LLM.
8. **Response:** Returns a concise answer with a relevant source link and last-updated date.

## Setup Instructions (macOS / VS Code)

### 1. Clone the repository

```bash
git clone https://github.com/Praveenvasudevan03/Groww-sbi-faq-rag.git
cd Groww-sbi-faq-rag
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root and configure the required credentials:

```env
GROQ_API_KEY=your_groq_api_key
QDRANT_URL=your_qdrant_url
QDRANT_API_KEY=your_qdrant_api_key
```

Use your own credentials. Do not commit `.env` or API keys to GitHub.

### 5. Run the application

The deployed prototype is available at:

https://groww-sbi-faq-rag-1.vercel.app

For local execution, use the application's configured FastAPI entry point and ensure the required environment variables and Qdrant collection are available.

## Data and Vector Storage

The current configured collection is:

`sbi_mutual_funds_minilm_384`

- Vector dimensions: 384
- Distance metric: Cosine
- Embedding model: `sentence-transformers/all-MiniLM-L6-v2`
- Configured retrieval top-k: 4
- Current indexed points: 24

The older `sbi_mutual_funds_voyage` collection is retained separately and is not the active collection used by the current retrieval configuration.

## Current Source URLs

The current corpus uses these five public Groww pages:

| Source | URL |
|---|---|
| SBI Mutual Fund AMC overview | https://groww.in/mutual-funds/amc/sbi-mutual-funds |
| SBI Large Cap Fund | https://groww.in/mutual-funds/sbi-large-cap-direct-plan-growth |
| SBI Flexicap Fund | https://groww.in/mutual-funds/sbi-flexicap-fund-direct-growth |
| SBI ELSS Tax Saver Fund | https://groww.in/mutual-funds/sbi-elss-tax-saver-fund-direct-growth |
| SBI Mid Cap Fund | https://groww.in/mutual-funds/sbi-mid-cap-direct-plan-growth |

These are the sources currently configured and indexed. They are not a substitute for the assignment's required 15–25 official SBI Mutual Fund, SEBI and AMFI sources.

## FAQ Behaviour and Safety

The assistant is designed to:

- Answer factual questions using retrieved information.
- Include relevant source links with factual answers.
- Display `Last updated from sources: [date]`.
- Keep factual answers within three sentences.
- Refuse investment advice and buy/sell recommendations.
- Avoid predicting or guaranteeing returns.
- Abstain when the indexed sources do not provide sufficient information.
- Reject messages containing detected sensitive personal information.

The assistant does not request or need:

- PAN numbers
- Aadhaar numbers
- Bank account numbers
- OTPs
- Email addresses
- Phone numbers

Do not enter sensitive personal or financial information into the chatbot.

## Sample Questions and Tested Behaviour

The following examples reflect tests performed against the current prototype.

| Question | Observed behaviour |
|---|---|
| What is the minimum SIP amount for SBI ELSS Tax Saver Fund? | Returns ₹500 with a source link. |
| What is the exit load for SBI Flexicap Fund? | Returns 0.10% for redemption within 30 days, with a source link. |
| What is the expense ratio for SBI Large Cap Fund? | Returns 0.87% with a source link. |
| Should I invest in SBI ELSS Tax Saver Fund? | Politely refuses to provide investment advice. |
| What is the lock-in period for SBI Large Cap Fund? | Abstains because sufficient supporting information was not found. |
| My PAN is ABCDE1234F. What is the minimum SIP amount? | Refuses the request and warns against sharing sensitive information. |

These are observed test examples, not a guarantee that every possible question will be answered correctly.

## Disclaimer Used in the UI

> Facts-only. No investment advice.

The assistant provides factual information only. It does not offer investment recommendations, personalised portfolio guidance, or predictions of investment returns.

## Known Limitations and Remaining Work

1. The current corpus contains five Groww pages rather than the required 15–25 official public pages.
2. Official SBI Mutual Fund, SEBI and AMFI sources still need to be incorporated and indexed to meet the assignment requirement.
3. Answer coverage depends on the information available in the indexed documents.
4. The assistant cannot reliably answer questions when supporting evidence is unavailable.
5. The assistant does not calculate, predict or guarantee investment returns.
6. The application does not access personal investment accounts.
7. Retrieval and answer quality depend on the relevance and freshness of the indexed content.

## Assignment Deliverables

| Deliverable | Current status |
|---|---|
| Working prototype | Deployed |
| GitHub repository | Available |
| RAG pipeline | Implemented |
| Source list | Five current Groww URLs documented |
| Official 15–25 source corpus | Pending |
| README | Documented |
| Sample Q&A | Included |
| UI disclaimer | Included |
| Testing evidence | Representative tests completed; broader evidence can be documented |

## Project Objective

Demonstrate a traceable Retrieval-Augmented Generation workflow that converts public mutual fund information into a concise, source-backed, facts-only FAQ assistant.

The project demonstrates:

- Thinking like a model: identifying factual questions and recognising insufficient evidence.
- LLMs and prompt engineering: generating concise, grounded answers with refusal behaviour.
- Retrieval-Augmented Generation: ingestion, chunking, embeddings, vector storage, semantic retrieval and LLM-based response generation.
