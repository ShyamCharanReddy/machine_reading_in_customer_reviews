import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from models import AnalyzeRequest, AnalyzeResponse
from services.ingestion import ingest_reviews
from services.benchmark import BenchmarkTracker
from services.ml_inference import run_hybrid_inference
from services.topic_modeling import extract_topics_lda
from services.explainability import extract_feature_attributions
from services.aspect_analysis import extract_aspect_breakdown
from services.evaluation import evaluate_against_ratings
from services.agent import generate_executive_summary

app = FastAPI(title="SentiInsight AI API - Enterprise Benchmark Engine")

_cors_env = os.getenv("CORS_ORIGINS", "*").strip()
_allowed_origins = [o.strip() for o in _cors_env.split(",") if o.strip()] if _cors_env else ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def read_root():
    return {"msg": "SentiInsight AI Pipeline Operational"}


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/analyze-url", response_model=AnalyzeResponse)
def analyze_url(req: AnalyzeRequest):
    tracker = BenchmarkTracker(num_items=req.benchmark_size if req.benchmark_size else 10)

    try:
        # 1. Ingestion Layer (CSV/JSON Upload, Benchmark Slice, or Live URL Scraper)
        tracker.start_stage("ingestion_ms")
        reviews, metadata, ratings = ingest_reviews(
            source_url=req.url,
            benchmark_size=req.benchmark_size,
            csv_content=req.csv_content,
            reviews_input=req.reviews,
            source_label=req.source_label,
        )
        tracker.stop_stage()
        tracker.num_items = max(len(reviews), 1)

        # 2. Hybrid ML Inference Layer (Cascaded VADER -> Hardware-Aware RoBERTa)
        tracker.start_stage("inference_ms")
        ml_scores, predictions, routing_telemetry = run_hybrid_inference(reviews)
        tracker.stop_stage()

        # 3. Topic Modeling Layer (Targeted Negative LDA)
        tracker.start_stage("lda_topic_modeling_ms")
        topics = extract_topics_lda(reviews, predictions=predictions)
        tracker.stop_stage()

        # 4. Feature Attributions Layer (Class-Balanced Logistic Regression N-Gram XAI)
        tracker.start_stage("feature_attributions_ms")
        attributions = extract_feature_attributions(reviews, predictions=predictions)
        tracker.stop_stage()

        # 5. Aspect-Based Sentiment + Verbatim Evidence Layer
        tracker.start_stage("aspect_analysis_ms")
        aspect_breakdown = extract_aspect_breakdown(reviews, predictions=predictions)
        tracker.stop_stage()

        # 6. Agentic Layer (O(1) Map-Reduce Semantic Synthesis via Gemini)
        tracker.start_stage("agentic_synthesis_ms")
        agent_insight = generate_executive_summary(
            metadata,
            ml_scores,
            topics,
            attributions=attributions,
            aspect_breakdown=aspect_breakdown,
        )
        tracker.stop_stage()

        # Ground-truth evaluation when star ratings exist
        evaluation_metrics = evaluate_against_ratings(predictions, ratings)

        item_latencies_ms = routing_telemetry.pop("item_latencies_ms", None)
        telemetry = tracker.compile_metrics(
            item_latencies_ms=item_latencies_ms,
            routing_stats=routing_telemetry,
            hardware_info=routing_telemetry.get("hardware"),
        )
        if evaluation_metrics:
            telemetry["evaluation"] = evaluation_metrics

        return AnalyzeResponse(
            status="success",
            extraction=metadata,
            hybrid_scoring=ml_scores,
            pain_points=topics,
            feature_attributions=attributions,
            explainability=attributions,
            aspect_breakdown=aspect_breakdown,
            agentic_insight=agent_insight,
            telemetry=telemetry,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Analysis pipeline failed: {exc}") from exc
