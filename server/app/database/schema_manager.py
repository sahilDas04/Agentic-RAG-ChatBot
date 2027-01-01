from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine
from app.config import settings
from app.database.database import Base
from app.database.models import (
    DocumentModel,
    ChatSession,
    ChatMessage,
)


APPLICATION_TABLES = (
    "documents",
    "chat_sessions",
    "chat_messages",
    "document_chunks",
)


def get_local_tables():

    return [
        DocumentModel.__table__,
        ChatSession.__table__,
        ChatMessage.__table__,
    ]


def get_postgresql_tables():

    from app.database.vector_models import DocumentChunk

    return [
        *get_local_tables(),
        DocumentChunk.__table__,
    ]


def validate_postgresql_schema_configuration():

    if settings.PGVECTOR_DIMENSIONS != 768:
        raise RuntimeError(
            "The database schema requires 768 dimensions."
        )

    if settings.GEMINI_EMBEDDING_DIMENSIONS != 768:
        raise RuntimeError(
            "Gemini embedding dimensions must be 768."
        )


def initialize_sqlite_schema(engine: Engine):

    if engine.dialect.name != "sqlite":
        raise ValueError(
            "Expected a SQLite database engine."
        )

    Base.metadata.create_all(
        bind=engine,
        tables=get_local_tables(),
    )


def initialize_postgresql_schema(engine: Engine):

    if engine.dialect.name != "postgresql":
        raise ValueError(
            "Expected a PostgreSQL database engine."
        )

    validate_postgresql_schema_configuration()

    with engine.begin() as connection:

        extension_schema = connection.execute(
            text(
                """
                SELECT n.nspname
                FROM pg_extension AS e
                JOIN pg_namespace AS n
                    ON n.oid = e.extnamespace
                WHERE e.extname = 'vector'
                """
            )
        ).scalar_one_or_none()

        if extension_schema != "extensions":
            raise RuntimeError(
                "pgvector must be installed in "
                "the extensions schema."
            )

        connection.execute(
            text(
                "SET LOCAL search_path "
                "TO public, extensions"
            )
        )

        Base.metadata.create_all(
            bind=connection,
            tables=get_postgresql_tables(),
        )

        for table_name in APPLICATION_TABLES:

            connection.execute(
                text(
                    f"ALTER TABLE public.{table_name} "
                    "ENABLE ROW LEVEL SECURITY"
                )
            )

            connection.execute(
                text(
                    f"REVOKE ALL ON TABLE "
                    f"public.{table_name} "
                    "FROM anon, authenticated, PUBLIC"
                )
            )


def get_schema_information(engine: Engine) -> dict:

    inspector = inspect(engine)

    schema = (
        "public"
        if engine.dialect.name == "postgresql"
        else None
    )

    tables = inspector.get_table_names(
        schema=schema
    )

    required_tables = (
        list(APPLICATION_TABLES)
        if engine.dialect.name == "postgresql"
        else list(APPLICATION_TABLES[:3])
    )

    return {
        "dialect": engine.dialect.name,

        "application_tables": [
            table
            for table in required_tables
            if table in tables
        ],

        "missing_tables": [
            table
            for table in required_tables
            if table not in tables
        ],

        "schema_ready": all(
            table in tables
            for table in required_tables
        ),
    }
