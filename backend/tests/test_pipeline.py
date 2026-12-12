import os
import sys
import unittest
import httpx

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from main import app
from services.aspect_analysis import extract_aspect_breakdown
from services.evaluation import evaluate_against_ratings


class TestAspectAndEvaluationUnits(unittest.TestCase):
    def test_aspect_breakdown_attaches_quotes(self):
        reviews = [
            "The build quality is flimsy and stopped working on day two.",
            "Crystal clear audio performance, worth every buck for the price!",
            "Packaging arrived dented and shipping was delayed.",
        ]
        preds = [
            {"label": "negative", "confidence": 0.91},
            {"label": "positive", "confidence": 0.88},
            {"label": "negative", "confidence": 0.79},
        ]
        breakdown = extract_aspect_breakdown(reviews, preds)
        aspect_names = {item["aspect"] for item in breakdown}
        self.assertIn("Build & Hardware Quality", aspect_names)
        self.assertIn("Packaging, Shipping & Support", aspect_names)
        for item in breakdown:
            self.assertGreaterEqual(len(item["quotes"]), 1)
            self.assertEqual(
                item["positive_pct"] + item["neutral_pct"] + item["negative_pct"],
                100,
            )

    def test_evaluation_against_ratings(self):
        preds = [
            {"label": "positive", "tier": "Tier-1 (VADER)"},
            {"label": "negative", "tier": "Tier-2 (RoBERTa-int8)"},
            {"label": "neutral", "tier": "Tier-2 (RoBERTa-int8)"},
        ]
        ratings = [5.0, 1.0, 3.0]
        metrics = evaluate_against_ratings(preds, ratings)
        self.assertIsNotNone(metrics)
        self.assertEqual(metrics["accuracy_pct"], 100.0)
        self.assertEqual(metrics["macro_f1"], 1.0)


class TestApiEndToEnd(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(transport=self.transport, base_url="http://testserver")

    async def asyncTearDown(self):
        await self.client.aclose()

    async def test_health_endpoints(self):
        r_root = await self.client.get("/")
        self.assertEqual(r_root.status_code, 200)
        r_health = await self.client.get("/health")
        self.assertEqual(r_health.status_code, 200)
        self.assertEqual(r_health.json(), {"status": "ok"})

    async def test_benchmark_slice_with_aspects_and_evaluation(self):
        resp = await self.client.post("/analyze-url", json={"benchmark_size": 50})
        self.assertEqual(resp.status_code, 200, resp.text)
        data = resp.json()

        dist = data["hybrid_scoring"]["roberta_distribution"]
        self.assertEqual(dist["positive"] + dist["neutral"] + dist["negative"], 100)
        self.assertGreater(len(data["aspect_breakdown"]), 0)
        self.assertIn("evaluation", data["telemetry"])
        self.assertGreater(data["telemetry"]["evaluation"]["macro_f1"], 0.0)
        self.assertLess(
            data["telemetry"]["p50_latency_ms"],
            data["telemetry"]["p95_latency_ms"],
        )

    async def test_csv_upload_mode(self):
        csv_payload = (
            "text,rating\n"
            "\"Amazing sound quality and solid build!\",5\n"
            "\"Terrible cheap plastic, stopped working immediately.\",1\n"
            "\"Shipping was delayed and box arrived damaged.\",2\n"
            "\"Great value for the price, works well.\",4\n"
            "\"Average setup instructions, took a bit to install.\",3\n"
        )
        resp = await self.client.post(
            "/analyze-url",
            json={"csv_content": csv_payload, "source_label": "Studio Mic CSV"},
        )
        self.assertEqual(resp.status_code, 200, resp.text)
        data = resp.json()
        self.assertTrue(data["extraction"]["is_custom_upload"])
        self.assertEqual(data["extraction"]["source_domain"], "Studio Mic CSV")
        self.assertEqual(data["extraction"]["total_reviews_scraped"], 5)
        self.assertIn("evaluation", data["telemetry"])

    async def test_ssrf_guard_and_validation(self):
        r_ssrf = await self.client.post("/analyze-url", json={"url": "http://127.0.0.1:8000/secret"})
        self.assertEqual(r_ssrf.status_code, 200)
        self.assertTrue(r_ssrf.json()["extraction"]["is_simulated"])

        r_bad_url = await self.client.post("/analyze-url", json={"url": "ftp://example.com"})
        self.assertEqual(r_bad_url.status_code, 422)

        r_bad_size = await self.client.post("/analyze-url", json={"benchmark_size": 0})
        self.assertEqual(r_bad_size.status_code, 422)


if __name__ == "__main__":
    unittest.main()
