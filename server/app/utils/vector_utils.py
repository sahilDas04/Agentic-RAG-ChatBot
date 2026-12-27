import math
from collections.abc import Sequence
from numbers import Real

class VectorValidationError(ValueError):
    """Raised when an embedding vector is invalid."""

    pass


def validate_vector(
    vector: Sequence[float],
    expected_dimensions: int | None = None,
) -> None:
    """Validate embedding dimensions and numerical values."""

    if vector is None or len(vector) == 0:
        raise VectorValidationError(
            "Embedding vector cannot be empty."
        )

    if expected_dimensions is not None:
        if len(vector) != expected_dimensions:
            raise VectorValidationError(
                f"Expected {expected_dimensions} dimensions, "
                f"received {len(vector)}."
            )

    for value in vector:
        if (
            isinstance(value, bool)
            or not isinstance(value, Real)
            or not math.isfinite(value)
        ):
            raise VectorValidationError(
                "Vector contains invalid numerical values."
            )

    if not any(value != 0 for value in vector):
        raise VectorValidationError(
            "Zero vectors are not allowed."
        )


def vector_norm(
    vector: Sequence[float],
) -> float:
    """Calculate the L2 magnitude of a vector."""

    validate_vector(vector)

    magnitude = math.hypot(*vector)

    if magnitude == 0 or not math.isfinite(magnitude):
        raise VectorValidationError(
            "Vector magnitude is invalid."
        )

    return magnitude


def normalize_vector(
    vector: Sequence[float],
    expected_dimensions: int | None = None,
) -> list[float]:
    """Convert an embedding into a unit vector."""

    validate_vector(
        vector,
        expected_dimensions,
    )

    magnitude = vector_norm(vector)

    return [
        float(value / magnitude)
        for value in vector
    ]


def is_normalized(
    vector: Sequence[float],
    tolerance: float = 1e-6,
) -> bool:
    """Check whether a vector has unit magnitude."""

    return math.isclose(
        vector_norm(vector),
        1.0,
        rel_tol=0.0,
        abs_tol=tolerance,
    )


def cosine_similarity(
    first_vector: Sequence[float],
    second_vector: Sequence[float],
) -> float:
    """Calculate cosine similarity between two vectors."""

    validate_vector(first_vector)

    validate_vector(
        second_vector,
        expected_dimensions=len(first_vector),
    )

    first = normalize_vector(first_vector)
    second = normalize_vector(second_vector)

    similarity = math.fsum(
        first_value * second_value
        for first_value, second_value
        in zip(first, second)
    )

    # Protect against floating-point rounding errors.
    return max(-1.0, min(1.0, similarity))


def cosine_distance(
    first_vector: Sequence[float],
    second_vector: Sequence[float],
) -> float:
    """Calculate cosine distance between two vectors."""

    return 1.0 - cosine_similarity(
        first_vector,
        second_vector,
    )
