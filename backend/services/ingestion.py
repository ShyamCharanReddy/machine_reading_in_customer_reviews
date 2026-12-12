import csv
import gzip
import io
import json
import os
import time
from typing import List, Dict, Any, Tuple, Optional
from services.scraper import extract_amazon_reviews

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "benchmark_reviews_5000.json.gz")
_MAX_CUSTOM_REVIEWS = 5000
_TEXT_COL_CANDIDATES = ("text", "review", "review_text", "content", "body", "comment", "feedback")
_RATING_COL_CANDIDATES = ("rating", "stars", "score", "overall")

_cached_benchmark_data: List[Dict[str, Any]] = []


def _get_benchmark_pool() -> List[Dict[str, Any]]:
    """Loads and caches the 5,000 real Stanford SNAP Amazon reviews in-memory."""
    global _cached_benchmark_data
    if not _cached_benchmark_data:
        if os.path.exists(DATA_PATH):
            with gzip.open(DATA_PATH, "rt", encoding="utf-8") as f:
                _cached_benchmark_data = json.load(f)
        else:
            raise FileNotFoundError(f"Benchmark dataset not found at {DATA_PATH}")
    return _cached_benchmark_data


def _parse_rating(raw: Any) -> Optional[float]:
    if raw is None or raw == "":
        return None
    try:
        val = float(raw)
        return val if 0.0 <= val <= 5.0 else None
    except (TypeError, ValueError):
        return None


def _parse_custom_payload(raw_text: str) -> Tuple[List[str], Optional[List[float]]]:
    """
    Parses JSON arrays, CSV tables (auto-detecting review & rating columns),
    or newline-delimited plain text reviews.
    """
    stripped = raw_text.strip()
    if not stripped:
        return [], None

    # 1. Try JSON payload first (list of strings or list of {text, rating} dicts)
    if stripped.startswith("["):
        try:
            parsed = json.loads(stripped)
            if isinstance(parsed, list):
                texts: List[str] = []
                ratings: List[Optional[float]] = []
                has_any_rating = False
                for item in parsed[:_MAX_CUSTOM_REVIEWS]:
                    if isinstance(item, str) and item.strip():
                        texts.append(item.strip())
                        ratings.append(None)
                    elif isinstance(item, dict):
                        text_val = next(
                            (str(item[k]).strip() for k in _TEXT_COL_CANDIDATES if k in item and item[k]),
                            "",
                        )
                        if text_val:
                            r_val = next(
                                (_parse_rating(item[k]) for k in _RATING_COL_CANDIDATES if k in item),
                                None,
                            )
                            if r_val is not None:
                                has_any_rating = True
                            texts.append(text_val)
                            ratings.append(r_val)
                if texts:
                    return texts, (ratings if has_any_rating else None)
        except json.JSONDecodeError:
            pass

    # 2. Try CSV with header detection
    lines = stripped.splitlines()
    if len(lines) >= 2 and "," in lines[0]:
        reader = csv.DictReader(io.StringIO(stripped))
        if reader.fieldnames:
            lower_map = {name.strip().lower(): name for name in reader.fieldnames if name}
            text_col = next((lower_map[c] for c in _TEXT_COL_CANDIDATES if c in lower_map), None)
            rating_col = next((lower_map[c] for c in _RATING_COL_CANDIDATES if c in lower_map), None)
            if text_col:
                texts = []
                ratings = []
                has_any_rating = False
                for row in reader:
                    if len(texts) >= _MAX_CUSTOM_REVIEWS:
                        break
                    val = (row.get(text_col) or "").strip()
                    if val:
                        r_val = _parse_rating(row.get(rating_col)) if rating_col else None
                        if r_val is not None:
                            has_any_rating = True
                        texts.append(val)
                        ratings.append(r_val)
                if texts:
                    return texts, (ratings if has_any_rating else None)

    # 3. Fallback: line-by-line plain text reviews
    texts = [line.strip() for line in lines if line.strip()][:_MAX_CUSTOM_REVIEWS]
    return texts, None


def ingest_reviews(
    source_url: str = None,
    benchmark_size: int = None,
    csv_content: str = None,
    reviews_input: List[str] = None,
    source_label: str = None,
) -> Tuple[List[str], Dict[str, Any], Optional[List[float]]]:
    """
    Multi-mode ingestion adapter:
    1. Custom Dataset Mode: Parses uploaded CSV/JSON or pasted review lists.
    2. Benchmark Mode: Loads a slice (100, 1000, 5000) of authentic Amazon reviews.
    3. Live URL Mode: Scrapes product reviews via the scraper service.

    Returns:
        (review_texts, metadata_dict, optional_ground_truth_ratings)
    """
    start_time = time.perf_counter()

    # 1a. Direct list of reviews
    if reviews_input:
        cleaned = [str(r).strip() for r in reviews_input if r and str(r).strip()][:_MAX_CUSTOM_REVIEWS]
        if cleaned:
            elapsed_ms = int((time.perf_counter() - start_time) * 1000)
            return cleaned, {
                "total_reviews_scraped": len(cleaned),
                "source_domain": source_label or "Custom Pasted Reviews",
                "extraction_time_ms": elapsed_ms,
                "is_simulated": False,
                "is_benchmark": False,
                "is_custom_upload": True,
            }, None

    # 1b. Uploaded CSV / JSON / Plaintext block
    if csv_content and csv_content.strip():
        texts, ratings = _parse_custom_payload(csv_content)
        if not texts:
            raise ValueError("No valid reviews found in uploaded CSV/JSON/text content.")
        elapsed_ms = int((time.perf_counter() - start_time) * 1000)
        valid_ratings = [r for r in ratings if r is not None] if ratings else []
        avg_rating = round(sum(valid_ratings) / len(valid_ratings), 2) if valid_ratings else None
        return texts, {
            "total_reviews_scraped": len(texts),
            "source_domain": source_label or "Custom Uploaded Dataset",
            "extraction_time_ms": elapsed_ms,
            "is_simulated": False,
            "is_benchmark": False,
            "is_custom_upload": True,
            "avg_rating": avg_rating,
        }, ratings

    # 2. Benchmark Mode
    if benchmark_size is not None and benchmark_size > 0:
        pool = _get_benchmark_pool()
        selected = pool[:min(benchmark_size, len(pool))]
        review_texts = [item["text"] for item in selected]
        ratings = [float(item.get("rating", 3.0)) for item in selected]

        elapsed_ms = int((time.perf_counter() - start_time) * 1000)
        avg_rating = round(sum(ratings) / len(ratings), 2) if ratings else None
        metadata = {
            "total_reviews_scraped": len(review_texts),
            "source_domain": source_label or "Amazon Electronics / Musical Instruments (Stanford SNAP)",
            "extraction_time_ms": elapsed_ms,
            "is_simulated": False,
            "is_benchmark": True,
            "benchmark_size": len(review_texts),
            "avg_rating": avg_rating,
        }
        return review_texts, metadata, ratings

    # 3. Live URL Mode
    if source_url:
        scraped = extract_amazon_reviews(source_url)
        return scraped.get("reviews", []), scraped.get("metadata", {}), None

    # Fallback to default 100 benchmark reviews
    return ingest_reviews(benchmark_size=100)
