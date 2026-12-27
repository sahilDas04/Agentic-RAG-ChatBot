import math
import pytest
from google import genai
from google.genai import types
from app.config import settings


@pytest.fixture(scope="module")
def gemini_client():
    api_key = settings.GOOGLE_API_KEY

    if hasattr(api_key, "get_secret_value"):
        api_key = api_key.get_secret_value()

    assert api_key, "GOOGLE_API_KEY is missing."

    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=settings.GEMINI_EMBEDDING_TIMEOUT * 1000
        ),
    )

    yield client

    client.close()


def validate_embedding(vector):
    assert vector is not None

    assert len(vector) == (
        settings.GEMINI_EMBEDDING_DIMENSIONS
    )

    assert all(
        math.isfinite(value)
        for value in vector
    )

    assert any(value != 0 for value in vector)


def test_document_embedding(gemini_client):
    text = (
        "Machine learning is a branch of artificial "
        "intelligence that enables computers to learn "
        "patterns from data."
    )

    response = gemini_client.models.embed_content(
        model=settings.GEMINI_EMBEDDING_MODEL,
        contents=text,
        config=types.EmbedContentConfig(
            task_type=settings.GEMINI_DOCUMENT_TASK_TYPE,
            output_dimensionality=(
                settings.GEMINI_EMBEDDING_DIMENSIONS
            ),
        ),
    )

    assert response.embeddings

    vector = response.embeddings[0].values

    validate_embedding(vector)

    print("\nDocument embedding successful.")
    print("Model:", settings.GEMINI_EMBEDDING_MODEL)
    print("Dimensions:", len(vector))
    print("First 5 values:", vector[:5])


def test_query_embedding(gemini_client):
    question = "What is machine learning?"

    response = gemini_client.models.embed_content(
        model=settings.GEMINI_EMBEDDING_MODEL,
        contents=question,
        config=types.EmbedContentConfig(
            task_type=settings.GEMINI_QUERY_TASK_TYPE,
            output_dimensionality=(
                settings.GEMINI_EMBEDDING_DIMENSIONS
            ),
        ),
    )

    assert response.embeddings

    vector = response.embeddings[0].values

    validate_embedding(vector)

    print("\nQuery embedding successful.")
    print("Dimensions:", len(vector))
    print("First 5 values:", vector[:5])


def test_batch_embeddings(gemini_client):
    documents = [
        "Python is a popular programming language.",
        "FastAPI is a Python web framework.",
        "PostgreSQL is a relational database.",
    ]

    response = gemini_client.models.embed_content(
        model=settings.GEMINI_EMBEDDING_MODEL,
        contents=documents,
        config=types.EmbedContentConfig(
            task_type=settings.GEMINI_DOCUMENT_TASK_TYPE,
            output_dimensionality=(
                settings.GEMINI_EMBEDDING_DIMENSIONS
            ),
        ),
    )

    assert response.embeddings

    vectors = [
        embedding.values
        for embedding in response.embeddings
    ]

    assert len(vectors) == len(documents)

    for vector in vectors:
        validate_embedding(vector)

    print("\nBatch embedding successful.")
    print("Total documents:", len(documents))
    print("Total embeddings:", len(vectors))
    print("Dimensions:", len(vectors[0]))
