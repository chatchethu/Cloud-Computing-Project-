"""
Carbon Intelligence Module
===========================
Calculates carbon emissions from energy consumption and provides
static fallback carbon intensity data for all major cloud regions.

Data sources:
- Electricity Maps API (live, preferred)
- Static annual averages from IEA / EPA eGrid / CEA India (fallback)
"""

from typing import Optional


# ─── Static Carbon Intensity Fallback ─────────────────────────────────────────
# Source: IEA 2023, EPA eGrid 2022, CEA India 2023
# Units: gCO₂e per kWh

STATIC_CARBON_INTENSITY: dict[str, float] = {
    # AWS Regions
    "us-east-1":      386.0,   # N. Virginia (US-East, PJM grid)
    "us-west-2":       78.0,   # Oregon (high hydro/wind)
    "eu-west-1":      316.0,   # Ireland (mixed EU grid)
    "eu-central-1":   311.0,   # Frankfurt
    "ap-south-1":     708.0,   # Mumbai (India coal-heavy grid)
    "ap-south-2":     708.0,   # Hyderabad (India CEA baseline v19)
    "ap-southeast-1": 408.0,   # Singapore
    "ap-northeast-1": 463.0,   # Tokyo
    "sa-east-1":       61.0,   # São Paulo (high hydro)
    "ca-central-1":    19.0,   # Canada (very low — Quebec hydro)
    # Azure Regions
    "eastus":         386.0,
    "westeurope":     311.0,
    "northeurope":    316.0,
    "southeastasia":  408.0,
    "australiaeast":  790.0,   # Australia (coal-heavy)
    # GCP Regions
    "us-central1":    444.0,   # Iowa
    "europe-west1":    76.0,   # Belgium (nuclear-heavy)
    "asia-south1":    708.0,   # Mumbai
    # Private / Default
    "default":        475.0,   # Global average
}


def get_carbon_intensity(region: str, live_intensity: Optional[float] = None) -> float:
    """
    Return carbon intensity (gCO₂e/kWh) for a region.

    Args:
        region: Cloud region identifier (e.g., 'ap-south-1')
        live_intensity: Live value from Electricity Maps API, if available

    Returns:
        Carbon intensity in gCO₂e/kWh
    """
    if live_intensity is not None:
        return live_intensity
    return STATIC_CARBON_INTENSITY.get(region, STATIC_CARBON_INTENSITY["default"])


def compute_carbon_emissions(
    energy_kwh: float,
    region: str,
    live_intensity: Optional[float] = None,
) -> float:
    """
    Compute carbon emissions from energy consumption and grid intensity.

    Args:
        energy_kwh: Energy consumed (kWh), already PUE-adjusted
        region: Cloud region identifier
        live_intensity: Live carbon intensity (gCO₂e/kWh), optional

    Returns:
        Carbon emissions in gCO₂e
    """
    ci = get_carbon_intensity(region, live_intensity)
    return energy_kwh * ci


def carbon_savings_vs_baseline(
    proposed_carbon: float,
    baseline_carbon: float,
) -> dict:
    """
    Calculate carbon savings and percentage reduction.

    Returns:
        Dict with absolute_savings_gco2e and percentage_reduction
    """
    savings = baseline_carbon - proposed_carbon
    pct = (savings / baseline_carbon * 100) if baseline_carbon > 0 else 0.0
    return {
        "absolute_savings_gco2e": round(savings, 2),
        "percentage_reduction": round(pct, 2),
    }


def rank_regions_by_carbon(regions: list[str]) -> list[dict]:
    """
    Rank a list of cloud regions by carbon intensity (ascending = cleanest first).

    Args:
        regions: List of region identifiers

    Returns:
        List of dicts [{region, carbon_intensity_gco2_kwh}] sorted ascending
    """
    ranked = [
        {"region": r, "carbon_intensity_gco2_kwh": get_carbon_intensity(r)}
        for r in regions
    ]
    return sorted(ranked, key=lambda x: x["carbon_intensity_gco2_kwh"])
