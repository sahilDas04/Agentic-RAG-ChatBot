# Agentic RAG Chatbot — Backend

A document question-answering backend powered by FastAPI, LangGraph, Gemini and ChromaDB. The system retrieves document context, evaluates relevance, rewrites queries, generates answers and checks grounding before returning a response.

**Status:** Backend development completed; frontend integration and production deployment are next.

## Why this project?

Basic RAG pipelines typically retrieve context and generate an answer in a single pass. This project explores a more adaptive approach: conditional routing, bounded retries and grounding checks help reduce unsupported answers. These checks do not guarantee factual accuracy.

## Features

- Document ingestion, chunking and semantic vector search
- Context relevance grading and query rewriting
- Context-aware answer generation and grounding verification
- Bounded retrieval and generation retries with fallback responses
- Document management, chat sessions and conversation history
- Execution traces, source metadata and response timing
- Interactive REST API documentation through Swagger UI

## Technology stack

| Layer | Technology |
|---|---|
| API | Python, FastAPI, Uvicorn, Pydantic |
| Agent orchestration | LangGraph, LangChain |
| LLM | Google Gemini |
| Embeddings | sentence-transformers/all-MiniLM-L6-v2 |
| Vector store | ChromaDB |
| Persistence | SQLite, SQLAlchemy |
| Package management | uv |

## Architecture

<h2>Agentic Workflow</h2>

<p align="center">
  <img src="server/Agentic_Workflow.png" alt="Agentic Workflow" width="400" height="600">
</p>
The graph preserves the original ten nodes and sixteen connections. Edge labels summarize the intended routing; the implementation in `app/agents/edges.py` is authoritative.

## Getting started

### Prerequisites

- Git and Python (use the version specified in `pyproject.toml`)
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- A Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey)
- Internet access for initial embedding model download and Gemini requests

### Installation (Windows PowerShell)

```powershell
git clone https://github.com/sahilDas04/Agentic-RAG-ChatBot.git
cd Agentic-RAG-ChatBot/server
uv sync
```

If you already have the repository locally, skip cloning. Adjust the repository URL if your remote differs.

### Environment configuration

Create `server/.env` (or copy `.env.example` if available). The following values reflect the development configuration discussed for this project; check `app/config.py` for the authoritative names and defaults.

```dotenv
GOOGLE_API_KEY=your_google_api_key
LLM_MODEL=gemini-3.5-flash-lite
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
TOP_K=5
MAX_RETRIES=2
TEMPERATURE=0.0
CHROMA_PATH=storage/chroma
UPLOAD_PATH=storage/uploads
DATABASE_URL=sqlite:///./storage/agentic_rag.db
COLLECTION_NAME=agentic_rag_app
MAX_UPLOAD_SIZE_MB=25
DEBUG=True
```

Never commit real API keys. Use the same Chroma collection for ingestion and retrieval. If an existing database uses another collection name, retain that name or re-ingest the documents.

### Start the backend

From `server/`:

```powershell
uv run uvicorn app.main:app --reload
```

| Resource | URL |
|---|---|
| Backend | http://127.0.0.1:8000 |
| Swagger UI | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |
| OpenAPI schema | http://127.0.0.1:8000/openapi.json |

The first request may take longer while the embedding model initializes.

## API reference

The following routes are based on the Step 13 API design. Confirm the exact paths, required fields and status codes in the running Swagger UI, which is generated from the installed backend.

| Method | Route | Purpose |
|---|---|---|
| POST | `/api/upload` | Upload and index a document |
| GET | `/api/documents` | List documents |
| GET | `/api/documents/{id}` | Get document metadata |
| DELETE | `/api/documents/{id}` | Delete a document |
| POST | `/api/chat` | Ask a question |
| GET | `/api/chat/workflow` | Retrieve workflow representation |

Session creation, listing, history and deletion are also part of the Step 13 design; use the exact session routes displayed in Swagger.

## Testing the backend in Swagger UI

Open http://127.0.0.1:8000/docs. Expand an endpoint, click **Try it out**, enter the inputs, click **Execute**, and inspect the response code and body.

### Test 1 — Upload a document

1. Expand `POST /api/upload`.
2. Click **Try it out** and select a PDF using the file chooser.
3. Click **Execute** and wait for indexing.
4. Check for a successful response, document metadata and a positive chunk count. Copy the returned `document.id` for later tests.

Use a non-sensitive test PDF. For reproducible testing, create a PDF containing: “Project Atlas uses FastAPI for its backend, ChromaDB for vector storage, and LangGraph for agent orchestration. Its maximum retry count is two.”

