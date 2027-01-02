import pytest
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker
from app.config import settings
from app.database.engine_factory import (
    create_database_engine,
)


@pytest.fixture(scope="module")
def postgres_engine():

    engine = create_database_engine("postgresql")

    yield engine

    engine.dispose()


def test_postgresql_connection(postgres_engine):

    with postgres_engine.connect() as connection:

        result = connection.execute(
            text("SELECT 1")
        ).scalar_one()

        assert result == 1


def test_postgresql_dialect(postgres_engine):

    assert postgres_engine.dialect.name == (
        "postgresql"
    )

    assert postgres_engine.dialect.driver == (
        "psycopg"
    )


def test_postgresql_session(postgres_engine):

    SessionFactory = sessionmaker(
        bind=postgres_engine,
        autoflush=False,
        expire_on_commit=False,
    )

    with SessionFactory() as session:

        result = session.execute(
            text("SELECT 1")
        ).scalar_one()

        assert result == 1


def test_postgresql_pool_size(postgres_engine):

    assert postgres_engine.pool.size() == (
        settings.POSTGRES_POOL_SIZE
    )


def test_pgvector_extension(postgres_engine):

    with postgres_engine.connect() as connection:

        version = connection.execute(
            text(
                "SELECT extversion "
                "FROM pg_extension "
                "WHERE extname = 'vector'"
            )
        ).scalar_one_or_none()

        assert version is not None

        print("pgvector version:", version)


def test_postgresql_transaction_rollback(
    postgres_engine,
):

    with postgres_engine.connect() as connection:

        transaction = connection.begin()

        try:

            connection.execute(
                text(
                    "CREATE TEMP TABLE "
                    "rag_session_test "
                    "(id INTEGER PRIMARY KEY) "
                    "ON COMMIT DROP"
                )
            )

            connection.execute(
                text(
                    "INSERT INTO rag_session_test "
                    "(id) VALUES (1)"
                )
            )

            count = connection.execute(
                text(
                    "SELECT COUNT(*) "
                    "FROM rag_session_test"
                )
            ).scalar_one()

            assert count == 1

        finally:

            transaction.rollback()

        exists = connection.execute(
            text(
                "SELECT to_regclass("
                "'pg_temp.rag_session_test')"
            )
        ).scalar_one()

        assert exists is None
