from unittest.mock import MagicMock
import pytest
from langchain_core.documents import Document
from app.services.chroma_adapter import (
    ChromaVectorStoreAdapter,
)
from app.services.vector_store_base import (
    VectorStoreError,
)


def test_chroma_document_id_mismatch():

    service = MagicMock()

    adapter = ChromaVectorStoreAdapter(
        service=service
    )

    documents = [
        Document(
            page_content="Test content",
            metadata={
                "document_id": "another-document",
            },
        )
    ]

    with pytest.raises(VectorStoreError):

        adapter.add_documents(
            documents,
            "document-id",
        )

    service.add_documents.assert_not_called()


def test_chroma_chunk_conversion():

    service = MagicMock()

    service.get_document_chunks.return_value = {
        "ids": ["chunk-1"],
        "documents": ["Machine learning"],
        "metadatas": [
            {
                "source": "sample.pdf",
                "page": 2,
                "chunk_index": 0,
            }
        ],
    }

    adapter = ChromaVectorStoreAdapter(
        service=service
    )

    chunks = adapter.get_document_chunks(
        "document-id"
    )

    assert len(chunks) == 1

    assert isinstance(chunks[0], Document)

    assert chunks[0].page_content == (
        "Machine learning"
    )

    assert chunks[0].metadata["page"] == 2

    assert chunks[0].metadata["source"] == (
        "sample.pdf"
    )

    assert chunks[0].metadata["chunk_id"] == (
        "chunk-1"
    )


def test_chroma_chunk_order():

    service = MagicMock()

    service.get_document_chunks.return_value = {
        "ids": ["chunk-2", "chunk-1"],
        "documents": ["Second", "First"],
        "metadatas": [
            {"chunk_index": 1},
            {"chunk_index": 0},
        ],
    }

    adapter = ChromaVectorStoreAdapter(
        service=service
    )

    chunks = adapter.get_document_chunks(
        "document-id"
    )

    assert [
        chunk.page_content
        for chunk in chunks
    ] == ["First", "Second"]


def test_invalid_chroma_response():

    service = MagicMock()

    service.get_document_chunks.return_value = {
        "ids": ["chunk-1"],
        "documents": [],
        "metadatas": [],
    }

    adapter = ChromaVectorStoreAdapter(
        service=service
    )

    with pytest.raises(VectorStoreError):

        adapter.get_document_chunks(
            "document-id"
        )


def test_chroma_missing_metadata():

    service = MagicMock()

    service.get_document_chunks.return_value = {
        "ids": ["chunk-1"],
        "documents": ["Test content"],
        "metadatas": [None],
    }

    adapter = ChromaVectorStoreAdapter(
        service=service
    )

    chunks = adapter.get_document_chunks(
        "document-id"
    )

    assert chunks[0].metadata["document_id"] == (
        "document-id"
    )
