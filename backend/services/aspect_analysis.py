import re
from typing import List, Dict, Any, Tuple

_ASPECT_DEFINITIONS: List[Tuple[str, Tuple[str, ...]]] = [
    (
        "Build & Hardware Quality",
        (
            "quality", "build", "durable", "durability", "sturdy", "solid", "flimsy",
            "cheap", "broken", "broke", "defective", "defect", "cracked", "loose",
            "plastic", "metal", "craftsmanship", "died", "stopped working", "fell apart",
        ),
    ),
    (
        "Audio & Functional Performance",
        (
            "sound", "audio", "noise", "noisy", "hum", "humming", "static", "buzz",
            "distortion", "crisp", "clear", "tone", "signal", "perform", "performance",
            "works", "working", "functional", "latency", "power", "volume", "recording",
        ),
    ),
    (
        "Price & Value",
        (
            "price", "pricing", "bucks", "worth", "value", "expensive", "overpriced",
            "affordable", "bargain", "money", "cost", "budget", "inexpensive",
        ),
    ),
    (
        "Usability & Setup",
        (
            "setup", "install", "installation", "instructions", "manual", "easy",
            "hard", "difficult", "confusing", "fit", "plug", "adapter", "size",
            "weight", "comfortable", "ergonomic", "intuitive",
        ),
    ),
    (
        "Packaging, Shipping & Support",
        (
            "shipping", "shipped", "shipd", "delivery", "arrived", "package",
            "packaging", "box", "dented", "damaged", "return", "refund",
            "warranty", "replacement", "support", "seller", "customer service",
        ),
    ),
]

_COMPILED_ASPECTS: List[Tuple[str, re.Pattern]] = [
    (
        name,
        re.compile(
            r"\b(?:" + "|".join(re.escape(kw) for kw in keywords) + r")\b",
            re.IGNORECASE,
        ),
    )
    for name, keywords in _ASPECT_DEFINITIONS
]


def _truncate_quote(text: str, max_len: int = 210) -> str:
    cleaned = " ".join(text.strip().split())
    if len(cleaned) <= max_len:
        return cleaned
    cutoff = cleaned[:max_len].rsplit(" ", 1)[0]
    return f"{cutoff}..."


def extract_aspect_breakdown(
    reviews: List[str],
    predictions: List[Dict[str, Any]] = None,
    max_quotes_per_aspect: int = 2,
) -> List[Dict[str, Any]]:
    """
    Performs Aspect-Based Sentiment Analysis (ABSA) and attaches verbatim
    evidence quotes from the input corpus for each product aspect.
    """
    if not reviews:
        return []

    preds = predictions if predictions and len(predictions) == len(reviews) else [
        {"label": "neutral", "confidence": 0.5} for _ in reviews
    ]

    buckets: Dict[str, Dict[str, Any]] = {
        name: {
            "positive": 0,
            "neutral": 0,
            "negative": 0,
            "neg_quotes": [],
            "pos_quotes": [],
            "neu_quotes": [],
        }
        for name, _ in _COMPILED_ASPECTS
    }

    for text, pred in zip(reviews, preds):
        if not text:
            continue
        label = pred.get("label", "neutral")
        conf = float(pred.get("confidence", 0.5))

        for aspect_name, pattern in _COMPILED_ASPECTS:
            if pattern.search(text):
                bucket = buckets[aspect_name]
                if label in ("positive", "neutral", "negative"):
                    bucket[label] += 1
                else:
                    bucket["neutral"] += 1

                quote_entry = {
                    "text": _truncate_quote(text),
                    "sentiment": label,
                    "confidence": round(conf, 2),
                }
                if label == "negative":
                    bucket["neg_quotes"].append(quote_entry)
                elif label == "positive":
                    bucket["pos_quotes"].append(quote_entry)
                else:
                    bucket["neu_quotes"].append(quote_entry)

    results: List[Dict[str, Any]] = []
    for aspect_name, _ in _COMPILED_ASPECTS:
        b = buckets[aspect_name]
        total = b["positive"] + b["neutral"] + b["negative"]
        if total == 0:
            continue

        pos_pct = round((b["positive"] / total) * 100)
        neg_pct = round((b["negative"] / total) * 100)
        neu_pct = max(0, 100 - pos_pct - neg_pct)

        if neg_pct >= 30:
            dominant = "Negative"
        elif pos_pct >= 55:
            dominant = "Positive"
        else:
            dominant = "Mixed"

        # Sort quotes by highest confidence and surface negative friction evidence first
        neg_sorted = sorted(b["neg_quotes"], key=lambda q: q["confidence"], reverse=True)
        pos_sorted = sorted(b["pos_quotes"], key=lambda q: q["confidence"], reverse=True)
        neu_sorted = sorted(b["neu_quotes"], key=lambda q: q["confidence"], reverse=True)

        selected_quotes: List[Dict[str, Any]] = []
        if neg_sorted:
            selected_quotes.append(neg_sorted[0])
        if pos_sorted and len(selected_quotes) < max_quotes_per_aspect:
            selected_quotes.append(pos_sorted[0])
        for pool in (neg_sorted[1:], neu_sorted, pos_sorted[1:]):
            for q in pool:
                if len(selected_quotes) >= max_quotes_per_aspect:
                    break
                selected_quotes.append(q)

        results.append(
            {
                "aspect": aspect_name,
                "mentions": total,
                "positive_pct": pos_pct,
                "neutral_pct": neu_pct,
                "negative_pct": neg_pct,
                "negative_count": b["negative"],
                "dominant_sentiment": dominant,
                "quotes": selected_quotes[:max_quotes_per_aspect],
            }
        )

    results.sort(key=lambda item: (item["negative_count"], item["mentions"]), reverse=True)
    return results
