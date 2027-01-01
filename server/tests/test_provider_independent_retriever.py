from unittest.mock import Mock, patch

import pytest

from langchain_core.documents import Document

from app.config import settings

from app.services.retriever import (
    RetrieverService,
    get_retriever_service,
)

from app.services.vector_store_base import (
    BaseVectorStoreService,
    VectorStoreError,
)


@pytest.fixture(autouse=True)
def mock_ready_document_lookup(monkeypatch):

    def ready_lookup(self, document_ids=None):

        ready_ids = ["doc-1", "doc-2"]

        if document_ids is None:

            return ready_ids

        return [
            document_id
            for document_id in ready_ids
            if document_id in document_ids
        ]

    monkeypatch.setattr(
        RetrieverService,
        "_get_ready_document_ids",
        ready_lookup,
    )

def create_document(
    content="Machine learning identifies patterns.",
    document_id="doc-1",
):

    return Document(
        page_content=content,
        metadata={
            "source": "sample.pdf",
            "page": 1,
            "document_id": document_id,
            "chunk_id": "chunk-1",
        },
    )


def create_vector_store(provider="chroma"):

    store = Mock(spec=BaseVectorStoreService)

    store.get_provider_name.return_value = provider

    store.similarity_search_with_score.return_value = []

    return store


# ==========================================
# Provider-specific thresholds
# ==========================================

@pytest.mark.parametrize(
    "provider,expected_threshold",
    [
        ("chroma", 0.30),
        ("pgvector", 0.70),
    ],
)
def test_provider_threshold(
    monkeypatch,
    provider,
    expected_threshold,
):

    monkeypatch.setattr(
        settings, "SIMILARITY_THRESHOLD", 0.30
    )

    monkeypatch.setattr(
        settings, "GEMINI_SIMILARITY_THRESHOLD", 0.70
    )

    store = create_vector_store(provider)

    retriever = RetrieverService(store)

    retriever.retrieve("Machine learning")

    store.similarity_search_with_score.assert_called_once_with(
        query="Machine learning",
        top_k=settings.TOP_K,
        document_id=None,
        threshold=expected_threshold,
        allowed_document_ids=["doc-1", "doc-2"],
    )

    store.similarity_search_with_score.assert_called_once_with(
        query="Machine learning",
        top_k=settings.TOP_K,
        document_id=None,
        threshold=expected_threshold,
        allowed_document_ids=["doc-1", "doc-2"],
    )


# ==========================================
# Similarity normalization and ranking
# ==========================================

def test_retrieve_returns_similarity():

    store = create_vector_store()

    store.similarity_search_with_score.return_value = [
        (create_document("Second"), 0.75),
        (create_document("First"), 0.95),
        (create_document("Irrelevant"), 0.10),
    ]

    retriever = RetrieverService(store)

    results = retriever.retrieve(
        query="Test query",
        similarity_threshold=0.70,
    )

    assert len(results) == 2

    assert results[0]["content"] == "First"

    assert results[0]["similarity"] == 0.95

    assert results[0]["distance"] == pytest.approx(0.05)

    assert results[0]["rank"] == 1

    assert results[1]["rank"] == 2


# ==========================================
# Custom retrieval parameters
# ==========================================

def test_explicit_options():

    store = create_vector_store("pgvector")

    retriever = RetrieverService(store)

    retriever.retrieve(
        query="  Test query  ",
        k=3,
        document_id="doc-1",
        similarity_threshold=0.85,
    )

    store.similarity_search_with_score.assert_called_once_with(
        query="Test query",
        top_k=3,
        document_id="doc-1",
        threshold=0.85,
        allowed_document_ids=["doc-1"],
    )

    store.similarity_search_with_score.assert_called_once_with(
        query="Test query",
        top_k=3,
        document_id="doc-1",
        threshold=0.85,
        allowed_document_ids=["doc-1"],
    )


# ==========================================
# Existing response contract
# ==========================================

