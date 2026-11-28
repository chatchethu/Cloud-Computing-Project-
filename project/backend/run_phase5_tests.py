"""
Phase 5 — Cost Engine Tests
=============================
Tests for:
  1. Cost formula arithmetic (CPU/RAM/Storage/Network components)
  2. Region multipliers
  3. Edge cases (zero resources, missing region, negative inputs)
  4. Fleet estimation and region comparison
  5. Spec example: 4 cores / 8 GB / 100 GB storage / 2h
  6. estimated=True flag on all engine outputs

No DB, no FastAPI dependencies required.
Run from backend/:
    python run_phase5_tests.py
"""

import sys, os
sys.path.insert(0, os.path.dirname(__file__))

PASS = "\033[92mPASS\033[0m"
FAIL = "\033[91mFAIL\033[0m"
results = []


def run_test(name, fn):
    try:
        fn()
        print(f"  {PASS}  {name}")
        results.append((name, True))
    except AssertionError as e:
        print(f"  {FAIL}  {name}")
        print(f"         → {e}")
        results.append((name, False))
    except Exception as e:
        print(f"  {FAIL}  {name}  [{type(e).__name__}: {e}]")
        results.append((name, False))


from app.cost.engine import CostEngine, DEFAULT_PRICING


# ══════════════════════════════════════════════════════════════════════════════
# 1. Basic Formula Verification
# ══════════════════════════════════════════════════════════════════════════════
print("\n── Cost Formula Arithmetic ──────────────────────────────")

# Engine with default INR pricing, ap-south-1 (multiplier=1.0)
eng = CostEngine.with_defaults()


def t_spec_example():
    """
    Spec example:
      CPU = 4 cores × ₹0.05 = ₹0.20/hr
      RAM = 8 GB × ₹0.01 = ₹0.08/hr
      ComputeCost = (0.20 + 0.08) × 2h = ₹0.56

      StorageCost = 100 GB × ₹0.002/GB-hr × 2h = ₹0.40

      NetworkCost = 1.0 GB × ₹0.001 = ₹0.001 (using default engine network_rate)

      ap-south-1 multiplier = 1.0
      Total ≈ 0.56 + 0.40 + 0.001 = ₹0.961
    """
    bd = eng.estimate(4, 8, 100, 1.0, 2.0, "ap-south-1")
    expected_compute = (4 * 0.05 + 8 * 0.01) * 2.0
    expected_storage = 100 * 0.002 * 2.0
    expected_network = 1.0 * eng.network_rate
    assert abs(bd.compute_cost - expected_compute) < 1e-6, \
        f"compute_cost={bd.compute_cost}, expected {expected_compute}"
    assert abs(bd.storage_cost - expected_storage) < 1e-6, \
        f"storage_cost={bd.storage_cost}, expected {expected_storage}"
    assert abs(bd.network_cost - expected_network) < 1e-6, \
        f"network_cost={bd.network_cost}, expected {expected_network}"
run_test("spec example: 4 cores / 8 GB / 100 GB / 2h → correct components", t_spec_example)


def t_total_is_sum():
    bd = eng.estimate(4, 8, 100, 1.0, 2.0, "ap-south-1")
    expected_total = bd.compute_cost + bd.storage_cost + bd.network_cost
    assert abs(bd.total_cost - expected_total) < 1e-6, \
        f"total_cost={bd.total_cost}, sum={expected_total}"
run_test("total_cost = compute + storage + network", t_total_is_sum)


def t_cpu_component():
    """CPU-only: 2 cores, 0 RAM, 0 storage, 0 network, 1h, ap-south-1"""
    bd = eng.estimate(2, 0, 0, 0, 1.0, "ap-south-1")
    expected = 2 * 0.05 * 1.0   # ₹0.10
    assert abs(bd.compute_cost - expected) < 1e-6
    assert bd.storage_cost == 0.0
    assert bd.network_cost == 0.0
run_test("CPU-only estimate: 2 cores × ₹0.05/hr × 1h = ₹0.10", t_cpu_component)


def t_ram_component():
    """RAM-only: 16 GB, 0 CPU, 0 storage, 0 network, 1h"""
    bd = eng.estimate(0, 16, 0, 0, 1.0, "ap-south-1")
    expected = 16 * 0.01 * 1.0  # ₹0.16
    assert abs(bd.compute_cost - expected) < 1e-6
