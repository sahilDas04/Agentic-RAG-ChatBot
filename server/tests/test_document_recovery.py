from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock
from uuid import uuid4
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.config import settings
from app.database.models import DocumentModel
from app.services.local_storage import (
    LocalStorageService,
)
from app.services.document_deletion import (
    DocumentDeletionService,
)
from app.services.document_recovery import (
    DocumentRecoveryService,
    DocumentRecoveryError,
)

@pytest.fixture
def recovery_environment(
    tmp_path,
    monkeypatch,
):

    configuration = {
        "DATABASE_PROVIDER": "sqlite",
        "EMBEDDING_PROVIDER": "huggingface",
        "VECTOR_STORE_PROVIDER": "chroma",
        "STORAGE_PROVIDER": "local",
        "DOCUMENT_RECOVERY_MIN_AGE_MINUTES": 60,
        "DOCUMENT_RECOVERY_BATCH_SIZE": 20,
        "UPLOAD_PATH": str(tmp_path / "uploads"),
    }

    for name, value in configuration.items():

        monkeypatch.setattr(
            settings,
            name,
            value,
        )

    engine = create_engine(
        f"sqlite:///{tmp_path / 'recovery.db'}"
    )

    DocumentModel.__table__.create(engine)

    SessionLocal = sessionmaker(
        bind=engine,
        expire_on_commit=False,
    )

    storage = LocalStorageService(
        root_path=settings.UPLOAD_PATH
    )

    vectors = MagicMock()

    vectors.get_provider_name.return_value = (
        "chroma"
    )

    vectors.delete_document.return_value = 1

    vectors.get_document_chunks.return_value = []

    with SessionLocal() as db:

        deletion = DocumentDeletionService(
            db=db,
            storage_service=storage,
            vector_store=vectors,
        )

        recovery = DocumentRecoveryService(
            db=db,
            deletion_service=deletion,
        )

        yield recovery, db, storage, vectors

    engine.dispose()


def create_document(
    db,
    storage,
    status="processing",
    age_minutes=120,
):

    document_id = str(uuid4())

    object_path = (
        f"documents/{document_id}/original.txt"
    )

    content = b"Recovery test document."

    storage.upload_file(
        object_path=object_path,
        content=content,
        content_type="text/plain",
    )

    document = DocumentModel(
        id=document_id,
        file_name="sample.txt",
        file_path=f"local://{object_path}",
        file_type="txt",
        file_size=len(content),
        total_chunks=1,
        status=status,
        created_at=(
            datetime.now(timezone.utc)
            - timedelta(minutes=age_minutes)
        ),
    )

    db.add(document)

    db.commit()

    return document, object_path


def test_find_interrupted_upload(
    recovery_environment,
):

    recovery, db, storage, vectors = (
        recovery_environment
    )

    document, path = create_document(
        db,
        storage,
    )

    candidates = recovery.find_candidates()

    assert len(candidates) == 1

    assert candidates[0]["document_id"] == (
        document.id
    )


def test_ready_document_excluded(
    recovery_environment,
):

    recovery, db, storage, vectors = (
        recovery_environment
    )

    create_document(
        db,
        storage,
        status="ready",
    )

    assert recovery.find_candidates() == []


def test_recent_document_excluded(
    recovery_environment,
):

    recovery, db, storage, vectors = (
        recovery_environment
    )

    create_document(
        db,
        storage,
        age_minutes=5,
    )

    assert recovery.find_candidates() == []


def test_dry_run_preserves_resources(
    recovery_environment,
):

    recovery, db, storage, vectors = (
        recovery_environment
    )

    document, path = create_document(
        db,
        storage,
    )

    report = recovery.run()

    assert report["dry_run"] is True

    assert report["candidates"] == 1

    assert report["recovered"] == 0

    assert storage.file_exists(path)

    assert db.get(
        DocumentModel,
        document.id,
    ) is not None

    vectors.delete_document.assert_not_called()


@pytest.mark.parametrize(
    "status",
    ["processing", "error", "deleting"],
)
def test_recover_incomplete_document(
    recovery_environment,
    status,
):

    recovery, db, storage, vectors = (
        recovery_environment
    )

    document, path = create_document(
        db,
        storage,
        status=status,
    )

    document_id = document.id

    result = recovery.recover_document(
        document_id,
        maintenance_confirmed=True,
    )

    assert result["status"] == "recovered"

    assert not storage.file_exists(path)

    assert db.get(
        DocumentModel,
        document_id,
    ) is None