def test_context_response():

    store = create_vector_store()

    store.similarity_search_with_score.return_value = [
        (create_document(), 0.95)
    ]

    retriever = RetrieverService(store)

    result = retriever.retrieve_context(
        query="Machine learning",
        similarity_threshold=0.70,
    )

    assert set(result) == {
        "query",
        "document_id",
        "total_chunks",
        "has_context",
        "context",
        "sources",
        "chunks",
    }

    assert result["total_chunks"] == 1

    assert result["has_context"]

    assert "[Source 1]" in result["context"]

    assert "sample.pdf" in result["context"]

    source = result["sources"][0]

    assert source["source_id"] == 1
    assert source["document_id"] == "doc-1"
    assert source["file_name"] == "sample.pdf"
    assert source["page"] == 1
    assert source["chunk_id"] == "chunk-1"
    assert source["similarity"] == 0.95


# ==========================================
# Document-specific isolation
# ==========================================

def test_document_scope():

    store = create_vector_store()

    store.similarity_search_with_score.return_value = [
        (create_document("First", "doc-1"), 0.90),
        (create_document("Second", "doc-2"), 0.95),
    ]

    retriever = RetrieverService(store)

    results = retriever.retrieve(
        query="Test query",
        document_id="doc-1",
        similarity_threshold=0.70,
    )

    assert len(results) == 1

    assert results[0]["metadata"]["document_id"] == "doc-1"


# ==========================================
# No relevant context
# ==========================================

def test_empty_context():

    retriever = RetrieverService(
        create_vector_store()
    )

    result = retriever.retrieve_context(
        "Unknown question"
    )

    assert result["total_chunks"] == 0
    assert result["has_context"] is False
    assert result["context"] == ""
    assert result["sources"] == []
    assert result["chunks"] == []


# ==========================================
# Invalid queries
# ==========================================

@pytest.mark.parametrize("query", ["", "   "])
def test_empty_query(query):

    store = create_vector_store()

    retriever = RetrieverService(store)

    with pytest.raises(ValueError):

        retriever.retrieve(query)

    store.similarity_search_with_score.assert_not_called()


# ==========================================
# Invalid retrieval limits
# ==========================================

@pytest.mark.parametrize("k", [0, -1, True, 1.5])
def test_invalid_k(k):

    retriever = RetrieverService(
        create_vector_store()
    )

    with pytest.raises(ValueError):

        retriever.retrieve(
            query="Test query",
            k=k,
        )


# ==========================================
# Invalid similarity thresholds
# ==========================================

@pytest.mark.parametrize(
    "threshold",
    [
        -1.1,
        1.1,
        float("nan"),
        float("inf"),
        True,
        "0.70",
    ],
)
def test_invalid_threshold(threshold):

    retriever = RetrieverService(
        create_vector_store()
    )

    with pytest.raises(ValueError):

        retriever.retrieve(
            query="Test query",
            similarity_threshold=threshold,
        )


# ==========================================
# Invalid provider scores
# ==========================================

@pytest.mark.parametrize(
    "score",
    [
        float("nan"),
        float("inf"),
        1.1,
        True,
    ],
)
def test_invalid_score(score):

    store = create_vector_store()

    store.similarity_search_with_score.return_value = [
        (create_document(), score)
    ]

    retriever = RetrieverService(store)

    with pytest.raises(VectorStoreError):

        retriever.retrieve("Test query")


# ==========================================
# Provider failure propagation
# ==========================================

def test_provider_failure():

    store = create_vector_store()

    store.similarity_search_with_score.side_effect = (
        VectorStoreError("Temporary provider failure.")
    )

    retriever = RetrieverService(store)

    with pytest.raises(VectorStoreError):

        retriever.retrieve("Test query")


# ==========================================
# Active provider resolution
# ==========================================

def test_active_provider_resolution():

    local_store = create_vector_store("chroma")

    cloud_store = create_vector_store("pgvector")

    with patch(
        "app.services.retriever.get_vector_store_provider",
        side_effect=[local_store, cloud_store],
    ):

        local_retriever = get_retriever_service()

        cloud_retriever = get_retriever_service()

        assert local_retriever.vector_store is local_store

        assert cloud_retriever.vector_store is cloud_store