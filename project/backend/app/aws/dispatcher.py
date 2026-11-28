"""
Phase 3 — Regional Workload Dispatcher
========================================
Routes workloads from the central GreenCloud OS router (Hyderabad) to the
correct regional EC2 worker via HTTP.

Decision flow:
  1. Central router receives a workload submission.
  2. Dispatcher queries each worker's /capacity endpoint (real-time resource state).
  3. Applies the multi-objective scoring from the existing optimization engine
     to pick the best available region: cost × w_cost + carbon × w_carbon + latency × w_sla.
  4. POSTs the workload to the selected worker's /workloads endpoint.
  5. Polls /workloads/{id} until terminal state, then writes result back to central DB.

Constraints enforced:
  - Only dispatches to workers that have sufficient free CPU and RAM.
  - Never dispatches more than a t3.micro can handle (2 vCPU, 1 GB RAM).
  - If all workers are full or unreachable, raises DispatchError — never silently drops.
  - Does NOT modify, restart, or launch EC2 instances.
"""

import time
import logging
import httpx
from typing import Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Worker registry — public IPs from Phase 1 inventory
# These are updated dynamically from the inventory module so IP changes
# (e.g., after a stop/start) are picked up automatically.
# ---------------------------------------------------------------------------
WORKER_URLS: dict[str, str] = {
    "ap-south-2":  "http://18.60.241.253:8000",
    "ap-south-1":  "http://15.252.136.221:8000",
    "eu-central-1": "http://18.194.183.244:8000",
}

# Regional properties for scoring (kept in sync with optimization engine)
REGION_META: dict[str, dict] = {
    "ap-south-2": {
        "location": "Hyderabad",
        "carbon_intensity_gco2_kwh": 708.0,   # Indian grid (coal-heavy) [estimate]
        "cost_usd_vcpu_hr": 0.0104,            # t3.micro on-demand ap-south-2
        "latency_ms_base": 5,                  # ~local for Indian users
    },
    "ap-south-1": {
        "location": "Mumbai",
        "carbon_intensity_gco2_kwh": 708.0,
        "cost_usd_vcpu_hr": 0.0104,
        "latency_ms_base": 15,
    },
    "eu-central-1": {
        "location": "Frankfurt",
        "carbon_intensity_gco2_kwh": 311.0,   # German grid (mix incl. renewables) [estimate]
        "cost_usd_vcpu_hr": 0.0132,            # t3.micro on-demand eu-central-1
        "latency_ms_base": 120,                # ~cross-continental
    },
}

PROBE_TIMEOUT = 3.0    # seconds for capacity/health probe
DISPATCH_TIMEOUT = 10.0
POLL_INTERVAL = 5      # seconds between status polls
MAX_POLL_ATTEMPTS = 60 # 5 min max wait


class DispatchError(Exception):
    pass


# ---------------------------------------------------------------------------
# Capacity probe
# ---------------------------------------------------------------------------

def probe_capacity(region: str) -> Optional[dict]:
    """
    GET /capacity from a regional worker.
    Returns capacity dict or None if unreachable.
    """
    url = WORKER_URLS.get(region)
    if not url:
        return None
    try:
        resp = httpx.get(f"{url}/capacity", timeout=PROBE_TIMEOUT)
        if resp.status_code == 200:
            return resp.json()
    except Exception as exc:
        logger.debug("Capacity probe failed for %s: %s", region, exc)
    return None


def get_all_capacities() -> dict[str, Optional[dict]]:
    """Return capacity for all three regions."""
    return {region: probe_capacity(region) for region in WORKER_URLS}


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------

def _score_region(region: str, capacity: dict,
                  w_cost: float, w_carbon: float, w_sla: float) -> float:
    """
    Lower score = better placement.
    Normalised 0–1 on each dimension then weighted sum.
    """
    meta = REGION_META[region]

    # Cost: normalise against max regional cost
    max_cost = max(m["cost_usd_vcpu_hr"] for m in REGION_META.values())
    cost_norm = meta["cost_usd_vcpu_hr"] / max_cost

    # Carbon: normalise against max intensity
    max_carbon = max(m["carbon_intensity_gco2_kwh"] for m in REGION_META.values())
    carbon_norm = meta["carbon_intensity_gco2_kwh"] / max_carbon

    # SLA / latency: normalise against max latency
    max_latency = max(m["latency_ms_base"] for m in REGION_META.values())
    latency_norm = meta["latency_ms_base"] / max_latency

    return w_cost * cost_norm + w_carbon * carbon_norm + w_sla * latency_norm


# ---------------------------------------------------------------------------
# Dispatch
# ---------------------------------------------------------------------------

