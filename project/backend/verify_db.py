"""
Phase 3 — Database Verification Tests
========================================
Verifies the full database layer after init_db.py has run:
  - All 9 tables exist
  - Row counts match expected seed data
  - estimated vs measured energy measurements are separate
  - FK constraints are intact
  - Composite index columns exist
  - optimization_runs records all 5 algorithms
  - carbon_kg = energy_kwh × carbon_intensity / 1000

Run from backend/:
    python verify_db.py
"""

import sys, os, sqlite3

sys.path.insert(0, os.path.dirname(__file__))

DB_PATH = os.path.join(os.path.dirname(__file__), "greencloud.db")

PASS = "\033[92mPASS\033[0m"
FAIL = "\033[91mFAIL\033[0m"
results = []


def run_test(name, fn):
    try:
        fn()
        print(f"  {PASS}  {name}")
        results.append((name, True))
    except Exception as e:
        print(f"  {FAIL}  {name}")
        print(f"         → {e}")
        results.append((name, False))


def get_con():
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Database not found at {DB_PATH}.\n"
            f"Run:  python init_db.py  first."
        )
    return sqlite3.connect(DB_PATH)


con = get_con()
cur = con.cursor()


# ── Table existence ────────────────────────────────────────────────────────────
print("\n── Table Existence ──────────────────────────────────────")

EXPECTED_TABLES = [
    "servers", "server_telemetry", "workloads",
    "workload_allocations", "electricity_prices", "carbon_intensity",
    "energy_measurements", "carbon_calculations", "optimization_runs",
]

for tbl in EXPECTED_TABLES:
    def _check(t=tbl):
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (t,))
        assert cur.fetchone(), f"Table '{t}' does not exist"
    run_test(f"table '{tbl}' exists", _check)


# ── Row counts ─────────────────────────────────────────────────────────────────
print("\n── Row Counts ───────────────────────────────────────────")

def t_servers_count():
    n = cur.execute("SELECT COUNT(*) FROM servers").fetchone()[0]
    assert n == 5, f"Expected 5 servers, got {n}"
run_test("servers: 5 rows", t_servers_count)

def t_workloads_count():
    n = cur.execute("SELECT COUNT(*) FROM workloads").fetchone()[0]
    assert n == 4, f"Expected 4 workloads, got {n}"
run_test("workloads: 4 rows", t_workloads_count)

def t_telemetry_count():
    n = cur.execute("SELECT COUNT(*) FROM server_telemetry").fetchone()[0]
    # 5 servers × 96 intervals (15-min for 24h)
    assert n == 5 * 96, f"Expected {5*96} telemetry rows, got {n}"
run_test(f"server_telemetry: {5*96} rows (5 servers × 96 intervals)", t_telemetry_count)

def t_elec_count():
    n = cur.execute("SELECT COUNT(*) FROM electricity_prices").fetchone()[0]
    assert n == 5 * 7, f"Expected {5*7} electricity rows, got {n}"
run_test(f"electricity_prices: {5*7} rows (5 regions × 7 days)", t_elec_count)

def t_carbon_ci_count():
    n = cur.execute("SELECT COUNT(*) FROM carbon_intensity").fetchone()[0]
    assert n == 5 * 7 * 24, f"Expected {5*7*24} CI rows, got {n}"
run_test(f"carbon_intensity: {5*7*24} rows (5 regions × 7d × 24h)", t_carbon_ci_count)

def t_alloc_count():
    n = cur.execute("SELECT COUNT(*) FROM workload_allocations").fetchone()[0]
    assert n == 4, f"Expected 4 allocations, got {n}"
run_test("workload_allocations: 4 rows", t_alloc_count)

def t_energy_count():
    n = cur.execute("SELECT COUNT(*) FROM energy_measurements").fetchone()[0]
    assert n == 4 * 2, f"Expected {4*2} energy rows, got {n}"
run_test(f"energy_measurements: {4*2} rows (4 workloads × 2 types)", t_energy_count)

def t_carbon_calc_count():
    n = cur.execute("SELECT COUNT(*) FROM carbon_calculations").fetchone()[0]
    assert n == 4, f"Expected 4 carbon_calc rows, got {n}"
run_test("carbon_calculations: 4 rows", t_carbon_calc_count)

def t_opt_runs_count():
    n = cur.execute("SELECT COUNT(*) FROM optimization_runs").fetchone()[0]
    assert n == 4 * 5, f"Expected {4*5} opt run rows, got {n}"
