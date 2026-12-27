
# Cloud Embedding Layer

## Overview

The Agentic RAG application supports a local embedding
implementation and a lightweight cloud embedding implementation.

The cloud embedding layer is designed to reduce local model
dependencies and prepare the backend for resource-constrained
free-tier cloud deployment.

## Supported Providers

| Component | Local | Cloud |
|---|---|---|
| Embedding Provider | Hugging Face | Google Gemini |
| Embedding Model | all-MiniLM-L6-v2 | gemini-embedding-001 |
| Dimensions | 384 | 768 |
| Vector Database | ChromaDB | Supabase pgvector |
| Similarity Metric | Cosine | Cosine |
| Similarity Threshold | 0.30 | 0.70 |
| Top-K | 5 | 5 |

The local providers remain active until the permanent
cloud database migration is completed.

## Cloud Architecture

```mermaid
flowchart TD
    A[Document or Query] --> B[Embedding Provider Factory]
    B --> C[Gemini Embedding Service]
    C --> D[Vector Validation]
    D --> E[L2 Normalization]
    E --> F[768-Dimensional Embedding]
    F --> G[Supabase pgvector]
    G --> H[Cosine Similarity Search]
    H --> I[Threshold and Top-K Filtering]
    I --> J[Agentic RAG Context]
```

The diagram represents the target cloud retrieval architecture.
Permanent application integration is planned for Step 15C.5.

## Key Features

- Lazy embedding provider initialization
- Cached embedding service instances
- Separate document and query embedding task types
- Batch document embedding generation
- Configurable request timeouts
- Limited retries for temporary server errors
- No automatic retries for quota exhaustion
- Embedding dimension validation
- Numerical value validation
- L2 vector normalization
- Cosine similarity and distance calculations
- Semantic document ranking
- Retrieval threshold calibration
- PostgreSQL pgvector compatibility
- Cloud configuration validation
- Sanitized embedding error messages

## Configuration

The following settings control the cloud embedding layer:

```env
EMBEDDING_PROVIDER=huggingface
VECTOR_STORE_PROVIDER=chroma

GEMINI_EMBEDDING_MODEL=gemini-embedding-001
GEMINI_EMBEDDING_DIMENSIONS=768
GEMINI_EMBEDDING_BATCH_SIZE=16
GEMINI_EMBEDDING_MAX_RETRIES=2
GEMINI_EMBEDDING_TIMEOUT=60

GEMINI_DOCUMENT_TASK_TYPE=RETRIEVAL_DOCUMENT
GEMINI_QUERY_TASK_TYPE=RETRIEVAL_QUERY

GEMINI_SIMILARITY_THRESHOLD=0.70
PGVECTOR_DIMENSIONS=768
PGVECTOR_DISTANCE_METRIC=cosine

TOP_K=5
```

Cloud credentials must be configured through environment
variables and must never be committed to GitHub.

## Semantic Similarity Calibration

The initial Gemini retrieval threshold was calibrated using
a labeled semantic similarity dataset.

| Metric | Result |
|---|---:|
| Documents | 8 |
| Queries | 3 |
| Labeled Query-Document Pairs | 24 |
| Similarity Threshold | 0.70 |
| Calibration F1-score | 1.00 |

The calibration result is based on a small dataset.
It is not an independent production-quality evaluation.

The threshold should be evaluated again using diverse
documents and questions after deployment.

## Memory Benchmark

| Measurement | Result |
|---|---:|
| Previous Complete Docker Backend | 546.30 MiB |
| Isolated Gemini Embedding Process | 79.69 MiB |
| Planned Cloud Memory Allowance | 512 MiB |

The Gemini measurement was obtained from an isolated
Windows Python process.

The previous backend measurement was obtained from a
complete Docker container.

These measurements represent different workloads and
cannot establish total backend memory savings.

The complete cloud backend will be benchmarked after
the database migration and Docker optimization.

## Testing Results

| Test Category | Passed |
|---|---:|
| Embedding Configuration | 4 |
| Gemini Embedding API | 3 |
| Gemini Embedding Service | 10 |
| Embedding Provider Factory | 9 |
| Embedding Integration | 2 |
| Vector Utilities | 16 |
| Gemini Vector Validation | 3 |
| Semantic Search | 10 |
| Semantic Similarity and Calibration | 7 |
| Threshold Calibration | 8 |
| PostgreSQL Connection | 2 |
| Supabase Storage | 2 |
| pgvector Utilities | 10 |
| pgvector Integration | 8 |
| Gemini and pgvector Integration | 4 |
| Cloud Readiness | 12 |
| Gemini Error Handling | 10 |
| Lightweight Imports | 3 |
| Total | 123 |

All 92 offline regression tests also passed.

## Running Offline Tests

Run from the server directory:

```powershell
uv run python -m pytest `
tests/test_embedding_config.py `
tests/test_gemini_embedding_service.py `
tests/test_embedding_factory.py `
tests/test_vector_utils.py `
tests/test_semantic_search.py `
tests/test_threshold_calibration.py `
tests/test_pgvector_utils.py `
tests/test_cloud_readiness.py `
tests/test_gemini_embedding_errors.py `
tests/test_cloud_imports.py `
-v
```

## Cloud Readiness Validation

```powershell
uv run python -c "from app.utils.cloud_readiness import validate_cloud_readiness; print(validate_cloud_readiness())"
```

## Memory Benchmark

On Windows:

```powershell
uv run python -m scripts.benchmark_cloud_embeddings
```

## Security

- Environment-based credential management
- Private Supabase document storage
- No secrets included in configuration reports
- Sanitized embedding API errors
- Limited retry attempts
- HTTPS cloud service configuration
- Temporary database tables for integration testing

## Free-Tier Deployment Strategy

The planned cloud architecture uses:

- Google Gemini API free-tier access
- Supabase Free PostgreSQL and pgvector
- Supabase private document storage
- Render Free backend hosting
- Vercel Hobby frontend hosting

No paid subscriptions or payment cards are required
for the completed embedding-layer implementation.

Future deployment remains subject to provider availability,
free-tier limits and account eligibility.

## Current Status

The cloud embedding layer has been implemented and validated.

The existing local backend remains operational.

Pending work:

- Permanent PostgreSQL database integration
- Permanent pgvector document storage
- Supabase document upload integration
- Cloud retrieval service integration
- Lightweight Docker image optimization
- Complete backend memory validation
- Backend and frontend cloud deployment

The existing frontend colors, theme and layout are unchanged.
