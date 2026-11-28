from fastapi import APIRouter
from app.prediction.engine import DemandForecaster
from app.schemas.prediction import PredictionResponse

router = APIRouter(prefix="/prediction", tags=["Workload Prediction (Phase 8)"])
forecaster = DemandForecaster()

@router.get("/forecast", response_model=PredictionResponse)
def get_workload_forecast(workload_id: str = "W001"):
    """
    Run the Phase 8 forecasting pipeline (MA -> ES -> XGBoost).
    Returns predictions, evaluation metrics (MAE, RMSE, MAPE), 
    and 24-hour test dataset comparison for charting.
    """
    results, chart_data = forecaster.run_prediction_pipeline()
    
    return PredictionResponse(
        workload_id=workload_id,
        historical_data_points=500,
        results=results,
        chart_data=chart_data
    )