def test_direct_recovery_protects_ready_document(
    recovery_environment,
):

    recovery, db, storage, vectors = (
        recovery_environment
    )

    document, path = create_document(
        db,
        storage,
        status="ready",
    )

    result = recovery.recover_document(
        document.id,
        maintenance_confirmed=True,
    )

    assert result["status"] == "skipped"

    assert storage.file_exists(path)

    vectors.delete_document.assert_not_called()


def test_recovery_requires_confirmation(
    recovery_environment,
):

    recovery, db, storage, vectors = (
        recovery_environment
    )

    document, path = create_document(
        db,
        storage,
    )

    with pytest.raises(DocumentRecoveryError):

        recovery.recover_document(
            document.id
        )

    assert storage.file_exists(path)


def test_apply_requires_confirmation(
    recovery_environment,
):

    recovery, db, storage, vectors = (
        recovery_environment
    )

    with pytest.raises(DocumentRecoveryError):

        recovery.run(dry_run=False)


def test_recovery_is_repeatable(
    recovery_environment,
):

    recovery, db, storage, vectors = (
        recovery_environment
    )

    document, path = create_document(
        db,
        storage,
    )

    document_id = document.id

    recovery.recover_document(
        document_id,
        maintenance_confirmed=True,
    )

    result = recovery.recover_document(
        document_id,
        maintenance_confirmed=True,
    )

    assert result["status"] == "already_removed"


def test_batch_size_limit(
    recovery_environment,
):

    recovery, db, storage, vectors = (
        recovery_environment
    )

    recovery.batch_size = 2

    for _ in range(3):

        create_document(db, storage)

    assert len(
        recovery.find_candidates()
    ) == 2


def test_failed_recovery_preserves_record(
    recovery_environment,
):

    recovery, db, storage, vectors = (
        recovery_environment
    )

    document, path = create_document(
        db,
        storage,
    )

    vectors.delete_document.side_effect = (
        RuntimeError("Temporary failure")
    )

    report = recovery.run(
        dry_run=False,
        maintenance_confirmed=True,
    )

    assert report["failed"] == 1

    assert report["recovered"] == 0

    assert storage.file_exists(path)

    db.refresh(document)

    assert document.status == "deleting"


def test_failed_recovery_can_be_retried(
    recovery_environment,
):

    recovery, db, storage, vectors = (
        recovery_environment
    )

    document, path = create_document(
        db,
        storage,
    )

    vectors.delete_document.side_effect = (
        RuntimeError("Temporary failure")
    )

    recovery.run(
        dry_run=False,
        maintenance_confirmed=True,
    )

    vectors.delete_document.side_effect = None

    report = recovery.run(
        dry_run=False,
        maintenance_confirmed=True,
    )

    assert report["recovered"] == 1

    assert report["failed"] == 0

    assert not storage.file_exists(path)


def test_other_documents_preserved(
    recovery_environment,
):

    recovery, db, storage, vectors = (
        recovery_environment
    )

    failed, failed_path = create_document(
        db,
        storage,
    )

    healthy, healthy_path = create_document(
        db,
        storage,
        status="ready",
    )

    report = recovery.run(
        dry_run=False,
        maintenance_confirmed=True,
    )

    assert report["recovered"] == 1

    assert not storage.file_exists(failed_path)

    assert storage.file_exists(healthy_path)

    assert db.get(
        DocumentModel,
        healthy.id,
    ) is not None


def test_recovery_rejects_unsafe_path(
    recovery_environment,
):

    recovery, db, storage, vectors = (
        recovery_environment
    )

    failed, failed_path = create_document(
        db,
        storage,
    )

    healthy, healthy_path = create_document(
        db,
        storage,
        status="ready",
    )

    failed.file_path = healthy.file_path

    db.commit()

    report = recovery.run(
        dry_run=False,
        maintenance_confirmed=True,
    )

    assert report["failed"] == 1

    assert storage.file_exists(failed_path)

    assert storage.file_exists(healthy_path)

    vectors.delete_document.assert_not_called()
