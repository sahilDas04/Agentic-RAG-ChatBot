from uuid import uuid4
from unittest.mock import MagicMock
import pytest
from sqlalchemy.orm import sessionmaker
from app.config import settings
from app.database.engine_factory import (
    create_sqlite_engine,
)
from app.database.models import (
    DocumentModel,
    ChatSession,
    ChatMessage,
)
from app.services.local_storage import (
    LocalStorageService,
)
from app.services.document_deletion import (
    DocumentDeletionService,
    DocumentDeletionError,
    DocumentNotFoundError,
    DocumentBusyError,
)
from app.utils.document_paths import (
    DocumentPathError,
)



@pytest.fixture
def deletion_environment(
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

    monkeypatch.setattr(
        settings,
        "DATABASE_URL",
        f"sqlite:///{tmp_path / 'test.db'}",
    )

    monkeypatch.setattr(
        settings,
        "UPLOAD_PATH",
        str(tmp_path / "uploads"),
    )

    engine = create_sqlite_engine()

    DocumentModel.__table__.create(engine)

    ChatSession.__table__.create(engine)

    ChatMessage.__table__.create(engine)

    SessionLocal = sessionmaker(
        bind=engine,
        expire_on_commit=False,
    )

    storage = LocalStorageService(
        root_path=settings.UPLOAD_PATH
    )

    vectors = MagicMock()

    # Resource verification after vector cleanup
    vectors.get_document_chunks.return_value = []

    vectors.get_provider_name.return_value = (
        "chroma"
    )

    vectors.delete_document.return_value = 1

    with SessionLocal() as db:

        service = DocumentDeletionService(
            db=db,
            storage_service=storage,
            vector_store=vectors,
        )

        yield service, db, storage, vectors

    engine.dispose()


def create_document(
    db,
    storage,
    legacy=False,
    status="ready",
):

    document_id = str(uuid4())

    content = b"Machine learning fundamentals."

    if legacy:

        file_path = (
            storage.root
            / document_id
            / "document.txt"
        )

        file_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        file_path.write_bytes(content)

        stored_path = str(file_path)

    else:

        object_path = (
            f"documents/{document_id}/original.txt"
        )

        storage.upload_file(
            object_path=object_path,
            content=content,
            content_type="text/plain",
        )

        file_path = storage.root / object_path

        stored_path = f"local://{object_path}"

    document = DocumentModel(
        id=document_id,
        file_name="sample.txt",
        file_path=stored_path,
        file_type="txt",
        file_size=len(content),
        total_chunks=1,
        status=status,
    )

    db.add(document)

    db.commit()

    return document, file_path


def test_delete_managed_document(
    deletion_environment,
):

    service, db, storage, vectors = (
        deletion_environment
    )

    document, path = create_document(
        db, storage
    )

    document_id = document.id

    result = service.delete_document(
        document_id
    )

    assert result["deleted_chunks"] == 1

    assert result["document_id"] == document_id

    assert db.get(
        DocumentModel,
        document_id,
    ) is None

    assert not path.exists()

    vectors.delete_document.assert_called_once_with(
        document_id
    )


def test_delete_legacy_document(
    deletion_environment,
):

    service, db, storage, vectors = (
        deletion_environment
    )

    document, path = create_document(
        db, storage, legacy=True
    )

    service.delete_document(document.id)

    assert not path.exists()

    assert not path.parent.exists()


def test_missing_document(
    deletion_environment,
):

    service, db, storage, vectors = (
        deletion_environment
    )

    with pytest.raises(DocumentNotFoundError):

        service.delete_document(str(uuid4()))

    vectors.delete_document.assert_not_called()


def test_processing_document_rejected(
    deletion_environment,
):

    service, db, storage, vectors = (
        deletion_environment
    )

    document, path = create_document(
        db,
        storage,
        status="processing",
    )

    with pytest.raises(DocumentBusyError):

        service.delete_document(document.id)

    assert path.exists()

    vectors.delete_document.assert_not_called()


def test_vector_failure_preserves_file(
    deletion_environment,
):

    service, db, storage, vectors = (
        deletion_environment
    )

    document, path = create_document(
        db, storage
    )

    vectors.delete_document.side_effect = (
        RuntimeError("Vector deletion failed")
    )

    with pytest.raises(DocumentDeletionError):

        service.delete_document(document.id)

    db.refresh(document)

    assert document.status == "deleting"

    assert path.exists()


def test_storage_failure_preserves_record(
    deletion_environment,
    monkeypatch,
):

    service, db, storage, vectors = (
        deletion_environment
    )

    document, path = create_document(
        db, storage
    )

    monkeypatch.setattr(
        storage,
        "delete_file",
        MagicMock(
            side_effect=RuntimeError(
                "Storage unavailable"
            )
        ),
    )

    with pytest.raises(DocumentDeletionError):

        service.delete_document(document.id)

    db.refresh(document)

    assert document.status == "deleting"

    assert path.exists()


def test_retry_failed_deletion(
    deletion_environment,
):

    service, db, storage, vectors = (
        deletion_environment
    )

    document, path = create_document(
        db, storage
    )

    document_id = document.id

    vectors.delete_document.side_effect = (
        RuntimeError("Temporary failure")
    )

    with pytest.raises(DocumentDeletionError):

        service.delete_document(document_id)

    vectors.delete_document.side_effect = None

    result = service.delete_document(
        document_id
    )

    assert result["deleted_chunks"] == 1

    assert not path.exists()

    assert db.get(
        DocumentModel,
        document_id,
    ) is None


def test_missing_original_file(
    deletion_environment,
):

    service, db, storage, vectors = (
        deletion_environment
    )

    document, path = create_document(
        db, storage
    )

    path.unlink()

    document_id = document.id

    service.delete_document(document_id)

    assert db.get(
        DocumentModel,
        document_id,
    ) is None


def test_delete_zero_chunks(
    deletion_environment,
):

    service, db, storage, vectors = (
        deletion_environment
    )

    document, path = create_document(
        db, storage
    )

    vectors.delete_document.return_value = 0

    result = service.delete_document(
        document.id
    )

    assert result["deleted_chunks"] == 0

    assert not path.exists()


def test_other_documents_preserved(
    deletion_environment,
):

    service, db, storage, vectors = (
        deletion_environment
    )

    first, first_path = create_document(
        db, storage
    )

    second, second_path = create_document(
        db, storage
    )

    service.delete_document(first.id)

    assert not first_path.exists()

    assert second_path.exists()

    assert db.get(
        DocumentModel,
        second.id,
    ) is not None


def test_unsafe_path_rejected(
    deletion_environment,
):

    service, db, storage, vectors = (
        deletion_environment
    )

    first, first_path = create_document(
        db, storage
    )

    second, second_path = create_document(
        db, storage
    )

    first.file_path = second.file_path

    db.commit()

    with pytest.raises(DocumentPathError):

        service.delete_document(first.id)

    assert first_path.exists()

    assert second_path.exists()

    vectors.delete_document.assert_not_called()


def test_legacy_extra_files_preserved(
    deletion_environment,
):

    service, db, storage, vectors = (
        deletion_environment
    )

    document, path = create_document(
        db, storage, legacy=True
    )

    extra_file = path.parent / "keep.txt"

    extra_file.write_text(
        "Do not delete",
        encoding="utf-8",
    )

    service.delete_document(document.id)

    assert not path.exists()

    assert extra_file.exists()


def test_chat_history_preserved(
    deletion_environment,
):

    service, db, storage, vectors = (
        deletion_environment
    )

    document, path = create_document(
        db, storage
    )

    session = ChatSession(
        title="Test Chat"
    )

    db.add(session)

    db.flush()

    message = ChatMessage(
        session_id=session.id,
        document_id=document.id,
        role="user",
        content="What is machine learning?",
    )

    db.add(message)

    db.commit()

    message_id = message.id

    session_id = session.id

    service.delete_document(document.id)

    db.expire_all()

    saved_message = db.get(
        ChatMessage,
        message_id,
    )

    assert saved_message is not None

    assert saved_message.document_id is None

    assert saved_message.content == (
        "What is machine learning?"
    )

    assert db.get(
        ChatSession,
        session_id,
    ) is not None


def test_invalid_vector_deletion_count(
    deletion_environment,
):

    service, db, storage, vectors = (
        deletion_environment
    )

    document, path = create_document(
        db, storage
    )

    vectors.delete_document.return_value = None

    with pytest.raises(DocumentDeletionError):

        service.delete_document(document.id)

    assert path.exists()

    db.refresh(document)

    assert document.status == "deleting"

def test_remaining_vectors_preserve_record(
    deletion_environment,
):

    from langchain_core.documents import Document

    service, db, storage, vectors = (
        deletion_environment
    )

    document, path = create_document(
        db, storage
    )

    vectors.get_document_chunks.return_value = [
        Document(page_content="Remaining chunk")
    ]

    with pytest.raises(DocumentDeletionError):

        service.delete_document(document.id)

    db.refresh(document)

    assert document.status == "deleting"

    assert path.exists()


def test_unverified_file_deletion_preserves_record(
    deletion_environment,
    monkeypatch,
):

    service, db, storage, vectors = (
        deletion_environment
    )

    document, path = create_document(
        db, storage
    )

    # Simulate a provider acknowledging deletion
    # without actually removing the object.
    monkeypatch.setattr(
        storage,
        "delete_file",
        MagicMock(),
    )

    with pytest.raises(DocumentDeletionError):

        service.delete_document(document.id)

    db.refresh(document)

    assert document.status == "deleting"

    assert path.exists()