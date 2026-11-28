"""
Phase 2 — Capacity Calculation Engine (capacity_calculator.py)
==============================================================
Calculates physical capacities, safe operating thresholds, current utilization,
remaining safe capacity, and maximum supported workload slots (N_max).

Formulas:
  - CPU_limit = CPU_total * Threshold_CPU / 100
  - RAM_limit = RAM_total * Threshold_RAM / 100
  - Storage_limit = Storage_total * Threshold_Storage / 100
  - Network_limit = Network_total * Threshold_Network / 100

  - Remaining = max(0.0, Safe_Limit - Used)

  - Homogeneous Workload Slots:
    N_CPU = floor(CPU_remaining / CPU_required)
    N_RAM = floor(RAM_remaining / RAM_required)
    N_Storage = floor(Storage_remaining / Storage_required)
    N_Network = floor(Network_remaining / Network_required)
    N_max = min(N_CPU, N_RAM, N_Storage, N_Network)
"""

import math
from typing import Dict, Any, Optional

DEFAULT_SAFE_THRESHOLDS = {
    "cpu": 80.0,       # 80% Green Utilization Cap
    "ram": 85.0,       # 85% Safe Memory Cap
    "storage": 85.0,   # 85% Safe Disk Cap
    "network": 80.0,   # 80% Safe Bandwidth Cap
}

# Standard hardware capacities for the 4 AWS EC2 regions
DEFAULT_SERVER_PROFILES = {
    "ap-south-1": {
        "server_id": "i-01f1e67c6e1719f60",
        "name": "Mumbai-Server-01",
        "region": "ap-south-1",
        "instance_type": "t3.micro",
        "cpu_cores": 2.0,
        "ram_total_gb": 1.0,
        "storage_total_gb": 30.0,
        "network_capacity_mbps": 1000.0,
    },
    "ap-south-2": {
        "server_id": "i-07cd48c11a85f8c78",
        "name": "Hyderabad-Router-01",
        "region": "ap-south-2",
        "instance_type": "t3.micro",
        "cpu_cores": 2.0,
        "ram_total_gb": 1.0,
        "storage_total_gb": 30.0,
        "network_capacity_mbps": 1000.0,
    },
    "eu-central-1": {
        "server_id": "i-05d29a9481e8a30c4",
        "name": "Frankfurt-Server-01",
        "region": "eu-central-1",
        "instance_type": "t3.micro",
        "cpu_cores": 2.0,
        "ram_total_gb": 1.0,
        "storage_total_gb": 30.0,
        "network_capacity_mbps": 1000.0,
    },
    "ap-northeast-1": {
        "server_id": "i-0db4be9413297c018",
        "name": "Tokyo-Server-01",
        "region": "ap-northeast-1",
        "instance_type": "t4g.micro",
        "cpu_cores": 2.0,
        "ram_total_gb": 1.0,
        "storage_total_gb": 30.0,
        "network_capacity_mbps": 1000.0,
    },
}


