import json
import pytest
from sqlalchemy import create_engine, text
from app.config import settings
from app.services.embedding_factory import (
    get_embedding_provider,
)
from app.utils.pgvector_utils import (
    prepare_pgvector_embedding,
    similarity_to_distance,
)
from app.utils.vector_utils import cosine_similarity


DOCUMENTS = [
    (
        "Machine learning is a branch of artificial "
        "intelligence that enables computers to learn "
        "patterns from data."
    ),
    (
        "FastAPI is a modern Python web framework "
        "for building REST APIs."
    ),
    (
        "Football is a team sport played between "
        "two teams of eleven players."
    ),
]

QUESTION = "What is machine learning?"


@pytest.fixture(scope="module")
def cloud_data():
    service = get_embedding_provider("gemini")

    document_vectors = [
        prepare_pgvector_embedding(vector)
        for vector in service.embed_documents(DOCUMENTS)
    ]

    query_vector = prepare_pgvector_embedding(
        service.embed_query(QUESTION)
    )

    database_url = (
        settings.SUPABASE_DATABASE_URL.get_secret_value()
    )

    engine = create_engine(
        database_url,
        pool_pre_ping=True,
        pool_size=1,
        max_overflow=0,
        connect_args={"connect_timeout": 15},
    )

    try:
        with engine.connect() as connection:
            transaction = connection.begin()

            try:
                connection.execute(text("""
                    CREATE TEMP TABLE gemini_vector_test (
                        id INTEGER PRIMARY KEY,
                        content TEXT NOT NULL,
                        embedding extensions.vector(768)
                            NOT NULL
                    ) ON COMMIT DROP
                """))

                rows = [
                    {
                        "id": index,
                        "content": document,
                        "embedding": json.dumps(vector),
                    }
                    for index, (document, vector)
                    in enumerate(
                        zip(DOCUMENTS, document_vectors)
                    )
                ]

                connection.execute(
                    text("""
                        INSERT INTO gemini_vector_test (
                            id,
                            content,
                            embedding
                        )
                        VALUES (
                            :id,
                            :content,
                            CAST(
                                :embedding
                                AS extensions.vector
                            )
                        )
                    """),
                    rows,
                )

                yield {
                    "connection": connection,
                    "document_vectors": document_vectors,
                    "query_vector": query_vector,
                }

            finally:
                if transaction.is_active:
                    transaction.rollback()

    finally:
        engine.dispose()


def search_documents(cloud_data, threshold=-1.0):
    connection = cloud_data["connection"]

    results = connection.execute(
        text("""
            SELECT
                id,
                content,
                1 - (
                    embedding
                    OPERATOR(extensions.<=>)
                    CAST(:query AS extensions.vector)
                ) AS similarity
            FROM gemini_vector_test
            WHERE (
                embedding
                OPERATOR(extensions.<=>)
                CAST(:query AS extensions.vector)
            ) <= :max_distance
            ORDER BY (
                embedding
                OPERATOR(extensions.<=>)
                CAST(:query AS extensions.vector)
            ) ASC, id ASC
            LIMIT :top_k
        """),
        {
            "query": json.dumps(
                cloud_data["query_vector"]
            ),
            "max_distance": similarity_to_distance(
                threshold
            ),
            "top_k": settings.TOP_K,
        },
    ).mappings().all()

    return results


def test_real_gemini_vector_storage(cloud_data):
    count = cloud_data["connection"].execute(
        text("""
            SELECT COUNT(*)
            FROM gemini_vector_test
        """)
    ).scalar_one()

    assert count == len(DOCUMENTS)

    print("\nReal Gemini vectors stored:", count)


def test_real_semantic_retrieval(cloud_data):
    results = search_documents(cloud_data)

    assert results
    assert results[0]["id"] == 0

    print("\nQuestion:", QUESTION)

    for result in results:
        print(
            f"Score: {result['similarity']:.6f} | "
            f"{result['content']}"
        )


def test_python_pgvector_score_consistency(cloud_data):
    results = search_documents(cloud_data)

    assert len(results) == len(DOCUMENTS)

    for result in results:
        python_score = cosine_similarity(
            cloud_data["query_vector"],
            cloud_data["document_vectors"][result["id"]],
        )

        assert result["similarity"] == pytest.approx(
            python_score,
            abs=1e-5,
        )

    print("\nPython and pgvector scores are consistent.")


def test_calibrated_threshold_retrieval(cloud_data):
    threshold = settings.GEMINI_SIMILARITY_THRESHOLD

    results = search_documents(
        cloud_data,
        threshold=threshold,
    )

    retrieved_ids = [
        result["id"]
        for result in results
    ]

    print("\nConfigured threshold:", threshold)
    print("Retrieved document IDs:", retrieved_ids)

    for result in results:
        assert result["similarity"] >= threshold - 1e-6

    assert 0 in retrieved_ids, (
        "The calibrated threshold excluded "
        "the expected relevant document."
    )

    assert 2 not in retrieved_ids, (
        "The calibrated threshold retrieved "
        "an unrelated football document."
    )
