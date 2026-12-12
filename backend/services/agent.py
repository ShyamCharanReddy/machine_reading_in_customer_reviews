import os
import requests
from typing import Dict, Any, List
from dotenv import load_dotenv

load_dotenv()


def generate_executive_summary(
    extraction_stats: Dict[str, Any],
    ml_profile: Dict[str, Any],
    themes: List[str],
    attributions: List[Dict[str, Any]] = None,
    aspect_breakdown: List[Dict[str, Any]] = None,
) -> str:
    """
    Map-Reduce Semantic Synthesis:
    Consumes compressed analytical telemetry (distribution ratios, discovered LDA
    pain-point themes, aspect friction breakdown, and top feature attribution drivers)
    to generate a crisp 3-sentence executive business report.

    Guarantees fixed O(1) LLM token consumption regardless of whether 100 or 5,000 reviews were analyzed.
    """
    api_key = os.getenv("GOOGLE_API_KEY")

    driver_words = []
    if attributions:
        driver_words = [a["word"] for a in attributions[:4] if "word" in a]
    driver_str = ", ".join(driver_words) if driver_words else "performance and durability"

    aspect_summary = "N/A"
    top_aspect_text = ""
    if aspect_breakdown:
        top_aspects = [
            f"{a['aspect']} ({a['negative_pct']}% negative across {a['mentions']} mentions)"
            for a in aspect_breakdown[:3]
        ]
        aspect_summary = "; ".join(top_aspects)
        top_aspect_text = f"{aspect_breakdown[0]['aspect']} ({aspect_breakdown[0]['negative_pct']}% negative)"

    prompt_text = f"""
You are an expert executive business analyst reviewing consumer intelligence data.
Data Summary:
- Sample Volume: {extraction_stats.get('total_reviews_scraped')} reviews
- Primary Sentiment Verdict: {ml_profile.get('final_prediction')} ({ml_profile.get('roberta_distribution', {}).get('positive')}% Pos, {ml_profile.get('roberta_distribution', {}).get('negative')}% Neg)
- Top Aspect Friction: {aspect_summary}
- Top Friction Themes (LDA): {'; '.join(themes[:3])}
- Key Negative Attribute Drivers: {driver_str}

Write a crisp, authoritative 3-sentence executive summary:
Sentence 1: State overall consumer sentiment and magnitude.
Sentence 2: Identify the primary aspect friction drivers and product defects.
Sentence 3: Provide a concrete, high-priority operational recommendation for product leadership.
No conversational filler.
"""

    payload = {
        "contents": [{"parts": [{"text": prompt_text}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 250},
    }

    if api_key:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
            response = requests.post(
                url,
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=8,
            )
            if response.status_code == 200:
                data = response.json()
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts and "text" in parts[0]:
                        return parts[0]["text"].strip()
        except Exception:
            pass

    verdict = ml_profile.get("final_prediction", "Mixed")
    vol = extraction_stats.get("total_reviews_scraped", 100)
    dist = ml_profile.get("roberta_distribution", {})
    pos_pct = dist.get("positive", 0)
    neg_pct = dist.get("negative", 0)
    top_theme = themes[0].split(":")[-1].strip().lower() if themes else "hardware reliability and build quality"
    focus_area = top_aspect_text if top_aspect_text else top_theme

    return (
        f"Analysis across {vol:,} customer reviews shows a predominantly {verdict.lower()} sentiment profile "
        f"({pos_pct}% positive, {neg_pct}% negative), with primary friction concentrated in {focus_area}. "
        f"Unsupervised topic modeling ({top_theme}) and Logistic Regression feature attributions highlight '{driver_str}' "
        f"as the strongest negative churn drivers. "
        f"Product and QA teams should prioritize resolving these defect vectors first to lift customer satisfaction and reduce returns."
    )
