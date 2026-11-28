"""
Phase 4 — Simulated Data Center Manager
=========================================
The SimulatedDataCenter class manages the 50-server fleet defined in fleet.py.

Responsibilities:
  - Maintains current utilization state for each server
  - Generates realistic telemetry (CPU%, RAM%, network%, power) on demand
  - Answers resource availability queries
  - Computes fleet-level aggregate metrics

Utilization patterns:
  - Follows a sinusoidal diurnal pattern (business hours peak)
  - Per-server noise (Gaussian, σ = 8%)
  - Gaussian perturbations represent arriving/completing workloads

This class is intentionally stateless across HTTP requests —
state is persisted to server_telemetry via the seeder.
"""

import math
import random
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from typing import Optional

from app.simulation.fleet import SIMULATED_SERVERS
from app.simulation.power_model import compute_power, compute_energy, PowerReading

# Static carbon intensity (gCO₂e/kWh) by region
CARBON_INTENSITY = {
    "ap-south-1":    708.0,
    "ap-southeast-1":408.0,
    "eu-central-1":  311.0,
    "europe-west1":   76.0,
    "ca-central-1":   19.0,
}

# Electricity price (USD/kWh) by region
ELECTRICITY_PRICE = {
    "ap-south-1":    0.07,
    "ap-southeast-1":0.12,
    "eu-central-1":  0.30,
    "europe-west1":  0.20,
    "ca-central-1":  0.06,
}


@dataclass
class ServerState:
    """Live state of a single simulated server."""
    server_name: str
    tier: str
    region: str
    cpu_capacity: float
    ram_capacity: float
    storage_capacity: float
    network_capacity: float
    idle_power: float
    max_power: float
    pue: float
    status: str = "active"

    # Current utilization (0–100)
    cpu_utilization: float = 0.0
    ram_utilization: float = 0.0
    network_utilization: float = 0.0

    # Derived
    @property
    def power_reading(self) -> PowerReading:
        return compute_power(
            self.idle_power, self.max_power,
            self.cpu_utilization, self.pue
        )

    @property
    def available_cpu(self) -> float:
        return self.cpu_capacity * (1 - self.cpu_utilization / 100)

    @property
    def available_ram(self) -> float:
        return self.ram_capacity * (1 - self.ram_utilization / 100)

    @property
    def carbon_intensity(self) -> float:
        return CARBON_INTENSITY.get(self.region, 475.0)

    @property
    def electricity_price(self) -> float:
        return ELECTRICITY_PRICE.get(self.region, 0.10)

    def to_dict(self) -> dict:
        pr = self.power_reading
        return {
            "server_name":          self.server_name,
            "tier":                 self.tier,
            "region":               self.region,
            "cpu_capacity":         self.cpu_capacity,
            "ram_capacity":         self.ram_capacity,
            "storage_capacity":     self.storage_capacity,
            "network_capacity":     self.network_capacity,
            "idle_power":           self.idle_power,
            "max_power":            self.max_power,
            "pue":                  self.pue,
            "cpu_utilization":      round(self.cpu_utilization, 2),
            "ram_utilization":      round(self.ram_utilization, 2),
            "network_utilization":  round(self.network_utilization, 2),
            "power_watts":          pr.datacenter_power_w,
            "available_cpu":        round(self.available_cpu, 2),
            "available_ram":        round(self.available_ram, 2),
            "carbon_intensity_gco2_kwh": self.carbon_intensity,
            "electricity_price_usd_kwh": self.electricity_price,
        }


