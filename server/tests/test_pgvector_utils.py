import pytest
from app.config import settings
from app.utils.pgvector_utils import (
    validate_pgvector_configuration,
    prepare_pgvector_embedding,
    similarity_to_distance,
    distance_to_similarity,
    get_pgvector_configuration,
)
from app.utils.vector_utils import (
    VectorValidationError,
    is_normalized,
)


def test_pgvector_configuration():
    validate_pgvector_configuration()


def test_pgvector_dimensions():
    assert settings.PGVECTOR_DIMENSIONS == 768

    assert (
        settings.PGVECTOR_DIMENSIONS
        == settings.GEMINI_EMBEDDING_DIMENSIONS
    )


def test_prepare_embedding():
    vector = prepare_pgvector_embedding(
        [1.0] * 768
    )

    assert len(vector) == 768
    assert is_normalized(vector)


def test_invalid_embedding_dimensions():
    with pytest.raises(VectorValidationError):
        prepare_pgvector_embedding(
            [1.0] * 384
        )


def test_zero_embedding():
    with pytest.raises(VectorValidationError):
        prepare_pgvector_embedding(
            [0.0] * 768
        )


def test_similarity_to_distance():
    assert similarity_to_distance(
        0.70
    ) == pytest.approx(0.30)


def test_distance_to_similarity():
    assert distance_to_similarity(
        0.30
    ) == pytest.approx(0.70)


def test_invalid_similarity():
    with pytest.raises(ValueError):
        similarity_to_distance(1.5)


def test_invalid_distance():
    with pytest.raises(ValueError):
        distance_to_similarity(2.5)


def test_configuration_information():
    config = get_pgvector_configuration()

    assert config["provider"] == "pgvector"
    assert config["dimensions"] == 768
    assert config["distance_metric"] == "cosine"

    assert config["similarity_threshold"] == (
        pytest.approx(0.70)
    )

    assert config["distance_threshold"] == (
        pytest.approx(0.30)
    )
