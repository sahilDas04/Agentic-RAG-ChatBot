import pytest
from app.services.embedding_factory import (
    get_embedding_provider,
)
from app.utils.semantic_search import rank_documents
from app.utils.threshold_calibration import (
    calibrate_threshold,
)


DOCUMENTS = [
    (
        "Machine learning is a branch of artificial "
        "intelligence that enables computers to learn "
        "patterns from data."
    ),
    (
        "Supervised learning trains machine learning "
        "models using labeled datasets."
    ),
    (
        "FastAPI is a modern Python web framework "
        "for building high-performance APIs."
    ),
    (
        "REST APIs allow applications to communicate "
        "through HTTP endpoints and JSON responses."
    ),
    (
        "PostgreSQL is an open-source relational "
        "database management system."
    ),
    (
        "pgvector is a PostgreSQL extension that "
        "supports vector storage and similarity search."
    ),
    (
        "Football is a team sport played between "
        "two teams of eleven players."
    ),
    (
        "Cooking pasta requires boiling water, "
        "adding salt and preparing a sauce."
    ),
]


QUERIES = [
    {
        "question": "What is machine learning?",
        "relevant": {0, 1},
    },
    {
        "question": "How can I build REST APIs with Python?",
        "relevant": {2, 3},
    },
    {
        "question": (
            "Which database supports vector similarity search?"
        ),
        "relevant": {4, 5},
    },
]


@pytest.fixture(scope="module")
def semantic_data():
    service = get_embedding_provider("gemini")

    document_vectors = service.embed_documents(
        DOCUMENTS
    )

    query_results = []

    for query in QUERIES:
        query_vector = service.embed_query(
            query["question"]
        )

        rankings = rank_documents(
            query_vector=query_vector,
            document_vectors=document_vectors,
            documents=DOCUMENTS,
            top_k=len(DOCUMENTS),
            threshold=-1.0,
        )

        query_results.append({
            "question": query["question"],
            "relevant": query["relevant"],
            "rankings": rankings,
        })

    return query_results


def test_machine_learning_retrieval(semantic_data):
    result = semantic_data[0]

    assert (
        result["rankings"][0]["index"]
        in result["relevant"]
    )


def test_backend_retrieval(semantic_data):
    result = semantic_data[1]

    assert (
        result["rankings"][0]["index"]
        in result["relevant"]
    )


def test_database_retrieval(semantic_data):
    result = semantic_data[2]

    assert (
        result["rankings"][0]["index"]
        in result["relevant"]
    )


def test_relevant_vs_unrelated(semantic_data):
    for result in semantic_data:
        relevant_scores = [
            item["similarity"]
            for item in result["rankings"]
            if item["index"] in result["relevant"]
        ]

        unrelated_scores = [
            item["similarity"]
            for item in result["rankings"]
            if item["index"] in {6, 7}
        ]

        assert (
            max(relevant_scores)
            > max(unrelated_scores)
        )


def test_top_three_retrieval(semantic_data):
    for result in semantic_data:
        top_three = {
            item["index"]
            for item in result["rankings"][:3]
        }

        assert top_three.intersection(
            result["relevant"]
        )


def test_semantic_similarity_report(semantic_data):
    for result in semantic_data:
        print("\n" + "=" * 65)
        print("Question:", result["question"])
        print("=" * 65)

        for rank, item in enumerate(
            result["rankings"],
            start=1,
        ):
            label = (
                "RELEVANT"
                if item["index"] in result["relevant"]
                else "NEGATIVE"
            )

            print(
                f"Rank {rank} | "
                f"Score: {item['similarity']:.6f} | "
                f"{label}"
            )

            print(item["document"])

        assert len(result["rankings"]) == len(DOCUMENTS)


def test_gemini_threshold_calibration(semantic_data):
    labeled_scores = []

    for result in semantic_data:
        for item in result["rankings"]:
            labeled_scores.append((
                item["similarity"],
                item["index"] in result["relevant"],
            ))

    calibration = calibrate_threshold(
        labeled_scores
    )

    best = calibration["best"]

    print("\n" + "=" * 65)
    print("GEMINI RETRIEVAL THRESHOLD CALIBRATION")
    print("=" * 65)

    print("Total labeled pairs:", len(labeled_scores))

    print(
        "Recommended threshold:",
        repr(best["threshold"]),
    )

    print(
        "Precision:",
        round(best["precision"], 4),
    )

    print(
        "Recall:",
        round(best["recall"], 4),
    )

    print(
        "F1-score:",
        round(best["f1_score"], 4),
    )

    print("True positives:", best["true_positives"])
    print("False positives:", best["false_positives"])
    print("False negatives:", best["false_negatives"])
    print("True negatives:", best["true_negatives"])

    print("=" * 65)

    assert len(labeled_scores) == 24
    assert -1.0 <= best["threshold"] <= 1.0
    assert 0.0 <= best["f1_score"] <= 1.0
