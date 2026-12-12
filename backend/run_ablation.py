import os
import sys
import time

backend_dir = os.path.dirname(os.path.abspath(__file__))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from services.ingestion import ingest_reviews
from services.ml_inference import run_hybrid_inference, _load_roberta_pipeline
from services.evaluation import evaluate_against_ratings


def run_ablation_study(sample_size: int = 500):
    """
    Compares VADER-only, RoBERTa-only, and Cascaded Hybrid (|compound| >= 0.65)
    against ground-truth Stanford SNAP star ratings on accuracy, macro-F1, and latency.
    """
    reviews, _, ratings = ingest_reviews(benchmark_size=sample_size)
    # Warm up RoBERTa singleton outside timing so model download/init doesn't skew RoBERTa latency
    _load_roberta_pipeline()

    modes = [
        ("Tier-1 VADER Only", "vader_only"),
        ("Tier-2 RoBERTa Only", "roberta_only"),
        ("Cascaded Hybrid (0.65)", "hybrid"),
    ]

    print(f"\n{'=' * 78}")
    print(f"  SENTIINSIGHT AI ABLATION STUDY (N = {len(reviews):,} REAL AMAZON REVIEWS)")
    print(f"{'=' * 78}")
    print(f"  {'Strategy':<24} | {'Acc %':>6} | {'Macro-F1':>8} | {'Time (ms)':>10} | {'Rev/s':>7} | {'RoBERTa %':>9}")
    print(f"  {'-' * 24}-+-{'-' * 6}-+-{'-' * 8}-+-{'-' * 10}-+-{'-' * 7}-+-{'-' * 9}")

    rows = []
    for label, mode in modes:
        t0 = time.perf_counter()
        _, preds, routing = run_hybrid_inference(reviews, mode=mode)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        eval_metrics = evaluate_against_ratings(preds, ratings) or {}
        throughput = len(reviews) / max(elapsed_ms / 1000.0, 1e-6)
        roberta_pct = routing.get("roberta_routed_pct", 0.0)

        acc = eval_metrics.get("accuracy_pct", 0.0)
        f1 = eval_metrics.get("macro_f1", 0.0)
        print(
            f"  {label:<24} | {acc:>5.1f}% | {f1:>8.3f} | {elapsed_ms:>10.1f} | {throughput:>7.1f} | {roberta_pct:>8.1f}%"
        )
        rows.append(
            {
                "strategy": label,
                "mode": mode,
                "accuracy_pct": acc,
                "macro_f1": f1,
                "latency_ms": round(elapsed_ms, 1),
                "throughput_rev_per_sec": round(throughput, 1),
                "roberta_routed_pct": roberta_pct,
            }
        )

    roberta_ms = rows[1]["latency_ms"]
    hybrid_ms = rows[2]["latency_ms"]
    speedup = roberta_ms / max(hybrid_ms, 1e-6)
    print(f"{'=' * 78}")
    print(f"  Hybrid Speedup vs. Full RoBERTa: {speedup:.2f}x | LLM Token Complexity: O(1) constant")
    print(f"{'=' * 78}\n")
    return rows


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 500
    run_ablation_study(n)
