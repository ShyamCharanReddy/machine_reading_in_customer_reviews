# SentiInsight AI — Machine Reading in Customer Reviews

A full-stack customer review intelligence platform combining a **two-tier cascaded sentiment inference engine** (VADER + hardware-aware RoBERTa), **aspect-based sentiment analysis with verbatim evidence citations**, **targeted negative LDA topic modeling**, **Logistic Regression n-gram feature attributions**, **ground-truth star-rating evaluation**, **O(1) map-reduce Gemini executive synthesis**, and **side-by-side A/B product comparison**.

---

## Architecture Overview

```
Reviews (CSV/JSON Upload, Pasted Text, Live URL, or Stanford SNAP 5,000-Review Pool)
   │
   ▼
[1. Ingestion Layer]              backend/services/ingestion.py
   │
   ▼
[2. Hybrid ML Inference Layer]    backend/services/ml_inference.py
   ├── Tier 1: VADER (high-confidence gate: |compound| >= 0.65)
   └── Tier 2: Batched RoBERTa (ambiguous reviews: -0.65 < compound < 0.65)
         ├── CUDA GPU: FP16 (batch_size=32)
         └── CPU Fallback: Dynamic int8 quantization (batch_size=64)
   │
   ▼
[3. Targeted Topic Modeling]      backend/services/topic_modeling.py
   └── Online LDA trained on negative reviews (fallback to full corpus)
   │
   ▼
[4. Feature Attributions (XAI)]   backend/services/explainability.py
   └── TF-IDF (1–2 n-grams) + Class-Balanced Logistic Regression log-odds
   │
   ▼
[5. Aspect Intelligence + Quotes] backend/services/aspect_analysis.py
   └── Per-aspect sentiment breakdown + citation-grounded customer quotes
   │
   ▼
[6. Agentic Synthesis & Eval]     backend/services/agent.py + evaluation.py
   └── O(1) Gemini 2.5 Flash summary + Accuracy/Macro-F1 vs. ground-truth ratings
   │
   ▼
[7. Telemetry & Comparison UI]    backend/services/benchmark.py + frontend/
```

---

## Key Features

- **Multi-Source Ingestion**:
  - **Benchmark Mode**: Evaluates slices (`100`, `1,000`, or `5,000` items) from an authentic compressed Stanford SNAP Amazon dataset (`backend/data/benchmark_reviews_5000.json.gz`).
  - **CSV / JSON / Raw Text Upload**: Upload `.csv`, `.json`, or `.txt` review datasets (auto-detecting `text` and optional `rating` columns) or paste reviews directly.
  - **Live URL Mode**: SSRF-hardened product review scraper (`backend/services/scraper.py`) with automatic demo fallback when blocked by anti-bot checks.
- **Two-Tier Confidence-Gated Sentiment Pipeline**:
  - Fast lexical scoring with **NLTK VADER** resolves clear positive/negative reviews immediately (`|compound| >= 0.65`).
  - Ambiguous reviews (`-0.65 < compound < 0.65`) are routed to **`cardiffnlp/twitter-roberta-base-sentiment-latest`** with automatic hardware selection (CUDA `FP16` or CPU dynamic `int8` quantization).
- **Aspect-Based Intelligence & Verbatim Citations**: Breaks down sentiment across key product dimensions (*Build & Hardware Quality*, *Audio & Functional Performance*, *Price & Value*, *Usability & Setup*, *Packaging, Shipping & Support*) with supporting customer quotes.
- **Targeted Pain-Point Extraction (LDA) & Global Feature Attributions**: Isolates negative reviews for online LDA and fits a class-balanced `LogisticRegression` over TF-IDF unigrams/bigrams to rank top negative log-odds drivers.
- **Ground-Truth Evaluation & Ablation Benchmarking**: Automatically computes Accuracy and Macro-F1 when star ratings are present, and ships with `backend/run_ablation.py` to compare VADER-only, RoBERTa-only, and Cascaded Hybrid strategies.
- **Side-by-Side A/B Comparison**: Pin any analysis run as Baseline A and compare sentiment deltas, aspect friction, and latency directly against Challenger B in the UI.
- **Map-Reduce Executive Summary**: Compresses distribution metrics, aspect friction, LDA themes, and attribution drivers into a fixed-size $O(1)$ prompt for **Gemini 2.5 Flash** (`gemini-2.5-flash`), with an automatic deterministic fallback offline.

---

## Ablation Benchmark (`N = 300` Real Amazon Reviews, CPU `int8`)

| Strategy | Accuracy | Macro-F1 | Latency (ms) | Throughput | Tier-2 RoBERTa Routed |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Tier-1 VADER Only** | 85.3% | 0.457 | 114.1 ms | 2,630.0 rev/s | 0.0% |
| **Tier-2 RoBERTa Only** | 83.0% | 0.588 | 15,044.4 ms | 19.9 rev/s | 100.0% |
| **Cascaded Hybrid (`0.65`)** | **89.0%** | **0.597** | **3,796.7 ms** | **79.0 rev/s** | **27.0%** |