### Test 2 — List and inspect documents

Execute `GET /api/documents`. Confirm the uploaded document appears. Then execute `GET /api/documents/{id}` using the copied ID. Verify the filename, status and chunk count.

### Test 3 — Ask a document-grounded question

Expand `POST /api/chat`, click **Try it out**, and enter the following JSON. Replace the placeholder with the actual document ID.

```json
{
  "question": "Which technologies does Project Atlas use for its backend, vector storage and agent orchestration?",
  "document_id": "YOUR_DOCUMENT_ID"
}
```

Expected answer for the sample PDF: FastAPI, ChromaDB and LangGraph. Check that the answer is supported by the source, that `sources` is populated and that `grounded` and `relevant` are true for a successful grounded response.

The response schema is designed to include `session_id`, `question`, `final_query`, `document_id`, `answer`, `sources`, `execution_trace`, `status`, `grounded`, `relevant`, `total_chunks`, `retrieval_retries`, `generation_retries`, `execution_time_ms` and `error`. Exact values depend on the document and execution.

### Test 4 — Test a follow-up in the same session

Copy `session_id` from the previous response and submit:

```json
{
  "question": "What is the maximum retry count for Project Atlas?",
  "document_id": "YOUR_DOCUMENT_ID",
  "session_id": "YOUR_SESSION_ID"
}
```

Expected answer: two. Check the session history endpoint shown in Swagger to confirm the messages were persisted. Session persistence alone does not prove conversational memory is supplied to the LLM.

### Test 5 — Test unsupported questions and fallback

```json
{
  "question": "What was Project Atlas's annual revenue in 2025?",
  "document_id": "YOUR_DOCUMENT_ID"
}
```

The sample PDF contains no revenue information. Expect a response acknowledging insufficient evidence rather than inventing a number. Inspect the execution trace, retry counters and status. A retry is conditional, not guaranteed for every question.

### Test 6 — Input validation

Submit an empty question (`{"question":""}`) and check for a validation error (typically HTTP 422). Try a nonexistent document ID and an unsupported file type; verify that the backend handles each gracefully. Consult Swagger for the declared error responses.

### Test 7 — Inspect the workflow

Execute `GET /api/chat/workflow` and inspect the returned graph representation. Compare it with the architecture above. If the route is not present, inspect the current OpenAPI schema.

### Test 8 — Delete the test document

Execute `DELETE /api/documents/{id}` using the test document ID only. Confirm that the document no longer appears in the list. Check that retrieval no longer exposes its chunks. This is a destructive operation; do not use an important document.

## Test checklist

- [ ] Server starts without errors
- [ ] Swagger UI loads
- [ ] PDF upload and indexing succeed
- [ ] Document listing and metadata are correct
- [ ] Grounded answer includes supporting sources
- [ ] Session history persists
- [ ] Unsupported question does not produce invented facts
- [ ] Invalid input is handled gracefully
- [ ] Workflow endpoint responds
- [ ] Test document deletion removes it from retrieval

## Automated testing

From `server/`, if pytest is installed as a project dependency:

```powershell
uv run pytest -q
```

To discover available tests:

```powershell
uv run pytest --collect-only -q
```

Tests that call Gemini may require a valid API key and network access. Use mocks for deterministic tests of conditional routing, retry limits and fallback behavior.

## Troubleshooting

| Issue | Check |
|---|---|
| Gemini authentication/model error | API key and available model ID in `.env` |
| No retrieved chunks | Upload status, document ID, embedding model and Chroma collection |
| Hugging Face download warning | Network access; authentication is optional for public models |
| Swagger unavailable | Run Uvicorn from `server/` using `app.main:app` |
| Unexpected fallback | Inspect sources, relevance, grounding and execution trace |
| Missing dependencies | Run `uv sync` using the project's lockfile |

## Security and limitations

- Keep `.env`, virtual environments, local databases, vector stores and private uploads out of Git.
- Treat uploaded documents as untrusted input; grounding checks are not a complete defense against prompt injection.
- Review authentication, authorization, upload validation, rate limiting and data isolation before public deployment.
- The current design uses LLM-based grading; it may still make mistakes.

## Roadmap

- [x] Document ingestion and semantic retrieval
- [x] LLM integration and agentic workflow
- [x] Relevance grading, verification and retry handling
- [x] Backend API and database integration
- [ ] React and TypeScript frontend integration
- [ ] End-to-end testing and production deployment

## Author

**Sahil Das** — [GitHub](https://github.com/sahilDas04) · [LinkedIn](https://www.linkedin.com/in/sahilbytes04/)
