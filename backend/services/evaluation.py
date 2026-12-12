from typing import List, Dict, Any, Optional
from sklearn.metrics import accuracy_score, f1_score


def rating_to_sentiment(rating: float) -> str:
    """Maps 1-5 star ratings to canonical 3-class sentiment labels."""
    if rating >= 4.0:
        return "positive"
    if rating <= 2.0:
        return "negative"
    return "neutral"


def evaluate_against_ratings(
    predictions: List[Dict[str, Any]],
    ratings: Optional[List[float]],
) -> Optional[Dict[str, Any]]:
    """
    Evaluates predicted sentiment labels against ground-truth star ratings
    when available (e.g., Stanford SNAP benchmark or rated CSV uploads).
    """
    if not predictions or not ratings or len(predictions) != len(ratings):
        return None

    y_true: List[str] = []
    y_pred: List[str] = []
    vader_true: List[str] = []
    vader_pred: List[str] = []
    roberta_true: List[str] = []
    roberta_pred: List[str] = []

    for pred, rating in zip(predictions, ratings):
        if rating is None:
            continue
        try:
            r_val = float(rating)
        except (TypeError, ValueError):
            continue

        true_label = rating_to_sentiment(r_val)
        pred_label = pred.get("label", "neutral")
        tier = pred.get("tier", "")

        y_true.append(true_label)
        y_pred.append(pred_label)

        if "Tier-1" in tier:
            vader_true.append(true_label)
            vader_pred.append(pred_label)
        elif "Tier-2" in tier:
            roberta_true.append(true_label)
            roberta_pred.append(pred_label)

    if not y_true:
        return None

    metrics: Dict[str, Any] = {
        "evaluated_count": len(y_true),
        "accuracy_pct": round(float(accuracy_score(y_true, y_pred)) * 100, 1),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 3),
        "weighted_f1": round(float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 3),
    }

    if vader_true:
        metrics["tier1_vader_accuracy_pct"] = round(
            float(accuracy_score(vader_true, vader_pred)) * 100, 1
        )
    if roberta_true:
        metrics["tier2_roberta_accuracy_pct"] = round(
            float(accuracy_score(roberta_true, roberta_pred)) * 100, 1
        )

    return metrics
