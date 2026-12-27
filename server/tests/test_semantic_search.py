import pytest
from app.utils.semantic_search import rank_documents
from app.utils.vector_utils import VectorValidationError


@pytest.fixture
def sample_data():
    return {
        "query_vector": [1.0, 0.0],
        "document_vectors": [
            [0.0, 1.0],
            [1.0, 0.0],
            [0.8, 0.6],
            [-1.0, 0.0],
        ],
        "documents": [
            "Unrelated document",
            "Most relevant document",
            "Partially relevant document",
            "Opposite direction document",
        ],
    }


def test_document_ranking(sample_data):
    results = rank_documents(
        **sample_data,
        top_k=4,
        threshold=-1.0,
    )

    assert results[0]["index"] == 1
    assert results[1]["index"] == 2
    assert results[0]["similarity"] == pytest.approx(1.0)


def test_top_k_retrieval(sample_data):
    results = rank_documents(
        **sample_data,
        top_k=2,
        threshold=-1.0,
    )

    assert len(results) == 2


def test_similarity_threshold(sample_data):
    results = rank_documents(
        **sample_data,
        threshold=0.7,
    )

    assert len(results) == 2

    assert all(
        item["similarity"] >= 0.7
        for item in results
    )


def test_no_matching_documents():
    results = rank_documents(
        query_vector=[1.0, 0.0],
        document_vectors=[[0.0, 1.0]],
        documents=["Unrelated document"],
        threshold=0.9,
    )

    assert results == []


def test_empty_documents():
    results = rank_documents(
        query_vector=[1.0, 0.0],
        document_vectors=[],
        documents=[],
    )

    assert results == []


def test_document_count_mismatch():
    with pytest.raises(ValueError):
        rank_documents(
            query_vector=[1.0, 0.0],
            document_vectors=[[1.0, 0.0]],
            documents=[],
        )


def test_invalid_top_k(sample_data):
    with pytest.raises(ValueError):
        rank_documents(
            **sample_data,
            top_k=0,
        )


def test_invalid_threshold(sample_data):
    with pytest.raises(ValueError):
        rank_documents(
            **sample_data,
            threshold=1.5,
        )


def test_vector_dimension_mismatch():
    with pytest.raises(VectorValidationError):
        rank_documents(
            query_vector=[1.0, 0.0],
            document_vectors=[[1.0, 0.0, 0.0]],
            documents=["Invalid vector"],
        )


def test_similarity_distance_consistency(sample_data):
    results = rank_documents(
        **sample_data,
        threshold=-1.0,
    )

    for result in results:
        assert (
            result["similarity"] + result["distance"]
        ) == pytest.approx(1.0)
