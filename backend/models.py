from pydantic import BaseModel, Field, field_validator
from typing import List, Dict, Any, Optional


class AnalyzeRequest(BaseModel):
    url: Optional[str] = None
    benchmark_size: Optional[int] = Field(default=None, ge=1, le=5000)
    csv_content: Optional[str] = Field(default=None, max_length=5_000_000)
    reviews: Optional[List[str]] = Field(default=None, max_length=5000)
    source_label: Optional[str] = Field(default=None, max_length=120)

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if not cleaned.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        return cleaned


class AnalyzeResponse(BaseModel):
    status: str
    extraction: Dict[str, Any]
    hybrid_scoring: Dict[str, Any]
    pain_points: List[str]
    feature_attributions: List[Dict[str, Any]]
    explainability: Optional[List[Dict[str, Any]]] = None  # Backward-compatibility alias
    aspect_breakdown: List[Dict[str, Any]] = Field(default_factory=list)
    agentic_insight: str
    telemetry: Optional[Dict[str, Any]] = None
