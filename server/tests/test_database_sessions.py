from unittest.mock import MagicMock, patch
import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database.database import (
    engine,
    SessionLocal,
    get_db,
    check_database_connection,
    get_database_info,
)
from app.database.engine_factory import (
    create_database_engine,
)


def test_active_database_is_sqlite():

    assert engine.dialect.name == "sqlite"


def test_session_factory():

    session = SessionLocal()

    try:

        assert isinstance(session, Session)

        assert session.expire_on_commit is False

        assert session.autoflush is False

    finally:

        session.close()


def test_database_dependency():

    dependency = get_db()

    try:

        session = next(dependency)

        assert isinstance(session, Session)

    finally:

        dependency.close()


def test_database_connection():

    assert check_database_connection() is True


def test_database_information():

    info = get_database_info()

    assert info["provider"] == "sqlite"

    assert info["dialect"] == "sqlite"

    assert info["connected"] is True


def test_sqlite_foreign_keys():

    test_engine = create_database_engine("sqlite")

    try:

        with test_engine.connect() as connection:

            result = connection.execute(
                text("PRAGMA foreign_keys")
            ).scalar_one()

            assert result == 1

    finally:

        test_engine.dispose()


def test_session_cleanup():

    mock_session = MagicMock()

    with patch(
        "app.database.database.SessionLocal",
        return_value=mock_session,
    ):

        dependency = get_db()

        next(dependency)

        dependency.close()

    mock_session.close.assert_called_once()


def test_session_rollback_on_error():

    mock_session = MagicMock()

    with patch(
        "app.database.database.SessionLocal",
        return_value=mock_session,
    ):

        dependency = get_db()

        next(dependency)

        with pytest.raises(RuntimeError):

            dependency.throw(
                RuntimeError("Simulated failure")
            )

    mock_session.rollback.assert_called_once()

    mock_session.close.assert_called_once()


def test_database_health_check_failure():

    with patch(
        "app.database.database.engine.connect",
        side_effect=RuntimeError(
            "Simulated connection failure"
        ),
    ):

        assert check_database_connection() is False
