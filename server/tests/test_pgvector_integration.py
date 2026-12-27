import json
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError
from app.config import settings
from app.utils.pgvector_utils import (
    prepare_pgvector_embedding,
    similarity_to_distance,
)


def make_vector(first, second=0.0):
    """Create a synthetic 768-dimensional vector."""

    vector = [0.0] * settings.PGVECTOR_DIMENSIONS

    vector[0] = first
    vector[1] = second

    return prepare_pgvector_embedding(vector)


@pytest.fixture(scope="module")
def connection():
    database_url = (
        settings.SUPABASE_DATABASE_URL.get_secret_value()
    )

    engine = create_engine(
        database_url,
        pool_pre_ping=True,
        pool_size=1,
        max_overflow=0,
        connect_args={
            "connect_timeout": 15,
        },
    )

    try:
        with engine.connect() as conn:
            transaction = conn.begin()

            try:
                conn.execute(text("""
                    CREATE TEMP TABLE pgvector_test_chunks (
                        id INTEGER PRIMARY KEY,
                        document_id TEXT NOT NULL,
                        content TEXT NOT NULL,
                        embedding extensions.vector(768)
                            NOT NULL
                    ) ON COMMIT DROP
                """))

                rows = [
                    {
                        "id": 1,
                        "document_id": "doc-1",
                        "content": "Most relevant chunk",
                        "embedding": json.dumps(
                            make_vector(1.0)
                        ),
                    },
                    {
                        "id": 2,
                        "document_id": "doc-1",
                        "content": "Relevant chunk",
                        "embedding": json.dumps(
                            make_vector(0.8, 0.6)
                        ),
                    },
                    {
                        "id": 3,
                        "document_id": "doc-2",
                        "content": "Unrelated chunk",
                        "embedding": json.dumps(
                            make_vector(0.0, 1.0)
                        ),
                    },
                ]

                conn.execute(
                    text("""
                        INSERT INTO pgvector_test_chunks (
                            id,
                            document_id,
                            content,
                            embedding
                        )
                        VALUES (
                            :id,
                            :document_id,
                            :content,
                            CAST(
                                :embedding
                                AS extensions.vector
                            )
                        )
                    """),
                    rows,
                )

                yield conn

            finally:
                if transaction.is_active:
                    transaction.rollback()

    finally:
        engine.dispose()


def test_pgvector_extension(connection):
    version = connection.execute(text("""
        SELECT extversion
        FROM pg_extension
        WHERE extname = 'vector'
    """)).scalar_one()

    assert version

    print("\npgvector version:", version)


def test_vector_storage(connection):
    count = connection.execute(text("""
        SELECT COUNT(*)
        FROM pgvector_test_chunks
    """)).scalar_one()

    assert count == 3

    print("\nStored vectors:", count)


def test_vector_dimensions(connection):
    dimensions = connection.execute(text("""
        SELECT DISTINCT
            extensions.vector_dims(embedding)
        FROM pgvector_test_chunks
    """)).scalars().all()

    assert dimensions == [768]

    print("\nStored vector dimensions:", dimensions)


def test_cosine_similarity_search(connection):
    query = json.dumps(make_vector(1.0))

    results = connection.execute(
        text("""
            SELECT
                id,
                1 - (
                    embedding
                    OPERATOR(extensions.<=>)
                    CAST(:query AS extensions.vector)
                ) AS similarity
            FROM pgvector_test_chunks
            ORDER BY similarity DESC, id ASC
        """),
        {"query": query},
    ).mappings().all()

    assert results[0]["id"] == 1
    assert results[1]["id"] == 2
    assert results[2]["id"] == 3

    assert results[0]["similarity"] == (
        pytest.approx(1.0)
    )

    assert results[1]["similarity"] == (
        pytest.approx(0.8, abs=1e-6)
    )

    print("\nCosine similarity ranking:")

    for result in results:
        print(dict(result))


def test_similarity_threshold(connection):
    query = json.dumps(make_vector(1.0))

    max_distance = similarity_to_distance(
        settings.GEMINI_SIMILARITY_THRESHOLD
    )

    results = connection.execute(
        text("""
            SELECT id
            FROM pgvector_test_chunks
            WHERE (
                embedding
                OPERATOR(extensions.<=>)
                CAST(:query AS extensions.vector)
            ) <= :max_distance
            ORDER BY (
                embedding
                OPERATOR(extensions.<=>)
                CAST(:query AS extensions.vector)
            ) ASC
        """),
        {
            "query": query,
            "max_distance": max_distance,
        },
    ).scalars().all()

    assert results == [1, 2]

    print("\nThreshold-filtered chunks:", results)


def test_top_k_search(connection):
    results = connection.execute(
        text("""
            SELECT id
            FROM pgvector_test_chunks
            ORDER BY (
                embedding
                OPERATOR(extensions.<=>)
                CAST(:query AS extensions.vector)
            ) ASC
            LIMIT :top_k
        """),
        {
            "query": json.dumps(make_vector(1.0)),
            "top_k": 1,
        },
    ).scalars().all()

    assert results == [1]


def test_document_specific_search(connection):
    results = connection.execute(
        text("""
            SELECT id
            FROM pgvector_test_chunks
            WHERE document_id = :document_id
            ORDER BY (
                embedding
                OPERATOR(extensions.<=>)
                CAST(:query AS extensions.vector)
            ) ASC
        """),
        {
            "document_id": "doc-2",
            "query": json.dumps(make_vector(1.0)),
        },
    ).scalars().all()

    assert results == [3]


def test_invalid_vector_dimensions(connection):
    invalid_vector = json.dumps(
        [1.0] * 384
    )

    # A savepoint prevents the expected SQL error
    # from invalidating the entire test transaction.

    with pytest.raises(DBAPIError):
        with connection.begin_nested():
            connection.execute(
                text("""
                    INSERT INTO pgvector_test_chunks (
                        id,
                        document_id,
                        content,
                        embedding
                    )
                    VALUES (
                        99,
                        'invalid-doc',
                        'Invalid dimensions',
                        CAST(
                            :embedding
                            AS extensions.vector
                        )
                    )
                """),
                {"embedding": invalid_vector},
            )

    count = connection.execute(text("""
        SELECT COUNT(*)
        FROM pgvector_test_chunks
    """)).scalar_one()

    assert count == 3
