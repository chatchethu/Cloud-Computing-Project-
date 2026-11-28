"""
Energy Module — Linear Power Model
===================================
Models server power consumption using the well-established linear model:

    P(u) = P_idle + (P_max - P_idle) * u

where u ∈ [0, 1] is CPU utilization fraction.

Reference: Barroso & Hölzle (2007), "The Case for Energy-Proportional Computing"
"""

from dataclasses import dataclass


@dataclass
class EnergyResult:
    power_watts: float          # Instantaneous power draw (W)
    energy_kwh: float           # Energy for a given duration (kWh)
    pue_adjusted_kwh: float     # Energy including data center overhead (kWh)
    utilization_fraction: float # CPU utilization used in calculation


def compute_power(
    idle_power: float,
    max_power: float,
    cpu_utilization_percent: float,
) -> float:
    """
    Compute instantaneous server power in Watts using the linear model.

    Args:
        idle_power: Power at 0% CPU utilization (Watts)
        max_power:  Power at 100% CPU utilization (Watts)
        cpu_utilization_percent: Current CPU utilization (0–100)

    Returns:
        Power draw in Watts
    """
    u = max(0.0, min(1.0, cpu_utilization_percent / 100.0))
    return idle_power + (max_power - idle_power) * u


def compute_energy(
    idle_power: float,
    max_power: float,
    cpu_utilization_percent: float,
    duration_hours: float,
    pue: float = 1.5,
) -> EnergyResult:
    """
    Compute energy consumption for a workload placed on a server.

    Args:
        idle_power: Watts at 0% utilization
        max_power: Watts at 100% utilization
        cpu_utilization_percent: CPU utilization when workload is running (0–100)
        duration_hours: Duration the workload runs (hours)
        pue: Power Usage Effectiveness of the data center

    Returns:
        EnergyResult with power, raw energy, and PUE-adjusted energy
    """
    u = max(0.0, min(1.0, cpu_utilization_percent / 100.0))
    power_w = compute_power(idle_power, max_power, cpu_utilization_percent)
    energy_kwh = (power_w * duration_hours) / 1000.0
    pue_adjusted_kwh = energy_kwh * pue

    return EnergyResult(
        power_watts=power_w,
        energy_kwh=energy_kwh,
        pue_adjusted_kwh=pue_adjusted_kwh,
        utilization_fraction=u,
    )


def estimate_workload_utilization(
    workload_cpu: float,
    server_cpu_capacity: float,
    current_utilization_percent: float = 0.0,
) -> float:
    """
    Estimate new CPU utilization after placing a workload on a server.

    Args:
        workload_cpu: vCores required by the workload
        server_cpu_capacity: Total vCores on the server
        current_utilization_percent: Current CPU utilization (0–100)

    Returns:
        Projected CPU utilization percent (0–100) after placement
    """
    current_load = (current_utilization_percent / 100.0) * server_cpu_capacity
    new_load = current_load + workload_cpu
    new_utilization = (new_load / server_cpu_capacity) * 100.0
    return min(100.0, new_utilization)