run_test("RAM-only estimate: 16 GB × ₹0.01/GB-hr × 1h = ₹0.16", t_ram_component)


def t_storage_component():
    """Storage-only: 500 GB, 0 CPU, 0 RAM, 0 network, 3h"""
    bd = eng.estimate(0, 0, 500, 0, 3.0, "ap-south-1")
    expected = 500 * 0.002 * 3.0  # ₹3.00
    assert abs(bd.storage_cost - expected) < 1e-6
run_test("Storage-only: 500 GB × ₹0.002/GB-hr × 3h = ₹3.00", t_storage_component)


def t_network_component():
    """Network-only: 100 GB, 0 CPU/RAM/storage, runtime doesn't affect network"""
    bd = eng.estimate(0, 0, 0, 100, 5.0, "ap-south-1")
    expected = 100 * eng.network_rate
    assert abs(bd.network_cost - expected) < 1e-6
run_test("Network: 100 GB × rate (runtime-independent)", t_network_component)


def t_runtime_scales_compute():
    bd1 = eng.estimate(4, 8, 0, 0, 1.0, "ap-south-1")
    bd2 = eng.estimate(4, 8, 0, 0, 2.0, "ap-south-1")
    assert abs(bd2.compute_cost - bd1.compute_cost * 2.0) < 1e-6
run_test("runtime doubles → compute_cost doubles", t_runtime_scales_compute)


def t_runtime_scales_storage():
    bd1 = eng.estimate(0, 0, 100, 0, 1.0, "ap-south-1")
    bd2 = eng.estimate(0, 0, 100, 0, 3.0, "ap-south-1")
    assert abs(bd2.storage_cost - bd1.storage_cost * 3.0) < 1e-6
run_test("3× runtime → 3× storage_cost", t_runtime_scales_storage)


def t_runtime_does_not_scale_network():
    bd1 = eng.estimate(0, 0, 0, 50, 1.0, "ap-south-1")
    bd2 = eng.estimate(0, 0, 0, 50, 10.0, "ap-south-1")
    assert abs(bd1.network_cost - bd2.network_cost) < 1e-9, \
        "Network cost should be runtime-independent"
run_test("runtime does NOT affect network_cost (per-GB flat rate)", t_runtime_does_not_scale_network)


def t_zero_resources():
    bd = eng.estimate(0, 0, 0, 0, 1.0, "ap-south-1")
    assert bd.total_cost == 0.0
run_test("all-zero resources → total_cost = ₹0", t_zero_resources)


# ══════════════════════════════════════════════════════════════════════════════
# 2. Region Multipliers
# ══════════════════════════════════════════════════════════════════════════════
print("\n── Region Multipliers ───────────────────────────────────")

def t_india_is_baseline():
    bd = eng.estimate(4, 8, 100, 1, 2, "ap-south-1")
    assert bd.region_multiplier == 1.0, f"India multiplier should be 1.0, got {bd.region_multiplier}"
run_test("ap-south-1 (India) multiplier = 1.0 (baseline)", t_india_is_baseline)


def t_belgium_more_expensive_than_india():
    bd_ind = eng.estimate(4, 8, 100, 1, 2, "ap-south-1")
    bd_bel = eng.estimate(4, 8, 100, 1, 2, "europe-west1")
    assert bd_bel.total_cost > bd_ind.total_cost, \
        f"Belgium ({bd_bel.total_cost}) should cost more than India ({bd_ind.total_cost})"
run_test("europe-west1 costs more than ap-south-1 (higher multiplier)", t_belgium_more_expensive_than_india)


def t_multiplier_applied_correctly():
    bd_ind = eng.estimate(4, 8, 100, 1, 2, "ap-south-1")  # multiplier=1.0
    bd_bel = eng.estimate(4, 8, 100, 1, 2, "europe-west1") # multiplier=1.35
    ratio = bd_bel.total_cost / bd_ind.total_cost
    assert abs(ratio - 1.35) < 0.01, f"Ratio should be ~1.35, got {ratio:.4f}"
run_test("Belgium/India cost ratio = 1.35 (verified multiplier math)", t_multiplier_applied_correctly)


def t_unknown_region_uses_default():
    bd = eng.estimate(4, 8, 100, 1, 2, "unknown-region-xyz")
    assert bd.region_multiplier == 1.2, \
        f"Unknown region should use default=1.2, got {bd.region_multiplier}"
