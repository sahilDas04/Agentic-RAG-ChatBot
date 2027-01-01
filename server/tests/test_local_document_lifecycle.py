from uuid import uuid4
import pytest
from sqlalchemy import create_engine, event, select, func
from sqlalchemy.orm import sessionmaker
from app.config import settings
from app.database.models import DocumentModel
from app.database.schema_manager import initialize_sqlite_schema
from app.services.local_storage import LocalStorageService
from app.services.document_processor import DocumentProcessor
from app.services.document_deletion import DocumentDeletionService


SAMPLE_TEXT = (
    "Machine learning enables computers to "
    "learn patterns from data and make predictions."
)


# Create a valid PDF without extra dependencies
def create_pdf_bytes():

    stream = (
        f"BT /F1 12 Tf 50 750 Td ({SAMPLE_TEXT}) Tj ET"
    ).encode("ascii")

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",

        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",

        (
            b"<< /Type /Page /Parent 2 0 R "
            b"/MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 4 0 R >> >> "
            b"/Contents 5 0 R >>"
        ),

        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",

        (
            f"<< /Length {len(stream)} >>\nstream\n"
            .encode("ascii")
            + stream
            + b"\nendstream"
        ),
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]

    for index, obj in enumerate(objects, start=1):

        offsets.append(len(pdf))

        pdf.extend(
            f"{index} 0 obj\n".encode("ascii")
            + obj
            + b"\nendobj\n"
        )

    xref_position = len(pdf)

    pdf.extend(
        f"xref\n0 {len(offsets)}\n".encode("ascii")
    )

    pdf.extend(b"0000000000 65535 f \n")

    for offset in offsets[1:]:

        pdf.extend(
            f"{offset:010d} 00000 n \n".encode("ascii")
        )

    pdf.extend(
        (
            f"trailer\n"
            f"<< /Size {len(offsets)} /Root 1 0 R >>\n"
            f"startxref\n{xref_position}\n%%EOF\n"
        ).encode("ascii")
    )

    return bytes(pdf)


# ==========================================
# Isolated local integration environment
# ==========================================

@pytest.fixture
def local_environment(tmp_path, monkeypatch):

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

    database_path = tmp_path / "integration.db"
    chroma_path = tmp_path / "chroma"
    upload_path = tmp_path / "uploads"

    collection_name = f"lifecycle_{uuid4().hex}"

    monkeypatch.setattr(
        settings, "DATABASE_URL",
        f"sqlite:///{database_path.as_posix()}"
    )

    monkeypatch.setattr(
        settings, "CHROMA_PATH", str(chroma_path)
    )

    monkeypatch.setattr(
        settings, "COLLECTION_NAME", collection_name
    )

    # Create a separate temporary database.
    engine = create_engine(
        f"sqlite:///{database_path.as_posix()}"
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):

        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    initialize_sqlite_schema(engine)

    SessionLocal = sessionmaker(
        bind=engine,
        expire_on_commit=False,
    )

    # Import local vector dependencies only here.
    from app.services.vector_store import VectorStoreService
    from app.services.chroma_adapter import ChromaVectorStoreAdapter

    storage = LocalStorageService(
        root_path=upload_path
    )

    chroma_service = VectorStoreService(
        persist_directory=str(chroma_path),
        collection_name=collection_name,
    )

    vectors = ChromaVectorStoreAdapter(
        service=chroma_service
    )

    try:

        with SessionLocal() as db:

            processor = DocumentProcessor(
                db=db,
                storage_service=storage,
                vector_store=vectors,
            )

            deletion = DocumentDeletionService(
                db=db,
                storage_service=storage,
                vector_store=vectors,
            )

            yield {
                "db": db,
                "session_factory": SessionLocal,
                "processor": processor,
                "deletion": deletion,
                "storage": storage,
                "vectors": vectors,
            }

    finally:

        engine.dispose()


# ==========================================
# Helper functions
# ==========================================

def count_documents(db):

    return db.scalar(
        select(func.count())
        .select_from(DocumentModel)
    )


