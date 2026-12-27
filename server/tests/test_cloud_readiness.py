import pytest
from pydantic import SecretStr
from app.config import settings
from app.utils.cloud_readiness import (
    CloudReadinessError,
    has_secret,
    validate_provider_pair,
    validate_cloud_credentials,
    validate_cloud_readiness,
)


def test_local_provider_pair():
    validate_provider_pair(
        "huggingface",
        "chroma",
    )


def test_cloud_provider_pair():
    validate_provider_pair(
        "gemini",
        "pgvector",
    )


def test_incompatible_gemini_chroma():
    with pytest.raises(CloudReadinessError):
        validate_provider_pair(
            "gemini",
            "chroma",
        )


def test_incompatible_huggingface_pgvector():
    with pytest.raises(CloudReadinessError):
        validate_provider_pair(
            "huggingface",
            "pgvector",
        )


def test_unknown_provider():
    with pytest.raises(CloudReadinessError):
        validate_provider_pair(
            "unknown",
            "pgvector",
        )


def test_provider_name_normalization():
    validate_provider_pair(
        " GEMINI ",
        " PGVECTOR ",
    )


def test_secret_validation():
    assert has_secret(SecretStr("test-secret"))
    assert has_secret("test-value")
    assert not has_secret(SecretStr(""))
    assert not has_secret("")
    assert not has_secret(None)
    assert not has_secret("   ")


def test_missing_cloud_credentials(monkeypatch):
    monkeypatch.setattr(
        settings,
        "SUPABASE_SECRET_KEY",
        SecretStr(""),
    )

    with pytest.raises(
        CloudReadinessError,
        match="SUPABASE_SECRET_KEY",
    ):
        validate_cloud_credentials()


def test_invalid_supabase_url(monkeypatch):
    monkeypatch.setattr(
        settings,
        "SUPABASE_URL",
        "http://example.com",
    )

    with pytest.raises(
        CloudReadinessError,
        match="HTTPS",
    ):
        validate_cloud_credentials()


def test_cloud_credentials_configured():
    validate_cloud_credentials()


def test_cloud_readiness_report():
    report = validate_cloud_readiness()

    assert report["configuration_valid"] is True
    assert report["credentials_configured"] is True

    assert report["target_embedding_provider"] == "gemini"
    assert report["target_vector_store"] == "pgvector"

    assert report["dimensions"] == 768

    assert report["similarity_threshold"] == (
        pytest.approx(0.70)
    )


def test_report_does_not_expose_secrets():
    report = validate_cloud_readiness()

    report_text = str(report)

    secrets = [
        settings.GOOGLE_API_KEY,
        settings.SUPABASE_SECRET_KEY,
        settings.SUPABASE_DATABASE_URL,
    ]

    for secret in secrets:
        if hasattr(secret, "get_secret_value"):
            secret = secret.get_secret_value()

        if secret:
            assert str(secret) not in report_text
