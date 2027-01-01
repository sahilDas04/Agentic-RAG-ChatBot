from uuid import uuid4
from unittest.mock import MagicMock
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
    PgVectorStoreError,
)

def make_vector(x, y):

    return [x, y] + [0.0] * 766


@pytest.fixture(scope="module")
def engine():

    engine = create_database_engine(
        "postgresql"
    )

    try:

        yield engine

    finally:

        engine.dispose()


@pytest.fixture
def document_id(engine):

    identifier = str(uuid4())

    with Session(engine) as session:

        session.add(
            DocumentModel(
                id=identifier,

                file_name="pgvector-test.txt",

                file_path=(
                    f"integration-tests/{identifier}.txt"
                ),

                file_type="txt",

                file_size=100,

                total_chunks=0,

                status="processing",
            )
        )

        session.commit()

    try:

        yield identifier

    finally:

        with Session(engine) as session:

            session.execute(
                delete(DocumentModel).where(
                    DocumentModel.id == identifier
                )
            )

            session.commit()


@pytest.fixture
def storage(engine):

    embeddings = MagicMock()

    embeddings.embed_documents.return_value = [
        make_vector(1.0, 0.0),
        make_vector(0.8, 0.6),
        make_vector(0.0, 1.0),
    ]

    embeddings.embed_query.return_value = (
        make_vector(1.0, 0.0)
    )

    return PgVectorStoreService(
        engine=engine,
        embedding_service=embeddings,
    )


@pytest.fixture
def indexed_document(
    storage,
    document_id,
):

    documents = [
        Document(
            page_content="Machine learning",
            metadata={
                "page": 1,
                "source": "pgvector-test.txt",
            },
        ),

        Document(
            page_content="Supervised learning",
            metadata={
                "page": 2,
                "source": "pgvector-test.txt",
            },
        ),

        Document(
            page_content="Football rules",
            metadata={
                "page": 3,
                "source": "pgvector-test.txt",
            },
        ),
    ]

    chunk_ids = storage.add_documents(
        documents,
        document_id,
    )

    return document_id, chunk_ids


def test_insert_document_chunks(
    storage,
    indexed_document,
):

    document_id, chunk_ids = indexed_document

    assert len(chunk_ids) == 3

    assert len(set(chunk_ids)) == 3

    assert storage.count(document_id) == 3


def test_retrieve_document_chunks(
    storage,
    indexed_document,
):

    document_id, _ = indexed_document

    chunks = storage.get_document_chunks(
        document_id
    )

    assert len(chunks) == 3

    assert chunks[0].page_content == (
        "Machine learning"
    )

    assert chunks[2].page_content == (
        "Football rules"
    )


def test_chunk_metadata_preserved(
    storage,
    indexed_document,
):

    document_id, chunk_ids = indexed_document

    chunks = storage.get_document_chunks(
        document_id
    )

    assert chunks[0].metadata["page"] == 1

    assert chunks[0].metadata["document_id"] == (
        document_id
    )

    assert chunks[0].metadata["chunk_id"] == (
        chunk_ids[0]
    )

    assert chunks[0].metadata["chunk_index"] == 0


def test_cosine_similarity_ranking(
    storage,
    indexed_document,
):

    document_id, _ = indexed_document

    results = storage.similarity_search_by_vector(
        make_vector(1.0, 0.0),

        document_id=document_id,

        top_k=3,

        threshold=-1.0,
    )

    assert len(results) == 3

    assert results[0][1] == pytest.approx(1.0)

    assert results[1][1] == pytest.approx(
        0.8,
        abs=1e-5,
    )

    assert results[2][1] == pytest.approx(0.0)


def test_similarity_threshold_filter(
    storage,
    indexed_document,
):

    document_id, _ = indexed_document

    results = storage.similarity_search_by_vector(
        make_vector(1.0, 0.0),

        document_id=document_id,

        threshold=0.70,

        top_k=5,
    )

    assert len(results) == 2

    assert all(
        score >= 0.70
        for _, score in results
    )


def test_top_k_limit(
    storage,
    indexed_document,
):

    document_id, _ = indexed_document

    results = storage.similarity_search_by_vector(
        make_vector(1.0, 0.0),

        document_id=document_id,

        threshold=0.0,

        top_k=1,
    )

    assert len(results) == 1

    assert results[0][0].page_content == (
        "Machine learning"
    )


def test_document_filter(
    storage,
    indexed_document,
):

    results = storage.similarity_search_by_vector(
        make_vector(1.0, 0.0),

        document_id=str(uuid4()),

        threshold=0.0,
    )

    assert results == []


def test_query_search(
    storage,
    indexed_document,
):

    document_id, _ = indexed_document

    results = (
        storage.similarity_search_with_score(
            "What is machine learning?",

            document_id=document_id,

            threshold=0.70,
        )
    )

    assert len(results) == 2

    assert results[0][0].page_content == (
        "Machine learning"
    )


def test_no_matching_chunks(
    storage,
    indexed_document,
):

    document_id, _ = indexed_document

    results = storage.similarity_search_by_vector(
        make_vector(-1.0, 0.0),

        document_id=document_id,

        threshold=0.70,
    )

    assert results == []


def test_delete_document_vectors(
    storage,
    indexed_document,
):

    document_id, _ = indexed_document

    deleted = storage.delete_document(
        document_id
    )

    assert deleted == 3

    assert storage.count(document_id) == 0

    assert storage.get_document_chunks(
        document_id
    ) == []


def test_missing_parent_document(storage):

    with pytest.raises(
        PgVectorStoreError,
        match="Parent document",
    ):

        storage.add_documents(
            [Document(page_content="Test")],

            str(uuid4()),
        )

    storage.embedding_service.embed_documents \
        .assert_not_called()


def test_embedding_count_mismatch(
    storage,
    document_id,
):

    storage.embedding_service.embed_documents \
        .return_value = []

    with pytest.raises(
        PgVectorStoreError,
        match="Embedding count mismatch",
    ):

        storage.add_documents(
            [Document(page_content="Test")],

            document_id,
        )

    assert storage.count(document_id) == 0


def test_duplicate_insert_rollback(
    storage,
    indexed_document,
):

    document_id, _ = indexed_document

    documents = [
        Document(page_content="Duplicate one"),

        Document(page_content="Duplicate two"),

        Document(page_content="Duplicate three"),
    ]

    with pytest.raises(PgVectorStoreError):

        storage.add_documents(
            documents,
            document_id,
        )

    assert storage.count(document_id) == 3


def test_batch_insertion(
    storage,
    document_id,
):

    storage.batch_size = 2

    documents = [
        Document(page_content="Chunk one"),

        Document(page_content="Chunk two"),

        Document(page_content="Chunk three"),
    ]

    result = storage.add_documents(
        documents,
        document_id,
    )

    assert len(result) == 3

    assert storage.count(document_id) == 3


def test_committed_vector_persistence(
    storage,
    indexed_document,
    engine,
):

    document_id, _ = indexed_document

    second_storage = PgVectorStoreService(
        engine=engine,

        embedding_service=MagicMock(),
    )

    assert second_storage.count(
        document_id
    ) == 3

    assert len(
        second_storage.get_document_chunks(
            document_id
        )
    ) == 3
