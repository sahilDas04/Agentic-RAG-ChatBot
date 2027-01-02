from unittest.mock import MagicMock
import pytest
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import sessionmaker
from app.config import settings
from app.database.models import DocumentModel
from app.services.local_storage import (
    LocalStorageService,
)
from app.services.document_processor import (
    DocumentProcessor,
    DocumentProcessingError,
)
from app.services.storage_base import (
    StorageValidationError,
)


@pytest.fixture
def processor_environment(
    tmp_path,
    monkeypatch,
):

    monkeypatch.setattr(
        settings, "DATABASE_PROVIDER", "sqlite"
    )

    monkeypatch.setattr(
        settings, "EMBEDDING_PROVIDER", "huggingface"
    )

    monkeypatch.setattr(
        settings, "VECTOR_STORE_PROVIDER", "chroma"
    )

    monkeypatch.setattr(
        settings, "STORAGE_PROVIDER", "local"
    )

    engine = create_engine(
        f"sqlite:///{tmp_path / 'test.db'}"
    )

    DocumentModel.__table__.create(engine)

    SessionLocal = sessionmaker(
        bind=engine,
        expire_on_commit=False,
    )

    storage = LocalStorageService(
        root_path=tmp_path / "uploads"
    )

    vectors = MagicMock()

    # Resource verification after vector cleanup
    vectors.get_document_chunks.return_value = []

    vectors.get_provider_name.return_value = (
        "chroma"
    )

    def index_documents(documents, document_id):

        return [
            document.metadata["chunk_id"]
            for document in documents
        ]

    vectors.add_documents.side_effect = (
        index_documents
    )

    with SessionLocal() as db:

        processor = DocumentProcessor(
            db=db,
            storage_service=storage,
            vector_store=vectors,
        )

        yield processor, db, storage, vectors

    engine.dispose()


def count_documents(db):

    return db.scalar(
        select(func.count())
        .select_from(DocumentModel)
    )


def test_successful_processing(
    processor_environment,
):

    processor, db, storage, vectors = (
        processor_environment
    )

    record = processor.process_document(
    content=b"Machine learning is a branch of artificial intelligence.",
    file_name="sample.txt",
    )

    assert record.status == "ready"

    assert record.total_chunks >= 1

    assert count_documents(db) == 1

    vectors.add_documents.assert_called_once()


def test_original_file_persistence(
    processor_environment,
):

    processor, db, storage, vectors = (
        processor_environment
    )

    content = b"Original document content."

    record = processor.process_document(
        content,
        "sample.txt",
    )

    object_path = record.file_path.removeprefix(
        "local://"
    )

    assert storage.download_file(
        object_path
    ) == content


def test_document_metadata(
    processor_environment,
):

    processor, db, storage, vectors = (
        processor_environment
    )

    content = b"Machine learning."

    record = processor.process_document(
        content,
        "original.txt",
    )

    assert record.file_name == "original.txt"

    assert record.file_type == "txt"

    assert record.file_size == len(content)

    assert record.file_path.startswith(
        "local://documents/"
    )



def test_parent_record_exists_before_indexing(
    processor_environment,
):

    processor, db, storage, vectors = (
        processor_environment
    )

    def index_documents(documents, document_id):

        # Verify visibility from an independent session.
        SessionLocal = sessionmaker(
            bind=db.get_bind()
        )

        with SessionLocal() as independent_db:

            record = independent_db.get(
                DocumentModel,
                document_id,
            )

            assert record is not None

            assert record.status == "processing"

        return [
            document.metadata["chunk_id"]
            for document in documents
        ]

    vectors.add_documents.side_effect = (
        index_documents
    )

    record = processor.process_document(
        content=b"Test document.",
        file_name="sample.txt",
    )

    assert record.status == "ready"


def test_invalid_upload_creates_no_record(
    processor_environment,
):

    processor, db, storage, vectors = (
        processor_environment
    )

    with pytest.raises(StorageValidationError):

        processor.process_document(
            b"",
            "sample.txt",
        )

    assert count_documents(db) == 0

    vectors.add_documents.assert_not_called()


