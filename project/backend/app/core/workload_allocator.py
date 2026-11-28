"""
Phase 3 — Workload Allocator Module (workload_allocator.py)
===========================================================
Implements multi-region workload admission, constraint filtering,
4-factor weighted scoring, and power/carbon estimation.

Formula:
  Score_i = w1 * Norm(Cost_i) + w2 * Norm(Carbon_i) + w3 * Norm(Latency_i) + w4 * Norm(ResourcePressure_i)

Default Weights:
  - Cost: 30% (w1 = 0.30)
  - Carbon: 30% (w2 = 0.30)
  - Latency: 15% (w3 = 0.15)
  - Resource Pressure Pi: 25% (w4 = 0.25)

Power & Carbon Formulation (Step 8):
  P(u) = P_idle + (P_max - P_idle) * (u_post / 100)^0.75
  Energy(kWh) = (P * PUE * Time_hours) / 1000
  Carbon(kgCO2e) = Energy(kWh) * CarbonIntensity
"""

import math
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone

from app.core.capacity_calculator import (
    DEFAULT_SERVER_PROFILES,
    calculate_capacity,
    calculate_workload_slots,
)
from app.core.server_classifier import (
    classify_server,
    ServerClassification,
)

# Inter-region network latency matrix (ms)
NETWORK_LATENCY_MATRIX = {
    ("ap-south-1", "ap-south-1"): 5.0,
    ("ap-south-1", "ap-south-2"): 14.0,
    ("ap-south-1", "ap-northeast-1"): 92.0,
    ("ap-south-1", "eu-central-1"): 145.0,

    ("ap-south-2", "ap-south-2"): 5.0,
    ("ap-south-2", "ap-south-1"): 14.0,
    ("ap-south-2", "ap-northeast-1"): 98.0,
    ("ap-south-2", "eu-central-1"): 140.0,

    ("eu-central-1", "eu-central-1"): 5.0,
    ("eu-central-1", "ap-south-1"): 145.0,
    ("eu-central-1", "ap-south-2"): 140.0,
    ("eu-central-1", "ap-northeast-1"): 160.0,

    ("ap-northeast-1", "ap-northeast-1"): 5.0,
    ("ap-northeast-1", "ap-south-1"): 92.0,
    ("ap-northeast-1", "ap-south-2"): 98.0,
    ("ap-northeast-1", "eu-central-1"): 160.0,
}

REGIONAL_SUSTAINABILITY_SPECS = {
    "ap-south-1": {
        "location": "Mumbai",
        "hourly_cost_usd": 0.0104,
        "carbon_intensity_kg_kwh": 0.708,   # 708 gCO2/kWh
        "pue": 1.25,
        "idle_power_w": 5.0,
        "max_power_w": 22.0,
    },
    "ap-south-2": {
        "location": "Hyderabad",
        "hourly_cost_usd": 0.0104,
        "carbon_intensity_kg_kwh": 0.708,   # 708 gCO2/kWh
        "pue": 1.25,
        "idle_power_w": 5.0,
        "max_power_w": 22.0,
    },
    "eu-central-1": {
        "location": "Frankfurt",
        "hourly_cost_usd": 0.0132,
        "carbon_intensity_kg_kwh": 0.311,   # 311 gCO2/kWh (Cleanest grid!)
        "pue": 1.20,
        "idle_power_w": 5.0,
        "max_power_w": 22.0,
    },
    "ap-northeast-1": {
        "location": "Tokyo",
        "hourly_cost_usd": 0.0084,          # ARM64 Graviton2 is most cost efficient
        "carbon_intensity_kg_kwh": 0.437,   # 437 gCO2/kWh
        "pue": 1.15,                        # Highly efficient Tokyo datacenter
        "idle_power_w": 2.5,
        "max_power_w": 8.5,
    },
}

DEFAULT_ALLOCATION_WEIGHTS = {
    "w_cost": 0.30,
    "w_carbon": 0.30,
    "w_pressure": 0.25,
    "w_latency": 0.15,
}


def get_network_latency(src_region: str, dst_region: str) -> float:
    """Lookup inter-region latency in ms."""
    if src_region == dst_region:
        return 5.0
    return NETWORK_LATENCY_MATRIX.get(
        (src_region, dst_region),
        NETWORK_LATENCY_MATRIX.get((dst_region, src_region), 150.0)
    )


def _normalize(values: List[float]) -> List[float]:
    """Normalize a list of numbers to [0.0, 1.0] scale where lower is better."""
    if not values:
        return []
    min_v = min(values)
    max_v = max(values)
    if math.isclose(min_v, max_v):
        return [0.0 for _ in values]
    return [round((v - min_v) / (max_v - min_v), 4) for v in values]