def get_object_path(record):

    scheme, object_path = record.file_path.split(
        "://", 1
    )

    assert scheme == "local"

    return object_path


def verify_deleted(environment, document_id, object_path):

    db = environment["db"]
    storage = environment["storage"]
    vectors = environment["vectors"]

    db.expire_all()

    assert db.get(
        DocumentModel, document_id
    ) is None

    assert not storage.file_exists(object_path)

    assert not vectors.get_document_chunks(
        document_id
    )


# ==========================================
# Test 1 and 2: Complete TXT and PDF lifecycle
# ==========================================

@pytest.mark.parametrize(
    "file_type",
    ["txt", "pdf"],
)
def test_complete_document_lifecycle(
    local_environment,
    file_type,
):

    env = local_environment

    db = env["db"]
    processor = env["processor"]
    deletion = env["deletion"]
    storage = env["storage"]
    vectors = env["vectors"]

    assert count_documents(db) == 0

    file_name = f"sample.{file_type}"

    if file_type == "txt":

        content = SAMPLE_TEXT.encode("utf-8")

    else:

        content = create_pdf_bytes()

    # Process and persist the document.
    record = processor.process_document(
        content=content,
        file_name=file_name,
    )

    document_id = record.id
    object_path = get_object_path(record)

    assert record.status == "ready"
    assert record.file_name == file_name
    assert record.file_size == len(content)
    assert record.total_chunks >= 1

    print(f"\n{file_type.upper()} processing successful.")

    # Verify committed database persistence.
    with env["session_factory"]() as independent_db:

        persisted = independent_db.get(
            DocumentModel,
            document_id,
        )

        assert persisted is not None
        assert persisted.status == "ready"

    print("SQLite persistence verified.")

    # Verify original file persistence.
    assert storage.file_exists(object_path)

    assert storage.download_file(
        object_path
    ) == content

    print("Original file persistence verified.")

    # Verify indexed vectors.
    chunks = vectors.get_document_chunks(
        document_id
    )

    assert len(chunks) == record.total_chunks

    print(f"Indexed chunks: {len(chunks)}")

    # Verify semantic retrieval.
    results = vectors.similarity_search_with_score(
        query="Machine learning learns patterns from data.",
        top_k=5,
        document_id=document_id,
        threshold=0.30,
    )

    assert results

    print("Semantic retrieval successful.")

    # Verify document deletion.
    deletion.delete_document(document_id)

    verify_deleted(
        env,
        document_id,
        object_path,
    )

    assert count_documents(db) == 0

    print("Document deletion successful.")
    print("Database, file and vector cleanup verified.")


# ==========================================
# Test 3: Document isolation
# ==========================================

def test_document_isolation(local_environment):

    env = local_environment

    processor = env["processor"]
    deletion = env["deletion"]
    storage = env["storage"]
    vectors = env["vectors"]
    db = env["db"]

    first = processor.process_document(
        content=b"Machine learning identifies patterns.",
        file_name="machine_learning.txt",
    )

    second = processor.process_document(
        content=b"PostgreSQL is a relational database.",
        file_name="database.txt",
    )

    first_id = first.id
    second_id = second.id

    first_path = get_object_path(first)
    second_path = get_object_path(second)

    assert first_id != second_id

    assert count_documents(db) == 2

    assert vectors.get_document_chunks(first_id)
    assert vectors.get_document_chunks(second_id)

    # Delete only the first document.
    deletion.delete_document(first_id)

    verify_deleted(
        env,
        first_id,
        first_path,
    )

    # Confirm the second document remains intact.
    assert count_documents(db) == 1

    assert db.get(
        DocumentModel, second_id
    ) is not None

    assert storage.file_exists(second_path)

    assert vectors.get_document_chunks(second_id)

    print("\nDocument isolation verified.")

    # Remove the remaining test document.
    deletion.delete_document(second_id)

    verify_deleted(
        env,
        second_id,
        second_path,
    )

    assert count_documents(db) == 0

    print("All test resources cleaned successfully.")