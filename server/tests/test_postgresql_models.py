from uuid import uuid4
import pytest
from sqlalchemy import (
    select,
    text,
    delete,
)
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session
from app.database.engine_factory import (
    create_database_engine,
)
from app.database.models import (
    DocumentModel,
    ChatSession,
    ChatMessage,
)
from app.database.vector_models import (
    DocumentChunk,
)
from app.database.schema_manager import (
    get_schema_information,
)

@pytest.fixture(scope="module")
def postgres_engine():

    engine = create_database_engine("postgresql")

    try:

        yield engine

    finally:

        engine.dispose()


@pytest.fixture
def db(postgres_engine):

    with postgres_engine.connect() as connection:

        transaction = connection.begin()

        session = Session(
            bind=connection,
            expire_on_commit=False,
        )

        try:

            yield session

        finally:

            session.close()

            if transaction.is_active:

                transaction.rollback()


def make_document(db):

    document = DocumentModel(
        file_name="integration-test.txt",

        file_path=(
            f"integration-tests/{uuid4()}.txt"
        ),

        file_type="txt",
        file_size=100,
        total_chunks=1,
        status="ready",
    )

    db.add(document)

    db.flush()

    return document


def make_chunk(db, document_id, index=0):

    chunk = DocumentChunk(
        document_id=document_id,

        chunk_index=index,

        content="Machine learning test content.",

        chunk_metadata={
            "page": 1,
            "source": "integration-test.txt",
        },

        embedding=[1.0] + [0.0] * 767,

        embedding_model="gemini-embedding-001",
    )

    db.add(chunk)

    db.flush()

    return chunk


def test_permanent_schema(postgres_engine):

    information = get_schema_information(
        postgres_engine
    )

    assert information["schema_ready"] is True

    assert len(
        information["application_tables"]
    ) == 4


def test_document_insert(db):

    document = make_document(db)

    result = db.get(
        DocumentModel,
        document.id,
    )

    assert result is not None

    assert result.file_name == "integration-test.txt"


def test_chat_session_insert(db):

    session = ChatSession(
        title="Integration Test"
    )

    db.add(session)

    db.flush()

    assert session.id is not None

    assert db.get(
        ChatSession,
        session.id,
    ).title == "Integration Test"


def test_chat_message_insert(db):

    document = make_document(db)

    session = ChatSession(
        title="Test Chat"
    )

    db.add(session)

    db.flush()

    message = ChatMessage(
        session_id=session.id,

        document_id=document.id,

        role="assistant",

        content="Test response",

        sources=[
            {"page": 1}
        ],

        execution_trace=[
            {"node": "retrieve_documents"}
        ],

        grounded=True,
    )

    db.add(message)

    db.flush()

    db.refresh(message)

    assert message.id is not None

    assert message.grounded is True

    assert message.sources[0]["page"] == 1

    assert (
        message.execution_trace[0]["node"]
        == "retrieve_documents"
    )


def test_document_chunk_insert(db):

    document = make_document(db)

    chunk = make_chunk(db, document.id)

    db.refresh(chunk)

    assert chunk.id is not None

    assert len(chunk.embedding) == 768

    assert chunk.chunk_metadata["page"] == 1

    assert chunk.embedding_model == (
        "gemini-embedding-001"
    )


def test_vector_dimensions_in_database(db):

    document = make_document(db)

    chunk = make_chunk(db, document.id)

    dimensions = db.execute(
        text(
            """
            SELECT extensions.vector_dims(embedding)
            FROM public.document_chunks
            WHERE id = :chunk_id
            """
        ),

        {"chunk_id": chunk.id},

    ).scalar_one()

    assert dimensions == 768


def test_duplicate_chunk_rejected(db):

    document = make_document(db)

    make_chunk(db, document.id)

    with pytest.raises(DBAPIError):

        with db.begin_nested():

            make_chunk(db, document.id)


def test_invalid_vector_dimensions_rejected(db):

    document = make_document(db)

    with pytest.raises(
        (DBAPIError, ValueError)
    ):

        with db.begin_nested():

            db.add(
                DocumentChunk(
                    document_id=document.id,

                    chunk_index=0,

                    content="Invalid vector test",

                    chunk_metadata={},

                    embedding=[1.0] * 384,
                )
            )

            db.flush()


def test_invalid_document_reference_rejected(db):

    with pytest.raises(DBAPIError):

        with db.begin_nested():

            make_chunk(
                db,
                str(uuid4()),
            )


def test_document_chunk_cascade_delete(db):

    document = make_document(db)

    chunk = make_chunk(db, document.id)

    chunk_id = chunk.id

    db.execute(
        delete(DocumentModel).where(
            DocumentModel.id == document.id
        )
    )

    db.flush()

    result = db.execute(
        select(DocumentChunk.id).where(
            DocumentChunk.id == chunk_id
        )
    ).scalar_one_or_none()

    assert result is None


def test_permanent_vector_similarity(db):

    document = make_document(db)

    chunk = make_chunk(db, document.id)

    query_vector = (
        "[" + ",".join(
            ["1"] + ["0"] * 767
        ) + "]"
    )

    similarity = db.execute(
        text(
            """
            SELECT 1 - (
                embedding
                OPERATOR(extensions.<=>)
                CAST(:query AS extensions.vector)
            )
            FROM public.document_chunks
            WHERE id = :chunk_id
            """
        ),

        {
            "query": query_vector,
            "chunk_id": chunk.id,
        },

    ).scalar_one()

    assert similarity == pytest.approx(1.0)


def test_application_tables_rls_enabled(db):

    rows = db.execute(
        text(
            """
            SELECT tablename, rowsecurity
            FROM pg_tables
            WHERE schemaname = 'public'
            AND tablename IN (
                'documents',
                'chat_sessions',
                'chat_messages',
                'document_chunks'
            )
            """
        )
    ).all()

    assert len(rows) == 4

    assert all(
        row.rowsecurity
        for row in rows
    )


def test_application_table_permissions(db):

    rows = db.execute(
        text(
            """
            SELECT
                tablename,

                has_table_privilege(
                    'anon',
                    format('public.%I', tablename),
                    'SELECT'
                ) AS anonymous_read,

                has_table_privilege(
                    'authenticated',
                    format('public.%I', tablename),
                    'SELECT'
                ) AS authenticated_read

            FROM pg_tables

            WHERE schemaname = 'public'

            AND tablename IN (
                'documents',
                'chat_sessions',
                'chat_messages',
                'document_chunks'
            )
            """
        )
    ).all()

    assert len(rows) == 4

    assert all(
        not row.anonymous_read
        and not row.authenticated_read
        for row in rows
    )
