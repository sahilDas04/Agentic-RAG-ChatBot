from sqlalchemy import create_engine, text

from app.config import settings


def test_postgresql_connection():

    database_url = (
        settings.SUPABASE_DATABASE_URL
        .get_secret_value()
    )

    assert database_url, (
        "SUPABASE_DATABASE_URL is missing."
    )

    engine = create_engine(

        database_url,

        pool_pre_ping=True,

        pool_size=2,

        max_overflow=1,

        connect_args={
            "connect_timeout": 15
        }

    )

    try:

        with engine.connect() as connection:

            result = connection.execute(
                text("SELECT 1")
            ).scalar_one()

            assert result == 1

            version = connection.execute(
                text("SELECT version()")
            ).scalar_one()

            print("\nPostgreSQL connection successful.")

            print(f"Database version: {version}")

    finally:

        engine.dispose()


def test_pgvector_extension():

    engine = create_engine(

        settings.SUPABASE_DATABASE_URL
        .get_secret_value(),

        connect_args={
            "connect_timeout": 15
        }

    )

    try:

        with engine.connect() as connection:

            version = connection.execute(

                text(
                    """
                    SELECT extversion
                    FROM pg_extension
                    WHERE extname = 'vector'
                    """
                )

            ).scalar_one_or_none()

            assert version is not None, (
                "pgvector extension is not installed."
            )

            print(f"\npgvector version: {version}")

    finally:

        engine.dispose()