run_test(f"optimization_runs: {4*5} rows (4 workloads × 5 algorithms)", t_opt_runs_count)


# ── Critical: estimated vs measured split ──────────────────────────────────────
print("\n── Energy: Estimated vs Measured Split ──────────────────")

def t_both_types_present():
    types = [r[0].upper() for r in cur.execute(
        "SELECT DISTINCT UPPER(measurement_type) FROM energy_measurements"
    ).fetchall()]
    assert "ESTIMATED" in types, f"No 'estimated' energy measurements found. Found: {types}"
    assert "MEASURED" in types, f"No 'measured' energy measurements found. Found: {types}"
run_test("both 'estimated' and 'measured' types present", t_both_types_present)

def t_estimated_count():
    n = cur.execute(
        "SELECT COUNT(*) FROM energy_measurements WHERE UPPER(measurement_type)='ESTIMATED'"
    ).fetchone()[0]
    assert n == 4, f"Expected 4 estimated rows, got {n}"
run_test("exactly 4 'estimated' energy rows", t_estimated_count)

def t_measured_count():
    n = cur.execute(
        "SELECT COUNT(*) FROM energy_measurements WHERE UPPER(measurement_type)='MEASURED'"
    ).fetchone()[0]
    assert n == 4, f"Expected 4 measured rows, got {n}"
run_test("exactly 4 'measured' energy rows", t_measured_count)

def t_no_null_type():
    n = cur.execute(
        "SELECT COUNT(*) FROM energy_measurements WHERE measurement_type IS NULL"
    ).fetchone()[0]
    assert n == 0, f"Found {n} energy rows with NULL measurement_type"
run_test("no NULL measurement_type values", t_no_null_type)


# ── Column integrity ───────────────────────────────────────────────────────────
print("\n── Column Integrity ─────────────────────────────────────")

def t_workload_has_sla_latency():
    cols = [r[1] for r in cur.execute("PRAGMA table_info(workloads)").fetchall()]
    assert "sla_latency_ms" in cols, f"Column sla_latency_ms missing; got: {cols}"
run_test("workloads.sla_latency_ms column exists", t_workload_has_sla_latency)

def t_workload_has_runtime_minutes():
    cols = [r[1] for r in cur.execute("PRAGMA table_info(workloads)").fetchall()]
    assert "runtime_minutes" in cols, "Column runtime_minutes missing"
run_test("workloads.runtime_minutes column exists (not hours)", t_workload_has_runtime_minutes)

def t_server_has_pue():
    cols = [r[1] for r in cur.execute("PRAGMA table_info(servers)").fetchall()]
    assert "pue" in cols, "Column pue missing from servers"
run_test("servers.pue column exists", t_server_has_pue)

def t_energy_has_measurement_type():
    cols = [r[1] for r in cur.execute("PRAGMA table_info(energy_measurements)").fetchall()]
    assert "measurement_type" in cols, "Column measurement_type missing"
run_test("energy_measurements.measurement_type column exists", t_energy_has_measurement_type)

def t_carbon_calc_has_formula_columns():
    cols = [r[1] for r in cur.execute("PRAGMA table_info(carbon_calculations)").fetchall()]
    for c in ["energy_kwh", "carbon_intensity", "carbon_kg", "region", "source"]:
        assert c in cols, f"Column {c} missing from carbon_calculations"
run_test("carbon_calculations has all formula columns", t_carbon_calc_has_formula_columns)

def t_opt_run_has_all_weights():
    cols = [r[1] for r in cur.execute("PRAGMA table_info(optimization_runs)").fetchall()]
    for c in ["cost_weight", "energy_weight", "carbon_weight", "sla_weight"]:
        assert c in cols, f"Column {c} missing from optimization_runs"
run_test("optimization_runs has all 4 weight columns", t_opt_run_has_all_weights)

def t_opt_run_has_runtime_ms():
    cols = [r[1] for r in cur.execute("PRAGMA table_info(optimization_runs)").fetchall()]
    assert "runtime_ms" in cols, "Column runtime_ms missing from optimization_runs"
run_test("optimization_runs.runtime_ms column exists", t_opt_run_has_runtime_ms)


# ── Data integrity ─────────────────────────────────────────────────────────────
print("\n── Data Integrity ───────────────────────────────────────")

