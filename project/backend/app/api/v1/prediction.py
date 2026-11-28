from typing import Optional
from fastapi import APIRouter, Query
from app.prediction.engine import DemandForecaster
from app.schemas.prediction import PredictionResponse

router = APIRouter(prefix="/prediction", tags=["Workload Prediction (Phase 8)"])
forecaster = DemandForecaster()


@router.get("/forecast", response_model=PredictionResponse)
def get_workload_forecast(
    workload_id: str = Query("W001", description="Workload ID"),
    workload_type: Optional[str] = Query(None, description="Workload type (e.g. generic, batch)"),
    region: Optional[str] = Query("ap-south-2", description="AWS Region (ap-south-2, ap-south-1, eu-central-1, ap-northeast-1)"),
):
    """
    Run the Phase 8 forecasting pipeline (Moving Average -> Exponential Smoothing -> XGBoost)
    trained on genuine AWS CloudWatch historical metrics for the target region.
    
    Returns regional predictions, live CPU/RAM metrics, accuracy diagnostics,
    and 24-period evaluation comparison for charting.
    """
    valid_regions = ["ap-south-2", "ap-south-1", "eu-central-1", "ap-northeast-1"]
    target_region = region if region in valid_regions else "ap-south-2"
    results, chart_data, current_metrics = forecaster.run_prediction_pipeline(region=target_region)

    return PredictionResponse(
        workload_id=workload_id,
        region=target_region,
        region_name=current_metrics.get("region_name", "Hyderabad"),
        instance_id=current_metrics.get("instance_id"),
        instance_type=current_metrics.get("instance_type"),
        current_cpu=current_metrics.get("current_cpu"),
        current_ram=current_metrics.get("current_ram"),
        historical_data_points=int(current_metrics.get("data_points_count", 286)),
        results=results,
        chart_data=chart_data
    )
