from unittest.mock import MagicMock, patch
import pytest
from langchain_core.documents import Document
from app.config import settings
from app.services.pgvector_store import (
    PgVectorStoreService,
    PgVectorStoreError,
)

@pytest.fixture
def storage():

    engine = MagicMock()

    engine.dialect.name = "postgresql"

    embedding_service = MagicMock()

    return PgVectorStoreService(
        engine=engine,
        embedding_service=embedding_service,
    )


def test_provider_name(storage):

    assert storage.get_provider_name() == "pgvector"


def test_embedding_dimensions(storage):

    assert storage.dimensions == 768


def test_similarity_threshold(storage):

    assert storage.threshold == pytest.approx(0.70)


def test_top_k_configuration(storage):

    assert storage.top_k == settings.TOP_K


def test_insert_batch_configuration(storage):

    assert storage.batch_size == 100


def test_normalized_vector(storage):

    vector = storage._prepare_vector(
        [2.0] + [0.0] * 767
    )

    assert len(vector) == 768

    assert vector[0] == pytest.approx(1.0)


def test_invalid_vector_dimensions(storage):

    with pytest.raises(PgVectorStoreError):

        storage._prepare_vector(
            [1.0] * 384
        )


def test_zero_vector(storage):

    with pytest.raises(PgVectorStoreError):

        storage._prepare_vector(
            [0.0] * 768
        )


def test_empty_document_list(storage):

    assert storage.add_documents(
        [],
        "test-document",
    ) == []

    storage.embedding_service.embed_documents \
        .assert_not_called()


def test_empty_document_chunk(storage):

    with pytest.raises(PgVectorStoreError):

        storage.add_documents(
            [Document(page_content="   ")],
            "test-document",
        )


def test_empty_search_query(storage):

    with pytest.raises(PgVectorStoreError):

        storage.similarity_search_with_score(
            ""
        )


def test_invalid_top_k(storage):

    with pytest.raises(PgVectorStoreError):

        storage.similarity_search_by_vector(
            [1.0] + [0.0] * 767,
            top_k=0,
        )


def test_invalid_similarity_threshold(storage):

    with pytest.raises(PgVectorStoreError):

        storage.similarity_search_by_vector(
            [1.0] + [0.0] * 767,
            threshold=1.5,
        )


def test_query_embedding_integration(storage):

    vector = [1.0] + [0.0] * 767

    storage.embedding_service.embed_query \
        .return_value = vector

    with patch.object(
        storage,
        "similarity_search_by_vector",
        return_value=[],
    ) as mock_search:

        result = (
            storage.similarity_search_with_score(
                "What is machine learning?",
                top_k=3,
                document_id="test-document",
                threshold=0.70,
            )
        )

        assert result == []

        mock_search.assert_called_once_with(
            query_vector=vector,
            top_k=3,
            document_id="test-document",
            threshold=0.70,
        )


def test_embedding_error_sanitized(storage):

    storage.embedding_service.embed_query \
        .side_effect = RuntimeError(
            "sensitive-api-key"
        )

    with pytest.raises(
        PgVectorStoreError
    ) as error:

        storage.similarity_search_with_score(
            "Test question"
        )

    assert (
        "sensitive-api-key"
        not in str(error.value)
    )


def test_external_engine_not_disposed(storage):

    storage.close()

    storage.engine.dispose.assert_not_called()
