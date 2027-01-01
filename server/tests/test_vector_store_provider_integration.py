from uuid import uuid4
import pytest
from app.services.vector_store_factory import (
    get_vector_store_provider,
    clear_vector_store_provider_cache,
)


@pytest.fixture(scope="module")
def local_provider():

    return get_vector_store_provider(
        "chroma"
    )


@pytest.fixture(scope="module")
def cloud_provider():

    provider = get_vector_store_provider(
        "pgvector"
    )

    try:

        yield provider

    finally:

        provider.service.close()

        clear_vector_store_provider_cache()


def test_local_provider_initialization(
    local_provider,
):

    assert local_provider.get_provider_name() == (
        "chroma"
    )


def test_local_vector_count(
    local_provider,
):

    count = local_provider.count()

    assert isinstance(count, int)

    assert count >= 0


def test_cloud_provider_initialization(
    cloud_provider,
):

    assert cloud_provider.get_provider_name() == (
        "pgvector"
    )


def test_cloud_vector_count(
    cloud_provider,
):

    count = cloud_provider.count()

    assert isinstance(count, int)

    assert count >= 0


def test_cloud_missing_document(
    cloud_provider,
):

    chunks = cloud_provider.get_document_chunks(
        str(uuid4())
    )

    assert chunks == []


def test_cloud_search_missing_document(
    cloud_provider,
):

    results = (
        cloud_provider.similarity_search_with_score(
            query="What is machine learning?",

            document_id=str(uuid4()),

            top_k=5,

            threshold=0.70,
        )
    )

    assert results == []
