
import pytest

from app.config import settings

from app.services.embedding_factory import (
    get_embedding_provider,
)

from app.utils.vector_utils import (
    validate_vector,
    vector_norm,
    is_normalized,
    cosine_similarity,
)


@pytest.fixture(scope="module")
def real_embeddings():
    service = get_embedding_provider("gemini")

    documents = [
        "Python is a popular programming language.",
        "FastAPI is a Python framework for web APIs.",
    ]

    document_vectors = service.embed_documents(
        documents
    )

    query_vector = service.embed_query(
        "What is Python?"
    )

    return document_vectors, query_vector


def test_real_vector_dimensions(real_embeddings):
    documents, query = real_embeddings

    for vector in [*documents, query]:
        validate_vector(
            vector,
            expected_dimensions=(
                settings.GEMINI_EMBEDDING_DIMENSIONS
            ),
        )

    print("\nAll Gemini vector dimensions are valid.")
    print("Dimensions:", len(query))


def test_real_vector_normalization(real_embeddings):
    documents, query = real_embeddings

    for index, vector in enumerate(
        [*documents, query],
        start=1,
    ):
        assert is_normalized(vector)

        print(
            f"\nVector {index} magnitude:",
            vector_norm(vector),
        )


def test_real_vector_similarity_range(real_embeddings):
    documents, query = real_embeddings

    for index, vector in enumerate(
        documents,
        start=1,
    ):
        similarity = cosine_similarity(
            query,
            vector,
        )

        assert -1.0 <= similarity <= 1.0

        print(
            f"\nDocument {index} similarity:",
            round(similarity, 6),
        )
