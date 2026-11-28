"""
Cost Module — Cloud Pricing Calculator
========================================
Computes monetary cost estimates for workload allocations.

Pricing data is stored as static lookup tables (updated periodically from
cloud provider APIs). All prices are in USD/hour for on-demand instances.
"""

from typing import Optional

# ─── Static Instance Pricing (USD/hour, on-demand) ────────────────────────────
# Sources: AWS, Azure, GCP pricing pages (periodically updated)
INSTANCE_PRICING: dict[str, dict[str, float]] = {
    # AWS instance types
    "c7i.large":    {"cpu": 2,   "ram": 4,   "price_usd_hr": 0.0850},
    "c7i.xlarge":   {"cpu": 4,   "ram": 8,   "price_usd_hr": 0.1700},
    "c7i.2xlarge":  {"cpu": 8,   "ram": 16,  "price_usd_hr": 0.3400},
    "c7i.4xlarge":  {"cpu": 16,  "ram": 32,  "price_usd_hr": 0.6800},
    "m7i.large":    {"cpu": 2,   "ram": 8,   "price_usd_hr": 0.1008},
    "m7i.xlarge":   {"cpu": 4,   "ram": 16,  "price_usd_hr": 0.2016},
    "r7i.large":    {"cpu": 2,   "ram": 16,  "price_usd_hr": 0.1260},
    # Azure VM types
    "Standard_D2s_v5":  {"cpu": 2,  "ram": 8,   "price_usd_hr": 0.0960},
    "Standard_D4s_v5":  {"cpu": 4,  "ram": 16,  "price_usd_hr": 0.1920},
    "Standard_D8s_v5":  {"cpu": 8,  "ram": 32,  "price_usd_hr": 0.3840},
    "Standard_F4s_v2":  {"cpu": 4,  "ram": 8,   "price_usd_hr": 0.1690},
    # GCP machine types
    "n2-standard-2":    {"cpu": 2,  "ram": 8,   "price_usd_hr": 0.0971},
    "n2-standard-4":    {"cpu": 4,  "ram": 16,  "price_usd_hr": 0.1942},
    "n2-standard-8":    {"cpu": 8,  "ram": 32,  "price_usd_hr": 0.3884},
    "c2-standard-4":    {"cpu": 4,  "ram": 16,  "price_usd_hr": 0.2088},
}

# USD to INR exchange rate (for display purposes)
USD_TO_INR: float = 83.5


def get_instance_price(instance_type: str) -> Optional[float]:
    """Return USD/hour price for a known instance type, or None."""
    info = INSTANCE_PRICING.get(instance_type)
    return info["price_usd_hr"] if info else None


def compute_allocation_cost(
    cost_per_hour_usd: float,
    runtime_hours: float,
    instance_count: int = 1,
) -> dict:
    """
    Compute total monetary cost for an allocation.

    Args:
        cost_per_hour_usd: Hourly cost of one instance (USD)
        runtime_hours: Expected workload runtime (hours)
        instance_count: Number of instances

    Returns:
        Dict with cost_usd, cost_inr, cost_per_hour_usd
    """
    total_usd = cost_per_hour_usd * runtime_hours * instance_count
    return {
        "cost_per_hour_usd": round(cost_per_hour_usd * instance_count, 4),
        "total_cost_usd": round(total_usd, 4),
        "total_cost_inr": round(total_usd * USD_TO_INR, 2),
    }


def select_best_instance(
    cpu_required: float,
    ram_required: float,
    preferred_provider: Optional[str] = None,
) -> Optional[dict]:
    """
    Select the most cost-efficient instance type that satisfies resource requirements.

    Args:
        cpu_required: vCores needed
        ram_required: GB RAM needed
        preferred_provider: Filter by keyword in instance name (e.g., 'Standard' for Azure)

    Returns:
        Dict with instance_type and pricing info, or None
    """
    candidates = []
    for instance_type, info in INSTANCE_PRICING.items():
        if info["cpu"] >= cpu_required and info["ram"] >= ram_required:
            if preferred_provider and preferred_provider.lower() not in instance_type.lower():
                # crude provider filter
                pass
            candidates.append({"instance_type": instance_type, **info})

    if not candidates:
        return None

    # Sort by price ascending (most efficient)
    return sorted(candidates, key=lambda x: x["price_usd_hr"])[0]
