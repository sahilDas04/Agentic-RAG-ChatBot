from unittest.mock import MagicMock

import pytest

from langchain_core.documents import Document

from app.services.chroma_adapter import (
    ChromaVectorStoreAdapter,
)

from app.services.pgvector_adapter import (
    PgVectorStoreAdapter,
)

from app.services.vector_store_base import (
    VectorStoreError,
)

from app.utils.vector_store_utils import (
    resolve_document_scope,
)


# ==========================================
# Shared scope validation
# ==========================================

@pytest.mark.parametrize(
    "document_id,allowed,expected",
    [
        (None, None, None),
        (None, [], []),
        ("doc-1", None, ["doc-1"]),
        (None, ["doc-1", "doc-1"], ["doc-1"]),
        ("doc-1", ["doc-1", "doc-2"], ["doc-1"]),
        ("doc-3", ["doc-1", "doc-2"], []),
    ],
)
def test_document_scope(
    document_id,
    allowed,
    expected,
):

    assert resolve_document_scope(
        document_id,
        allowed,
    ) == expected


@pytest.mark.parametrize(
    "allowed",
    ["doc-1", [None], [""], [123]],
)
def test_invalid_scope(allowed):

    with pytest.raises(VectorStoreError):

        resolve_document_scope(
            allowed_document_ids=allowed
        )


# ==========================================
# Both vector adapters
# ==========================================

@pytest.fixture(
    params=["chroma", "pgvector"]
)
def adapter_environment(request):

    service = MagicMock()

    if request.param == "chroma":

        adapter = ChromaVectorStoreAdapter(
            service=service
        )

        score = 0.05

    else:

        adapter = PgVectorStoreAdapter(
            service=service
        )

        score = 0.95

    return adapter, service, score


def test_empty_scope(adapter_environment):

    adapter, service, score = adapter_environment

    assert adapter.similarity_search_with_score(
        query="Machine learning",
        allowed_document_ids=[],
    ) == []

    service.similarity_search_with_score.assert_not_called()


def test_document_outside_scope(adapter_environment):

    adapter, service, score = adapter_environment

    assert adapter.similarity_search_with_score(
        query="Machine learning",
        document_id="doc-3",
        allowed_document_ids=["doc-1", "doc-2"],
    ) == []

    service.similarity_search_with_score.assert_not_called()


def test_scope_forwarding(adapter_environment):

    adapter, service, score = adapter_environment

    document = Document(
        page_content="Machine learning",
        metadata={"document_id": "doc-1"},
    )

    service.similarity_search_with_score.return_value = [
        (document, score)
    ]

    results = adapter.similarity_search_with_score(
        query="Machine learning",
        threshold=0.70,
        allowed_document_ids=["doc-1", "doc-2"],
    )

    assert len(results) == 1

    assert results[0][1] == pytest.approx(0.95)

    assert (
        service.similarity_search_with_score
        .call_args.kwargs["allowed_document_ids"]
        == ["doc-1", "doc-2"]
    )


def test_excluded_result_rejected(adapter_environment):

    adapter, service, score = adapter_environment

    service.similarity_search_with_score.return_value = [
        (
            Document(
                page_content="Excluded document",
                metadata={"document_id": "doc-3"},
            ),
            score,
        )
    ]

    results = adapter.similarity_search_with_score(
        query="Machine learning",
        threshold=0.70,
        allowed_document_ids=["doc-1"],
    )

    assert results == []


# ==========================================
# ChromaDB metadata filter construction
# ==========================================

def test_chroma_metadata_filter():

    from app.services.vector_store import (
        VectorStoreService,
    )

    service = VectorStoreService.__new__(
        VectorStoreService
    )

    service.vector_store = MagicMock()

    service.similarity_search_with_score(
        query="Machine learning",
        k=5,
        allowed_document_ids=["doc-1", "doc-2"],
    )

    service.vector_store.similarity_search_with_score.assert_called_once_with(
        query="Machine learning",
        k=5,
        filter={
            "document_id": {
                "$in": ["doc-1", "doc-2"]
            }
        },
    )


# ==========================================
# pgvector SQL filter before Top-K
# ==========================================

def test_pgvector_sql_filter():

    from app.services.pgvector_store import (
        PgVectorStoreService,
    )

    service = PgVectorStoreService.__new__(
        PgVectorStoreService
    )

    service.top_k = 5
    service.threshold = 0.70
    service.model = "test-model"

    service._prepare_vector = MagicMock(
        return_value=[0.1] * 768
    )

    service.SessionLocal = MagicMock()

    session = (
        service.SessionLocal.return_value
        .__enter__.return_value
    )

    session.execute.return_value.mappings.return_value.all.return_value = []

    service.similarity_search_by_vector(
        query_vector=[0.1] * 768,
        allowed_document_ids=["doc-1", "doc-2"],
    )

    call = session.execute.call_args

    sql = " ".join(str(call.args[0]).split())

    parameters = (
        call.args[1]
        if len(call.args) > 1
        else call.kwargs["params"]
    )

    assert "document_id IN" in sql

    assert sql.index(
        "document_id IN"
    ) < sql.index("ORDER BY")

    assert parameters["allowed_document_0"] == "doc-1"

    assert parameters["allowed_document_1"] == "doc-2"


# ==========================================
# Skip Gemini for empty document scope
# ==========================================

def test_empty_scope_skips_gemini():

    from app.services.pgvector_store import (
        PgVectorStoreService,
    )

    service = PgVectorStoreService.__new__(
        PgVectorStoreService
    )

    service.embedding_service = MagicMock()

    result = service.similarity_search_with_score(
        query="Machine learning",
        allowed_document_ids=[],
    )

    assert result == []

    service.embedding_service.embed_query.assert_not_called()