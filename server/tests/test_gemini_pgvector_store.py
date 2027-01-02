from uuid import uuid4
import pytest
from sqlalchemy import delete
from sqlalchemy.orm import Session
from langchain_core.documents import Document
from app.database.engine_factory import (
    create_database_engine,
)
from app.database.models import DocumentModel
from app.services.pgvector_store import (
    PgVectorStoreService,
)

@pytest.fixture(scope="module")
def indexed_store():

    engine = create_database_engine(
        "postgresql"
    )

    document_id = str(uuid4())

    storage = None

    try:

        storage = PgVectorStoreService(
            engine=engine
        )

        with Session(engine) as session:

            session.add(
                DocumentModel(
                    id=document_id,

                    file_name="semantic-test.txt",

                    file_path=(
                        f"integration-tests/"
                        f"{document_id}.txt"
                    ),

                    file_type="txt",

                    file_size=500,

                    total_chunks=3,

                    status="processing",
                )
            )

            session.commit()

        documents = [
            Document(
                page_content=(
                    "Machine learning is a branch of "
                    "artificial intelligence that enables "
                    "computers to learn patterns from data "
                    "and make predictions."
                ),

                metadata={
                    "page": 1,
                    "source": "semantic-test.txt",
                },
            ),

            Document(
                page_content=(
                    "Supervised learning uses labeled "
                    "training data to learn relationships "
                    "between inputs and outputs."
                ),

                metadata={
                    "page": 2,
                    "source": "semantic-test.txt",
                },
            ),

            Document(
                page_content=(
                    "Football is a team sport played "
                    "with a ball between two teams "
                    "of eleven players."
                ),

                metadata={
                    "page": 3,
                    "source": "semantic-test.txt",
                },
            ),
        ]

        storage.add_documents(
            documents,
            document_id,
        )

        # Reuse one real query embedding for all tests.
        query_vector = (
            storage.embedding_service.embed_query(
                "What is machine learning?"
            )
        )

        yield storage, document_id, query_vector

    finally:

        try:

            with Session(engine) as session:

                session.execute(
                    delete(DocumentModel).where(
                        DocumentModel.id == document_id
                    )
                )

                session.commit()

        finally:

            engine.dispose()


def test_real_gemini_vector_insertion(
    indexed_store,
):

    storage, document_id, _ = indexed_store

    assert storage.count(document_id) == 3


def test_real_semantic_ranking(
    indexed_store,
):

    storage, document_id, query_vector = (
        indexed_store
    )

    results = storage.similarity_search_by_vector(
        query_vector,

        document_id=document_id,

        top_k=3,

        threshold=-1.0,
    )

    assert len(results) == 3

    assert results[0][0].metadata["page"] == 1

    print("\nGEMINI PGVECTOR SEMANTIC RESULTS")

    for document, score in results:

        print(
            f"Page: {document.metadata['page']} "
            f"| Similarity: {score:.4f}"
        )


def test_real_threshold_filter(
    indexed_store,
):

    storage, document_id, query_vector = (
        indexed_store
    )

    results = storage.similarity_search_by_vector(
        query_vector,

        document_id=document_id,

        threshold=0.70,

        top_k=5,
    )

    assert results

    assert results[0][0].metadata["page"] == 1

    assert all(
        score >= 0.70
        for _, score in results
    )

    assert all(
        document.metadata["page"] != 3
        for document, _ in results
    )


def test_real_source_metadata(
    indexed_store,
):

    storage, document_id, _ = indexed_store

    chunks = storage.get_document_chunks(
        document_id
    )

    assert len(chunks) == 3

    assert all(
        chunk.metadata["source"]
        == "semantic-test.txt"
        for chunk in chunks
    )

    assert all(
        chunk.metadata["document_id"]
        == document_id
        for chunk in chunks
    )