class SimulatedDataCenter:
    """
    Manages the 50-server simulated fleet.

    Usage:
        dc = SimulatedDataCenter(seed=42)
        snapshot = dc.snapshot()         # current utilization state
        dc.tick(hours=1)                 # advance time by 1 hour
        available = dc.available_servers(cpu_req=8, ram_req=16)
    """

    def __init__(self, seed: int = 42):
        self._rng = random.Random(seed)
        self._servers: list[ServerState] = [
            ServerState(**{k: v for k, v in s.items() if k != "tier"},
                       tier=s["tier"])
            for s in SIMULATED_SERVERS
        ]
        # Set initial utilization based on a midday snapshot
        self._set_utilization(hour_of_day=12.0)

    # ── Utilization Engine ─────────────────────────────────────────────────

    def _diurnal_base_utilization(self, hour_of_day: float) -> float:
        """
        Sinusoidal diurnal pattern: peak at 14:00 (~65%), trough at 04:00 (~15%).
        Formula: base = 40 + 25 × sin(π × (hour - 4) / 10)  clamped [10, 85]
        """
        base = 40 + 25 * math.sin(math.pi * max(0, hour_of_day - 4) / 10)
        return max(10.0, min(85.0, base))

    def _set_utilization(self, hour_of_day: float = 12.0) -> None:
        """Set all server utilizations based on hour of day with per-server noise."""
        base = self._diurnal_base_utilization(hour_of_day)
        for sv in self._servers:
            noise = self._rng.gauss(0, 8)
            cpu = max(5.0, min(92.0, base + noise))
            # RAM tracks CPU with a lag and additional noise
            ram = max(5.0, min(90.0, cpu * 0.75 + self._rng.gauss(0, 5)))
            # Network is sparse
            net = max(0.0, min(60.0, cpu * 0.2 + self._rng.gauss(0, 4)))
            sv.cpu_utilization = round(cpu, 2)
            sv.ram_utilization = round(ram, 2)
            sv.network_utilization = round(net, 2)

    def tick(self, hours: float = 1.0) -> None:
        """Advance the simulation by `hours` and update all utilizations."""
        now = datetime.now(timezone.utc)
        future = now + timedelta(hours=hours)
        hour_of_day = future.hour + future.minute / 60.0
        self._set_utilization(hour_of_day)

    # ── Query Interface ────────────────────────────────────────────────────

    def snapshot(self) -> list[dict]:
        """Return current state of all 50 servers."""
        return [sv.to_dict() for sv in self._servers]

    def get_server(self, server_name: str) -> Optional[ServerState]:
        for sv in self._servers:
            if sv.server_name == server_name:
                return sv
        return None

    def available_servers(
        self,
        cpu_req: float,
        ram_req: float,
        storage_req: float = 0.0,
        network_req: float = 0.0,
    ) -> list[ServerState]:
        """Return servers that have enough free capacity for the given requirements."""
        return [
            sv for sv in self._servers
            if (sv.available_cpu >= cpu_req
                and sv.available_ram >= ram_req
                and sv.storage_capacity * 0.8 >= storage_req
                and sv.network_capacity >= network_req)
        ]

    def servers_by_region(self, region: str) -> list[ServerState]:
        return [sv for sv in self._servers if sv.region == region]

    def servers_by_tier(self, tier: str) -> list[ServerState]:
        return [sv for sv in self._servers if sv.tier == tier]

    # ── Fleet-Level Metrics ────────────────────────────────────────────────

    def fleet_summary(self) -> dict:
        """Compute aggregate metrics for the entire 50-server fleet."""
        total_power_w = sum(sv.power_reading.datacenter_power_w for sv in self._servers)
        total_cpu = sum(sv.cpu_capacity for sv in self._servers)
        used_cpu = sum(sv.cpu_capacity * sv.cpu_utilization / 100 for sv in self._servers)
        total_ram = sum(sv.ram_capacity for sv in self._servers)
        used_ram = sum(sv.ram_capacity * sv.ram_utilization / 100 for sv in self._servers)

        # Weighted average carbon intensity
        total_power_it = sum(sv.power_reading.server_power_w for sv in self._servers)
        weighted_ci = (
            sum(sv.power_reading.server_power_w * sv.carbon_intensity for sv in self._servers)
            / total_power_it if total_power_it > 0 else 0
        )

        by_region = {}
        for sv in self._servers:
            r = sv.region
            if r not in by_region:
                by_region[r] = {"count": 0, "power_w": 0, "cpu_used": 0, "cpu_total": 0}
            by_region[r]["count"] += 1
            by_region[r]["power_w"] += sv.power_reading.datacenter_power_w
            by_region[r]["cpu_used"] += sv.cpu_capacity * sv.cpu_utilization / 100
            by_region[r]["cpu_total"] += sv.cpu_capacity

        by_tier = {}
        for sv in self._servers:
            t = sv.tier
            if t not in by_tier:
                by_tier[t] = {"count": 0, "avg_cpu_utilization": 0}
            by_tier[t]["count"] += 1
            by_tier[t]["avg_cpu_utilization"] += sv.cpu_utilization

        for t in by_tier:
            n = by_tier[t]["count"]
            by_tier[t]["avg_cpu_utilization"] = round(
                by_tier[t]["avg_cpu_utilization"] / n, 2
            )

        return {
            "total_servers":           len(self._servers),
            "active_servers":          len(self._servers),
            "total_fleet_power_w":     round(total_power_w, 1),
            "total_fleet_power_kw":    round(total_power_w / 1000, 3),
            "avg_cpu_utilization_pct": round(used_cpu / total_cpu * 100, 2),
            "avg_ram_utilization_pct": round(used_ram / total_ram * 100, 2),
            "total_cpu_capacity":      total_cpu,
            "used_cpu_cores":          round(used_cpu, 1),
            "total_ram_gb":            total_ram,
            "used_ram_gb":             round(used_ram, 1),
            "weighted_carbon_intensity_gco2_kwh": round(weighted_ci, 2),
            "hourly_energy_kwh":       round(total_power_w / 1000, 3),
            "by_region":               by_region,
            "by_tier":                 by_tier,
        }

    def power_breakdown(self) -> list[dict]:
        """Per-server power breakdown table — used for the dashboard table."""
        rows = []
        for sv in self._servers:
            pr = sv.power_reading
            energy_hr = pr.pue * sv.idle_power / 1000  # approximate
            rows.append({
                "server_name":      sv.server_name,
                "tier":             sv.tier,
                "region":           sv.region,
                "cpu_utilization":  sv.cpu_utilization,
                "power_watts":      pr.datacenter_power_w,
                "idle_power_w":     sv.idle_power,
                "max_power_w":      sv.max_power,
                "pue":              sv.pue,
                "carbon_intensity": sv.carbon_intensity,
                "proportionality":  round(1 - sv.idle_power / sv.max_power, 3),
            })
        return sorted(rows, key=lambda x: x["power_watts"], reverse=True)

    def generate_telemetry_batch(
        self, hours: int = 24, interval_minutes: int = 15
    ) -> list[dict]:
        """
        Generate historical telemetry for all servers over the past `hours`.
        Returns a list of telemetry dicts ready for DB insertion.
        """
        intervals = (hours * 60) // interval_minutes
        records = []
        now = datetime.now(timezone.utc)

        for sv in self._servers:
            base_cpu = 30 + (hash(sv.server_name) % 30)  # deterministic per-server base
            for i in range(intervals):
                hours_ago = (intervals - i) * (interval_minutes / 60)
                t = now - timedelta(hours=hours_ago)
                hour_of_day = t.hour + t.minute / 60

                base = self._diurnal_base_utilization(hour_of_day)
                noise = self._rng.gauss(0, 7)
                cpu_u = max(5.0, min(92.0, (base + base_cpu) / 2 + noise))
                ram_u = max(5.0, min(90.0, cpu_u * 0.75 + self._rng.gauss(0, 5)))
                net_u = max(0.0, min(60.0, cpu_u * 0.20 + self._rng.gauss(0, 3)))
                pr = compute_power(sv.idle_power, sv.max_power, cpu_u, sv.pue)
                temp = round(40 + cpu_u * 0.35 + self._rng.gauss(0, 2), 1)

                records.append({
                    "server_name":          sv.server_name,
                    "timestamp":            t.isoformat(),
                    "cpu_utilization":      round(cpu_u, 2),
                    "ram_utilization":      round(ram_u, 2),
                    "network_utilization":  round(net_u, 2),
                    "power_watts":          pr.datacenter_power_w,
                    "temperature":          temp,
                })

        return records


# ── Module-level singleton ─────────────────────────────────────────────────────
_default_dc: Optional[SimulatedDataCenter] = None


def get_datacenter(seed: int = 42) -> SimulatedDataCenter:
    """Return the module-level singleton SimulatedDataCenter."""
    global _default_dc
    if _default_dc is None:
        _default_dc = SimulatedDataCenter(seed=seed)
    return _default_dc
