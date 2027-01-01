from sqlalchemy import create_engine, inspect
from sqlalchemy.schema import CreateTable
from sqlalchemy.dialects import postgresql
from app.database.models import (
    DocumentModel,
    ChatSession,
    ChatMessage,
)
from app.database.vector_models import (
    DocumentChunk,
)
from app.database.schema_manager import (
    initialize_sqlite_schema,
    get_schema_information,
    get_postgresql_tables,
)

def test_document_model():

    assert DocumentModel.__tablename__ == "documents"

    assert len(DocumentModel.__table__.columns) == 8


def test_chat_session_model():

    assert ChatSession.__tablename__ == "chat_sessions"

    assert len(ChatSession.__table__.columns) == 4


def test_chat_message_model():

    assert ChatMessage.__tablename__ == "chat_messages"

    assert len(ChatMessage.__table__.columns) == 15


def test_document_chunk_model():

    assert DocumentChunk.__tablename__ == "document_chunks"

    assert len(DocumentChunk.__table__.columns) == 8


def test_embedding_dimensions():

    column = DocumentChunk.__table__.c.embedding

    assert column.type.dim == 768

    assert column.nullable is False


def test_document_chunk_foreign_key():

    foreign_key = next(
        iter(
            DocumentChunk.__table__
            .c.document_id.foreign_keys
        )
    )

    assert foreign_key.target_fullname == "documents.id"

    assert foreign_key.ondelete == "CASCADE"


def test_unique_chunk_constraint():

    constraints = {
        constraint.name
        for constraint in
        DocumentChunk.__table__.constraints
    }

    assert (
        "uq_document_chunks_document_index"
        in constraints
    )


def test_postgresql_vector_ddl():

    ddl = str(
        CreateTable(
            DocumentChunk.__table__
        ).compile(
            dialect=postgresql.dialect()
        )
    ).lower()

    assert "extensions.vector(768)" in ddl

    assert "jsonb" in ddl

    assert "on delete cascade" in ddl


def test_postgresql_table_inventory():

    tables = {
        table.name
        for table in get_postgresql_tables()
    }

    assert tables == {
        "documents",
        "chat_sessions",
        "chat_messages",
        "document_chunks",
    }


def test_sqlite_schema_excludes_vector_model():

    engine = create_engine("sqlite:///:memory:")

    try:

        initialize_sqlite_schema(engine)

        tables = set(
            inspect(engine).get_table_names()
        )

        assert tables == {
            "documents",
            "chat_sessions",
            "chat_messages",
        }

        assert "document_chunks" not in tables

        assert get_schema_information(
            engine
        )["schema_ready"] is True

    finally:

        engine.dispose()
