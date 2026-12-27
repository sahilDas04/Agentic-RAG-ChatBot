
import pytest

from app.utils.vector_utils import (
    VectorValidationError,
    validate_vector,
    vector_norm,
    normalize_vector,
    is_normalized,
    cosine_similarity,
    cosine_distance,
)


def test_valid_vector():
    vector = [1.0] * 768

    validate_vector(
        vector,
        expected_dimensions=768,
    )


def test_invalid_dimensions():
    with pytest.raises(VectorValidationError):
        validate_vector(
            [1.0] * 384,
            expected_dimensions=768,
        )


def test_empty_vector():
    with pytest.raises(VectorValidationError):
        validate_vector([])


def test_zero_vector():
    with pytest.raises(VectorValidationError):
        validate_vector([0.0] * 768)


def test_nan_vector():
    with pytest.raises(VectorValidationError):
        validate_vector([1.0, float("nan")])


def test_infinite_vector():
    with pytest.raises(VectorValidationError):
        validate_vector([1.0, float("inf")])


def test_invalid_value_type():
    with pytest.raises(VectorValidationError):
        validate_vector([1.0, "invalid"])


def test_vector_norm():
    magnitude = vector_norm([3.0, 4.0])

    assert magnitude == pytest.approx(5.0)


def test_normalize_vector():
    vector = normalize_vector([3.0, 4.0])

    assert vector == pytest.approx([0.6, 0.8])


def test_normalized_768_dimensions():
    vector = normalize_vector(
        [1.0] * 768,
        expected_dimensions=768,
    )

    assert len(vector) == 768
    assert is_normalized(vector)


def test_non_normalized_vector():
    assert not is_normalized([3.0, 4.0])


def test_identical_cosine_similarity():
    similarity = cosine_similarity(
        [1.0, 0.0],
        [1.0, 0.0],
    )

    assert similarity == pytest.approx(1.0)


def test_orthogonal_cosine_similarity():
    similarity = cosine_similarity(
        [1.0, 0.0],
        [0.0, 1.0],
    )

    assert similarity == pytest.approx(0.0)


def test_opposite_cosine_similarity():
    similarity = cosine_similarity(
        [1.0, 0.0],
        [-1.0, 0.0],
    )

    assert similarity == pytest.approx(-1.0)


def test_cosine_distance():
    distance = cosine_distance(
        [1.0, 0.0],
        [0.8, 0.6],
    )

    assert distance == pytest.approx(0.2)


def test_similarity_dimension_mismatch():
    with pytest.raises(VectorValidationError):
        cosine_similarity(
            [1.0] * 384,
            [1.0] * 768,
        )
