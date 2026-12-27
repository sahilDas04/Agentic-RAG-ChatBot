import math
import pytest
from app.config import settings
from app.services.embedding_factory import (
    get_embedding_provider,
)


@pytest.fixture(scope="module")
def embedding_service():
    return get_embedding_provider("gemini")


def test_document_embedding_integration(
    embedding_service,
):
    documents = [
        (
            "Machine learning allows computers "
            "to learn patterns from data."
        ),
        (
            "FastAPI is a modern Python framework "
            "for building web APIs."
        ),
        (
            "PostgreSQL is an open-source "
            "relational database."
        ),
    ]

    embeddings = (
        embedding_service.embed_documents(
            documents
        )
    )

    assert len(embeddings) == len(documents)

    for vector in embeddings:
        assert len(vector) == (
            settings.GEMINI_EMBEDDING_DIMENSIONS
        )

        assert all(
            math.isfinite(value)
            for value in vector
        )

        magnitude = math.sqrt(
            math.fsum(
                value * value
                for value in vector
            )
        )

        assert magnitude == pytest.approx(
            1.0,
            abs=1e-6,
        )

    print("\nDocument integration successful.")
    print("Documents:", len(documents))
    print("Embeddings:", len(embeddings))
    print("Dimensions:", len(embeddings[0]))


def test_query_embedding_integration(
    embedding_service,
):
    question = "What is machine learning?"

    vector = embedding_service.embed_query(
        question
    )

    assert len(vector) == (
        settings.GEMINI_EMBEDDING_DIMENSIONS
    )

    assert all(
        math.isfinite(value)
        for value in vector
    )

    magnitude = math.sqrt(
        math.fsum(
            value * value
            for value in vector
        )
    )

    assert magnitude == pytest.approx(
        1.0,
        abs=1e-6,
    )

    print("\nQuery integration successful.")
    print("Question:", question)
    print("Dimensions:", len(vector))
    print("Vector magnitude:", magnitude)
