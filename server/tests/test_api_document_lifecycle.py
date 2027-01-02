import os
from uuid import uuid4
from contextlib import contextmanager
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.config import settings
from app.database.database import get_db
from app.database.models import DocumentModel
from app.routes import upload, documents
from app.services import document_processor as processor_module
from app.services import document_deletion as deletion_module
from app.services.document_processor import DocumentProcessor
from app.services.document_deletion import DocumentDeletionService
from tests.test_local_document_lifecycle import (
    local_environment,
    SAMPLE_TEXT,
    create_pdf_bytes,
)
from tests.test_cloud_document_lifecycle import (
    cloud_environment,
    verify_deleted,
)


# Provider selection for API integration
@pytest.fixture(
    params=[
        pytest.param("local", id="local"),

        pytest.param(
            "cloud",
            id="cloud",
            marks=pytest.mark.skipif(
                os.getenv("RUN_CLOUD_LIFECYCLE_TESTS") != "1",
                reason="Live cloud tests are disabled.",
            ),
        ),
    ]
)
def api_environment(request, monkeypatch):

    mode = request.param

    env = request.getfixturevalue(
        f"{mode}_environment"
    )

    monkeypatch.setattr(
        settings,
        "DOCUMENT_PROCESSOR_ENABLED",
        True,
    )

    usage = {
        "processor": 0,
        "deletion": 0,
    }

    # Inject actual test providers.
    # Processing and deletion behavior remain unchanged.

    def create_processor(db, **kwargs):

        usage["processor"] += 1

        return DocumentProcessor(
            db=db,
            storage_service=env["storage"],
            vector_store=env["vectors"],
        )

    def create_deletion_service(db, **kwargs):

        usage["deletion"] += 1

        return DocumentDeletionService(
            db=db,
            storage_service=env["storage"],
            vector_store=env["vectors"],
        )

    monkeypatch.setattr(
        processor_module,
        "DocumentProcessor",
        create_processor,
    )

    monkeypatch.setattr(
        deletion_module,
        "DocumentDeletionService",
        create_deletion_service,
    )

    # Also support module-level imports in the routers.
    if hasattr(upload, "DocumentProcessor"):

        monkeypatch.setattr(
            upload,
            "DocumentProcessor",
            create_processor,
        )

    if hasattr(documents, "DocumentDeletionService"):

        monkeypatch.setattr(
            documents,
            "DocumentDeletionService",
            create_deletion_service,
        )

    # Create an isolated application using real routers.
    test_app = FastAPI()

    test_app.include_router(upload.router)
    test_app.include_router(documents.router)

    # Each request receives its own database session.
    def override_get_db():

        with env["session_factory"]() as db:

            try:

                yield db

            except Exception:

                db.rollback()
                raise

    test_app.dependency_overrides[get_db] = (
        override_get_db
    )

    # Verify database dependency isolation.
    def uses_database_dependency(dependant):

        return any(
            child.call is get_db
            or uses_database_dependency(child)
            for child in dependant.dependencies
        )

    # Verify registered endpoints through OpenAPI.
    registered_paths = test_app.openapi()["paths"]

    required_routes = [
        ("POST", "/api/upload"),
        ("GET", "/api/documents"),
        ("DELETE", "/api/documents/{document_id}"),
    ]

    # Inspect original router definitions.
    source_routes = [
        *upload.router.routes,
        *documents.router.routes,
    ]

    for method, path in required_routes:

        assert path in registered_paths, (
            f"Missing endpoint: {path}"
        )

        assert method.lower() in registered_paths[path], (
            f"Missing HTTP method: {method} {path}"
        )

        matching = [
            route
            for route in source_routes
            if route.path == path
            and method in getattr(route, "methods", set())
        ]

        assert matching, (
            f"Missing source route: {method} {path}"
        )

        assert all(
            uses_database_dependency(route.dependant)
            for route in matching
        ), f"Database dependency not isolated: {path}"

        print(f"Verified endpoint: {method} {path}")

    with TestClient(test_app) as client:

        yield {
            **env,
            "client": client,
            "mode": mode,
            "usage": usage,
        }

    test_app.dependency_overrides.clear()