def test_vector_failure_cleanup(
    processor_environment,
):

    processor, db, storage, vectors = (
        processor_environment
    )

    vectors.add_documents.side_effect = (
        RuntimeError("Indexing failed")
    )

    with pytest.raises(DocumentProcessingError):

        processor.process_document(
            b"Test document.",
            "sample.txt",
        )

    assert count_documents(db) == 0

    assert not list(
        storage.root.rglob("*.txt")
    )

    vectors.delete_document.assert_called_once()


def test_storage_failure_cleanup(
    processor_environment,
    monkeypatch,
):

    processor, db, storage, vectors = (
        processor_environment
    )

    def fail_upload(**kwargs):

        raise RuntimeError("Storage unavailable")

    monkeypatch.setattr(
        storage,
        "upload_file",
        fail_upload,
    )

    with pytest.raises(DocumentProcessingError):

        processor.process_document(
            b"Test document.",
            "sample.txt",
        )

    assert count_documents(db) == 0

    vectors.add_documents.assert_not_called()


def test_chunk_count_mismatch(
    processor_environment,
):

    processor, db, storage, vectors = (
        processor_environment
    )

    vectors.add_documents.side_effect = None

    vectors.add_documents.return_value = []

    with pytest.raises(DocumentProcessingError):

        processor.process_document(
            b"Test document.",
            "sample.txt",
        )

    assert count_documents(db) == 0

    assert not list(
        storage.root.rglob("*.txt")
    )


def test_cleanup_failure_preserves_error_record(
    processor_environment,
):

    processor, db, storage, vectors = (
        processor_environment
    )

    vectors.add_documents.side_effect = (
        RuntimeError("Indexing failed")
    )

    vectors.delete_document.side_effect = (
        RuntimeError("Cleanup failed")
    )

    with pytest.raises(DocumentProcessingError):

        processor.process_document(
            b"Test document.",
            "sample.txt",
        )

    record = db.scalars(
        select(DocumentModel)
    ).one()

    assert record.status == "error"


def test_multiple_documents_are_isolated(
    processor_environment,
):

    processor, db, storage, vectors = (
        processor_environment
    )

    first = processor.process_document(
        b"First document.",
        "sample.txt",
    )

    second = processor.process_document(
        b"Second document.",
        "sample.txt",
    )

    assert first.id != second.id

    assert first.file_path != second.file_path

    assert count_documents(db) == 2


def test_failed_upload_preserves_other_documents(
    processor_environment,
):

    processor, db, storage, vectors = (
        processor_environment
    )

    first = processor.process_document(
        b"Existing document.",
        "existing.txt",
    )

    vectors.add_documents.side_effect = (
        RuntimeError("Indexing failed")
    )

    with pytest.raises(DocumentProcessingError):

        processor.process_document(
            b"Failed document.",
            "failed.txt",
        )

    assert count_documents(db) == 1

    assert db.get(
        DocumentModel,
        first.id,
    ).status == "ready"

    assert storage.download_file(
        first.file_path.removeprefix("local://")
    ) == b"Existing document."


def test_storage_provider_mismatch(
    processor_environment,
):

    processor, db, storage, vectors = (
        processor_environment
    )

    invalid_storage = MagicMock()

    invalid_storage.get_provider_name.return_value = (
        "supabase"
    )

    with pytest.raises(DocumentProcessingError):

        DocumentProcessor(
            db=db,
            storage_service=invalid_storage,
            vector_store=vectors,
        )


def test_vector_provider_mismatch(
    processor_environment,
):

    processor, db, storage, vectors = (
        processor_environment
    )

    invalid_vectors = MagicMock()

    invalid_vectors.get_provider_name.return_value = (
        "pgvector"
    )

    with pytest.raises(DocumentProcessingError):

        DocumentProcessor(
            db=db,
            storage_service=storage,
            vector_store=invalid_vectors,
        )

def test_unverified_vector_cleanup_preserves_record(
    processor_environment,
):

    from langchain_core.documents import Document

    processor, db, storage, vectors = (
        processor_environment
    )

    vectors.add_documents.side_effect = (
        RuntimeError("Indexing failed")
    )

    vectors.get_document_chunks.return_value = [
        Document(page_content="Remaining chunk")
    ]

    with pytest.raises(DocumentProcessingError):

        processor.process_document(
            b"Test document.",
            "sample.txt",
        )

    record = db.scalars(
        select(DocumentModel)
    ).one()

    assert record.status == "error"