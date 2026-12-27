import math
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
import pytest
from app.services.gemini_embeddings import (
    GeminiEmbeddingService,
    GeminiEmbeddingError,
    get_gemini_embedding_service,
)


@pytest.fixture
def service():
    with patch(
        "app.services.gemini_embeddings.genai.Client"
    ) as mock_client:

        instance = GeminiEmbeddingService()
        instance.client = mock_client.return_value

        yield instance

        instance.close()


def mock_embedding_response(
    count: int,
    dimensions: int,
):
    return SimpleNamespace(
        embeddings=[
            SimpleNamespace(
                values=[1.0] * dimensions
            )
            for _ in range(count)
        ]
    )


def test_service_initialization(service):
    assert service.model == "gemini-embedding-001"
    assert service.dimensions == 768
    assert service.batch_size > 0

    print("\nService initialization successful.")


def test_vector_normalization(service):
    vector = [1.0] * service.dimensions

    normalized = service._normalize_vector(vector)

    magnitude = math.sqrt(
        sum(value ** 2 for value in normalized)
    )

    assert len(normalized) == service.dimensions
    assert magnitude == pytest.approx(1.0)

    print("\nVector normalization successful.")


def test_invalid_dimensions(service):
    with pytest.raises(GeminiEmbeddingError):
        service._normalize_vector([1.0, 2.0])

    print("\nInvalid dimensions correctly rejected.")


def test_zero_vector(service):
    with pytest.raises(GeminiEmbeddingError):
        service._normalize_vector(
            [0.0] * service.dimensions
        )

    print("\nZero vector correctly rejected.")


def test_document_embeddings(service):
    documents = [
        "Python is a programming language.",
        "FastAPI is a Python web framework.",
        "PostgreSQL is a relational database.",
    ]

    service.client.models.embed_content.return_value = (
        mock_embedding_response(
            count=len(documents),
            dimensions=service.dimensions,
        )
    )

    embeddings = service.embed_documents(documents)

    assert len(embeddings) == len(documents)

    assert all(
        len(vector) == service.dimensions
        for vector in embeddings
    )

    print("\nDocument embedding method successful.")


def test_query_embedding(service):
    service.client.models.embed_content.return_value = (
        mock_embedding_response(
            count=1,
            dimensions=service.dimensions,
        )
    )

    embedding = service.embed_query(
        "What is FastAPI?"
    )

    assert len(embedding) == service.dimensions

    call = (
        service.client.models.embed_content.call_args
    )

    assert (
        call.kwargs["config"].task_type
        == service.query_task_type
    )

    print("\nQuery embedding method successful.")


def test_batch_processing(service):
    service.batch_size = 2

    documents = [
        f"Document number {index}"
        for index in range(5)
    ]

    def fake_embed_content(**kwargs):
        return mock_embedding_response(
            count=len(kwargs["contents"]),
            dimensions=service.dimensions,
        )

    service.client.models.embed_content.side_effect = (
        fake_embed_content
    )

    embeddings = service.embed_documents(documents)

    assert len(embeddings) == 5

    assert (
        service.client.models.embed_content.call_count
        == 3
    )

    print("\nBatch processing successful.")


def test_empty_document_list(service):
    assert service.embed_documents([]) == []

    service.client.models.embed_content.assert_not_called()

    print("\nEmpty document list handled correctly.")


def test_empty_query(service):
    with pytest.raises(ValueError):
        service.embed_query("   ")

    service.client.models.embed_content.assert_not_called()

    print("\nEmpty query correctly rejected.")


def test_singleton_service():
    get_gemini_embedding_service.cache_clear()

    try:
        with patch(
            "app.services.gemini_embeddings.genai.Client"
        ):
            first = get_gemini_embedding_service()
            second = get_gemini_embedding_service()

            assert first is second

            first.close()

    finally:
        get_gemini_embedding_service.cache_clear()

    print("\nSingleton service verified.")
