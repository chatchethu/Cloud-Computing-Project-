from pydantic import BaseModel
from typing import List, Dict, Any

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

class PredictionResponse(BaseModel):
    workload_id: str
    historical_data_points: int
    results: List[ModelResult]
    # For visualizing the test set (last 24 periods)
    chart_data: List[Dict[str, Any]]
