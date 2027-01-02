from uuid import uuid4

import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.models import DocumentModel

from app.services.ready_documents import (
    get_ready_document_ids,
    is_ready_document,
)


# ==========================================
# Isolated test database
# ==========================================

@pytest.fixture
def ready_document_environment(tmp_path):

    engine = create_engine(
        f"sqlite:///{tmp_path / 'ready_documents.db'}"
    )

    DocumentModel.__table__.create(engine)

    SessionLocal = sessionmaker(
        bind=engine,
        expire_on_commit=False,
    )

    ids = {}

    try:

        with SessionLocal() as db:

            for name, status in [
                ("ready_1", "ready"),
                ("ready_2", "ready"),
                ("processing", "processing"),
                ("error", "error"),
                ("deleting", "deleting"),
            ]:

                document_id = str(uuid4())

                ids[name] = document_id

                record = DocumentModel(
                    id=document_id,
                    file_name=f"{name}.txt",
                    file_path=(
                        f"local://documents/"
                        f"{document_id}/{name}.txt"
                    ),
                    file_type="txt",
                    file_size=100,
                    total_chunks=1,
                    status=status,
                )

                db.add(record)

            db.commit()

            yield db, ids

    finally:

        engine.dispose()


# ==========================================
# Test 1: Ready documents only
# ==========================================

def test_only_ready_documents(
    ready_document_environment,
):

    db, ids = ready_document_environment

    result = get_ready_document_ids(db)

    assert set(result) == {
        ids["ready_1"],
        ids["ready_2"],
    }


# ==========================================
# Tests 2–4: Exclude non-ready statuses
# ==========================================

@pytest.mark.parametrize(
    "status",
    ["processing", "error", "deleting"],
)
def test_non_ready_documents_excluded(
    ready_document_environment,
    status,
):

    db, ids = ready_document_environment

    assert not is_ready_document(
        db,
        ids[status],
    )


# ==========================================
# Test 5: Selected ready document
# ==========================================

def test_selected_ready_document(
    ready_document_environment,
):

    db, ids = ready_document_environment

    assert is_ready_document(
        db,
        ids["ready_1"],
    )


# ==========================================
# Test 6: Missing document
# ==========================================

def test_missing_document(
    ready_document_environment,
):

    db, ids = ready_document_environment

    assert not is_ready_document(
        db,
        str(uuid4()),
    )


# ==========================================
# Test 7: Empty selection
# ==========================================

def test_empty_document_selection(
    ready_document_environment,
):

    db, ids = ready_document_environment

    assert get_ready_document_ids(
        db,
        document_ids=[],
    ) == []


# ==========================================
# Test 8: Mixed and duplicate IDs
# ==========================================

def test_mixed_document_selection(
    ready_document_environment,
):

    db, ids = ready_document_environment

    result = get_ready_document_ids(
        db,
        document_ids=[
            ids["ready_1"],
            ids["ready_1"],
            ids["processing"],
            ids["error"],
        ],
    )

    assert result == [ids["ready_1"]]


# ==========================================
# Test 9: Document status changes
# ==========================================

def test_document_status_change(
    ready_document_environment,
):

    db, ids = ready_document_environment

    document_id = ids["ready_1"]

    assert is_ready_document(db, document_id)

    record = db.get(
        DocumentModel,
        document_id,
    )

    record.status = "deleting"

    db.commit()

    assert not is_ready_document(
        db,
        document_id,
    )

    assert get_ready_document_ids(db) == [
        ids["ready_2"]
    ]


# ==========================================
# Test 10: Invalid selection type
# ==========================================

def test_invalid_document_selection(
    ready_document_environment,
):

    db, ids = ready_document_environment

    with pytest.raises(ValueError):

        get_ready_document_ids(
            db,
            document_ids=ids["ready_1"],
        )