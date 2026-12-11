import os
import time
from typing import List, Dict, Any, Tuple
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer
import nltk
from nltk.sentiment import SentimentIntensityAnalyzer

# Ensure NLTK searches the local project directory
local_nltk = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "venv", "nltk_data"))
if local_nltk not in nltk.data.path:
    nltk.data.path.insert(0, local_nltk)

# Suppress offline HF network pings
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

# Initialize VADER analyzer
sia = SentimentIntensityAnalyzer()

# Lazy-loaded singletons
_tokenizer = None
_model = None
_hardware_info: Dict[str, Any] = {}

def get_hardware_config() -> Tuple[torch.device, int, str]:
    """
    Detects hardware capabilities and configures batch size and quantization mode:
    - CUDA available: GPU mode with FP16, batch_size=32 (memory safe for 4GB RTX 3050).
    - CPU fallback: Dynamic int8 quantization on Linear layers, batch_size=64.
    """
    global _hardware_info
    if torch.cuda.is_available():
        device = torch.device("cuda")
        batch_size = 32
        device_name = torch.cuda.get_device_name(0)
        mode = f"CUDA FP16 ({device_name})"
        _hardware_info = {
            "device": "cuda",
            "device_name": device_name,
            "precision": "fp16",
            "batch_size": batch_size,
            "mode": mode
        }
    else:
        device = torch.device("cpu")
        batch_size = 64
        mode = "CPU (Dynamic int8 Quantized)"
        _hardware_info = {
            "device": "cpu",
            "device_name": "Host CPU",
            "precision": "int8_quantized",
            "batch_size": batch_size,
            "mode": mode
        }
    return device, batch_size, mode

def _load_roberta_pipeline():
    """Initializes and optimizes the RoBERTa model based on available hardware."""
    global _tokenizer, _model
    if _model is not None and _tokenizer is not None:
        return _tokenizer, _model

    device, _, mode = get_hardware_config()
    model_id = "cardiffnlp/twitter-roberta-base-sentiment-latest"
    
    _tokenizer = AutoTokenizer.from_pretrained(model_id, local_files_only=True)
    base_model = AutoModelForSequenceClassification.from_pretrained(model_id, local_files_only=True, use_safetensors=False)
    base_model.eval()

    if device.type == "cuda":
        # GPU mode: Half precision (FP16)
        _model = base_model.half().to(device)
    else:
        # CPU mode: PyTorch dynamic int8 quantization on linear projections
        _model = torch.quantization.quantize_dynamic(
            base_model, {torch.nn.Linear}, dtype=torch.qint8
        )
        _model.to(device)
        
    return _tokenizer, _model

