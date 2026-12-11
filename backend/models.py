from pydantic import BaseModel
from typing import List, Dict, Any, Optional

class AnalyzeRequest(BaseModel):
    url: Optional[str] = None
    benchmark_size: Optional[int] = None

class AnalyzeResponse(BaseModel):
    status: str
    extraction: Dict[str, Any]
    hybrid_scoring: Dict[str, Any]
    pain_points: List[str]
    feature_attributions: List[Dict[str, Any]]
    explainability: Optional[List[Dict[str, Any]]] = None  # Backward-compatibility alias
    agentic_insight: str
    telemetry: Optional[Dict[str, Any]] = None