def t_carbon_formula():
    """carbon_kg = energy_kwh × carbon_intensity / 1000  (±1%)"""
    rows = cur.execute(
        "SELECT energy_kwh, carbon_intensity, carbon_kg FROM carbon_calculations"
    ).fetchall()
    for e, ci, ck in rows:
        expected = (e * ci) / 1000.0
        error = abs(ck - expected) / expected if expected > 0 else 0
        assert error < 0.01, f"carbon_kg={ck:.6f} != {expected:.6f} (error {error:.2%})"
run_test("carbon_kg = energy_kwh × carbon_intensity / 1000 (±1%)", t_carbon_formula)

def t_all_5_algorithms_present():
    algos = set(r[0].lower() for r in cur.execute(
        "SELECT DISTINCT LOWER(algorithm) FROM optimization_runs"
    ).fetchall())
    expected = {"greedy_weighted_sum", "static_round_robin", "cost_only",
                "energy_aware", "carbon_aware"}
    assert algos == expected, f"Missing algorithms: {expected - algos}"
run_test("all 5 optimization algorithms recorded", t_all_5_algorithms_present)

def t_server_fk_valid():
    """All server_telemetry.server_id values exist in servers.id"""
    n = cur.execute("""
        SELECT COUNT(*) FROM server_telemetry t
        LEFT JOIN servers s ON t.server_id = s.id
        WHERE s.id IS NULL
    """).fetchone()[0]
    assert n == 0, f"Found {n} orphaned server_telemetry rows"
run_test("server_telemetry FK integrity (no orphaned rows)", t_server_fk_valid)

def t_alloc_fk_valid():
    """All workload_allocations.workload_id values exist in workloads.id"""
    n = cur.execute("""
        SELECT COUNT(*) FROM workload_allocations a
        LEFT JOIN workloads w ON a.workload_id = w.id
        WHERE w.id IS NULL
    """).fetchone()[0]
    assert n == 0, f"Found {n} orphaned allocation rows"
run_test("workload_allocations FK integrity (no orphaned rows)", t_alloc_fk_valid)

def t_energy_workload_fk():
    n = cur.execute("""
        SELECT COUNT(*) FROM energy_measurements e
        LEFT JOIN workloads w ON e.workload_id = w.id
        WHERE w.id IS NULL
    """).fetchone()[0]
    assert n == 0, f"Found {n} orphaned energy_measurement rows"
run_test("energy_measurements FK integrity (no orphaned rows)", t_energy_workload_fk)

def t_sla_latency_positive():
    n = cur.execute("SELECT COUNT(*) FROM workloads WHERE sla_latency_ms <= 0").fetchone()[0]
    assert n == 0, f"Found {n} workloads with non-positive sla_latency_ms"
run_test("all sla_latency_ms values are positive", t_sla_latency_positive)

def t_pue_gte_one():
    n = cur.execute("SELECT COUNT(*) FROM servers WHERE pue < 1.0").fetchone()[0]
    assert n == 0, f"Found {n} servers with PUE < 1.0"
run_test("all PUE values ≥ 1.0", t_pue_gte_one)

def t_max_power_gt_idle():
    n = cur.execute("SELECT COUNT(*) FROM servers WHERE max_power <= idle_power").fetchone()[0]
    assert n == 0, f"Found {n} servers where max_power ≤ idle_power"
run_test("max_power > idle_power for all servers", t_max_power_gt_idle)

def t_carbon_ci_nonneg():
    n = cur.execute("SELECT COUNT(*) FROM carbon_intensity WHERE carbon_gco2_per_kwh < 0").fetchone()[0]
    assert n == 0, f"Found {n} negative carbon intensity values"
run_test("all carbon intensities ≥ 0", t_carbon_ci_nonneg)

def t_diurnal_variation_present():
    """Carbon intensity should vary across hours for the same region"""
    rows = cur.execute(
        "SELECT MIN(carbon_gco2_per_kwh), MAX(carbon_gco2_per_kwh) "
        "FROM carbon_intensity WHERE region='ap-south-1'"
    ).fetchone()
    assert rows[1] - rows[0] > 10, (
        f"Expected diurnal variation >10 gCO₂/kWh, got {rows[1]-rows[0]:.2f}"
    )
run_test("carbon_intensity shows diurnal variation per region", t_diurnal_variation_present)

# ── Summary ────────────────────────────────────────────────────────────────────
passed = sum(1 for _, ok in results if ok)
failed = sum(1 for _, ok in results if not ok)
con.close()

print(f"\n{'='*55}")
print(f"  RESULTS: {passed} passed, {failed} failed  (total {len(results)})")
print(f"{'='*55}")

if failed:
    sys.exit(1)
else:
    print("  ✓ All database verification tests passed!")
