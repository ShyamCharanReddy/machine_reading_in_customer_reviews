import os
import sys

# Ensure backend root is on path
backend_dir = os.path.dirname(os.path.abspath(__file__))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from services.ingestion import ingest_reviews
from services.benchmark import BenchmarkTracker
from services.ml_inference import run_hybrid_inference
from services.topic_modeling import extract_topics_lda
from services.explainability import extract_feature_attributions
from services.aspect_analysis import extract_aspect_breakdown
from services.evaluation import evaluate_against_ratings
from services.agent import generate_executive_summary


def run_scale_benchmark(benchmark_size: int = 5000):
    print(f"\n{'=' * 70}")
    print(f"  RUNNING SENTIINSIGHT AI BENCHMARK: N = {benchmark_size:,} REAL AMAZON REVIEWS")
    print(f"{'=' * 70}")

    tracker = BenchmarkTracker(num_items=benchmark_size)

    # 1. Ingestion
    tracker.start_stage("ingestion_ms")
    reviews, meta, ratings = ingest_reviews(benchmark_size=benchmark_size)
    tracker.stop_stage()
    print(f"[1/6] Ingestion: Loaded {len(reviews):,} real Amazon reviews from Stanford SNAP dataset.")

    # 2. Hybrid ML Inference
    tracker.start_stage("inference_ms")
    scores, predictions, routing = run_hybrid_inference(reviews)
    tracker.stop_stage()
    print("[2/6] ML Inference Complete:")
    print(f"      - Hardware: {routing.get('hardware', {}).get('mode', 'N/A')}")
    print(
        f"      - Tier-1 VADER Resolved: {routing.get('vader_resolved_count'):,} items "
        f"({routing.get('vader_resolved_pct')}%) in {routing.get('vader_tier_time_ms'):.1f}ms"
    )
    print(
        f"      - Tier-2 RoBERTa Routed: {routing.get('roberta_routed_count'):,} items "
        f"({routing.get('roberta_routed_pct')}%) in {routing.get('roberta_tier_time_ms'):.1f}ms"
    )
    print(f"      - Aggregated Scores: {scores}")

    # 3. Topic Modeling
    tracker.start_stage("lda_topic_modeling_ms")
    topics = extract_topics_lda(reviews, predictions=predictions)
    tracker.stop_stage()
    print(f"[3/6] Targeted LDA Pain Points Extracted: {len(topics)} topics")
    for t in topics:
        print(f"      * {t}")

    # 4. Feature Attributions (XAI)
    tracker.start_stage("feature_attributions_ms")
    attributions = extract_feature_attributions(reviews, predictions=predictions)
    tracker.stop_stage()
    print("[4/6] Logistic Regression N-Gram Feature Attributions:")
    for attr in attributions:
        print(f'      * "{attr["word"]}": {attr["attributionScore"]} log-odds impact')

    # 5. Aspect-Based Sentiment + Verbatim Citations
    tracker.start_stage("aspect_analysis_ms")
    aspect_breakdown = extract_aspect_breakdown(reviews, predictions=predictions)
    tracker.stop_stage()
    print(f"[5/6] Aspect-Based Sentiment Breakdown ({len(aspect_breakdown)} aspects):")
    for asp in aspect_breakdown:
        print(f"      * {asp['aspect']}: {asp['mentions']} mentions ({asp['negative_pct']}% neg)")

    # 6. Agentic Synthesis
    tracker.start_stage("agentic_synthesis_ms")
    summary = generate_executive_summary(
        meta, scores, topics, attributions=attributions, aspect_breakdown=aspect_breakdown
    )
    tracker.stop_stage()
    print(f'[6/6] Agentic Synthesis Output:\n      "{summary}"')

    eval_metrics = evaluate_against_ratings(predictions, ratings)
    item_latencies_ms = routing.pop("item_latencies_ms", None)
    telemetry = tracker.compile_metrics(
        item_latencies_ms=item_latencies_ms,
        routing_stats=routing,
        hardware_info=routing.get("hardware"),
    )
    if eval_metrics:
        telemetry["evaluation"] = eval_metrics

    print(f"\n{'-' * 70}")
    print(f"  FINAL BENCHMARK TELEMETRY RESULTS (N = {benchmark_size:,})")
    print(f"{'-' * 70}")
    print(
        f"  • Total Execution Time : {telemetry['total_latency_ms'] / 1000.0:.2f} seconds "
        f"({telemetry['total_latency_ms']:.1f} ms)"
    )
    print(f"  • Pipeline Throughput  : {telemetry['throughput_reviews_per_sec']:.1f} reviews/sec")
    print(f"  • p50 Latency (per-item): {telemetry['p50_latency_ms']:.2f} ms")
    print(f"  • p95 Latency (per-item): {telemetry['p95_latency_ms']:.2f} ms")
    print(f"  • p99 Latency (per-item): {telemetry['p99_latency_ms']:.2f} ms")
    if eval_metrics:
        print(
            f"  • Ground-Truth Accuracy: {eval_metrics['accuracy_pct']}% "
            f"(Macro-F1: {eval_metrics['macro_f1']}, Weighted-F1: {eval_metrics['weighted_f1']})"
        )
    print("\n  Stage-by-Stage Latency Breakdown:")
    for stage, ms in telemetry["stage_breakdown_ms"].items():
        pct = (ms / max(telemetry["total_latency_ms"], 1e-6)) * 100
        print(f"    - {stage:<25}: {ms:>8.1f} ms ({pct:>5.1f}%)")
    print(f"{'=' * 70}\n")
    return telemetry


if __name__ == "__main__":
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
    run_scale_benchmark(size)
