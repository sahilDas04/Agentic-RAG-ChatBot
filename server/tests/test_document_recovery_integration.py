import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.config import settings
from app.database.models import DocumentModel
from app.database.engine_factory import create_database_engine

from tests.test_api_document_lifecycle import (
    api_environment,
    managed_api_document,
)
from tests.test_cloud_document_lifecycle import (
    cloud_environment,
    verify_deleted,
)
from tests.test_local_document_lifecycle import (
    local_environment,
    SAMPLE_TEXT,
)


SAMPLE_CONTENT = SAMPLE_TEXT.encode("utf-8")


# Helper: Upload through the actual API
def upload_document(env, file_name):

    return env["client"].post(
        "/api/upload",
        files={
            "file": (
                file_name,
                SAMPLE_CONTENT,
                "text/plain",
            )
        },
    )


# Test 1 and 2:
# Failure after persistent resource creation
@pytest.mark.parametrize(
    "failure_stage",
    ["storage", "vectors"],
)
def test_upload_failure_recovery(
    api_environment,
    monkeypatch,
    failure_stage,
):

    env = api_environment

    storage = env["storage"]
    vectors = env["vectors"]

    with managed_api_document(
        env,
        monkeypatch,
        "txt",
    ) as (document_id, file_name, object_path):

        if failure_stage == "storage":

            target = storage
            method_name = "upload_file"

        else:

            target = vectors
            method_name = "add_documents"

        original_method = getattr(
            target,
            method_name,
        )

        observed = {
            "write_completed": False,
        }

        def fail_after_write(*args, **kwargs):

            # Execute the actual persistent write.
            original_method(*args, **kwargs)

            # Verify that resources really existed.
            if failure_stage == "storage":

                assert storage.file_exists(
                    object_path
                )

            else:

                assert vectors.get_document_chunks(
                    document_id
                )

            observed["write_completed"] = True

            # Simulate failure after persistence.
            raise RuntimeError(
                f"Injected {failure_stage} failure "
                "after successful write."
            )

        with monkeypatch.context() as patch:

            patch.setattr(
                target,
                method_name,
                fail_after_write,
            )

            response = upload_document(
                env,
                file_name,
            )

        # Confirm the actual write occurred.
        assert observed["write_completed"]

        # Confirm the API reported failure.
        assert 500 <= response.status_code < 600

        print(
            f"\nInjected {failure_stage} failure "
            "successfully."
        )

        # Verify automatic compensation.
        verify_deleted(
            env,
            document_id,
            object_path,
        )

        print("Database cleanup verified.")
        print("Storage cleanup verified.")
        print("Vector cleanup verified.")
        print("Failure recovery successful.")


# ==========================================
# Test 3: Interrupted deletion and retry
# ==========================================

def test_failed_deletion_retry(
    api_environment,
    monkeypatch,
):

    env = api_environment

    storage = env["storage"]
    vectors = env["vectors"]
    client = env["client"]

    with managed_api_document(
        env,
        monkeypatch,
        "txt",
    ) as (document_id, file_name, object_path):

        response = upload_document(
            env,
            file_name,
        )

        assert response.status_code in (200, 201)

        assert storage.file_exists(object_path)

        assert vectors.get_document_chunks(
            document_id
        )

        observed = {
            "deletion_attempted": False,
        }

        def fail_storage_deletion(*args, **kwargs):

            observed["deletion_attempted"] = True

            raise RuntimeError(
                "Injected temporary storage deletion failure."
            )

        # Temporarily interrupt storage deletion.
        with monkeypatch.context() as patch:

            patch.setattr(
                storage,
                "delete_file",
                fail_storage_deletion,
            )

            response = client.delete(
                f"/api/documents/{document_id}"
            )

        assert observed["deletion_attempted"]

        assert 500 <= response.status_code < 600

        print("\nDeletion failure injected successfully.")

        # Database metadata must remain available.
        with env["session_factory"]() as db:

            record = db.get(
                DocumentModel,
                document_id,
            )

            assert record is not None

            print(f"Retained status: {record.status}")

        # The original file was not deleted.
        assert storage.file_exists(object_path)

        # Vectors were removed before file deletion.
        assert not vectors.get_document_chunks(
            document_id
        )

        print("Retryable partial deletion verified.")

        # The original storage service is restored.
        response = client.delete(
            f"/api/documents/{document_id}"
        )

        assert response.status_code in (200, 204)

        verify_deleted(
            env,
            document_id,
            object_path,
        )

        print("Deletion retry successful.")
        print("All remaining resources removed.")


# ==========================================
# Test 4: Persistence after reconnection
# ==========================================

def test_document_persistence_after_reconnection(
    api_environment,
    monkeypatch,
    tmp_path,
):

    env = api_environment

    with managed_api_document(
        env,
        monkeypatch,
        "txt",
    ) as (document_id, file_name, object_path):

        response = upload_document(
            env,
            file_name,
        )

        assert response.status_code in (200, 201)

        if env["mode"] == "local":

            from app.services.local_storage import (
                LocalStorageService,
            )

            from app.services.vector_store import (
                VectorStoreService,
            )

            from app.services.chroma_adapter import (
                ChromaVectorStoreAdapter,
            )

            fresh_engine = create_engine(
                str(settings.DATABASE_URL)
            )

            try:

                fresh_storage = LocalStorageService(
                    root_path=tmp_path / "uploads"
                )

                fresh_vectors = ChromaVectorStoreAdapter(
                    service=VectorStoreService(
                        persist_directory=str(
                            settings.CHROMA_PATH
                        ),
                        collection_name=settings.COLLECTION_NAME,
                    )
                )

                verify_persistence(
                    fresh_engine,
                    fresh_storage,
                    fresh_vectors,
                    document_id,
                    object_path,
                )

            finally:

                fresh_engine.dispose()

        else:

            from app.services.supabase_storage import (
                SupabaseStorageService,
            )

            from app.services.pgvector_store import (
                PgVectorStoreService,
            )

            from app.services.pgvector_adapter import (
                PgVectorStoreAdapter,
            )

            fresh_engine = create_database_engine(
                "postgresql"
            )

            try:

                fresh_storage = SupabaseStorageService()

                fresh_vectors = PgVectorStoreAdapter(
                    service=PgVectorStoreService(
                        engine=fresh_engine
                    )
                )

                verify_persistence(
                    fresh_engine,
                    fresh_storage,
                    fresh_vectors,
                    document_id,
                    object_path,
                )

            finally:

                fresh_engine.dispose()

        print("\nService reconnection successful.")
        print("Database persistence verified.")
        print("Original file persistence verified.")
        print("Vector persistence verified.")

        # Remove the test document using the actual API.
        response = env["client"].delete(
            f"/api/documents/{document_id}"
        )

        assert response.status_code in (200, 204)

        verify_deleted(
            env,
            document_id,
            object_path,
        )

        print("All test resources cleaned successfully.")


# ==========================================
# Helper: Verify persistent resources
# ==========================================

def verify_persistence(
    engine,
    storage,
    vectors,
    document_id,
    object_path,
):

    SessionLocal = sessionmaker(
        bind=engine,
        expire_on_commit=False,
    )

    with SessionLocal() as db:

        record = db.get(
            DocumentModel,
            document_id,
        )

        assert record is not None

        assert record.status == "ready"

        assert record.total_chunks >= 1

        total_chunks = record.total_chunks

    assert storage.file_exists(object_path)

    assert storage.download_file(
        object_path
    ) == SAMPLE_CONTENT

    chunks = vectors.get_document_chunks(
        document_id
    )

    assert len(chunks) == total_chunks