run_test("unknown region uses default multiplier = 1.2", t_unknown_region_uses_default)


def t_all_five_regions():
    regions = ["ap-south-1", "ap-southeast-1", "eu-central-1", "europe-west1", "ca-central-1"]
    for r in regions:
        bd = eng.estimate(4, 8, 100, 1, 2, r)
        assert bd.total_cost > 0, f"{r}: total_cost should be > 0"
run_test("all 5 configured regions produce valid estimates", t_all_five_regions)


def t_canada_cheaper_than_europe():
    bd_can = eng.estimate(4, 8, 100, 1, 2, "ca-central-1")
    bd_fra = eng.estimate(4, 8, 100, 1, 2, "eu-central-1")
    assert bd_can.total_cost < bd_fra.total_cost, \
        f"Canada ({bd_can.total_cost}) should be < Frankfurt ({bd_fra.total_cost})"
run_test("ca-central-1 cheaper than eu-central-1 (1.10 < 1.30)", t_canada_cheaper_than_europe)


# ══════════════════════════════════════════════════════════════════════════════
# 3. Metadata & Flags
# ══════════════════════════════════════════════════════════════════════════════
print("\n── Metadata & Flags ─────────────────────────────────────")

def t_estimated_flag_true():
    bd = eng.estimate(4, 8, 100, 1, 2, "ap-south-1")
    assert bd.estimated is True, "estimated must be True for engine estimates"
run_test("estimated=True on all engine estimates", t_estimated_flag_true)


def t_currency_inr():
    bd = eng.estimate(4, 8, 100, 1, 2, "ap-south-1")
    assert bd.currency == "INR"
run_test("currency = 'INR' on default engine", t_currency_inr)


def t_api_response_structure():
    bd = eng.estimate(4, 8, 100, 1, 2, "ap-south-1")
    resp = bd.to_api_response()
    required = ["compute_cost", "storage_cost", "network_cost", "total_cost",
                "currency", "estimated", "region", "region_multiplier",
                "breakdown", "pricing_assumption"]
    for k in required:
        assert k in resp, f"API response missing key: {k}"
run_test("API response contains all required Phase 5 fields", t_api_response_structure)


def t_breakdown_has_formula():
    bd = eng.estimate(4, 8, 100, 1, 2, "ap-south-1")
    resp = bd.to_api_response()
    assert "formula" in resp["breakdown"]["compute"]
    assert "formula" in resp["breakdown"]["storage"]
    assert "formula" in resp["breakdown"]["network"]
run_test("breakdown contains formula strings for each component", t_breakdown_has_formula)


def t_region_in_response():
    bd = eng.estimate(4, 8, 100, 1, 2, "europe-west1")
    assert bd.region == "europe-west1"
run_test("region is stored in CostBreakdown", t_region_in_response)


# ══════════════════════════════════════════════════════════════════════════════
# 4. Fleet Estimation & Region Comparison
# ══════════════════════════════════════════════════════════════════════════════
print("\n── Fleet & Region Comparison ────────────────────────────")

SERVERS = [
    {"server_name": "M1-MUM-01", "region": "ap-south-1"},
    {"server_name": "M10-BEL-01", "region": "europe-west1"},
    {"server_name": "M13-CAN-01", "region": "ca-central-1"},
    {"server_name": "L5-FRA-01",  "region": "eu-central-1"},
    {"server_name": "M4-SIN-01",  "region": "ap-southeast-1"},
]


def t_fleet_returns_all_servers():
    results = eng.estimate_fleet(SERVERS, 4, 8, 100, 1, 2)
    assert len(results) == len(SERVERS)
run_test("estimate_fleet() returns results for all servers", t_fleet_returns_all_servers)


def t_fleet_sorted_ascending():
    results = eng.estimate_fleet(SERVERS, 4, 8, 100, 1, 2)
    costs = [r["total_cost"] for r in results]
    assert costs == sorted(costs), "Fleet results should be sorted cheapest-first"
run_test("estimate_fleet() sorted cheapest first", t_fleet_sorted_ascending)


def t_fleet_cheapest_is_india():
    results = eng.estimate_fleet(SERVERS, 4, 8, 100, 1, 2)
    # India has multiplier=1.0, should always be cheapest
    assert results[0]["region"] == "ap-south-1", \
        f"Cheapest should be India, got {results[0]['region']}"
