import pytest
from langchain_core.documents import Document
from app.services.vector_store_base import (
    VectorStoreError,
)
from app.utils.vector_store_utils import (
    normalize_similarity_score,
    validate_search_parameters,
    filter_and_rank_results,
)


@pytest.mark.parametrize(
    "distance, expected",
    [
        (0.0, 1.0),
        (0.2, 0.8),
        (1.0, 0.0),
        (2.0, -1.0),
    ],
)
def test_distance_conversion(
    distance,
    expected,
):

    assert normalize_similarity_score(
        distance,
        "distance",
    ) == pytest.approx(expected)


def test_similarity_unchanged():

    assert normalize_similarity_score(
        0.85,
        "similarity",
    ) == pytest.approx(0.85)


def test_floating_point_clamping():

    assert normalize_similarity_score(
        1.00000001,
        "similarity",
    ) == 1.0


def test_invalid_score_type():

    with pytest.raises(VectorStoreError):

        normalize_similarity_score(
            0.5,
            "unknown",
        )


@pytest.mark.parametrize(
    "score",
    [
        float("nan"),
        float("inf"),
        3.0,
    ],
)
def test_invalid_scores(score):

    with pytest.raises(VectorStoreError):

        normalize_similarity_score(
            score,
            "similarity",
        )


@pytest.mark.parametrize(
    "top_k, threshold",
    [
        (0, 0.7),
        (-1, 0.7),
        (True, 0.7),
        (5, 1.5),
        (5, -1.5),
        (5, float("nan")),
    ],
)
def test_invalid_search_parameters(
    top_k,
    threshold,
):

    with pytest.raises(VectorStoreError):

        validate_search_parameters(
            top_k,
            threshold,
        )


def test_filter_and_rank_distance():

    results = [
        (Document(page_content="A"), 0.5),
        (Document(page_content="B"), 0.1),
        (Document(page_content="C"), 0.2),
    ]

    ranked = filter_and_rank_results(
        results=results,
        top_k=5,
        threshold=0.7,
        score_type="distance",
    )

    assert [
        doc.page_content
        for doc, _ in ranked
    ] == ["B", "C"]


def test_filter_and_rank_similarity():

    results = [
        (Document(page_content="A"), 0.8),
        (Document(page_content="B"), 0.9),
        (Document(page_content="C"), 0.2),
    ]

    ranked = filter_and_rank_results(
        results=results,
        top_k=1,
        threshold=0.7,
        score_type="similarity",
    )

    assert len(ranked) == 1

    assert ranked[0][0].page_content == "B"


def test_empty_results():

    assert filter_and_rank_results(
        results=[],
        top_k=5,
        threshold=0.7,
        score_type="similarity",
    ) == []