> The confidence-gated hybrid cascade achieves higher Accuracy and Macro-F1 than either standalone model while running **3.96× faster** than full RoBERTa and maintaining **$O(1)$** LLM token consumption.

---

## Project Structure

```
sentiment_analysis/
├── .github/workflows/ci.yml                 # CI pipeline (backend tests + frontend lint/build)
├── backend/
│   ├── data/
│   │   └── benchmark_reviews_5000.json.gz   # 5,000 Stanford SNAP Amazon reviews
│   ├── services/
│   │   ├── agent.py                         # Gemini executive summary + fallback
│   │   ├── aspect_analysis.py               # Aspect-based sentiment + verbatim quotes
│   │   ├── benchmark.py                     # Stage & percentile latency tracker
│   │   ├── evaluation.py                    # Accuracy & Macro-F1 vs. ground-truth ratings
│   │   ├── explainability.py                # TF-IDF + LogisticRegression attributions
│   │   ├── ingestion.py                     # CSV/JSON, benchmark & URL ingestion adapter
│   │   ├── ml_inference.py                  # VADER + RoBERTa cascaded inference
│   │   ├── scraper.py                       # SSRF-hardened live review scraper
│   │   └── topic_modeling.py                # Targeted negative LDA topic extraction
│   ├── tests/
│   │   └── test_pipeline.py                 # Unit & ASGI integration test suite
│   ├── main.py                              # FastAPI app & /analyze-url endpoint
│   ├── models.py                            # Pydantic request/response schemas
│   ├── requirements.txt                     # Python dependencies
│   ├── run_ablation.py                      # VADER vs. RoBERTa vs. Hybrid ablation CLI
│   └── run_benchmark.py                     # CLI script for scale benchmarking
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── AspectBreakdown.jsx          # Aspect bars + citation quotes
│   │   │   ├── ComparisonView.jsx           # Baseline A vs. Challenger B view
│   │   │   ├── FeatureAttributions.jsx
│   │   │   ├── InputSection.jsx
│   │   │   └── ResultsDashboard.jsx
│   │   ├── services/
│   │   │   └── api.js                       # Axios client (VITE_API_URL)
│   │   └── App.jsx
│   └── package.json
└── project.ipynb                            # Exploratory notebook
```

---

## Getting Started

### Prerequisites

- **Python** 3.10+
- **Node.js** 18+ and `npm`
- Internet access on first run to download `cardiffnlp/twitter-roberta-base-sentiment-latest` and NLTK `vader_lexicon` if not already cached locally (subsequent runs auto-detect the local cache and run offline)

### 1. Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Download NLTK VADER lexicon if not already present:

```bash
python -c "import nltk; nltk.download('vader_lexicon')"
```

*(Optional)* Create `backend/.env` with your Gemini API key for LLM executive summaries (without it, the deterministic offline fallback summary is used automatically):

```env
GOOGLE_API_KEY=your_gemini_api_key_here
# Optional deployment tuning:
# ENABLE_ROBERTA=true          # Set to false on very low-RAM (e.g. 512MB) hosts to run VADER-only
# ROBERTA_BATCH_SIZE=64        # Lower to 8 or 16 on memory-constrained servers
# CORS_ORIGINS=*               # Comma-separated origins (e.g. https://your-frontend.onrender.com)
# HF_OFFLINE=0                 # Set to 1 to strictly forbid Hugging Face Hub network calls
```

Start the FastAPI server:

```bash
uvicorn main:app --reload --port 8000
```

### 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

By default, `frontend/src/services/api.js` connects to `http://localhost:8000`. To point to a different backend URL, set `VITE_API_URL` in `frontend/.env`:

```env
VITE_API_URL=http://localhost:8000
```

---

## Running the CLI Benchmark

You can run the full 5-stage pipeline directly from the command line without starting the web UI:

```bash
cd backend
python run_benchmark.py 5000
```

Pass any slice size (e.g., `100`, `1000`, `5000`) as the first argument.

---

## API Reference

### `GET /` and `GET /health`
Health check endpoints returning `{"msg": "SentiInsight AI Pipeline Operational"}` and `{"status": "ok"}`.

### `POST /analyze-url`
Runs the 5-stage analysis pipeline on either a product URL or a benchmark slice.

**Request Body:**
```json
{
  "url": "https://www.amazon.com/dp/...",
  "benchmark_size": 1000
}
```
*(Provide either `url` for live scraping or `benchmark_size` for the Stanford SNAP dataset; defaults to `100` benchmark reviews if neither is provided.)*

**Response Fields:**
- `status` — Execution status (`"success"`)
- `extraction` — Source metadata (`total_reviews_scraped`, `source_domain`, `is_benchmark`, `is_simulated`, etc.)
- `hybrid_scoring` — VADER compound score, RoBERTa sentiment distribution (`positive`, `neutral`, `negative`), and `final_prediction`
- `pain_points` — Extracted LDA friction themes
- `feature_attributions` — Top negative n-gram drivers with log-odds `attributionScore`
- `agentic_insight` — 3-sentence executive summary
- `telemetry` — Total latency, throughput (`reviews/sec`), `p50`/`p95`/`p99` per-item latency, stage breakdown, routing counts, and hardware mode
