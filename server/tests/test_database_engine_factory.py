from unittest.mock import patch
import pytest
from pydantic import SecretStr
from app.config import settings
from app.database.engine_factory import (
    DatabaseConfigurationError,
    get_database_provider,
    get_database_url,
    create_database_engine,
    validate_postgresql_pool,
)


def test_default_database_provider():

    assert get_database_provider() == "sqlite"


def test_explicit_sqlite_provider():

    assert get_database_provider("sqlite") == "sqlite"


def test_explicit_postgresql_provider():

    assert (
        get_database_provider("postgresql")
        == "postgresql"
    )


def test_provider_normalization():

    assert (
        get_database_provider(" POSTGRESQL ")
        == "postgresql"
    )


def test_invalid_database_provider():

    with pytest.raises(DatabaseConfigurationError):

        get_database_provider("mysql")


def test_sqlite_database_url():

    assert get_database_url("sqlite").startswith(
        "sqlite"
    )


def test_postgresql_database_url():

    assert get_database_url("postgresql").startswith(
        "postgresql+psycopg://"
    )


def test_missing_postgresql_url(monkeypatch):

    monkeypatch.setattr(
        settings,
        "SUPABASE_DATABASE_URL",
        SecretStr(""),
    )

    with pytest.raises(DatabaseConfigurationError):

        get_database_url("postgresql")


def test_incompatible_database_url(monkeypatch):

    monkeypatch.setattr(
        settings,
        "SUPABASE_DATABASE_URL",
        SecretStr("sqlite:///test.db"),
    )

    with pytest.raises(DatabaseConfigurationError):

        get_database_url("postgresql")


def test_postgresql_requires_ssl(monkeypatch):

    monkeypatch.setattr(
        settings,
        "SUPABASE_DATABASE_URL",
        SecretStr(
            "postgresql+psycopg://user:password"
            "@localhost:5432/test"
        ),
    )

    with pytest.raises(
        DatabaseConfigurationError,
        match="SSL",
    ):

        get_database_url("postgresql")


def test_valid_postgresql_pool():

    validate_postgresql_pool()


def test_invalid_pool_size(monkeypatch):

    monkeypatch.setattr(
        settings,
        "POSTGRES_POOL_SIZE",
        0,
    )

    with pytest.raises(DatabaseConfigurationError):

        validate_postgresql_pool()


def test_invalid_pool_overflow(monkeypatch):

    monkeypatch.setattr(
        settings,
        "POSTGRES_MAX_OVERFLOW",
        -1,
    )

    with pytest.raises(DatabaseConfigurationError):

        validate_postgresql_pool()


def test_sqlite_engine_creation():

    engine = create_database_engine("sqlite")

    try:

        assert engine.dialect.name == "sqlite"

    finally:

        engine.dispose()


def test_postgresql_engine_creation():

    engine = create_database_engine("postgresql")

    try:

        assert engine.dialect.name == "postgresql"

        assert engine.dialect.driver == "psycopg"

    finally:

        engine.dispose()


def test_postgresql_engine_configuration():

    with patch(
        "app.database.engine_factory.create_engine"
    ) as mock_create_engine:

        create_database_engine("postgresql")

        kwargs = mock_create_engine.call_args.kwargs

        assert kwargs["pool_pre_ping"] is True

        assert (
            kwargs["pool_size"]
            == settings.POSTGRES_POOL_SIZE
        )

        assert (
            kwargs["max_overflow"]
            == settings.POSTGRES_MAX_OVERFLOW
        )

        assert kwargs["hide_parameters"] is True

        assert (
            "check_same_thread"
            not in kwargs["connect_args"]
        )