def run_hybrid_inference(reviews: List[str]) -> Tuple[Dict[str, Any], List[Dict[str, Any]], Dict[str, Any]]:
    """
    Two-Tier Confidence-Gated Hybrid Sentiment Pipeline:
    1. Tier 1 (VADER): Evaluates all N reviews at sub-millisecond latency.
       - High confidence (|compound| >= 0.65) resolved immediately.
    2. Tier 2 (Batched RoBERTa): Ambiguous reviews (-0.65 < compound < 0.65)
       are routed to batched int8 (CPU) or FP16 (GPU) RoBERTa.
       
    Returns:
        (ml_scores_summary, per_review_predictions, routing_telemetry)
    """
    if not reviews:
        default_summary = {
            "vader_compound": 0.0,
            "roberta_distribution": {"positive": 33, "neutral": 34, "negative": 33},
            "final_prediction": "Neutral"
        }
        return default_summary, [], {}

    device, batch_size, _ = get_hardware_config()
    
    # 1. Tier 1: Fast VADER Evaluation across all items
    t_vader_start = time.perf_counter()
    vader_results = []
    ambiguous_indices = []
    
    for idx, text in enumerate(reviews):
        scores = sia.polarity_scores(text)
        compound = scores["compound"]
        vader_results.append(scores)
        
        # Check confidence gate
        if -0.65 < compound < 0.65:
            ambiguous_indices.append(idx)
            
    t_vader_ms = (time.perf_counter() - t_vader_start) * 1000.0

    # Initialize per-review prediction structures
    predictions: List[Dict[str, Any]] = [{} for _ in range(len(reviews))]
    counts = {"positive": 0, "neutral": 0, "negative": 0}
    
    # Resolve high-confidence items directly via VADER
    for idx in range(len(reviews)):
        if idx not in ambiguous_indices:
            c = vader_results[idx]["compound"]
            label = "positive" if c >= 0.65 else "negative"
            counts[label] += 1
            predictions[idx] = {
                "label": label,
                "confidence": abs(c),
                "tier": "Tier-1 (VADER)",
                "vader_compound": c
            }

    # 2. Tier 2: Batched Hardware-Aware RoBERTa for Ambiguous Items
    t_roberta_ms = 0.0
    if ambiguous_indices:
        t_roberta_start = time.perf_counter()
        tokenizer, model = _load_roberta_pipeline()
        
        ambiguous_texts = [reviews[i] for i in ambiguous_indices]
        id2label = {0: "negative", 1: "neutral", 2: "positive"}
        
        for batch_start in range(0, len(ambiguous_texts), batch_size):
            batch_slice = ambiguous_texts[batch_start:batch_start + batch_size]
            indices_slice = ambiguous_indices[batch_start:batch_start + batch_size]
            
            inputs = tokenizer(
                batch_slice, 
                padding=True, 
                truncation=True, 
                max_length=128, 
                return_tensors="pt"
            ).to(device)
            
            with torch.no_grad():
                outputs = model(**inputs)
                probs = torch.softmax(outputs.logits.float(), dim=-1).cpu().numpy()
                
            for i, prob_dist in enumerate(probs):
                orig_idx = indices_slice[i]
                pred_class = int(prob_dist.argmax())
                label = id2label[pred_class]
                counts[label] += 1
                predictions[orig_idx] = {
                    "label": label,
                    "confidence": float(prob_dist[pred_class]),
                    "tier": f"Tier-2 (RoBERTa-{_hardware_info.get('precision', 'int8')})",
                    "vader_compound": vader_results[orig_idx]["compound"]
                }
                
        t_roberta_ms = (time.perf_counter() - t_roberta_start) * 1000.0

    # 3. Aggregate Hybrid Summary Profile
    total_reviews = len(reviews)
    avg_compound = sum(r["compound"] for r in vader_results) / total_reviews
    
    pos_pct = round((counts["positive"] / total_reviews) * 100)
    neu_pct = round((counts["neutral"] / total_reviews) * 100)
    neg_pct = round((counts["negative"] / total_reviews) * 100)
    
    # Calibrated decision boundary for final verdict
    if neg_pct >= 35 or avg_compound < -0.15:
        final_verdict = "Negative"
    elif pos_pct >= 50 or avg_compound > 0.25:
        final_verdict = "Positive"
    else:
        final_verdict = "Neutral"

    vader_resolved_count = total_reviews - len(ambiguous_indices)
    vader_pct = round((vader_resolved_count / total_reviews) * 100, 1)
    roberta_pct = round((len(ambiguous_indices) / total_reviews) * 100, 1)

    routing_telemetry = {
        "total_reviews": total_reviews,
        "vader_tier_time_ms": round(t_vader_ms, 2),
        "roberta_tier_time_ms": round(t_roberta_ms, 2),
        "vader_resolved_count": vader_resolved_count,
        "vader_resolved_pct": vader_pct,
        "roberta_routed_count": len(ambiguous_indices),
        "roberta_routed_pct": roberta_pct,
        "hardware": _hardware_info
    }

    hybrid_profile = {
        "vader_compound": round(avg_compound, 2),
        "roberta_distribution": {
            "positive": pos_pct,
            "neutral": neu_pct,
            "negative": neg_pct
        },
        "final_prediction": final_verdict
    }

    return hybrid_profile, predictions, routing_telemetry
