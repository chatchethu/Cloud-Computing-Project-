from pydantic import BaseModel
from typing import List, Dict, Any, Optional

class PredictionMetrics(BaseModel):
    mae: float
    rmse: float
    mape: float

class ModelResult(BaseModel):
    model_name: str
    predicted_cpu: float
    predicted_ram: float
    cpu_metrics: PredictionMetrics
    ram_metrics: PredictionMetrics
    confidence: Optional[str] = "MODERATE"

class PredictionResponse(BaseModel):
    workload_id: str
    region: Optional[str] = "ap-south-2"
    region_name: Optional[str] = "Hyderabad"
    instance_id: Optional[str] = None
    instance_type: Optional[str] = None
    current_cpu: Optional[float] = None
    current_ram: Optional[float] = None
    historical_data_points: int
    results: List[ModelResult]
    # For visualizing the test set (last 24 periods)
    chart_data: List[Dict[str, Any]]
