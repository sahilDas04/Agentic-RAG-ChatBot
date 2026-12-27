import pytest
from app.utils.threshold_calibration import (
    evaluate_threshold,
    calibrate_threshold,
)


def test_perfect_threshold():
    scores = [
        (0.9, True),
        (0.8, True),
        (0.3, False),
        (0.2, False),
    ]

    result = evaluate_threshold(scores, 0.5)

    assert result["precision"] == 1.0
    assert result["recall"] == 1.0
    assert result["f1_score"] == 1.0


def test_false_positive():
    scores = [
        (0.9, True),
        (0.8, False),
    ]

    result = evaluate_threshold(scores, 0.5)

    assert result["false_positives"] == 1
    assert result["precision"] == 0.5


def test_false_negative():
    scores = [
        (0.9, True),
        (0.4, True),
    ]

    result = evaluate_threshold(scores, 0.5)

    assert result["false_negatives"] == 1
    assert result["recall"] == 0.5


def test_no_retrieved_documents():
    scores = [
        (0.4, True),
        (0.2, False),
    ]

    result = evaluate_threshold(scores, 0.9)

    assert result["precision"] == 0.0
    assert result["recall"] == 0.0
    assert result["f1_score"] == 0.0


def test_best_threshold():
    scores = [
        (0.95, True),
        (0.85, True),
        (0.75, True),
        (0.40, False),
        (0.25, False),
    ]

    result = calibrate_threshold(scores)

    assert result["best"]["f1_score"] == 1.0

    assert (
        0.40 < result["best"]["threshold"] <= 0.75
    )


def test_empty_calibration_data():
    with pytest.raises(ValueError):
        calibrate_threshold([])


def test_missing_negative_examples():
    with pytest.raises(ValueError):
        calibrate_threshold([
            (0.9, True),
            (0.8, True),
        ])


def test_missing_positive_examples():
    with pytest.raises(ValueError):
        calibrate_threshold([
            (0.3, False),
            (0.2, False),
        ])