run_test("estimate_fleet(): India (1.0×) is cheapest candidate", t_fleet_cheapest_is_india)


def t_compare_regions_sorted():
    results = eng.compare_regions(4, 8, 100, 1, 2)
    costs = [r["total_cost"] for r in results]
    assert costs == sorted(costs)
run_test("compare_regions() returns ascending order", t_compare_regions_sorted)


def t_compare_regions_all_five():
    results = eng.compare_regions(4, 8, 100, 1, 2)
    regions = {r["region"] for r in results}
    expected = {"ap-south-1", "ap-southeast-1", "eu-central-1", "europe-west1", "ca-central-1"}
    assert regions == expected
run_test("compare_regions() covers all 5 regions", t_compare_regions_all_five)


def t_compare_regions_india_cheapest():
    results = eng.compare_regions(4, 8, 100, 1, 2)
    assert results[0]["region"] == "ap-south-1"
run_test("compare_regions(): India is cheapest (multiplier=1.0)", t_compare_regions_india_cheapest)


def t_compare_regions_belgium_most_expensive():
    results = eng.compare_regions(4, 8, 100, 1, 2)
    assert results[-1]["region"] == "europe-west1", \
        f"Most expensive should be Belgium (1.35×), got {results[-1]['region']}"
run_test("compare_regions(): Belgium is most expensive (multiplier=1.35)", t_compare_regions_belgium_most_expensive)


# ══════════════════════════════════════════════════════════════════════════════
# 5. Custom Engine Configuration
# ══════════════════════════════════════════════════════════════════════════════
print("\n── Custom Engine Configuration ──────────────────────────")

def t_custom_rates():
    custom = CostEngine(cpu_rate=1.0, ram_rate=0.5, storage_rate=0.1,
                        network_rate=0.05, currency="USD")
    bd = custom.estimate(4, 8, 100, 10, 2, "ap-south-1")
    assert bd.currency == "USD"
    expected_compute = (4 * 1.0 + 8 * 0.5) * 2.0  # (4+4)×2 = 16
    assert abs(bd.compute_cost - expected_compute) < 1e-6
run_test("custom engine with USD rates computes correctly", t_custom_rates)


def t_custom_multiplier():
    custom = CostEngine(region_multipliers={"my-region": 2.0, "default": 1.0})
    bd = custom.estimate(4, 8, 100, 1, 2, "my-region")
    assert bd.region_multiplier == 2.0
run_test("custom region multiplier applied correctly", t_custom_multiplier)


def t_negative_inputs_raise():
    raised = False
    try:
        eng.estimate(-1, 8, 100, 0, 2, "ap-south-1")
    except ValueError:
        raised = True
    assert raised, "Negative cpu_required should raise ValueError"
run_test("negative cpu_required raises ValueError", t_negative_inputs_raise)


def t_zero_runtime_raises():
    raised = False
    try:
        eng.estimate(4, 8, 100, 0, 0, "ap-south-1")
    except ValueError:
        raised = True
    assert raised, "Zero runtime_hours should raise ValueError"
run_test("zero runtime_hours raises ValueError", t_zero_runtime_raises)


def t_default_pricing_constants():
    assert DEFAULT_PRICING["cpu_rate_per_core_hour"]  == 0.05
    assert DEFAULT_PRICING["ram_rate_per_gb_hour"]    == 0.01
    assert DEFAULT_PRICING["storage_rate_per_gb_hour"]== 0.002
    assert DEFAULT_PRICING["network_rate_per_gb"]     == 0.001
    assert DEFAULT_PRICING["currency"]                == "INR"
run_test("DEFAULT_PRICING constants match spec (₹0.05/₹0.01/₹0.002/₹0.001)", t_default_pricing_constants)


# ── Summary ────────────────────────────────────────────────────────────────────
passed = sum(1 for _, ok in results if ok)
failed = sum(1 for _, ok in results if not ok)

print(f"\n{'='*55}")
print(f"  RESULTS: {passed} passed, {failed} failed  (total {len(results)})")
print(f"{'='*55}")

if failed:
    print("\nFailed tests:")
    for name, ok in results:
        if not ok: print(f"  ✗ {name}")
    sys.exit(1)
else:
    print("  ✓ All Phase 5 tests passed!")
