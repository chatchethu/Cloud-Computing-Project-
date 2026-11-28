"""
Phase 7 — Carbon Intelligence Engine
======================================
Implements the core carbon computation and carbon-aware scheduling
intelligence described in Radovanovic et al. (2023).

Core formula:
    CO₂e (gCO₂e) = Energy (kWh) × CarbonIntensity (gCO₂e/kWh)
    CO₂e (kgCO₂e) = CO₂e_grams / 1000

Key capabilities:
  1. calculate()          — Basic carbon from energy + intensity
  2. calculate_for_region() — Looks up static/DB intensity for a region
  3. compare_regions()    — Ranks all 5 regions by carbon (cleanest first)
  4. find_best_window()   — Temporal optimization: finds lowest-carbon hour
                            in the carbon_intensity DB table (RQ2)
  5. carbon_savings()     — Quantifies CO₂e saved by region/time choice (RQ4)
  6. time_shift_savings() — What-if: move from peak to off-peak carbon hour

Reference:
  Radovanovic, A. et al. (2023). "Carbon-Aware Computing for Datacenters."
  IEEE Transactions on Power Systems, 38(2), 1270–1280.
  Key insight: real-time carbon intensity varies 2–10× within the same day.
"""

import logging
import math
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from app.carbon.calculator import (
    STATIC_CARBON_INTENSITY,
    get_carbon_intensity,
    carbon_savings_vs_baseline,
    rank_regions_by_carbon,
)

logger = logging.getLogger(__name__)

# ── Five project regions with their static intensities ────────────────────────
PROJECT_REGIONS = {
    "ap-south-1":    708.0,   # India Mumbai (coal-heavy CEA Baseline v19)
    "ap-south-2":    708.0,   # India Hyderabad (CEA Baseline v19)
    "ap-northeast-1":437.0,   # Japan Tokyo (TEPCO MOE Grid factor)
    "eu-central-1":  311.0,   # Frankfurt (Germany UBA)
    "ap-southeast-1":408.0,   # Singapore
    "europe-west1":   76.0,   # Belgium (nuclear)
    "ca-central-1":   19.0,   # Canada QC (hydro)
}

# Diurnal variation amplitude per region (gCO₂e/kWh peak-to-trough swing)
# Based on typical renewable intermittency patterns
DIURNAL_AMPLITUDE = {
    "ap-south-1":     80.0,   # Solar during day reduces coal dominance
    "ap-south-2":     80.0,
    "ap-northeast-1": 50.0,   # Tokyo peak-to-trough swing
    "eu-central-1":   90.0,   # More solar/wind variability
    "ap-southeast-1": 60.0,
    "europe-west1":   20.0,   # Mostly nuclear — very stable
    "ca-central-1":    5.0,   # Hydro — almost flat
    "default":        50.0,
}

# Peak hour (hour of day when intensity is highest — typically grid demand peak)
PEAK_HOUR = 19.0  # 7 PM — evening peak demand


# ─── Result Dataclasses ────────────────────────────────────────────────────────

@dataclass
class CarbonResult:
    """Output of a single carbon calculation."""
    energy_kwh: float
    carbon_intensity_gco2_kwh: float
    carbon_gco2: float             # = energy × intensity
    carbon_kg: float               # = carbon_gco2 / 1000
    region: str
    hour_of_day: Optional[float]
    source: str
    estimated: bool = True

    def to_api_response(self) -> dict:
        return {
            # ── Spec-mandated ────────────────────────────────────────────────
            "carbon_gco2e":             round(self.carbon_gco2, 4),
            "carbon_kg":                round(self.carbon_kg, 6),
            "carbon_intensity_gco2_kwh":self.carbon_intensity_gco2_kwh,
            "energy_kwh":               self.energy_kwh,
            "estimated":                self.estimated,
            # ── Extended ────────────────────────────────────────────────────
            "region":       self.region,
            "source":       self.source,
            "hour_of_day":  self.hour_of_day,
            "formula": {
                "expression":  "CO₂e = Energy × CarbonIntensity",
                "expanded":    (
                    f"CO₂e = {self.energy_kwh} kWh × "
                    f"{self.carbon_intensity_gco2_kwh} gCO₂e/kWh"
                    f" = {self.carbon_gco2:.4f} gCO₂e"
                    f" = {self.carbon_kg:.6f} kgCO₂e"
                ),
            },
        }


