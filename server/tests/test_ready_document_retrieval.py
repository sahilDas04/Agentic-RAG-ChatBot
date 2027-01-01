from uuid import uuid4
from unittest.mock import Mock

import pytest

from sqlalchemy.orm import sessionmaker

from langchain_core.documents import Document

from app.config import settings
from app.database.models import DocumentModel
from app.services.retriever import RetrieverService

from app.services.vector_store_base import (
    BaseVectorStoreService,
)

from tests.test_ready_documents import (
    ready_document_environment,
)


def create_store(provider="chroma"):

    store = Mock(spec=BaseVectorStoreService)

    store.get_provider_name.return_value = provider

    store.similarity_search_with_score.return_value = []

    return store


def create_chunk(document_id, content="Machine learning"):

    return Document(
        page_content=content,
        metadata={
            "document_id": document_id,
            "source": "sample.txt",
            "page": 1,
            "chunk_id": str(uuid4()),
        },
    )


@pytest.fixture
def retrieval_environment(
    ready_document_environment,
):

    db, ids = ready_document_environment

    SessionLocal = sessionmaker(
        bind=db.get_bind(),
        expire_on_commit=False,
    )

    return SessionLocal, ids


# ==========================================
# Ready documents and provider thresholds
# ==========================================

@pytest.mark.parametrize(
    "provider,threshold",
    [
        ("chroma", 0.30),
        ("pgvector", 0.70),
    ],
)
def test_ready_provider_retrieval(
    retrieval_environment,
    monkeypatch,
    provider,
    threshold,
):

    SessionLocal, ids = retrieval_environment

    monkeypatch.setattr(
        settings, "SIMILARITY_THRESHOLD", 0.30
    )

    monkeypatch.setattr(
        settings, "GEMINI_SIMILARITY_THRESHOLD", 0.70
    )

    store = create_store(provider)

    store.similarity_search_with_score.return_value = [
        (create_chunk(ids["processing"]), 0.99),
        (create_chunk(ids["ready_1"]), 0.90),
        (create_chunk(ids["ready_2"]), 0.85),
    ]

    retriever = RetrieverService(
        vector_store=store,
        session_factory=SessionLocal,
    )

    results = retriever.retrieve(
        "Machine learning",
        k=2,
    )

    assert len(results) == 2

    assert results[0]["rank"] == 1
    assert results[1]["rank"] == 2

    arguments = (
        store.similarity_search_with_score
        .call_args.kwargs
    )

    assert arguments["threshold"] == threshold

    assert set(arguments["allowed_document_ids"]) == {
        ids["ready_1"],
        ids["ready_2"],
    }


# ==========================================
# Selected ready document
# ==========================================

def test_selected_ready_document(
    retrieval_environment,
):

    SessionLocal, ids = retrieval_environment

    store = create_store()

    store.similarity_search_with_score.return_value = [
        (create_chunk(ids["ready_1"]), 0.95)
    ]

    retriever = RetrieverService(
        store,
        SessionLocal,
    )

    results = retriever.retrieve(
        query="Machine learning",
        document_id=ids["ready_1"],
    )

    assert len(results) == 1

    arguments = (
        store.similarity_search_with_score
        .call_args.kwargs
    )

    assert arguments["allowed_document_ids"] == [
        ids["ready_1"]
    ]


# ==========================================
# Skip non-ready and missing documents
# ==========================================

@pytest.mark.parametrize(
    "status",
    ["processing", "error", "deleting", "missing"],
)
def test_unavailable_document(
    retrieval_environment,
    status,
):

    SessionLocal, ids = retrieval_environment

    store = create_store()

    retriever = RetrieverService(
        store,
        SessionLocal,
    )

    document_id = (
        str(uuid4())
        if status == "missing"
        else ids[status]
    )

    result = retriever.retrieve_context(
        query="Machine learning",
        document_id=document_id,
    )

    assert result["has_context"] is False

    assert result["chunks"] == []

    store.similarity_search_with_score.assert_not_called()


# ==========================================
# No ready documents
# ==========================================

def test_no_ready_documents(
    retrieval_environment,
):

    SessionLocal, ids = retrieval_environment

    with SessionLocal() as db:

        for name in ["ready_1", "ready_2"]:

            record = db.get(
                DocumentModel,
                ids[name],
            )

            record.status = "deleting"

        db.commit()

    store = create_store()

    retriever = RetrieverService(
        store,
        SessionLocal,
    )

    result = retriever.retrieve_context(
        "Machine learning"
    )

    assert result["total_chunks"] == 0
    assert result["has_context"] is False
    assert result["context"] == ""
    assert result["sources"] == []

    store.similarity_search_with_score.assert_not_called()


# ==========================================
# Status changes during vector retrieval
# ==========================================

def test_status_changes_during_search(
    retrieval_environment,
):

    SessionLocal, ids = retrieval_environment

    store = create_store()

    def search(*args, **kwargs):

        with SessionLocal() as db:

            record = db.get(
                DocumentModel,
                ids["ready_1"],
            )

            record.status = "deleting"

            db.commit()

        return [
            (create_chunk(ids["ready_1"]), 0.99),
            (create_chunk(ids["ready_2"]), 0.90),
        ]

    store.similarity_search_with_score.side_effect = search

    retriever = RetrieverService(
        store,
        SessionLocal,
    )

    results = retriever.retrieve(
        "Machine learning"
    )

    assert len(results) == 1

    assert results[0]["metadata"]["document_id"] == (
        ids["ready_2"]
    )

    assert results[0]["rank"] == 1


# ==========================================
# Database failure must not broaden search
# ==========================================

def test_database_failure():

    store = create_store()

    session_factory = Mock(
        side_effect=RuntimeError(
            "Database unavailable."
        )
    )

    retriever = RetrieverService(
        store,
        session_factory,
    )

    with pytest.raises(RuntimeError):

        retriever.retrieve(
            "Machine learning"
        )

    store.similarity_search_with_score.assert_not_called()


# ==========================================
# Reject results without document metadata
# ==========================================

def test_missing_document_metadata(
    retrieval_environment,
):

    SessionLocal, ids = retrieval_environment

    store = create_store()

    store.similarity_search_with_score.return_value = [
        (
            Document(
                page_content="Unknown document",
                metadata={},
            ),
            0.99,
        )
    ]

    retriever = RetrieverService(
        store,
        SessionLocal,
    )

    assert retriever.retrieve(
        "Machine learning"
    ) == []