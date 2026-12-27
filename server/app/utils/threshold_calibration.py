import math

def evaluate_threshold(
    labeled_scores: list[tuple[float, bool]],
    threshold: float,
) -> dict:
    """Evaluate a retrieval similarity threshold."""

    if not labeled_scores:
        raise ValueError("Labeled scores are required.")

    if not -1.0 <= threshold <= 1.0:
        raise ValueError("Invalid threshold.")

    tp = fp = fn = tn = 0

    for score, relevant in labeled_scores:
        if not math.isfinite(score) or not -1.0 <= score <= 1.0:
            raise ValueError("Invalid similarity score.")

        predicted_relevant = score >= threshold

        if predicted_relevant and relevant:
            tp += 1

        elif predicted_relevant and not relevant:
            fp += 1

        elif not predicted_relevant and relevant:
            fn += 1

        else:
            tn += 1

    precision = (
        tp / (tp + fp)
        if tp + fp > 0
        else 0.0
    )

    recall = (
        tp / (tp + fn)
        if tp + fn > 0
        else 0.0
    )

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall > 0
        else 0.0
    )

    return {
        "threshold": threshold,
        "precision": precision,
        "recall": recall,
        "f1_score": f1,
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "true_negatives": tn,
    }


def calibrate_threshold(
    labeled_scores: list[tuple[float, bool]],
) -> dict:
    """Find the best threshold using labeled scores."""

    if not labeled_scores:
        raise ValueError("Labeled scores are required.")

    if not any(label for _, label in labeled_scores):
        raise ValueError("Positive examples are required.")

    if not any(not label for _, label in labeled_scores):
        raise ValueError("Negative examples are required.")

    candidates = sorted({
        -1.0,
        1.0,
        *(score for score, _ in labeled_scores),
    })

    evaluations = [
        evaluate_threshold(
            labeled_scores,
            threshold,
        )
        for threshold in candidates
    ]

    best = max(
        evaluations,
        key=lambda item: (
            item["f1_score"],
            item["recall"],
            item["precision"],
            item["threshold"],
        ),
    )

    return {
        "best": best,
        "evaluations": evaluations,
    }