@dataclass
class RegionCarbonRow:
    """Carbon result for one region (used in compare_regions)."""
    region: str
    carbon_intensity_gco2_kwh: float
    carbon_gco2: float
    carbon_kg: float
    vs_worst_saving_gco2: float     # vs highest-carbon region
    vs_worst_saving_pct: float


@dataclass
class BestWindowResult:
    """Result of temporal carbon optimization (find_best_window)."""
    region: str
    energy_kwh: float
    best_hour: float
    best_intensity_gco2_kwh: float
    best_carbon_gco2: float
    worst_hour: float
    worst_intensity_gco2_kwh: float
    worst_carbon_gco2: float
    current_hour: float
    current_intensity_gco2_kwh: float
    current_carbon_gco2: float
    temporal_saving_gco2: float     # best vs worst
    temporal_saving_pct: float
    schedule_now_saving_gco2: float # best vs current
    hourly_profile: list[dict]      # full 24-hour profile


# ─── Carbon Intelligence Engine ───────────────────────────────────────────────

class CarbonIntelligence:
    """
    Phase 7 Carbon Intelligence Module.

    Implements Radovanovic et al. (2023) carbon-aware computing:
    - Spatial awareness: different grids, different carbon
    - Temporal awareness: same grid, different hour, different carbon
    - Combined optimization: best region + best hour

    Usage:
        ci = CarbonIntelligence()
        result = ci.calculate(energy_kwh=0.588, carbon_intensity=320)
        # → carbon_gco2=188.16, carbon_kg=0.18816
    """

    # ── Core Calculation ───────────────────────────────────────────────────────

    def calculate(
        self,
        energy_kwh: float,
        carbon_intensity_gco2_kwh: float,
        region: str = "default",
        hour_of_day: Optional[float] = None,
        source: str = "static",
    ) -> CarbonResult:
        """
        Calculate carbon emissions from energy and intensity.

        Formula: CO₂e (gCO₂e) = energy_kwh × carbon_intensity_gco2_kwh
                 CO₂e (kgCO₂e) = CO₂e_grams / 1000

        Phase 7 spec example:
            energy = 0.588 kWh, intensity = 320 gCO₂e/kWh
            → CO₂e = 0.588 × 320 = 188.16 gCO₂e = 0.18816 kgCO₂e

        Args:
            energy_kwh:                PUE-adjusted facility energy (kWh)
            carbon_intensity_gco2_kwh: Grid intensity (gCO₂e/kWh)
            region:                    Cloud region (stored for provenance)
            hour_of_day:               Hour 0–23.99 (for temporal records)
            source:                    Intensity data source label

        Returns:
            CarbonResult with grams and kilograms CO₂e
        """
        if energy_kwh < 0:
            raise ValueError(f"energy_kwh must be ≥ 0, got {energy_kwh}")
        if carbon_intensity_gco2_kwh < 0:
            raise ValueError(f"carbon_intensity must be ≥ 0, got {carbon_intensity_gco2_kwh}")

        carbon_gco2 = energy_kwh * carbon_intensity_gco2_kwh
        carbon_kg   = carbon_gco2 / 1000.0

        logger.debug(
            f"Carbon: {energy_kwh} kWh × {carbon_intensity_gco2_kwh} "
            f"= {carbon_gco2:.4f} gCO₂e ({region})"
        )

        return CarbonResult(
            energy_kwh=energy_kwh,
            carbon_intensity_gco2_kwh=carbon_intensity_gco2_kwh,
            carbon_gco2=round(carbon_gco2, 4),
            carbon_kg=round(carbon_kg, 6),
            region=region,
            hour_of_day=hour_of_day,
            source=source,
            estimated=True,
        )

    def calculate_for_region(
        self,
        energy_kwh: float,
        region: str,
        hour_of_day: Optional[float] = None,
        live_intensity: Optional[float] = None,
    ) -> CarbonResult:
        """
        Calculate carbon using the static intensity map for a region.

        Optionally accepts a live_intensity override (from Electricity Maps API).
        Falls back to the static annual average if not provided.
        """
        if live_intensity is not None:
            ci = live_intensity
            src = "live_api"
        else:
            # Use hour-adjusted intensity if hour is given
            if hour_of_day is not None:
                ci = self._hourly_intensity(region, hour_of_day)
                src = "db_hourly"
            else:
                ci = get_carbon_intensity(region)
                src = "static"

        return self.calculate(energy_kwh, ci, region, hour_of_day, src)

    # ── Spatial Comparison ────────────────────────────────────────────────────

    def compare_regions(
        self,
        energy_kwh: float,
        hour_of_day: Optional[float] = None,
    ) -> list[RegionCarbonRow]:
        """
        Calculate carbon emissions for the same workload across all 5 project
        regions, sorted cleanest (lowest CO₂e) to dirtiest.

        Directly answers RQ4: trade-off between carbon and cost/region choice.

        Args:
            energy_kwh:   Workload energy (kWh)
            hour_of_day:  If given, use hourly intensity (RQ2 temporal factor)

        Returns:
            List of RegionCarbonRow sorted by carbon_gco2 ascending
        """
        results = []
        for region in PROJECT_REGIONS:
            if hour_of_day is not None:
                ci = self._hourly_intensity(region, hour_of_day)
            else:
                ci = PROJECT_REGIONS[region]
            result = self.calculate(energy_kwh, ci, region, hour_of_day)
            results.append(result)

        results.sort(key=lambda r: r.carbon_gco2)
        worst = results[-1].carbon_gco2

        return [
            RegionCarbonRow(
                region=r.region,
                carbon_intensity_gco2_kwh=r.carbon_intensity_gco2_kwh,
                carbon_gco2=r.carbon_gco2,
                carbon_kg=r.carbon_kg,
                vs_worst_saving_gco2=round(worst - r.carbon_gco2, 4),
                vs_worst_saving_pct=round((worst - r.carbon_gco2) / worst * 100, 2) if worst > 0 else 0.0,
            )
            for r in results
        ]

    def carbon_savings(
        self,
        energy_kwh: float,
        from_region: str,
        to_region: str,
        hour_of_day: Optional[float] = None,
    ) -> dict:
        """
        Calculate how much CO₂e is saved by moving a workload from
        from_region to to_region (e.g., India → Belgium).

        Args:
            energy_kwh:   Workload energy
            from_region:  Source region (high carbon)
            to_region:    Target region (low carbon)

        Returns:
            Dict with saving_gco2, saving_kg, saving_pct, and per-region details
        """
        r_from = self.calculate_for_region(energy_kwh, from_region, hour_of_day)
        r_to   = self.calculate_for_region(energy_kwh, to_region,   hour_of_day)

        saving_gco2 = r_from.carbon_gco2 - r_to.carbon_gco2
        saving_pct  = (saving_gco2 / r_from.carbon_gco2 * 100) if r_from.carbon_gco2 > 0 else 0.0

        return {
            "from_region":              from_region,
            "to_region":                to_region,
            "from_carbon_gco2":         r_from.carbon_gco2,
            "to_carbon_gco2":           r_to.carbon_gco2,
            "from_carbon_intensity":    r_from.carbon_intensity_gco2_kwh,
            "to_carbon_intensity":      r_to.carbon_intensity_gco2_kwh,
            "saving_gco2":              round(saving_gco2, 4),
            "saving_kg":                round(saving_gco2 / 1000, 6),
            "saving_pct":               round(saving_pct, 2),
            "interpretation": (
                f"Running this workload in {to_region} instead of {from_region} "
                f"saves {saving_gco2:.2f} gCO₂e ({saving_pct:.1f}% reduction)."
            ),
        }

    # ── Temporal Optimization (Radovanovic et al.) ────────────────────────────

    def find_best_window(
        self,
        energy_kwh: float,
        region: str,
        db=None,
    ) -> BestWindowResult:
        """
        Find the hour of day with the lowest carbon intensity for scheduling.

        Implements the core idea from Radovanovic et al. (2023):
        "Carbon-aware computing: Shift flexible workloads to times when
        the electricity grid is cleaner."

        Strategy:
          1. If DB session given: query carbon_intensity table for real data
          2. Otherwise: use the analytical diurnal model

        Args:
            energy_kwh: Workload energy (kWh)
            region:     Cloud region
            db:         Optional SQLAlchemy session (queries Phase 3 DB data)

        Returns:
            BestWindowResult with best_hour, worst_hour, savings
        """
        # Build 24-hour intensity profile
        if db is not None:
            profile = self._profile_from_db(region, db)
        else:
            profile = self._profile_analytical(region)

        # Find best and worst hours
        best  = min(profile, key=lambda x: x["carbon_intensity"])
        worst = max(profile, key=lambda x: x["carbon_intensity"])
        now_h = datetime.now(timezone.utc).hour
        current = next(
            (p for p in profile if int(p["hour"]) == now_h),
            profile[now_h % len(profile)]
        )

        best_carbon    = round(energy_kwh * best["carbon_intensity"], 4)
        worst_carbon   = round(energy_kwh * worst["carbon_intensity"], 4)
        current_carbon = round(energy_kwh * current["carbon_intensity"], 4)

        temporal_saving     = round(worst_carbon - best_carbon, 4)
        temporal_saving_pct = round(temporal_saving / worst_carbon * 100, 2) if worst_carbon > 0 else 0.0
        schedule_now_saving = round(current_carbon - best_carbon, 4)

        # Enrich profile with carbon per entry
        for p in profile:
            p["carbon_gco2"] = round(energy_kwh * p["carbon_intensity"], 4)

        return BestWindowResult(
            region=region,
            energy_kwh=energy_kwh,
            best_hour=best["hour"],
            best_intensity_gco2_kwh=best["carbon_intensity"],
            best_carbon_gco2=best_carbon,
            worst_hour=worst["hour"],
            worst_intensity_gco2_kwh=worst["carbon_intensity"],
            worst_carbon_gco2=worst_carbon,
            current_hour=float(now_h),
            current_intensity_gco2_kwh=current["carbon_intensity"],
            current_carbon_gco2=current_carbon,
            temporal_saving_gco2=temporal_saving,
            temporal_saving_pct=temporal_saving_pct,
            schedule_now_saving_gco2=schedule_now_saving,
            hourly_profile=profile,
        )

    # ── Analytical Diurnal Model ───────────────────────────────────────────────

    def _hourly_intensity(self, region: str, hour: float) -> float:
        """
        Compute carbon intensity at a specific hour using the sinusoidal
        diurnal model (same model used to generate the Phase 3 seed data).

        Formula:
            I(h) = I_base + A × sin(π × (h - 4) / 12)

        where:
            I_base = annual average intensity for the region
            A      = diurnal amplitude (peak-to-trough / 2)
            Peak at h=16 (4 PM), trough at h=4 (4 AM)
        """
        i_base = PROJECT_REGIONS.get(region, STATIC_CARBON_INTENSITY.get(region, 475.0))
        amp    = DIURNAL_AMPLITUDE.get(region, DIURNAL_AMPLITUDE["default"]) / 2.0
        # Sinusoidal: peak at 16:00, trough at 04:00
        # sin(pi/2) = 1 -> we want (hour - X)/12 = 0.5 -> hour - X = 6 -> hour = X + 6
        # If peak is 16, X = 10.
        val = i_base + amp * math.sin(math.pi * (hour - 10) / 12)
        return round(max(0.0, val), 2)

    def _profile_analytical(self, region: str) -> list[dict]:
        """Build 24-hour analytical intensity profile."""
        return [
            {"hour": float(h), "carbon_intensity": self._hourly_intensity(region, float(h))}
            for h in range(24)
        ]

    def _profile_from_db(self, region: str, db) -> list[dict]:
        """
        Query the Phase 3 carbon_intensity table for real hourly data.
        Falls back to analytical if no DB rows found.
        """
        try:
            from app.models.carbon_intensity import CarbonIntensity
            rows = (
                db.query(CarbonIntensity)
                .filter(CarbonIntensity.region == region)
                .order_by(CarbonIntensity.timestamp.asc())
                .limit(48)          # last ~2 days of hourly data
                .all()
            )
            if not rows:
                return self._profile_analytical(region)

            # Group by hour, average intensity per hour slot
            hourly: dict[int, list[float]] = {}
            for r in rows:
                try:
                    h = int(r.timestamp[11:13])  # "2026-10-02T14:00:..." → 14
                    hourly.setdefault(h, []).append(r.carbon_gco2_per_kwh)
                except Exception:
                    continue

            if len(hourly) < 12:
                return self._profile_analytical(region)

            profile = [
                {
                    "hour": float(h),
                    "carbon_intensity": round(sum(vals) / len(vals), 2),
                }
                for h, vals in sorted(hourly.items())
            ]
            return profile

        except Exception as exc:
            logger.warning(f"DB profile query failed for {region}: {exc} — using analytical")
            return self._profile_analytical(region)

    # ── Combined Optimizer ─────────────────────────────────────────────────────

    def optimal_placement(
        self,
        energy_kwh: float,
        db=None,
    ) -> dict:
        """
        Find the globally optimal (region, hour) combination for minimum carbon.

        Evaluates all 5 regions × 24 hours = 120 combinations.
        Returns the winner plus the full ranking.

        This is the core decision logic that feeds the multi-objective optimizer
        in Phase 9 (carbon_weight=1.0 mode).
        """
        candidates = []
        for region in PROJECT_REGIONS:
            profile = self._profile_analytical(region)
            for entry in profile:
                ci   = entry["carbon_intensity"]
                co2  = energy_kwh * ci
                candidates.append({
                    "region":             region,
                    "hour":               entry["hour"],
                    "carbon_intensity":   ci,
                    "carbon_gco2":        round(co2, 4),
                    "carbon_kg":          round(co2 / 1000, 6),
                })

        candidates.sort(key=lambda x: x["carbon_gco2"])
        best  = candidates[0]
        worst = candidates[-1]
        max_saving = round(worst["carbon_gco2"] - best["carbon_gco2"], 4)

        return {
            "optimal_region":         best["region"],
            "optimal_hour":           best["hour"],
            "optimal_carbon_gco2":    best["carbon_gco2"],
            "optimal_carbon_kg":      best["carbon_kg"],
            "worst_region":           worst["region"],
            "worst_hour":             worst["hour"],
            "worst_carbon_gco2":      worst["carbon_gco2"],
            "max_possible_saving_gco2": max_saving,
            "max_possible_saving_pct":  round(max_saving / worst["carbon_gco2"] * 100, 2),
            "top_5": candidates[:5],
        }


# ─── DB persistence helper ─────────────────────────────────────────────────────

def save_carbon_estimate(
    db,
    result: CarbonResult,
    workload_id: str = None,
    server_id: str = None,
    temporal_optimized: bool = False,
    best_hour: float = None,
    potential_saving_gco2: float = None,
    potential_saving_pct: float = None,
):
    """Persist a CarbonResult to the carbon_estimates table."""
    from app.models.carbon_estimate import CarbonEstimate
    now = datetime.now(timezone.utc).isoformat()
    record = CarbonEstimate(
        id=str(uuid.uuid4()),
        workload_id=workload_id,
        server_id=server_id,
        energy_kwh=result.energy_kwh,
        carbon_intensity_gco2_kwh=result.carbon_intensity_gco2_kwh,
        region=result.region,
        hour_of_day=result.hour_of_day,
        carbon_gco2=result.carbon_gco2,
        carbon_kg=result.carbon_kg,
        temporal_optimized=temporal_optimized,
        best_hour=best_hour,
        potential_saving_gco2=potential_saving_gco2,
        potential_saving_pct=potential_saving_pct,
        estimated=result.estimated,
        source=result.source,
        created_at=now,
        updated_at=now,
    )
    db.add(record)
    return record