# Safe resource management
@contextmanager
def managed_api_document(
    env,
    monkeypatch,
    file_type,
):

    test_uuid = uuid4()

    document_id = str(test_uuid)

    file_name = (
        f"api_test_{test_uuid.hex[:12]}.{file_type}"
    )

    cloud_mode = env["mode"] == "cloud"

    prefix = (
        settings.SUPABASE_STORAGE_PREFIX
        if cloud_mode
        else "documents"
    )

    scheme = "supabase" if cloud_mode else "local"

    object_path = processor_module.build_storage_path(
        document_id=document_id,
        file_name=file_name,
        prefix=prefix,
    )

    expected_file_path = f"{scheme}://{object_path}"

    storage = env["storage"]
    vectors = env["vectors"]

    # Confirm that the generated ID is unused.
    verify_deleted(env, document_id, object_path)

    print(f"\nAPI test document ID: {document_id}")

    allocated = False

    def allocate_uuid():

        nonlocal allocated

        if not allocated:

            allocated = True
            return test_uuid

        return uuid4()

    try:

        with monkeypatch.context() as patch:

            patch.setattr(
                processor_module,
                "uuid4",
                allocate_uuid,
            )

            yield document_id, file_name, object_path

    finally:

        # Cleanup is restricted to this test document.
        with env["session_factory"]() as cleanup_db:

            record = cleanup_db.get(
                DocumentModel,
                document_id,
            )

            if record is not None:

                assert record.file_name == file_name
                assert record.file_path == expected_file_path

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

                if vectors.get_document_chunks(document_id):

                    vectors.delete_document(document_id)

                if storage.file_exists(object_path):

                    storage.delete_file(object_path)

        verify_deleted(
            env,
            document_id,
            object_path,
        )


# ==========================================
# Test 1 and 2: Complete API lifecycle
# ==========================================

@pytest.mark.parametrize(
    "file_type",
    ["txt", "pdf"],
)
def test_api_document_lifecycle(
    api_environment,
    monkeypatch,
    file_type,
):

    env = api_environment

    client = env["client"]
    storage = env["storage"]
    vectors = env["vectors"]

    if file_type == "txt":

        content = SAMPLE_TEXT.encode("utf-8")
        content_type = "text/plain"

    else:

        content = create_pdf_bytes()
        content_type = "application/pdf"

    with managed_api_document(
        env,
        monkeypatch,
        file_type,
    ) as (document_id, file_name, object_path):

        # ------------------------------
        # Upload through the actual API
        # ------------------------------

        response = client.post(
            "/api/upload",
            files={
                "file": (
                    file_name,
                    content,
                    content_type,
                )
            },
        )

        assert response.status_code in (200, 201)

        assert env["usage"]["processor"] >= 1

        print(f"POST /api/upload: {response.status_code}")

        # Verify committed database metadata.
        with env["session_factory"]() as db:

            record = db.get(
                DocumentModel,
                document_id,
            )

            assert record is not None
            assert record.status == "ready"
            assert record.file_name == file_name
            assert record.file_size == len(content)
            assert record.total_chunks >= 1

            total_chunks = record.total_chunks

        # Verify original file and vector persistence.
        assert storage.file_exists(object_path)

        assert storage.download_file(
            object_path
        ) == content

        assert len(
            vectors.get_document_chunks(document_id)
        ) == total_chunks

        # ------------------------------
        # Retrieve document metadata
        # ------------------------------

        response = client.get("/api/documents")

        assert response.status_code == 200

        document_list = response.json()

        assert isinstance(document_list, list)

        matching = [
            item
            for item in document_list
            if item["id"] == document_id
        ]

        assert len(matching) == 1

        assert matching[0]["file_name"] == file_name
        assert matching[0]["status"] == "ready"

        print("GET /api/documents: 200")

        # ------------------------------
        # Delete through the actual API
        # ------------------------------

        response = client.delete(
            f"/api/documents/{document_id}"
        )

        assert response.status_code in (200, 204)

        assert env["usage"]["deletion"] >= 1

        print(
            f"DELETE /api/documents: "
            f"{response.status_code}"
        )

        verify_deleted(
            env,
            document_id,
            object_path,
        )

        # Verify removal from the API listing.
        response = client.get("/api/documents")

        assert response.status_code == 200

        assert not any(
            item["id"] == document_id
            for item in response.json()
        )

        print("Complete API lifecycle verified.")
        print("All test resources removed.")


# ==========================================
# Test 3: Reject invalid uploads
# ==========================================

def test_api_rejects_empty_upload(
    api_environment,
    monkeypatch,
):

    env = api_environment

    with managed_api_document(
        env,
        monkeypatch,
        "txt",
    ) as (document_id, file_name, object_path):

        response = env["client"].post(
            "/api/upload",
            files={
                "file": (
                    file_name,
                    b"",
                    "text/plain",
                )
            },
        )

        assert response.status_code in (400, 422)

        verify_deleted(
            env,
            document_id,
            object_path,
        )

        print("Empty upload rejected successfully.")
        print("No persistent resources created.")


# Test 4: Reject nonexistent document deletion
def test_api_delete_missing_document(
    api_environment,
):

    env = api_environment

    missing_id = str(uuid4())

    with env["session_factory"]() as db:

        assert db.get(
            DocumentModel,
            missing_id,
        ) is None

    response = env["client"].delete(
        f"/api/documents/{missing_id}"
    )

    assert response.status_code == 404

    print("Missing document correctly returns HTTP 404.")