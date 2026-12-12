import gc
import os
import threading
import time
from typing import List, Dict, Any, Tuple
import nltk
import torch
from huggingface_hub import try_to_load_from_cache
from nltk.sentiment import SentimentIntensityAnalyzer

_MODEL_ID = "cardiffnlp/twitter-roberta-base-sentiment-latest"

# Enable offline mode automatically when the model is already cached locally (or HF_OFFLINE=1)
# to avoid spurious HF Hub checks, while allowing Hub downloads on fresh deployments like Render.
_is_cached_locally = isinstance(try_to_load_from_cache(_MODEL_ID, "config.json"), str)
_hf_offline = os.getenv("HF_OFFLINE", "0") == "1" or _is_cached_locally
if _hf_offline:
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    import huggingface_hub.constants as _hf_constants
    _hf_constants.HF_HUB_OFFLINE = True
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

from transformers import AutoModelForSequenceClassification, AutoTokenizer

# Ensure NLTK searches the local project venv directory first
local_nltk = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "venv", "nltk_data"))
if os.path.isdir(local_nltk) and local_nltk not in nltk.data.path:
    nltk.data.path.insert(0, local_nltk)

try:
    nltk.data.find("sentiment/vader_lexicon.zip")
except LookupError:
    nltk.download("vader_lexicon", quiet=True)

# Initialize VADER analyzer
sia = SentimentIntensityAnalyzer()

# Thread-safe lazy-loaded singletons
_model_lock = threading.Lock()
_tokenizer = None
_model = None
_hardware_info: Dict[str, Any] = {}

_VADER_CONFIDENCE_THRESHOLD = 0.65


def _round_percentages(counts: Dict[str, int], total: int) -> Dict[str, int]:
    """Rounds category counts to integer percentages that always sum to 100."""
    if total <= 0:
        return {"positive": 33, "neutral": 34, "negative": 33}

    keys = ("positive", "neutral", "negative")
    exact = {k: (counts[k] / total) * 100.0 for k in keys}
    floored = {k: int(exact[k]) for k in keys}
    remainder = 100 - sum(floored.values())

    for k in sorted(keys, key=lambda key: exact[key] - floored[key], reverse=True)[:remainder]:
        floored[k] += 1
    return floored


def get_hardware_config() -> Tuple[torch.device, int, str]:
    """
    Detects hardware capabilities and configures batch size and quantization mode:
    - CUDA available: GPU mode with FP16, default batch_size=32.
    - CPU fallback: Dynamic int8 quantization on Linear layers, default batch_size=64.
    """
    global _hardware_info
    env_batch = os.getenv("ROBERTA_BATCH_SIZE")

    if torch.cuda.is_available():
        device = torch.device("cuda")
        batch_size = int(env_batch) if env_batch and env_batch.isdigit() else 32
        device_name = torch.cuda.get_device_name(0)
        mode = f"CUDA FP16 ({device_name})"
        _hardware_info = {
            "device": "cuda",
            "device_name": device_name,
            "precision": "fp16",
            "batch_size": batch_size,
            "mode": mode,
        }
    else:
        device = torch.device("cpu")
        batch_size = int(env_batch) if env_batch and env_batch.isdigit() else 64
        mode = "CPU (Dynamic int8 Quantized)"
        _hardware_info = {
            "device": "cpu",
            "device_name": "Host CPU",
            "precision": "int8_quantized",
            "batch_size": batch_size,
            "mode": mode,
        }
    return device, max(1, batch_size), mode


def _load_roberta_pipeline():
    """Thread-safely initializes and optimizes the RoBERTa model based on available hardware."""
    global _tokenizer, _model
    if _model is not None and _tokenizer is not None:
        return _tokenizer, _model

    with _model_lock:
        if _model is not None and _tokenizer is not None:
            return _tokenizer, _model

        device, _, _ = get_hardware_config()

        # Prefer local cache to avoid unnecessary HF Hub checks, falling back to Hub download if needed
        try:
            _tokenizer = AutoTokenizer.from_pretrained(_MODEL_ID, local_files_only=True)
            base_model = AutoModelForSequenceClassification.from_pretrained(
                _MODEL_ID, local_files_only=True
            )
        except OSError:
            if _hf_offline:
                raise
            _tokenizer = AutoTokenizer.from_pretrained(_MODEL_ID)
            base_model = AutoModelForSequenceClassification.from_pretrained(_MODEL_ID)

        base_model.eval()

        if device.type == "cuda":
            _model = base_model.half().to(device)
        else:
            quantize_fn = (
                torch.ao.quantization.quantize_dynamic
                if hasattr(torch, "ao") and hasattr(torch.ao, "quantization")
                else torch.quantization.quantize_dynamic
            )
            _model = quantize_fn(base_model, {torch.nn.Linear}, dtype=torch.qint8)
            _model.to(device)
            del base_model
            gc.collect()

    return _tokenizer, _model


