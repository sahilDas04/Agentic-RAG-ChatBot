import pytest

from pydantic import SecretStr

from fastapi.testclient import TestClient

from app.main import app

from app.config import settings


TEST_TOKEN = "integration-test-token-not-for-production"


@pytest.fixture
def protected_client(monkeypatch):

    monkeypatch.setattr(
        settings,
        "API_AUTH_ENABLED",
        True
    )

    monkeypatch.setattr(
        settings,
        "API_ACCESS_TOKEN",
        SecretStr(TEST_TOKEN)
    )

    with TestClient(app) as client:

        yield client


def test_public_health(protected_client):

    response = protected_client.get(
        "/health"
    )

    assert response.status_code == 200


def test_unauthorized_request(protected_client):

    response = protected_client.get(
        "/api/documents"
    )

    assert response.status_code == 401


def test_invalid_token(protected_client):

    response = protected_client.get(

        "/api/documents",

        headers={
            "Authorization": "Bearer invalid-token"
        }

    )

    assert response.status_code == 401


def test_valid_token(protected_client):

    response = protected_client.get(

        "/api/documents",

        headers={
            "Authorization": f"Bearer {TEST_TOKEN}"
        }

    )

    assert response.status_code == 200


def test_security_headers(protected_client):

    response = protected_client.get(
        "/health"
    )

    assert (
        response.headers["X-Content-Type-Options"]
        == "nosniff"
    )

    assert (
        response.headers["X-Frame-Options"]
        == "DENY"
    )

    assert (
        response.headers["Cache-Control"]
        == "no-store"
    )

    assert "X-Request-ID" in response.headers


def test_allowed_cors_origin(protected_client):

    response = protected_client.options(

        "/api/chat",

        headers={

            "Origin": settings.CORS_ORIGINS[0],

            "Access-Control-Request-Method": "POST",

            "Access-Control-Request-Headers": (
                "content-type,authorization"
            )

        }

    )

    assert response.status_code == 200

    assert (

        response.headers[
            "access-control-allow-origin"
        ]

        == settings.CORS_ORIGINS[0]

    )


def test_disallowed_cors_origin(protected_client):

    response = protected_client.options(

        "/api/chat",

        headers={

            "Origin": "https://untrusted.example",

            "Access-Control-Request-Method": "POST"

        }

    )

    assert response.status_code == 400

    assert (
        "access-control-allow-origin"
        not in response.headers
    )