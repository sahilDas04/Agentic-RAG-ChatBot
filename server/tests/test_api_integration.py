from uuid import uuid4

import pytest

from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():

    with TestClient(app) as test_client:

        yield test_client


# ==========================================
# Test backend health
# ==========================================

def test_health(client):

    response = client.get("/health")

    assert response.status_code == 200

    assert response.json()["status"] == "healthy"


# ==========================================
# Test application configuration
# ==========================================

def test_configuration(client):

    response = client.get("/api/config")

    assert response.status_code == 200

    data = response.json()

    assert "llm_model" in data

    assert "embedding_model" in data

    assert "chunk_size" in data

    assert "top_k" in data

    assert "max_retries" in data


# ==========================================
# Test document listing
# ==========================================

def test_list_documents(client):

    response = client.get("/api/documents")

    assert response.status_code == 200

    assert isinstance(response.json(), list)


# ==========================================
# Test invalid document ID
# ==========================================

def test_document_not_found(client):

    response = client.get(
        f"/api/documents/{uuid4()}"
    )

    assert response.status_code == 404


# ==========================================
# Test unsupported file upload
# ==========================================

def test_invalid_file_upload(client):

    response = client.post(
        "/api/upload",
        files={
            "file": (
                "invalid.exe",
                b"Integration test content",
                "application/octet-stream"
            )
        }
    )

    assert response.status_code in (400, 415, 422)


# ==========================================
# Test document lifecycle
# ==========================================

def test_document_lifecycle(client):

    document_id = None

    try:

        response = client.post(
            "/api/upload",
            files={
                "file": (
                    f"integration-{uuid4()}.txt",
                    b"Random Forest combines multiple decision trees.",
                    "text/plain"
                )
            }
        )

        assert response.status_code == 201

        document = response.json()["document"]

        document_id = document["id"]

        assert document["status"] == "ready"

        assert document["total_chunks"] > 0

        detail = client.get(
            f"/api/documents/{document_id}"
        )

        assert detail.status_code == 200

        assert detail.json()["id"] == document_id

        deletion = client.delete(
            f"/api/documents/{document_id}"
        )

        assert deletion.status_code == 200

        missing = client.get(
            f"/api/documents/{document_id}"
        )

        assert missing.status_code == 404

        document_id = None

    finally:

        if document_id:

            client.delete(
                f"/api/documents/{document_id}"
            )


# ==========================================
# Test chat session listing
# ==========================================

def test_list_sessions(client):

    response = client.get("/api/chat/sessions")

    assert response.status_code == 200

    assert isinstance(response.json(), list)


# ==========================================
# Test session lifecycle
# ==========================================

def test_session_lifecycle(client):

    session_id = None

    try:

        response = client.post(
            "/api/chat/sessions",
            json={
                "title": f"Integration Test {uuid4()}"
            }
        )

        assert response.status_code in (200, 201)

        session_id = response.json()["id"]

        history = client.get(
            f"/api/chat/sessions/{session_id}/history"
        )

        assert history.status_code == 200

        assert history.json()["messages"] == []

        deletion = client.delete(
            f"/api/chat/sessions/{session_id}"
        )

        assert deletion.status_code == 200

        session_id = None

    finally:

        if session_id:

            client.delete(
                f"/api/chat/sessions/{session_id}"
            )


# ==========================================
# Test invalid chat request
# ==========================================

def test_invalid_chat_request(client):

    response = client.post(
        "/api/chat",
        json={}
    )

    assert response.status_code == 422


# ==========================================
# Test Mermaid workflow endpoint
# ==========================================

def test_agent_workflow(client):

    response = client.get("/api/chat/workflow")

    assert response.status_code == 200

    data = response.json()

    assert data["format"] == "mermaid"

    assert "retrieve_documents" in data["workflow"]

    assert "generate_answer" in data["workflow"]

    assert "verify_answer" in data["workflow"]
    