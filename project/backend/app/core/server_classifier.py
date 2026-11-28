"""
Phase 2 — Automatic Server Classifier (server_classifier.py)
=============================================================
Classifies cloud servers into UNDERUTILIZED, BALANCED, HIGH_UTILIZATION, or OVERLOADED
using both explicit resource ceiling checks and the normalized capacity pressure score (Pi).

Formulas:
  P_i = max(
      CPU_used / CPU_limit,
      RAM_used / RAM_limit,
      Storage_used / Storage_limit,
      Network_used / Network_limit
  )

Scale Interpretation:
  - P_i < 0.375: Very low resource usage -> UNDERUTILIZED (candidate for 0W Eco-Sleep)
  - 0.375 <= P_i < 0.875: Normal operating zone -> BALANCED
  - 0.875 <= P_i <= 1.000: Warning zone -> HIGH_UTILIZATION (approaching safe limit)
  - P_i > 1.000: Safety constraint breached -> OVERLOADED (rejects new workloads / triggers migration)
"""

from typing import Dict, Any, Tuple


class ServerClassification:
    UNDERUTILIZED = "UNDERUTILIZED"
    BALANCED = "BALANCED"
    HIGH_UTILIZATION = "HIGH_UTILIZATION"
    OVERLOADED = "OVERLOADED"


def calculate_pressure_score(capacity_data: Dict[str, Any]) -> Tuple[float, str, Dict[str, float]]:
    """
    Calculate the normalized capacity pressure score (Pi) across all 4 resource dimensions.
    Returns: (Pi, bottleneck_dimension, detailed_ratios)
    """
    ratios = capacity_data.get("resource_pressure_ratios", {})

    cpu_p = float(ratios.get("cpu", 0.0))
    ram_p = float(ratios.get("ram", 0.0))
    storage_p = float(ratios.get("storage", 0.0))
    net_p = float(ratios.get("network", 0.0))

    pressure_map = {
        "CPU": cpu_p,
        "RAM": ram_p,
        "Storage": storage_p,
        "Network": net_p,
    }

    # Bottleneck is the dimension exerting maximum pressure against its safe limit
    bottleneck_dimension = max(pressure_map.keys(), key=lambda k: pressure_map[k])
    p_i = round(pressure_map[bottleneck_dimension], 4)

    return p_i, bottleneck_dimension, pressure_map


def classify_server(metrics: Dict[str, Any], capacity_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Classify server state based on both direct threshold boundaries and normalized pressure score Pi.
    """
    cpu_pct = float(metrics.get("cpu_usage", 0.0))
    ram_pct = float(metrics.get("ram_usage", 0.0))
    storage_pct = float(metrics.get("storage_usage", 0.0))
    net_in = float(metrics.get("network_in_mbps", 0.0))
    net_out = float(metrics.get("network_out_mbps", 0.0))

    net_total = float(capacity_data.get("physical_capacity", {}).get("network_mbps", 1000.0))
    net_pct = round(((net_in + net_out) / net_total) * 100.0, 2) if net_total > 0 else 0.0

    # 1. Compute Normalized Capacity Pressure Score Pi
    p_i, bottleneck_dim, pressure_map = calculate_pressure_score(capacity_data)

    # 2. Hard threshold checks
    is_hard_overloaded = (
        cpu_pct >= 80.0 or
        ram_pct >= 85.0 or
        storage_pct >= 85.0 or
        net_pct >= 80.0 or
        p_i > 1.0
    )

    is_all_underutilized = (
        cpu_pct < 30.0 and
        ram_pct < 30.0 and
        storage_pct < 30.0 and
        net_pct < 30.0 and
        p_i < 0.375
    )

    if is_hard_overloaded:
        classification = ServerClassification.OVERLOADED
        status_color = "red"
        badge = "🔴 OVERLOADED"
        recommendation = f"Safety cap breached on {bottleneck_dim} (Pressure: {p_i*100:.1f}%). Shed or migrate incoming workloads."
        can_accept_new_workloads = False
    elif p_i >= 0.875:
        classification = ServerClassification.HIGH_UTILIZATION
        status_color = "amber"
        badge = "🟠 HIGH UTILIZATION"
        recommendation = f"Approaching safe limit on {bottleneck_dim} (Pressure: {p_i*100:.1f}%). Limit high-demand batch jobs."
        can_accept_new_workloads = True
    elif is_all_underutilized:
        classification = ServerClassification.UNDERUTILIZED
        status_color = "indigo"
        badge = "💤 UNDERUTILIZED"
        recommendation = "Low resource demand across all dimensions. Eligible for consolidation or 0W Eco-Sleep Standby."
        can_accept_new_workloads = True
    else:
        classification = ServerClassification.BALANCED
        status_color = "emerald"
        badge = "🟢 BALANCED"
        recommendation = f"Healthy operating zone (Pressure: {p_i*100:.1f}%). Ready to receive routine workloads."
        can_accept_new_workloads = True

    return {
        "server_id": capacity_data.get("server_id"),
        "name": capacity_data.get("name"),
        "region": capacity_data.get("region"),
        "classification": classification,
        "badge": badge,
        "status_color": status_color,
        "capacity_pressure_score_pi": p_i,
        "bottleneck_resource": bottleneck_dim,
        "pressure_ratios": pressure_map,
        "can_accept_new_workloads": can_accept_new_workloads,
        "recommendation": recommendation,
        "direct_percentages": {
            "cpu_pct": cpu_pct,
            "ram_pct": ram_pct,
            "storage_pct": storage_pct,
            "network_pct": net_pct,
        }
    }


def classify_fleet(fleet_capacities: Dict[str, Dict[str, Any]], fleet_metrics: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """
    Classify all servers across the multi-region fleet and provide fleet-level aggregate counts.
    """
    classifications: Dict[str, Any] = {}
    counts = {
        ServerClassification.OVERLOADED: 0,
        ServerClassification.HIGH_UTILIZATION: 0,
        ServerClassification.BALANCED: 0,
        ServerClassification.UNDERUTILIZED: 0,
    }

    for reg, cap_data in fleet_capacities.items():
        metrics = fleet_metrics.get(reg, {})
        cls_result = classify_server(metrics, cap_data)
        classifications[reg] = cls_result
        cls_type = cls_result["classification"]
        counts[cls_type] = counts.get(cls_type, 0) + 1

    return {
        "fleet_counts": {
            "total_servers": len(classifications),
            "balanced": counts[ServerClassification.BALANCED],
            "underutilized": counts[ServerClassification.UNDERUTILIZED],
            "high_utilization": counts[ServerClassification.HIGH_UTILIZATION],
            "overloaded": counts[ServerClassification.OVERLOADED],
        },
        "server_classifications": classifications,
    }
