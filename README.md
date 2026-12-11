# SentiInsight AI — Machine Reading in Customer Reviews

A full-stack customer review intelligence platform combining a **two-tier cascaded sentiment inference engine** (VADER + hardware-aware RoBERTa), **targeted negative LDA topic modeling**, **Logistic Regression n-gram feature attributions**, **O(1) map-reduce Gemini executive synthesis**, and **end-to-end latency/throughput telemetry**.

---

## Architecture Overview

```
Reviews (Live URL Scraper or Stanford SNAP 5,000-Review Benchmark)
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
   └── TF-IDF (1–2 n-grams) + Logistic Regression log-odds coefficients
   │
   ▼
[5. Agentic Synthesis]            backend/services/agent.py
   └── Gemini 2.5 Flash 3-sentence executive summary (with offline deterministic fallback)
   │
   ▼
[6. Telemetry & Dashboard]        backend/services/benchmark.py + frontend/
```

---

## Key Features

- **Dual-Mode Ingestion**:
  - **Benchmark Mode**: Evaluates slices (`100`, `1,000`, or `5,000` items) from an authentic compressed Stanford SNAP Amazon dataset (`backend/data/benchmark_reviews_5000.json.gz`).
  - **Live URL Mode**: Scrapes product reviews from a supplied product URL via `backend/services/scraper.py`.
- **Two-Tier Confidence-Gated Sentiment Pipeline**:
  - Fast lexical scoring with **NLTK VADER** resolves clear positive/negative reviews immediately (`|compound| >= 0.65`).
  - Ambiguous reviews (`-0.65 < compound < 0.65`) are routed to **`cardiffnlp/twitter-roberta-base-sentiment-latest`** with automatic hardware selection (CUDA `FP16` or CPU dynamic `int8` quantization).
- **Targeted Pain-Point Extraction (LDA)**: Filters for negative sentiment reviews before fitting `LatentDirichletAllocation` so extracted themes reflect actual user friction points.
- **Global Feature Attributions**: Fits a `LogisticRegression` classifier over TF-IDF unigrams/bigrams to identify the strongest negative log-odds drivers.
- **Map-Reduce Executive Summary**: Compresses distribution metrics, LDA themes, and attribution drivers into a fixed-size prompt for **Gemini 2.5 Flash** (`gemini-2.5-flash`), guaranteeing constant token usage regardless of review volume, with an automatic deterministic fallback when offline or without an API key.
- **Interactive Telemetry Dashboard**: React + Tailwind CSS + Recharts frontend displaying sentiment distribution, routing breakdown, stage-by-stage latency, throughput (`reviews/sec`), and `p50` / `p95` / `p99` latency metrics.

---

## Project Structure

```
sentiment_analysis/
├── backend/
│   ├── data/
│   │   └── benchmark_reviews_5000.json.gz   # 5,000 Stanford SNAP Amazon reviews
│   ├── services/
│   │   ├── agent.py                         # Gemini executive summary + fallback
│   │   ├── benchmark.py                     # Stage & percentile latency tracker
│   │   ├── explainability.py                # TF-IDF + LogisticRegression attributions
│   │   ├── ingestion.py                     # Benchmark & live URL ingestion adapter
│   │   ├── ml_inference.py                  # VADER + RoBERTa cascaded inference
│   │   ├── scraper.py                       # Live product review scraper
│   │   └── topic_modeling.py                # Targeted negative LDA topic extraction
│   ├── main.py                              # FastAPI app & /analyze-url endpoint
│   ├── models.py                            # Pydantic request/response schemas
│   ├── requirements.txt                     # Python dependencies
│   └── run_benchmark.py                     # CLI script for scale benchmarking
├── frontend/
│   ├── src/
│   │   ├── components/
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
