from pathlib import Path
from uuid import uuid4
import pymupdf
import pytest
from app.services.document_loader import (
    DocumentLoader,
)
from app.services.document_processor import (
    DocumentProcessor,
    DocumentExtractionError,
)
from app.services.storage_base import (
    StorageValidationError,
)


@pytest.fixture
def pdf_content():

    with pymupdf.open() as pdf:

        first_page = pdf.new_page()

        first_page.insert_text(
            (72, 72),
            "Machine learning fundamentals.",
        )

        second_page = pdf.new_page()

        second_page.insert_text(
            (72, 72),
            "Supervised learning algorithms.",
        )

        return pdf.tobytes()


def test_extract_txt():

    documents = DocumentProcessor.extract_documents(
        b"Machine learning is a branch of AI.",
        "machine_learning.txt",
    )

    assert len(documents) == 1

    assert "Machine learning" in (
        documents[0].page_content
    )


def test_txt_metadata():

    documents = DocumentProcessor.extract_documents(
        b"Test document content.",
        "original.txt",
    )

    assert documents[0].metadata["source"] == (
        "original.txt"
    )

    assert documents[0].metadata["page"] == 1

    assert documents[0].metadata["file_type"] == "txt"


def test_extract_pdf(pdf_content):

    documents = DocumentProcessor.extract_documents(
        pdf_content,
        "machine_learning.pdf",
    )

    assert len(documents) == 2


def test_pdf_page_metadata(pdf_content):

    documents = DocumentProcessor.extract_documents(
        pdf_content,
        "original.pdf",
    )

    assert [
        document.metadata["page"]
        for document in documents
    ] == [1, 2]

    assert all(
        document.metadata["source"] == "original.pdf"
        for document in documents
    )


def test_utf8_bom():

    documents = DocumentProcessor.extract_documents(
        "Hello world".encode("utf-8-sig"),
        "sample.txt",
    )

    assert documents[0].page_content == "Hello world"


def test_empty_file():

    with pytest.raises(StorageValidationError):

        DocumentProcessor.extract_documents(
            b"",
            "sample.txt",
        )


def test_unsupported_file():

    with pytest.raises(StorageValidationError):

        DocumentProcessor.extract_documents(
            b"Test content",
            "sample.exe",
        )


def test_invalid_pdf():

    with pytest.raises(StorageValidationError):

        DocumentProcessor.extract_documents(
            b"Not a PDF",
            "sample.pdf",
        )


def test_corrupted_pdf():

    with pytest.raises(DocumentExtractionError):

        DocumentProcessor.extract_documents(
            b"%PDF-1.7\nInvalid document",
            "sample.pdf",
        )


def test_blank_pdf():

    with pymupdf.open() as pdf:

        pdf.new_page()

        content = pdf.tobytes()

    with pytest.raises(DocumentExtractionError):

        DocumentProcessor.extract_documents(
            content,
            "blank.pdf",
        )


def test_temporary_file_cleanup(monkeypatch):

    paths = []

    original_loader = DocumentLoader.load_document

    def capture_path(file_path):

        paths.append(Path(file_path))

        return original_loader(file_path)

    monkeypatch.setattr(
        DocumentLoader,
        "load_document",
        capture_path,
    )

    DocumentProcessor.extract_documents(
        b"Temporary document content.",
        "sample.txt",
    )

    assert len(paths) == 1

    assert not paths[0].exists()

    assert not paths[0].parent.exists()


def test_chunk_metadata():

    document_id = str(uuid4())

    documents = DocumentProcessor.extract_documents(
        b"Machine learning fundamentals.",
        "sample.txt",
    )

    chunks = DocumentProcessor.create_chunks(
        documents,
        document_id,
    )

    assert len(chunks) >= 1

    assert all(
        chunk.metadata["document_id"] == document_id
        for chunk in chunks
    )

    assert all(
        chunk.metadata["source"] == "sample.txt"
        for chunk in chunks
    )
