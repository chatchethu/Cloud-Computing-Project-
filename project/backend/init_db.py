"""
Phase 3 — Database Initialization & Seed Script
=================================================
Creates all tables and populates them with realistic seed data for:
  - 5 servers across 3 cloud providers and 4 regions
  - 4 workloads covering all SLA tiers
  - Historical carbon intensity data (7 days × 5 regions)
  - Historical electricity prices (7 days × 5 regions)
  - Sample server telemetry (1 day × 5 servers)
  - Energy measurements (both estimated and measured types)
  - Carbon calculations
  - Optimization run records (all 5 algorithms)

Run from the backend/ directory:
    python init_db.py
"""

import sys, os, uuid
from datetime import datetime, timezone, timedelta
import random

sys.path.insert(0, os.path.dirname(__file__))

from app.database.session import engine, SessionLocal
from app.database.base import Base
import app.models as M  # triggers metadata registration


def utc_now_str() -> str:
    return datetime.now(timezone.utc).isoformat()


def ts(days_ago: float = 0, hours_ago: float = 0) -> str:
    dt = datetime.now(timezone.utc) - timedelta(days=days_ago, hours=hours_ago)
    return dt.isoformat()


# ── Carbon intensity reference (static baseline) ───────────────────────────────
CARBON_INTENSITY_MAP = {
    "ap-south-1":    708.0,   # India (coal-heavy)
    "ap-southeast-1":408.0,   # Singapore
    "eu-central-1":  311.0,   # Frankfurt
    "europe-west1":   76.0,   # Belgium (nuclear)
    "ca-central-1":   19.0,   # Canada QC (hydro)
}

# ── Electricity prices (USD/kWh) ───────────────────────────────────────────────
ELEC_PRICE_MAP = {
    "ap-south-1":    0.07,
    "ap-southeast-1":0.12,
    "eu-central-1":  0.30,
    "europe-west1":  0.20,
    "ca-central-1":  0.06,
}


