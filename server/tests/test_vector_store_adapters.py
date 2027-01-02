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


@pytest.fixture(
    params=["chroma", "pgvector"]
)
def adapter(request):

    service = MagicMock()

    if request.param == "chroma":

        instance = ChromaVectorStoreAdapter(
            service=service
        )

    else:

        instance = PgVectorStoreAdapter(
            service=service
        )

    return instance, service


def test_provider_name(adapter):

    instance, _ = adapter

    assert instance.get_provider_name() in {
        "chroma",
        "pgvector",
    }


def test_add_documents(adapter):

    instance, service = adapter

    documents = [
        Document(
            page_content="Test chunk",
            metadata={
                "document_id": "document-id",
                "chunk_id": "chunk-id",
            },
        )
    ]

    service.add_documents.return_value = [
        "chunk-id"
    ]

    assert instance.add_documents(
        documents,
        "document-id",
    ) == ["chunk-id"]

    if instance.get_provider_name() == "chroma":

        service.add_documents.assert_called_once_with(
            documents=documents,
        )

    else:

        service.add_documents.assert_called_once_with(
            documents=documents,
            document_id="document-id",
        )


def test_get_document_chunks(adapter):

    instance, service = adapter

    if instance.get_provider_name() == "chroma":

        service.get_document_chunks.return_value = {
            "ids": [],
            "documents": [],
            "metadatas": [],
        }

    else:

        service.get_document_chunks.return_value = []

    assert instance.get_document_chunks(
        "document-id"
    ) == []

    service.get_document_chunks.assert_called_once_with(
        "document-id"
    )

def test_delete_document(adapter):

    instance, service = adapter

    service.delete_document.return_value = 3

    assert instance.delete_document(
        "document-id"
    ) == 3

    service.delete_document.assert_called_once_with(
        "document-id"
    )


def test_count(adapter):

    instance, service = adapter

    service.count.return_value = 10

    assert instance.count() == 10


def test_empty_query(adapter):

    instance, service = adapter

    with pytest.raises(VectorStoreError):

        instance.similarity_search_with_score(
            ""
        )

    service.similarity_search_with_score \
        .assert_not_called()


def test_invalid_top_k(adapter):

    instance, service = adapter

    with pytest.raises(VectorStoreError):

        instance.similarity_search_with_score(
            "Test question",
            top_k=0,
        )

    service.similarity_search_with_score \
        .assert_not_called()


def test_unified_similarity_scores(adapter):

    instance, service = adapter

    document = Document(
        page_content="Relevant chunk"
    )

    if instance.get_provider_name() == "chroma":

        raw_score = 0.1

    else:

        raw_score = 0.9

    service.similarity_search_with_score \
        .return_value = [
            (document, raw_score)
        ]

    results = instance.similarity_search_with_score(
        "Test question",
        threshold=0.7,
    )

    assert len(results) == 1

    assert results[0][1] == pytest.approx(0.9)


def test_chroma_search_arguments():

    service = MagicMock()

    service.similarity_search_with_score \
        .return_value = []

    adapter = ChromaVectorStoreAdapter(
        service=service
    )

    adapter.similarity_search_with_score(
        query="Test question",
        top_k=3,
        document_id="document-id",
        threshold=0.3,
    )

    service.similarity_search_with_score \
        .assert_called_once_with(
            query="Test question",
            k=3,
            document_id="document-id",
        )


def test_pgvector_search_arguments():

    service = MagicMock()

    service.similarity_search_with_score \
        .return_value = []

    adapter = PgVectorStoreAdapter(
        service=service
    )

    adapter.similarity_search_with_score(
        query="Test question",
        top_k=3,
        document_id="document-id",
        threshold=0.7,
    )

    service.similarity_search_with_score \
        .assert_called_once_with(
            query="Test question",
            top_k=3,
            document_id="document-id",
            threshold=0.7,
        )


def test_chroma_default_threshold():

    service = MagicMock()

    adapter = ChromaVectorStoreAdapter(
        service=service
    )

    assert adapter.threshold == pytest.approx(
        0.30
    )


def test_pgvector_default_threshold():

    service = MagicMock()

    adapter = PgVectorStoreAdapter(
        service=service
    )

    assert adapter.threshold == pytest.approx(
        0.70
    )