def allocate_workload(
    workload: Dict[str, Any],
    fleet_metrics: Dict[str, Dict[str, Any]],
    origin_region: str = "ap-south-1",
    weights: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """
    Select the optimal regional destination for a new workload using the 4-factor allocation score.

    Workflow:
      1. Check resource capacity and filter out infeasible/overloaded servers.
      2. For each feasible server, compute Cost, Carbon, Latency, and Post-Allocation Pressure Pi.
      3. Normalize each factor to 0-1 scale.
      4. Calculate composite score:
         Score_i = w_cost * Norm(Cost) + w_carbon * Norm(Carbon) + w_latency * Norm(Latency) + w_pressure * Norm(Pi)
      5. Return ranked candidates with the lowest score as the optimal choice.
    """
    w_req = {
        "cpu_cores": max(0.1, float(workload.get("cpu_cores", 0.5))),
        "ram_gb": max(0.05, float(workload.get("ram_gb", 0.25))),
        "storage_gb": max(0.0, float(workload.get("storage_gb", 1.0))),
        "network_mbps": max(0.0, float(workload.get("network_mbps", 5.0))),
        "duration_sec": max(1.0, float(workload.get("duration_sec", 60.0))),
    }

    w_config = weights or DEFAULT_ALLOCATION_WEIGHTS
    w_cost = float(w_config.get("w_cost", 0.30))
    w_carbon = float(w_config.get("w_carbon", 0.30))
    w_pressure = float(w_config.get("w_pressure", 0.25))
    w_latency = float(w_config.get("w_latency", 0.15))

    feasible_candidates: List[Dict[str, Any]] = []
    infeasible_candidates: List[Dict[str, Any]] = []

    # 1. Capacity Evaluation & Feasibility Filter
    for reg, profile in DEFAULT_SERVER_PROFILES.items():
        metrics = fleet_metrics.get(reg, {})
        cap = calculate_capacity(profile, metrics)
        cls_info = classify_server(metrics, cap)
        slots = calculate_workload_slots(cap, w_req)

        rem = cap["remaining_safe_capacity"]
        cur = cap["current_usage"]
        phy = cap["physical_capacity"]
        safe = cap["safe_limits"]

        # Check hard resource constraints
        has_cpu = rem["cpu_remaining_cores"] >= w_req["cpu_cores"]
        has_ram = rem["ram_remaining_gb"] >= w_req["ram_gb"]
        has_storage = rem["storage_remaining_gb"] >= w_req["storage_gb"]
        has_net = rem["network_remaining_mbps"] >= w_req["network_mbps"]
        not_overloaded = (cls_info["classification"] != ServerClassification.OVERLOADED)

        is_feasible = (has_cpu and has_ram and has_storage and has_net and not_overloaded)

        if not is_feasible:
            reasons = []
            if not has_cpu:
                reasons.append(f"Insufficient vCPU ({rem['cpu_remaining_cores']} cores left < {w_req['cpu_cores']} req)")
            if not has_ram:
                reasons.append(f"Insufficient RAM ({rem['ram_remaining_gb']} GB left < {w_req['ram_gb']} req)")
            if not has_storage:
                reasons.append(f"Insufficient Storage ({rem['storage_remaining_gb']} GB left)")
            if not has_net:
                reasons.append(f"Insufficient Network Bandwidth ({rem['network_remaining_mbps']} Mbps left)")
            if not not_overloaded:
                reasons.append(f"Server is currently {cls_info['classification']} (Pressure Pi={cls_info['capacity_pressure_score_pi']*100:.1f}%)")

            infeasible_candidates.append({
                "region": reg,
                "name": profile["name"],
                "server_id": profile["server_id"],
                "instance_type": profile["instance_type"],
                "feasible": False,
                "rejection_reasons": reasons,
                "current_classification": cls_info["classification"],
                "badge": cls_info["badge"],
            })
            continue

        # 2. Compute Raw Factors for Feasible Server
        spec = REGIONAL_SUSTAINABILITY_SPECS[reg]
        duration_hr = w_req["duration_sec"] / 3600.0

        # A. Cost
        cost_usd = round(spec["hourly_cost_usd"] * duration_hr, 6)

        # B. Power & Energy (SPECpower Model)
        added_load_pct = (w_req["cpu_cores"] / phy["cpu_cores"]) * 100.0
        post_cpu_pct = min(100.0, cur["cpu_usage_pct"] + added_load_pct)
        u_post = post_cpu_pct / 100.0
        p_idle = spec["idle_power_w"]
        p_max = spec["max_power_w"]
        power_w = p_idle + (p_max - p_idle) * (u_post ** 0.75)
        energy_kwh = round((power_w * spec["pue"] * duration_hr) / 1000.0, 6)

        # C. Carbon Emissions
        carbon_kg = round(energy_kwh * spec["carbon_intensity_kg_kwh"], 6)
        carbon_g = round(carbon_kg * 1000.0, 3)

        # D. Network Latency
        latency_ms = get_network_latency(origin_region, reg)

        # E. Post-Allocation Resource Pressure (Pi_post)
        cpu_used_post = cur["cpu_used_cores"] + w_req["cpu_cores"]
        ram_used_post = cur["ram_used_gb"] + w_req["ram_gb"]
        storage_used_post = cur["storage_used_gb"] + w_req["storage_gb"]
        net_used_post = cur["network_used_total_mbps"] + w_req["network_mbps"]

        pi_cpu = cpu_used_post / safe["cpu_limit_cores"] if safe["cpu_limit_cores"] > 0 else 1.0
        pi_ram = ram_used_post / safe["ram_limit_gb"] if safe["ram_limit_gb"] > 0 else 1.0
        pi_storage = storage_used_post / safe["storage_limit_gb"] if safe["storage_limit_gb"] > 0 else 1.0
        pi_net = net_used_post / safe["network_limit_mbps"] if safe["network_limit_mbps"] > 0 else 1.0

        pi_post = round(max(pi_cpu, pi_ram, pi_storage, pi_net), 4)

        feasible_candidates.append({
            "region": reg,
            "name": profile["name"],
            "server_id": profile["server_id"],
            "instance_type": profile["instance_type"],
            "location": spec["location"],
            "feasible": True,
            "raw_cost_usd": cost_usd,
            "raw_carbon_g": carbon_g,
            "raw_energy_kwh": energy_kwh,
            "raw_latency_ms": latency_ms,
            "raw_pressure_pi": pi_post,
            "power_w": round(power_w, 2),
            "current_classification": cls_info["classification"],
            "badge": cls_info["badge"],
            "slots_supported": slots["additional_workloads_supported"],
            "bottleneck_resource": slots["bottleneck_resource"],
            "remaining_after_cores": round(rem["cpu_remaining_cores"] - w_req["cpu_cores"], 3),
            "remaining_after_ram_gb": round(rem["ram_remaining_gb"] - w_req["ram_gb"], 3),
        })

    # 3. Normalization & Weighted Scoring
    if feasible_candidates:
        costs = [c["raw_cost_usd"] for c in feasible_candidates]
        carbons = [c["raw_carbon_g"] for c in feasible_candidates]
        latencies = [c["raw_latency_ms"] for c in feasible_candidates]
        pressures = [c["raw_pressure_pi"] for c in feasible_candidates]

        norm_costs = _normalize(costs)
        norm_carbons = _normalize(carbons)
        norm_latencies = _normalize(latencies)
        norm_pressures = _normalize(pressures)

        for i, c in enumerate(feasible_candidates):
            nc = norm_costs[i]
            n_carb = norm_carbons[i]
            nl = norm_latencies[i]
            np_val = norm_pressures[i]

            composite_score = round(
                (w_cost * nc) +
                (w_carbon * n_carb) +
                (w_latency * nl) +
                (w_pressure * np_val),
                4
            )

            c["normalized_factors"] = {
                "norm_cost": nc,
                "norm_carbon": n_carb,
                "norm_latency": nl,
                "norm_pressure": np_val,
            }
            c["composite_score"] = composite_score

        # Sort: Lowest score is optimal
        feasible_candidates.sort(key=lambda x: x["composite_score"])
        winner = feasible_candidates[0]
    else:
        winner = None

    return {
        "status": "success" if winner else "rejected_no_capacity",
        "workload_demand": w_req,
        "origin_region": origin_region,
        "weights_used": {
            "w_cost": w_cost,
            "w_carbon": w_carbon,
            "w_latency": w_latency,
            "w_pressure": w_pressure,
        },
        "selected_destination": winner,
        "allocation_rationale": (
            f"Selected {winner['name']} in {winner['location']} ({winner['region']}) with lowest score "
            f"({winner['composite_score']:.4f}). Carbon: {winner['raw_carbon_g']}g | "
            f"Latency: {winner['raw_latency_ms']}ms | Power: {winner['power_w']}W | "
            f"Post-Allocation Pressure Pi: {winner['raw_pressure_pi']*100:.1f}%."
        ) if winner else "All servers are overloaded or do not have sufficient capacity to admit this workload.",
        "feasible_candidates": feasible_candidates,
        "infeasible_candidates": infeasible_candidates,
        "total_evaluated": len(DEFAULT_SERVER_PROFILES),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
