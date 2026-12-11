from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from models import AnalyzeRequest, AnalyzeResponse
from services.ingestion import ingest_reviews
from services.benchmark import BenchmarkTracker
from services.ml_inference import run_hybrid_inference
from services.topic_modeling import extract_topics_lda
from services.explainability import extract_feature_attributions
from services.agent import generate_executive_summary

app = FastAPI(title="SentiInsight AI API - Enterprise Benchmark Engine")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"msg": "SentiInsight AI Pipeline Operational"}

@app.post("/analyze-url", response_model=AnalyzeResponse)
def analyze_url(req: AnalyzeRequest):
    benchmark_size = req.benchmark_size
    url = req.url
    
    tracker = BenchmarkTracker(num_items=benchmark_size if benchmark_size else 10)
    
    # 1. Ingestion Layer (Real Amazon Benchmark Slice or Live URL Scraper)
    tracker.start_stage("ingestion_ms")
    reviews, metadata = ingest_reviews(source_url=url, benchmark_size=benchmark_size)
    tracker.stop_stage()
    tracker.num_items = len(reviews)
    
    # 2. Hybrid ML Inference Layer (Cascaded VADER -> Hardware-Aware RoBERTa)
    tracker.start_stage("inference_ms")
    ml_scores, predictions, routing_telemetry = run_hybrid_inference(reviews)
    tracker.stop_stage()
    
    # 3. Topic Modeling Layer (Targeted Negative LDA)
    tracker.start_stage("lda_topic_modeling_ms")
    topics = extract_topics_lda(reviews, predictions=predictions)
    tracker.stop_stage()
    
    # 4. Feature Attributions Layer (True Logistic Regression N-Gram XAI)
    tracker.start_stage("feature_attributions_ms")
    attributions = extract_feature_attributions(reviews, predictions=predictions)
    tracker.stop_stage()
    
    # 5. Agentic Layer (Map-Reduce Semantic Synthesis via Gemini)
    tracker.start_stage("agentic_synthesis_ms")
    agent_insight = generate_executive_summary(metadata, ml_scores, topics, attributions=attributions)
    tracker.stop_stage()
    
    # Compile performance telemetry metrics
    telemetry = tracker.compile_metrics(
        routing_stats=routing_telemetry,
        hardware_info=routing_telemetry.get("hardware")
    )
    
    return AnalyzeResponse(
        status="success",
        extraction=metadata,
        hybrid_scoring=ml_scores,
        pain_points=topics,
        feature_attributions=attributions,
        explainability=attributions,
        agentic_insight=agent_insight,
        telemetry=telemetry
    )