def seed(db):
    now = utc_now_str()
    rng = random.Random(42)

    # ── 1. Servers ─────────────────────────────────────────────────────────────
    print("  Seeding: servers")
    servers = [
        M.Server(id=str(uuid.uuid4()), server_name="aws-mumbai-01",
                 region="ap-south-1",    cpu_capacity=32,  ram_capacity=64,
                 storage_capacity=2000,  network_capacity=12.5,
                 idle_power=150, max_power=500, pue=1.45, status="active",
                 created_at=now, updated_at=now),
        M.Server(id=str(uuid.uuid4()), server_name="aws-singapore-01",
                 region="ap-southeast-1", cpu_capacity=16, ram_capacity=32,
                 storage_capacity=1000,  network_capacity=10,
                 idle_power=100, max_power=380, pue=1.35, status="active",
                 created_at=now, updated_at=now),
        M.Server(id=str(uuid.uuid4()), server_name="azure-frankfurt-01",
                 region="eu-central-1",  cpu_capacity=16, ram_capacity=64,
                 storage_capacity=1000,  network_capacity=8,
                 idle_power=110, max_power=400, pue=1.3, status="active",
                 created_at=now, updated_at=now),
        M.Server(id=str(uuid.uuid4()), server_name="gcp-belgium-01",
                 region="europe-west1",  cpu_capacity=16, ram_capacity=32,
                 storage_capacity=500,   network_capacity=10,
                 idle_power=80,  max_power=300, pue=1.1, status="active",
                 created_at=now, updated_at=now),
        M.Server(id=str(uuid.uuid4()), server_name="azure-canada-01",
                 region="ca-central-1",  cpu_capacity=8,  ram_capacity=32,
                 storage_capacity=500,   network_capacity=5,
                 idle_power=70,  max_power=250, pue=1.2, status="active",
                 created_at=now, updated_at=now),
    ]
    db.add_all(servers)
    db.flush()

    # ── 2. Workloads ───────────────────────────────────────────────────────────
    print("  Seeding: workloads")
    workloads = [
        M.Workload(id=str(uuid.uuid4()), workload_name="Nightly Analytics Batch",
                   cpu_required=8, ram_required=16, storage_required=500,
                   network_required=0.5, runtime_minutes=180,
                   priority=4, sla_latency_ms=10000, status="pending",
                   created_at=now, updated_at=now),
        M.Workload(id=str(uuid.uuid4()), workload_name="Real-Time Fraud Detection",
                   cpu_required=4, ram_required=8, storage_required=50,
                   network_required=1.0, runtime_minutes=15,
                   priority=10, sla_latency_ms=100, status="pending",
                   created_at=now, updated_at=now),
        M.Workload(id=str(uuid.uuid4()), workload_name="Log Archival Job",
                   cpu_required=2, ram_required=4, storage_required=2000,
                   network_required=0.1, runtime_minutes=480,
                   priority=1, sla_latency_ms=50000, status="pending",
                   created_at=now, updated_at=now),
        M.Workload(id=str(uuid.uuid4()), workload_name="ML Model Training",
                   cpu_required=16, ram_required=32, storage_required=1000,
                   network_required=2.0, runtime_minutes=360,
                   priority=7, sla_latency_ms=500, status="pending",
                   created_at=now, updated_at=now),
    ]
    db.add_all(workloads)
    db.flush()

    # ── 3. Server Telemetry — 24h, every 15 min, for each server ──────────────
    print("  Seeding: server_telemetry (24h × 5 servers × 96 intervals)")
    telemetry_rows = []
    for sv in servers:
        base_cpu = rng.uniform(15, 40)
        for h in range(96):          # 96 × 15min = 24h
            cpu_u = max(0, min(100, base_cpu + rng.gauss(0, 8)))
            ram_u = max(0, min(100, cpu_u * 0.7 + rng.gauss(0, 5)))
            net_u = max(0, min(100, cpu_u * 0.2 + rng.gauss(0, 3)))
            idle = sv.idle_power
            max_p = sv.max_power
            power = idle + (max_p - idle) * (cpu_u / 100)
            telemetry_rows.append(M.ServerTelemetry(
                id=str(uuid.uuid4()), server_id=sv.id,
                timestamp=ts(hours_ago=(96 - h) * 0.25),
                cpu_utilization=round(cpu_u, 2),
                ram_utilization=round(ram_u, 2),
                network_utilization=round(net_u, 2),
                power_watts=round(power, 2),
                temperature=round(rng.uniform(40, 75), 1),
            ))
    db.add_all(telemetry_rows)
    db.flush()

    # ── 4. Electricity Prices — 7 days, daily, all regions ───────────────────
    print("  Seeding: electricity_prices (7 days × 5 regions)")
    for region, base_price in ELEC_PRICE_MAP.items():
        for d in range(7):
            price = base_price * rng.uniform(0.9, 1.1)
            db.add(M.ElectricityPrice(
                id=str(uuid.uuid4()), region=region,
                timestamp=ts(days_ago=(7 - d)),
                price_per_kwh=round(price, 4),
                currency="USD", source="static",
            ))
    db.flush()

    # ── 5. Carbon Intensity — 7 days, hourly, all regions ────────────────────
    print("  Seeding: carbon_intensity (7 days × 5 regions × 24h)")
    for region, base_ci in CARBON_INTENSITY_MAP.items():
        for h in range(7 * 24):       # 168 hours
            # Simulate diurnal variation: ±15% with sinusoidal pattern
            import math
            hour_of_day = h % 24
            variation = 1.0 + 0.15 * math.sin(math.pi * hour_of_day / 12)
            ci = base_ci * variation * rng.uniform(0.95, 1.05)
            db.add(M.CarbonIntensity(
                id=str(uuid.uuid4()), region=region,
                timestamp=ts(hours_ago=(7 * 24 - h)),
                carbon_gco2_per_kwh=round(ci, 2),
                source="static",
            ))
    db.flush()

    # ── 6. Workload Allocations ────────────────────────────────────────────────
    print("  Seeding: workload_allocations")
    # Assign each workload to the server with lowest carbon in its region
    alloc_server = servers[3]  # GCP Belgium — lowest carbon
    allocations = []
    for wl in workloads:
        alloc = M.WorkloadAllocation(
            id=str(uuid.uuid4()),
            workload_id=wl.id, server_id=alloc_server.id,
            allocation_time=now,
            status="recommended",
            objective_value=round(rng.uniform(0.15, 0.45), 4),
        )
        allocations.append(alloc)
    db.add_all(allocations)
    db.flush()

    # ── 7. Energy Measurements — both estimated and measured ──────────────────
    print("  Seeding: energy_measurements (estimated + measured for each workload)")
    for wl in workloads:
        sv = alloc_server
        runtime_h = wl.runtime_minutes / 60.0
        # Estimated (from linear model)
        cpu_u = 50.0
        power_est = sv.idle_power + (sv.max_power - sv.idle_power) * (cpu_u / 100) * sv.pue
        energy_est = (power_est * runtime_h) / 1000.0
        db.add(M.EnergyMeasurement(
            id=str(uuid.uuid4()),
            server_id=sv.id, workload_id=wl.id,
            timestamp=ts(hours_ago=2),
            power_watts=round(power_est, 2),
            runtime_hours=round(runtime_h, 4),
            energy_kwh=round(energy_est, 4),
            measurement_type="estimated",
        ))
        # Measured (from sensor, ±10% of estimate)
        power_meas = power_est * rng.uniform(0.90, 1.10)
        energy_meas = (power_meas * runtime_h) / 1000.0
        db.add(M.EnergyMeasurement(
            id=str(uuid.uuid4()),
            server_id=sv.id, workload_id=wl.id,
            timestamp=ts(hours_ago=1),
            power_watts=round(power_meas, 2),
            runtime_hours=round(runtime_h, 4),
            energy_kwh=round(energy_meas, 4),
            measurement_type="measured",
        ))
    db.flush()

    # ── 8. Carbon Calculations ─────────────────────────────────────────────────
    print("  Seeding: carbon_calculations")
    belgium_ci = CARBON_INTENSITY_MAP["europe-west1"]
    for wl in workloads:
        runtime_h = wl.runtime_minutes / 60.0
        power_est = alloc_server.idle_power + (alloc_server.max_power - alloc_server.idle_power) * 0.5 * alloc_server.pue
        energy_kwh = (power_est * runtime_h) / 1000.0
        carbon_kg = (energy_kwh * belgium_ci) / 1000.0
        db.add(M.CarbonCalculation(
            id=str(uuid.uuid4()),
            workload_id=wl.id,
            energy_kwh=round(energy_kwh, 4),
            carbon_intensity=belgium_ci,
            carbon_kg=round(carbon_kg, 6),
            region="europe-west1",
            timestamp=now,
            source="static",
        ))
    db.flush()

    # ── 9. Optimization Runs — all 5 algorithms for each workload ─────────────
    print("  Seeding: optimization_runs (5 algorithms × 4 workloads)")
    algorithms = [
        ("greedy_weighted_sum", 0.25, 0.25, 0.25, 0.25),
        ("static_round_robin",  0.25, 0.25, 0.25, 0.25),
        ("cost_only",           1.00, 0.00, 0.00, 0.00),
        ("energy_aware",        0.00, 1.00, 0.00, 0.00),
        ("carbon_aware",        0.00, 0.00, 1.00, 0.00),
    ]
    for wl in workloads:
        for algo, cw, ew, co2w, sw in algorithms:
            runtime_ms = rng.uniform(5, 80)
            obj = rng.uniform(0.10, 0.50)
            db.add(M.OptimizationRun(
                id=str(uuid.uuid4()),
                workload_id=wl.id,
                algorithm=algo,
                cost_weight=cw, energy_weight=ew,
                carbon_weight=co2w, sla_weight=sw,
                objective_value=round(obj, 4),
                runtime_ms=round(runtime_ms, 2),
                created_at=now, updated_at=now,
            ))
    db.flush()

    print(f"\n  Summary:")
    print(f"    servers:              {len(servers)}")
    print(f"    workloads:            {len(workloads)}")
    print(f"    server_telemetry:     {len(telemetry_rows)}")
    print(f"    electricity_prices:   {5 * 7}")
    print(f"    carbon_intensity:     {5 * 7 * 24}")
    print(f"    workload_allocations: {len(allocations)}")
    print(f"    energy_measurements:  {len(workloads) * 2} (estimated + measured)")
    print(f"    carbon_calculations:  {len(workloads)}")
    print(f"    optimization_runs:    {len(workloads) * len(algorithms)}")


def main():
    print("Phase 3 — Database Initialization")
    print("=" * 45)

    print("\n[1/2] Creating tables from ORM metadata…")
    Base.metadata.create_all(bind=engine)
    print("      Tables created.")

    print("\n[2/2] Seeding with realistic data…")
    db = SessionLocal()
    try:
        seed(db)
        db.commit()
        print("\n  ✓ All data committed successfully.")
    except Exception as exc:
        db.rollback()
        print(f"\n  ✗ Error during seeding: {exc}")
        raise
    finally:
        db.close()

    print("\n" + "=" * 45)
    print("Database initialized. Run the server:")
    print("  uvicorn app.main:app --reload")
    print("  → http://localhost:8000/docs")


if __name__ == "__main__":
    main()