def dispatch_workload(
    workload_id: str,
    name: str,
    cpu_requested: float,
    ram_requested_gb: float,
    duration_seconds: int,
    priority: str = "normal",
    job_type: str = "generic",
    w_cost: float = 0.33,
    w_carbon: float = 0.34,
    w_sla: float = 0.33,
    preferred_region: Optional[str] = None,
) -> dict:
    """
    Select the optimal worker region and dispatch the workload.

    Returns dispatch result dict including:
      - selected_region
      - worker_url
      - worker_response
      - score_breakdown (why this region was chosen)
    """
    # Hard constraint: t3.micro limits
    if cpu_requested > 2.0:
        raise DispatchError(f"All regional workers are t3.micro (max 2 vCPU). Requested: {cpu_requested}")
    if ram_requested_gb > 1.0:
        raise DispatchError(f"All regional workers are t3.micro (max 1 GB RAM). Requested: {ram_requested_gb}")

    # Probe all capacity
    capacities = get_all_capacities()
    logger.info("Capacity probed: %s", {r: c for r, c in capacities.items()})

    # Filter to regions with enough free capacity
    eligible: list[tuple[str, dict, float]] = []
    unavailable_reasons: dict[str, str] = {}

    for region, cap in capacities.items():
        if preferred_region and region != preferred_region:
            continue
        if cap is None:
            unavailable_reasons[region] = "worker unreachable"
            continue
        if cap["free_vcpu"] < cpu_requested:
            unavailable_reasons[region] = f"insufficient CPU ({cap['free_vcpu']:.1f} free, {cpu_requested} needed)"
            continue
        if cap["free_ram_gb"] < ram_requested_gb:
            unavailable_reasons[region] = f"insufficient RAM ({cap['free_ram_gb']:.2f} GB free, {ram_requested_gb} needed)"
            continue
        score = _score_region(region, cap, w_cost, w_carbon, w_sla)
        eligible.append((region, cap, score))

    if not eligible:
        raise DispatchError(
            f"No eligible worker available. "
            f"Reasons: {unavailable_reasons}. "
            f"Workers may be full, unreachable, or worker agent not yet deployed."
        )

    # Select lowest score (best placement)
    eligible.sort(key=lambda x: x[2])
    selected_region, selected_cap, selected_score = eligible[0]

    score_breakdown = {
        r: round(_score_region(r, cap or {}, w_cost, w_carbon, w_sla), 4)
        for r, cap in capacities.items() if cap
    }

    # Submit to selected worker
    worker_url = WORKER_URLS[selected_region]
    payload = {
        "workload_id": workload_id,
        "name": name,
        "cpu_requested": cpu_requested,
        "ram_requested_gb": ram_requested_gb,
        "duration_seconds": duration_seconds,
        "priority": priority,
        "job_type": job_type,
    }

    try:
        resp = httpx.post(f"{worker_url}/workloads", json=payload, timeout=DISPATCH_TIMEOUT)
        resp.raise_for_status()
        worker_response = resp.json()
    except httpx.HTTPStatusError as exc:
        raise DispatchError(
            f"Worker in {selected_region} rejected workload: {exc.response.status_code} — {exc.response.text}"
        ) from exc
    except Exception as exc:
        raise DispatchError(f"Failed to reach worker in {selected_region}: {exc}") from exc

    logger.info(
        "Workload %s dispatched to %s (score=%.4f). Scores: %s",
        workload_id, selected_region, selected_score, score_breakdown
    )

    return {
        "workload_id": workload_id,
        "selected_region": selected_region,
        "selected_location": REGION_META[selected_region]["location"],
        "worker_url": worker_url,
        "placement_score": round(selected_score, 4),
        "score_breakdown": score_breakdown,
        "eligible_regions": [r for r, _, _ in eligible],
        "unavailable_regions": unavailable_reasons,
        "worker_response": worker_response,
        "capacities_at_dispatch": capacities,
        "weights": {"cost": w_cost, "carbon": w_carbon, "sla": w_sla},
    }


def poll_workload_status(region: str, workload_id: str) -> dict:
    """
    Poll a worker until the workload reaches a terminal state.
    Returns final status dict.
    """
    url = WORKER_URLS.get(region)
    if not url:
        raise DispatchError(f"No worker URL for region {region}")

    for attempt in range(MAX_POLL_ATTEMPTS):
        try:
            resp = httpx.get(f"{url}/workloads/{workload_id}", timeout=PROBE_TIMEOUT)
            if resp.status_code == 200:
                data = resp.json()
                if data.get("status") in ("completed", "failed", "cancelled"):
                    return data
        except Exception as exc:
            logger.debug("Poll attempt %d failed: %s", attempt, exc)
        time.sleep(POLL_INTERVAL)

    raise DispatchError(f"Workload {workload_id} did not complete within {MAX_POLL_ATTEMPTS * POLL_INTERVAL}s")
