import os
import gzip
import json
import time
from typing import List, Dict, Any, Tuple
from services.scraper import extract_amazon_reviews

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "benchmark_reviews_5000.json.gz")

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

def ingest_reviews(source_url: str = None, benchmark_size: int = None) -> Tuple[List[str], Dict[str, Any]]:
    """
    Dual-mode ingestion adapter:
    1. Benchmark Mode: Loads a slice (100, 1000, 5000) of authentic Amazon reviews.
    2. Live URL Mode: Scrapes product reviews via the scraper service.
    
    Returns:
        (review_texts, metadata_dict)
    """
    start_time = time.perf_counter()
    
    # 1. Benchmark Mode
    if benchmark_size is not None and benchmark_size > 0:
        pool = _get_benchmark_pool()
        selected = pool[:min(benchmark_size, len(pool))]
        review_texts = [item["text"] for item in selected]
        ratings = [item.get("rating", 3.0) for item in selected]
        
        elapsed_ms = int((time.perf_counter() - start_time) * 1000)
        avg_rating = round(sum(ratings) / len(ratings), 2) if ratings else None
        metadata = {
            "total_reviews_scraped": len(review_texts),
            "source_domain": "Amazon Electronics / Musical Instruments (Stanford SNAP)",
            "extraction_time_ms": elapsed_ms,
            "is_simulated": False,
            "is_benchmark": True,
            "benchmark_size": len(review_texts),
            "avg_rating": avg_rating
        }
        return review_texts, metadata
        
    # 2. Live URL Mode
    if source_url:
        scraped = extract_amazon_reviews(source_url)
        return scraped.get("reviews", []), scraped.get("metadata", {})
        
    # Fallback to default 100 benchmark reviews
    return ingest_reviews(benchmark_size=100)
