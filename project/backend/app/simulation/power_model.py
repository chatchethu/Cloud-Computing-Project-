"""
Phase 4 — Server Power Model
==============================
Implements the linear power model from Barroso & Hölzle (2007):

    P(u) = P_idle + (P_max - P_idle) × u

where u ∈ [0.0, 1.0] is CPU utilization fraction.

This model is:
  - Transparent: the formula is auditable and easy to defend in a paper
  - Well-cited: used in hundreds of energy-aware cloud computing papers
  - Accurate enough: within ~3% of SPEC Power measurements for most servers

Key properties:
  - u = 0.0  →  P = P_idle  (server is ON but doing nothing)
  - u = 1.0  →  P = P_max   (server is fully loaded)
  - Linear between idle and max

PUE adjustment:
    P_datacenter(u) = P(u) × PUE

    where PUE (Power Usage Effectiveness) ≥ 1.0 accounts for
    cooling, power distribution, lighting, and UPS overhead.
    World-class: PUE = 1.1.  Industry average: PUE ≈ 1.5.
"""

from dataclasses import dataclass
from typing import Optional


# ─── Data Classes ─────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class PowerReading:
    utilization_percent: float   # 0–100
    utilization_fraction: float  # 0.0–1.0
    server_power_w: float        # IT equipment power (Watts)
    datacenter_power_w: float    # After PUE adjustment (Watts)
    energy_per_hour_kwh: float   # kWh per hour of operation
    pue: float


@dataclass(frozen=True)
class EnergyResult:
    runtime_hours: float
    utilization_percent: float
    raw_energy_kwh: float        # IT equipment only
    pue_adjusted_kwh: float      # Including datacenter overhead
    pue: float


# ─── Core Power Model ─────────────────────────────────────────────────────────

def compute_power(
    idle_power_w: float,
    max_power_w: float,
    utilization_percent: float,
    pue: float = 1.0,
) -> PowerReading:
    """
    Compute server power at a given utilization.

    Formula:  P(u) = P_idle + (P_max - P_idle) × u

    Args:
        idle_power_w:        Power at 0% load (Watts)
        max_power_w:         Power at 100% load (Watts)
        utilization_percent: CPU utilization (0–100)
        pue:                 Power Usage Effectiveness (≥ 1.0)

    Returns:
        PowerReading with raw and PUE-adjusted values

    Examples:
        P_idle=120, P_max=300, u=0%    → server_power=120 W
        P_idle=120, P_max=300, u=50%   → server_power=210 W
        P_idle=120, P_max=300, u=100%  → server_power=300 W
    """
    # Clamp utilization to [0, 100]
    u_pct = max(0.0, min(100.0, utilization_percent))
    u = u_pct / 100.0

    # Linear interpolation between idle and max
    server_power_w = idle_power_w + (max_power_w - idle_power_w) * u

    # PUE adjustment covers cooling, UPS, lighting overhead
    datacenter_power_w = server_power_w * pue

    # Energy per hour = Power × time / 1000 (convert W to kW)
    energy_per_hour_kwh = datacenter_power_w / 1000.0

    return PowerReading(
        utilization_percent=u_pct,
        utilization_fraction=u,
        server_power_w=round(server_power_w, 3),
        datacenter_power_w=round(datacenter_power_w, 3),
        energy_per_hour_kwh=round(energy_per_hour_kwh, 6),
        pue=pue,
    )


def compute_energy(
    idle_power_w: float,
    max_power_w: float,
    utilization_percent: float,
    runtime_hours: float,
    pue: float = 1.5,
) -> EnergyResult:
    """
    Compute total energy consumption for a workload duration.

    Args:
        idle_power_w:        Watts at 0% load
        max_power_w:         Watts at 100% load
        utilization_percent: CPU utilization during workload (0–100)
        runtime_hours:       Duration of workload (hours)
        pue:                 Datacenter Power Usage Effectiveness

    Returns:
        EnergyResult with raw and PUE-adjusted kWh
    """
    reading = compute_power(idle_power_w, max_power_w, utilization_percent, pue=1.0)
    raw_energy_kwh = (reading.server_power_w * runtime_hours) / 1000.0
    pue_adjusted_kwh = raw_energy_kwh * pue

    return EnergyResult(
        runtime_hours=runtime_hours,
        utilization_percent=max(0.0, min(100.0, utilization_percent)),
        raw_energy_kwh=round(raw_energy_kwh, 6),
        pue_adjusted_kwh=round(pue_adjusted_kwh, 6),
        pue=pue,
    )


def compute_carbon_emissions(
    energy_kwh: float,
    carbon_intensity_gco2_kwh: float,
) -> float:
    """
    Compute carbon emissions from energy consumption.

    Formula:  carbon_kg = (energy_kwh × carbon_intensity_gco2_kwh) / 1000

    Args:
        energy_kwh:                PUE-adjusted energy (kWh)
        carbon_intensity_gco2_kwh: Grid intensity (gCO₂e/kWh)

    Returns:
        Carbon emissions in kg CO₂e
    """
    return round((energy_kwh * carbon_intensity_gco2_kwh) / 1000.0, 6)


def energy_proportionality_ratio(
    idle_power_w: float,
    max_power_w: float,
) -> float:
    """
    Compute the energy proportionality ratio of a server.

    A perfectly energy-proportional server has ratio = 1.0 (idle power = 0).
    Most real servers: ratio ≈ 0.5–0.7 (50–70% power even when idle).

    Formula: 1 - (P_idle / P_max)
    """
    return round(1.0 - (idle_power_w / max_power_w), 4)


# ─── Utilization → Power Table (for reporting) ────────────────────────────────

def power_curve(
    idle_power_w: float,
    max_power_w: float,
    pue: float = 1.0,
    steps: int = 11,
) -> list[dict]:
    """
    Generate a power curve table for a server (useful for visualizations).

    Returns:
        List of dicts [{utilization_pct, server_power_w, datacenter_power_w}]
        at evenly spaced utilization points.
    """
    curve = []
    for i in range(steps):
        u_pct = i * (100.0 / (steps - 1))
        reading = compute_power(idle_power_w, max_power_w, u_pct, pue)
        curve.append({
            "utilization_pct": round(u_pct, 1),
            "server_power_w":  reading.server_power_w,
            "datacenter_power_w": reading.datacenter_power_w,
        })
    return curve
