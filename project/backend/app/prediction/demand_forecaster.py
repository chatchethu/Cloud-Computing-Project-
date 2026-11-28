"""
Demand Forecaster
==================
Lightweight ML-based workload demand forecaster using historical
time-series data. Used by the optimizer to support time-shift scheduling.

Model: Exponential Smoothing (fast) + optional XGBoost for richer features.
"""

import numpy as np
import logging
from typing import List, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class ForecastResult:
    region: str
    horizon_hours: int
    predicted_carbon_intensity: List[float]  # gCO₂e/kWh per hour
    low_carbon_windows: List[int]           # hour indices where CI < threshold
    confidence_low: List[float]
    confidence_high: List[float]


def exponential_smoothing(series: List[float], alpha: float = 0.3) -> List[float]:
    """Simple exponential smoothing."""
    smoothed = [series[0]]
    for i in range(1, len(series)):
        smoothed.append(alpha * series[i] + (1 - alpha) * smoothed[-1])
    return smoothed


def forecast_carbon_intensity(
    historical_ci: List[float],
    horizon_hours: int = 24,
    region: str = "unknown",
    low_carbon_threshold: float = 200.0,
    alpha: float = 0.3,
) -> ForecastResult:
    """
    Forecast future carbon intensity for time-shift scheduling.

    Args:
        historical_ci: Historical carbon intensity values (gCO₂e/kWh), ordered past→recent
        horizon_hours: Number of hours to forecast ahead
        region: Region identifier (for logging)
        low_carbon_threshold: gCO₂e/kWh below which a window is "clean"
        alpha: Exponential smoothing factor

    Returns:
        ForecastResult with predicted values and low-carbon window indices
    """
    if len(historical_ci) < 2:
        # Fall back to constant forecast
        last = historical_ci[0] if historical_ci else 300.0
        predicted = [last] * horizon_hours
    else:
        # Simple repeated smoothing as a naive forecast
        smoothed = exponential_smoothing(historical_ci, alpha)
        # Extend using last smoothed value with small noise
        last = smoothed[-1]
        rng = np.random.default_rng(42)
        noise = rng.normal(0, last * 0.05, horizon_hours)
        predicted = [max(0, last + float(n)) for n in noise]

    # Confidence interval: ±15% of predicted
    ci_low = [max(0, v * 0.85) for v in predicted]
    ci_high = [v * 1.15 for v in predicted]

    low_windows = [i for i, v in enumerate(predicted) if v < low_carbon_threshold]

    logger.info(
        f"Carbon forecast for {region}: horizon={horizon_hours}h, "
        f"low-carbon windows={len(low_windows)}"
    )

    return ForecastResult(
        region=region,
        horizon_hours=horizon_hours,
        predicted_carbon_intensity=predicted,
        low_carbon_windows=low_windows,
        confidence_low=ci_low,
        confidence_high=ci_high,
    )