def calculate_capacity(
    server_profile: Dict[str, Any],
    metrics: Dict[str, Any],
    thresholds: Optional[Dict[str, float]] = None
) -> Dict[str, Any]:
    """
    Calculate physical capacity, safe limits, current utilization, and remaining safe capacity.
    """
    thresh = thresholds or DEFAULT_SAFE_THRESHOLDS
    t_cpu = float(thresh.get("cpu", 80.0))
    t_ram = float(thresh.get("ram", 85.0))
    t_storage = float(thresh.get("storage", 85.0))
    t_net = float(thresh.get("network", 80.0))

    # 1. Physical Capacities
    cpu_total = float(server_profile.get("cpu_cores", 2.0))
    ram_total = float(server_profile.get("ram_total_gb", 1.0))
    storage_total = float(server_profile.get("storage_total_gb", 30.0))
    network_total = float(server_profile.get("network_capacity_mbps", 1000.0))

    # 2. Current Usage
    cpu_pct = float(metrics.get("cpu_usage", 0.0))
    cpu_used = round(cpu_total * (cpu_pct / 100.0), 3)

    # Use actual RAM GB if provided; else derive from percentage
    if "ram_used_gb" in metrics and metrics["ram_used_gb"] is not None:
        ram_used = min(ram_total, float(metrics["ram_used_gb"]))
    else:
        ram_pct = float(metrics.get("ram_usage", 0.0))
        ram_used = round(ram_total * (ram_pct / 100.0), 3)

    # Use actual Storage GB if provided; else derive from percentage
    if "storage_used_gb" in metrics and metrics["storage_used_gb"] is not None:
        storage_used = min(storage_total, float(metrics["storage_used_gb"]))
    else:
        storage_pct = float(metrics.get("storage_usage", 0.0))
        storage_used = round(storage_total * (storage_pct / 100.0), 3)

    # Network throughput (sum of in and out Mbps)
    net_in = float(metrics.get("network_in_mbps", 0.0))
    net_out = float(metrics.get("network_out_mbps", 0.0))
    network_used = round(net_in + net_out, 3)

    # 3. Maximum Safe Operating Limits
    cpu_limit = round(cpu_total * (t_cpu / 100.0), 3)
    ram_limit = round(ram_total * (t_ram / 100.0), 3)
    storage_limit = round(storage_total * (t_storage / 100.0), 3)
    network_limit = round(network_total * (t_net / 100.0), 3)

    # 4. Remaining Safe Margins (Cap - Used)
    cpu_remaining = round(max(0.0, cpu_limit - cpu_used), 3)
    ram_remaining = round(max(0.0, ram_limit - ram_used), 3)
    storage_remaining = round(max(0.0, storage_limit - storage_used), 3)
    network_remaining = round(max(0.0, network_limit - network_used), 3)

    # 5. Effective Utilization Percentage Relative to Safe Limit
    cpu_pressure = round((cpu_used / cpu_limit) if cpu_limit > 0 else 1.0, 4)
    ram_pressure = round((ram_used / ram_limit) if ram_limit > 0 else 1.0, 4)
    storage_pressure = round((storage_used / storage_limit) if storage_limit > 0 else 1.0, 4)
    network_pressure = round((network_used / network_limit) if network_limit > 0 else 1.0, 4)

    return {
        "server_id": server_profile.get("server_id"),
        "name": server_profile.get("name"),
        "region": server_profile.get("region"),
        "instance_type": server_profile.get("instance_type", "t3.micro"),
        "physical_capacity": {
            "cpu_cores": cpu_total,
            "ram_gb": ram_total,
            "storage_gb": storage_total,
            "network_mbps": network_total,
        },
        "safe_limits": {
            "thresholds_pct": {"cpu": t_cpu, "ram": t_ram, "storage": t_storage, "network": t_net},
            "cpu_limit_cores": cpu_limit,
            "ram_limit_gb": ram_limit,
            "storage_limit_gb": storage_limit,
            "network_limit_mbps": network_limit,
        },
        "current_usage": {
            "cpu_used_cores": cpu_used,
            "cpu_usage_pct": cpu_pct,
            "ram_used_gb": ram_used,
            "ram_usage_pct": round((ram_used / ram_total) * 100.0, 2) if ram_total > 0 else 0.0,
            "storage_used_gb": storage_used,
            "storage_usage_pct": round((storage_used / storage_total) * 100.0, 2) if storage_total > 0 else 0.0,
            "network_in_mbps": net_in,
            "network_out_mbps": net_out,
            "network_used_total_mbps": network_used,
            "network_usage_pct": round((network_used / network_total) * 100.0, 2) if network_total > 0 else 0.0,
        },
        "remaining_safe_capacity": {
            "cpu_remaining_cores": cpu_remaining,
            "ram_remaining_gb": ram_remaining,
            "storage_remaining_gb": storage_remaining,
            "network_remaining_mbps": network_remaining,
        },
        "resource_pressure_ratios": {
            "cpu": cpu_pressure,
            "ram": ram_pressure,
            "storage": storage_pressure,
            "network": network_pressure,
        }
    }


def calculate_workload_slots(
    capacity_data: Dict[str, Any],
    workload_req: Dict[str, float]
) -> Dict[str, Any]:
    """
    Calculate maximum additional homogeneous workloads (N_max) supported by server
    and identify the constraining bottleneck resource.

    Formula:
      N_CPU = floor(CPU_remaining / CPU_required)
      N_RAM = floor(RAM_remaining / RAM_required)
      N_Storage = floor(Storage_remaining / Storage_required)
      N_Network = floor(Network_remaining / Network_required)
      N_max = min(N_CPU, N_RAM, N_Storage, N_Network)
    """
    rem = capacity_data["remaining_safe_capacity"]

    req_cpu = max(0.001, float(workload_req.get("cpu_cores", 0.5)))
    req_ram = max(0.001, float(workload_req.get("ram_gb", 0.25)))
    req_storage = max(0.001, float(workload_req.get("storage_gb", 1.0)))
    req_network = max(0.001, float(workload_req.get("network_mbps", 5.0)))

    n_cpu = math.floor(rem["cpu_remaining_cores"] / req_cpu)
    n_ram = math.floor(rem["ram_remaining_gb"] / req_ram)
    n_storage = math.floor(rem["storage_remaining_gb"] / req_storage)
    n_network = math.floor(rem["network_remaining_mbps"] / req_network)

    slots_by_resource = {
        "CPU": max(0, n_cpu),
        "RAM": max(0, n_ram),
        "Storage": max(0, n_storage),
        "Network": max(0, n_network),
    }

    # Find the limiting bottleneck
    bottleneck_resource = min(slots_by_resource.keys(), key=lambda k: slots_by_resource[k])
    n_max = slots_by_resource[bottleneck_resource]
    can_admit = (n_max >= 1)

    return {
        "server_id": capacity_data.get("server_id"),
        "region": capacity_data.get("region"),
        "can_admit_workload": can_admit,
        "additional_workloads_supported": n_max,
        "bottleneck_resource": bottleneck_resource,
        "slots_breakdown": slots_by_resource,
        "workload_demand": {
            "cpu_cores": req_cpu,
            "ram_gb": req_ram,
            "storage_gb": req_storage,
            "network_mbps": req_network,
        },
    }
