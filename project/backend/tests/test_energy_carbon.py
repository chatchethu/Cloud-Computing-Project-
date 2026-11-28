"""Tests for the energy model and carbon calculator."""

import pytest
from app.energy.model import compute_power, compute_energy, estimate_workload_utilization
from app.carbon.calculator import (
    compute_carbon_emissions, get_carbon_intensity,
    carbon_savings_vs_baseline, rank_regions_by_carbon,
    STATIC_CARBON_INTENSITY,
)


class TestEnergyModel:

    def test_power_at_zero_utilization_equals_idle(self):
        assert compute_power(100.0, 400.0, 0.0) == pytest.approx(100.0)

    def test_power_at_full_utilization_equals_max(self):
        assert compute_power(100.0, 400.0, 100.0) == pytest.approx(400.0)

    def test_power_at_50_percent_is_midpoint(self):
        assert compute_power(100.0, 400.0, 50.0) == pytest.approx(250.0)

    def test_power_clamps_below_zero(self):
        assert compute_power(100.0, 400.0, -10.0) == pytest.approx(100.0)

    def test_power_clamps_above_100(self):
        assert compute_power(100.0, 400.0, 120.0) == pytest.approx(400.0)

    def test_energy_kwh_positive(self):
        result = compute_energy(100.0, 400.0, 50.0, duration_hours=1.0, pue=1.5)
        assert result.energy_kwh > 0

    def test_pue_multiplies_energy(self):
        r1 = compute_energy(100.0, 400.0, 50.0, 1.0, pue=1.0)
        r2 = compute_energy(100.0, 400.0, 50.0, 1.0, pue=2.0)
        assert r2.pue_adjusted_kwh == pytest.approx(r1.pue_adjusted_kwh * 2.0)

    def test_workload_utilization_increases(self):
        new_util = estimate_workload_utilization(
            workload_cpu=4, server_cpu_capacity=32, current_utilization_percent=20
        )
        assert new_util > 20

    def test_workload_utilization_caps_at_100(self):
        new_util = estimate_workload_utilization(
            workload_cpu=100, server_cpu_capacity=32, current_utilization_percent=90
        )
        assert new_util == 100.0


class TestCarbonCalculator:

    def test_static_intensity_mumbai_high(self):
        ci = get_carbon_intensity("ap-south-1")
        assert ci > 500, "India grid should be high-carbon"

    def test_static_intensity_belgium_low(self):
        ci = get_carbon_intensity("europe-west1")
        assert ci < 100, "Belgium (nuclear) should be low-carbon"

    def test_live_intensity_takes_priority(self):
        ci = get_carbon_intensity("ap-south-1", live_intensity=50.0)
        assert ci == 50.0

    def test_unknown_region_returns_default(self):
        ci = get_carbon_intensity("unknown-region-xyz")
        assert ci == STATIC_CARBON_INTENSITY["default"]

    def test_carbon_emissions_proportional_to_energy(self):
        e1 = compute_carbon_emissions(1.0, "ap-south-1")
        e2 = compute_carbon_emissions(2.0, "ap-south-1")
        assert e2 == pytest.approx(e1 * 2.0)

    def test_rank_regions_ascending(self):
        regions = ["ap-south-1", "europe-west1", "ca-central-1"]
        ranked = rank_regions_by_carbon(regions)
        intensities = [r["carbon_intensity_gco2_kwh"] for r in ranked]
        assert intensities == sorted(intensities)

    def test_carbon_savings_calculation(self):
        savings = carbon_savings_vs_baseline(500.0, 1000.0)
        assert savings["absolute_savings_gco2e"] == pytest.approx(500.0)
        assert savings["percentage_reduction"] == pytest.approx(50.0)
