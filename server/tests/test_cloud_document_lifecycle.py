import os
from uuid import uuid4
from contextlib import contextmanager
import pytest
from sqlalchemy import inspect
from sqlalchemy.orm import sessionmaker
from app.config import settings
from app.database.models import DocumentModel
from app.database.engine_factory import create_database_engine
from app.services import document_processor as processor_module
from app.services.document_processor import DocumentProcessor
from app.services.document_deletion import DocumentDeletionService
from app.services.supabase_storage import SupabaseStorageService
from tests.test_local_document_lifecycle import (
    SAMPLE_TEXT,
    create_pdf_bytes,
)
from app.services.pgvector_store import PgVectorStoreService
from app.services.pgvector_adapter import PgVectorStoreAdapter


# Explicit opt-in for live cloud tests
pytestmark = pytest.mark.skipif(
    os.getenv("RUN_CLOUD_LIFECYCLE_TESTS") != "1",
    reason="Live cloud lifecycle tests are disabled.",
)


# Cloud integration environment
@pytest.fixture
def cloud_environment(monkeypatch):

    monkeypatch.setattr(
        settings, "DATABASE_PROVIDER", "postgresql"
    )

    monkeypatch.setattr(
        settings, "EMBEDDING_PROVIDER", "gemini"
    )

    monkeypatch.setattr(
        settings, "VECTOR_STORE_PROVIDER", "pgvector"
    )

    monkeypatch.setattr(
        settings, "STORAGE_PROVIDER", "supabase"
    )

    engine = create_database_engine("postgresql")

    try:

        assert engine.dialect.name == "postgresql"

        inspector = inspect(engine)

        assert inspector.has_table("documents")
        assert inspector.has_table("document_chunks")

        SessionLocal = sessionmaker(
            bind=engine,
            expire_on_commit=False,
        )

        storage = SupabaseStorageService()

        pgvector_service = PgVectorStoreService(
            engine=engine
        )

        vectors = PgVectorStoreAdapter(
            service=pgvector_service
        )

        assert storage.get_provider_name() == "supabase"
        assert vectors.get_provider_name() == "pgvector"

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


# Verify resource cleanup
def verify_deleted(env, document_id, object_path):

    with env["session_factory"]() as db:

        assert db.get(
            DocumentModel,
            document_id,
        ) is None

    assert not env["storage"].file_exists(
        object_path
    )

    assert not env["vectors"].get_document_chunks(
        document_id
    )


# Safe cloud test document management
@contextmanager
def managed_test_document(
    env,
    monkeypatch,
    content,
    extension,
):

    test_uuid = uuid4()
    document_id = str(test_uuid)

    file_name = (
        f"cloud_test_{test_uuid.hex[:12]}.{extension}"
    )

    object_path = processor_module.build_storage_path(
        document_id=document_id,
        file_name=file_name,
        prefix=settings.SUPABASE_STORAGE_PREFIX,
    )

    expected_file_path = f"supabase://{object_path}"

    storage = env["storage"]
    vectors = env["vectors"]

    # Ensure these resources do not already exist.
    verify_deleted(
        env,
        document_id,
        object_path,
    )

    print(f"\nCloud test document ID: {document_id}")

    allocated = False

    def allocate_uuid():

        nonlocal allocated

        if not allocated:

            allocated = True

            return test_uuid

        return uuid4()

    try:

        # Assign a known test UUID for targeted cleanup.
        with monkeypatch.context() as patch:

            patch.setattr(
                processor_module,
                "uuid4",
                allocate_uuid,
            )

            record = env["processor"].process_document(
                content=content,
                file_name=file_name,
            )

        assert record.id == document_id
        assert record.file_path == expected_file_path

        yield record, object_path

    finally:

        # Use an independent database session for cleanup.
        with env["session_factory"]() as cleanup_db:

            record = cleanup_db.get(
                DocumentModel,
                document_id,
            )

            if record is not None:

                # Never delete a record with unexpected metadata.
                assert record.file_name == file_name
                assert record.file_path == expected_file_path

                # Recovery is limited to this completed
                # synchronous test invocation.
                if record.status == "processing":

                    record.status = "error"
                    cleanup_db.commit()

                deletion = DocumentDeletionService(
                    db=cleanup_db,
                    storage_service=storage,
                    vector_store=vectors,
                )

                deletion.delete_document(document_id)

            else:

                # Recover any partial resources belonging
                # exclusively to this unique test document.
                if vectors.get_document_chunks(document_id):

                    vectors.delete_document(document_id)

                if storage.file_exists(object_path):

                    storage.delete_file(object_path)

        verify_deleted(
            env,
            document_id,
            object_path,
        )