def run_hybrid_inference(
    reviews: List[str],
    mode: str = "hybrid",
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], Dict[str, Any]]:
    """
    Two-Tier Confidence-Gated Hybrid Sentiment Pipeline:
    - mode="hybrid" (default): VADER resolves |compound| >= 0.65; ambiguous reviews route to RoBERTa.
    - mode="vader_only": Forces all items through Tier-1 VADER.
    - mode="roberta_only": Routes all items directly through Tier-2 batched RoBERTa.

    Returns:
        (ml_scores_summary, per_review_predictions, routing_telemetry)
    """
    clean_reviews = [str(r) if r is not None else "" for r in (reviews or [])]
    if not clean_reviews:
        default_summary = {
            "vader_compound": 0.0,
            "roberta_distribution": {"positive": 33, "neutral": 34, "negative": 33},
            "final_prediction": "Neutral",
        }
        return default_summary, [], {}

    device, batch_size, _ = get_hardware_config()
    roberta_enabled = (
        mode != "vader_only"
        and os.getenv("ENABLE_ROBERTA", "true").lower() != "false"
    )

    total_reviews = len(clean_reviews)
    vader_results: List[Dict[str, float]] = [{} for _ in range(total_reviews)]
    predictions: List[Dict[str, Any]] = [{} for _ in range(total_reviews)]
    item_latencies_ms: List[float] = [0.0] * total_reviews
    counts = {"positive": 0, "neutral": 0, "negative": 0}
    ambiguous_indices: List[int] = []

    # 1. Tier 1: O(N) VADER Evaluation + Confidence-Gated Resolution
    t_vader_start = time.perf_counter()
    for idx, text in enumerate(clean_reviews):
        item_start = time.perf_counter()
        scores = sia.polarity_scores(text)
        compound = scores["compound"]
        vader_results[idx] = scores

        resolve_with_vader = (
            mode == "vader_only"
            or not roberta_enabled
            or (mode == "hybrid" and abs(compound) >= _VADER_CONFIDENCE_THRESHOLD)
        )

        if resolve_with_vader:
            if compound >= 0.05:
                label = "positive"
            elif compound <= -0.05:
                label = "negative"
            else:
                label = "neutral"
            counts[label] += 1
            predictions[idx] = {
                "label": label,
                "confidence": abs(compound),
                "tier": "Tier-1 (VADER)",
                "vader_compound": compound,
            }
        else:
            ambiguous_indices.append(idx)

        item_latencies_ms[idx] = (time.perf_counter() - item_start) * 1000.0

    t_vader_ms = (time.perf_counter() - t_vader_start) * 1000.0

    # 2. Tier 2: Batched Hardware-Aware RoBERTa for Ambiguous Items
    t_roberta_ms = 0.0
    if ambiguous_indices:
        t_roberta_start = time.perf_counter()
        tokenizer, model = _load_roberta_pipeline()

        ambiguous_texts = [clean_reviews[i] for i in ambiguous_indices]
        id2label = {0: "negative", 1: "neutral", 2: "positive"}

        for batch_start in range(0, len(ambiguous_texts), batch_size):
            batch_t0 = time.perf_counter()
            batch_slice = ambiguous_texts[batch_start:batch_start + batch_size]
            indices_slice = ambiguous_indices[batch_start:batch_start + batch_size]

            inputs = tokenizer(
                batch_slice,
                padding=True,
                truncation=True,
                max_length=128,
                return_tensors="pt",
            ).to(device)

            with torch.inference_mode():
                outputs = model(**inputs)
                probs = torch.softmax(outputs.logits.float(), dim=-1).cpu().numpy()

            per_item_batch_ms = ((time.perf_counter() - batch_t0) * 1000.0) / max(len(batch_slice), 1)

            for i, prob_dist in enumerate(probs):
                orig_idx = indices_slice[i]
                pred_class = int(prob_dist.argmax())
                label = id2label[pred_class]
                counts[label] += 1
                predictions[orig_idx] = {
                    "label": label,
                    "confidence": float(prob_dist[pred_class]),
                    "tier": f"Tier-2 (RoBERTa-{_hardware_info.get('precision', 'int8')})",
                    "vader_compound": vader_results[orig_idx]["compound"],
                }
                item_latencies_ms[orig_idx] += per_item_batch_ms

        t_roberta_ms = (time.perf_counter() - t_roberta_start) * 1000.0

    # 3. Aggregate Hybrid Summary Profile
    avg_compound = sum(r["compound"] for r in vader_results) / total_reviews
    dist = _round_percentages(counts, total_reviews)
    pos_pct, neg_pct = dist["positive"], dist["negative"]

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
        "hardware": _hardware_info,
        "item_latencies_ms": item_latencies_ms,
    }

    hybrid_profile = {
        "vader_compound": round(avg_compound, 2),
        "roberta_distribution": dist,
        "final_prediction": final_verdict,
    }

    return hybrid_profile, predictions, routing_telemetry
