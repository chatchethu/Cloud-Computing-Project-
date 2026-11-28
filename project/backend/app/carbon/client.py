"""
Carbon API Client
==================
Fetches live carbon intensity from the Electricity Maps API.
Falls back gracefully when the API key is not configured or the API is unavailable.
"""

import httpx
import logging
from typing import Optional
from app.core.config import settings

logger = logging.getLogger(__name__)

ELECTRICITY_MAPS_BASE = "https://api.electricitymap.org/v3"

# Map cloud regions to Electricity Maps zone identifiers
REGION_TO_ZONE: dict[str, str] = {
    "us-east-1":      "US-PJM",
    "us-west-2":      "US-NW-PACW",
    "eu-west-1":      "IE",
    "eu-central-1":   "DE",
    "ap-south-1":     "IN-WE",
    "ap-south-2":     "IN-SO",
    "ap-southeast-1": "SG",
    "ap-northeast-1": "JP-TK",
    "sa-east-1":      "BR-CS",
    "ca-central-1":   "CA-QC",
    "eastus":         "US-PJM",
    "westeurope":     "NL",
    "northeurope":    "IE",
    "europe-west1":   "BE",
    "us-central1":    "US-MIDA-PJM",
    "asia-south1":    "IN-WE",
}


async def fetch_live_carbon_intensity(region: str) -> Optional[float]:
    """
    Fetch live carbon intensity for a cloud region from Electricity Maps API.

    Args:
        region: Cloud region identifier (e.g., 'ap-south-1')

    Returns:
        Carbon intensity in gCO₂e/kWh, or None if unavailable
    """
    if not settings.ELECTRICITY_MAPS_API_KEY:
        logger.debug("Electricity Maps API key not configured — using static fallback")
        return None

    zone = REGION_TO_ZONE.get(region)
    if not zone:
        logger.warning(f"No zone mapping for region '{region}' — using static fallback")
        return None

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(
                f"{ELECTRICITY_MAPS_BASE}/carbon-intensity/latest",
                params={"zone": zone},
                headers={"auth-token": settings.ELECTRICITY_MAPS_API_KEY},
            )
            resp.raise_for_status()
            data = resp.json()
            intensity = data.get("carbonIntensity")
            logger.info(f"Live carbon intensity for {region} ({zone}): {intensity} gCO₂e/kWh")
            return float(intensity) if intensity is not None else None
    except Exception as exc:
        logger.warning(f"Failed to fetch live carbon intensity for {region}: {exc}")
        return None