# Test 1 and 2: Complete TXT and PDF lifecycle
@pytest.mark.parametrize(
    "file_type",
    ["txt", "pdf"],
)
def test_cloud_document_lifecycle(
    cloud_environment,
    monkeypatch,
    file_type,
):

    env = cloud_environment

    storage = env["storage"]
    vectors = env["vectors"]
    deletion = env["deletion"]

    if file_type == "txt":

        content = SAMPLE_TEXT.encode("utf-8")

    else:

        content = create_pdf_bytes()

    with managed_test_document(
        env,
        monkeypatch,
        content,
        file_type,
    ) as (record, object_path):

        document_id = record.id

        assert record.status == "ready"
        assert record.file_size == len(content)
        assert record.total_chunks >= 1

        print(f"{file_type.upper()} processing successful.")

        # Verify permanent PostgreSQL persistence.
        with env["session_factory"]() as independent_db:

            persisted = independent_db.get(
                DocumentModel,
                document_id,
            )

            assert persisted is not None
            assert persisted.status == "ready"

            assert persisted.total_chunks == (
                record.total_chunks
            )

        print("PostgreSQL persistence verified.")

        # Verify private cloud storage.
        assert storage.file_exists(object_path)

        downloaded_content = storage.download_file(
            object_path
        )

        assert downloaded_content == content

        print("Supabase file persistence verified.")

        # Verify pgvector persistence.
        chunks = vectors.get_document_chunks(
            document_id
        )

        assert len(chunks) == record.total_chunks

        print(f"Persisted pgvector chunks: {len(chunks)}")

        # Test real Gemini query embeddings and retrieval.
        results = vectors.similarity_search_with_score(
            query=SAMPLE_TEXT,
            top_k=5,
            document_id=document_id,
            threshold=0.70,
        )

        assert results

        print("Gemini semantic retrieval successful.")

        # Verify document deletion.
        deletion.delete_document(document_id)

        verify_deleted(
            env,
            document_id,
            object_path,
        )

        print("Cloud document deletion successful.")
        print("Database, file and vector cleanup verified.")


# Test 3: Cloud document isolation
def test_cloud_document_isolation(
    cloud_environment,
    monkeypatch,
):

    env = cloud_environment

    storage = env["storage"]
    vectors = env["vectors"]
    deletion = env["deletion"]

    first_content = (
        b"Machine learning identifies patterns in data."
    )

    second_content = (
        b"PostgreSQL is a relational database system."
    )

    with managed_test_document(
        env,
        monkeypatch,
        first_content,
        "txt",
    ) as (first, first_path):

        with managed_test_document(
            env,
            monkeypatch,
            second_content,
            "txt",
        ) as (second, second_path):

            first_id = first.id
            second_id = second.id

            assert first_id != second_id

            assert vectors.get_document_chunks(first_id)
            assert vectors.get_document_chunks(second_id)

            # Delete only the first test document.
            deletion.delete_document(first_id)

            verify_deleted(
                env,
                first_id,
                first_path,
            )

            # Verify the second document remains available.
            with env["session_factory"]() as db:

                assert db.get(
                    DocumentModel,
                    second_id,
                ) is not None

            assert storage.file_exists(second_path)

            assert storage.download_file(
                second_path
            ) == second_content

            assert vectors.get_document_chunks(second_id)

            print("Cloud document isolation verified.")

            deletion.delete_document(second_id)

            verify_deleted(
                env,
                second_id,
                second_path,
            )

            print("All cloud test resources cleaned successfully.")