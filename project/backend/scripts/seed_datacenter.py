"""
 — Seed the database with 50 simulated servers + 24h telemetry
=======================================================================
Drops existing servers/telemetry and re-seeds from the canonical fleet
definition in app/simulation/fleet.py.

Run from backend/:
    python scripts/seed_datacenter.py
    python scripts/seed_datacenter.py --skip-telemetry   (servers only, fast)
    python scripts/seed_datacenter.py --wipe              (wipe all data first)
"""

import sys
import os
import uuid
import argparse

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.database.session import engine, SessionLocal
from app.database.base import Base
import app.models as M
from app.simulation.fleet import SIMULATED_SERVERS
from app.simulation.datacenter import SimulatedDataCenter


def get_args():
    p = argparse.ArgumentParser(description="Seed simulated data center")
    p.add_argument("--skip-telemetry", action="store_true",
                   help="Only seed servers, skip 24h telemetry (faster)")
    p.add_argument("--wipe", action="store_true",
                   help="Delete ALL existing data before seeding")
    p.add_argument("--telemetry-hours", type=int, default=24,
                   help="Hours of telemetry history to generate (default: 24)")
    return p.parse_args()


def seed_servers(db, wipe: bool = False) -> dict[str, str]:
    """
    Seed all 50 servers.
    Returns a mapping {server_name: server_id} for telemetry seeding.
    """
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).isoformat()

    if wipe:
        print("  Wiping server_telemetry…")
        db.query(M.ServerTelemetry).delete()
        print("  Wiping workload_allocations…")
        db.query(M.WorkloadAllocation).delete()
        print("  Wiping energy_measurements…")
        db.query(M.EnergyMeasurement).delete()
        print("  Wiping servers…")
        db.query(M.Server).delete()
        db.flush()

    name_to_id: dict[str, str] = {}
    new_count = 0
    existing_count = 0

    for spec in SIMULATED_SERVERS:
        # Check if already exists
        existing = db.query(M.Server).filter(
            M.Server.server_name == spec["server_name"]
        ).first()

        if existing:
            name_to_id[spec["server_name"]] = existing.id
            existing_count += 1
            continue

        server_id = str(uuid.uuid4())
        sv = M.Server(
            id=server_id,
            server_name=spec["server_name"],
            region=spec["region"],
            cpu_capacity=spec["cpu_capacity"],
            ram_capacity=spec["ram_capacity"],
            storage_capacity=spec["storage_capacity"],
            network_capacity=spec["network_capacity"],
            idle_power=spec["idle_power"],
            max_power=spec["max_power"],
            pue=spec["pue"],
            status=spec["status"],
            created_at=now,
            updated_at=now,
        )
        db.add(sv)
        name_to_id[spec["server_name"]] = server_id
        new_count += 1

    db.flush()
    print(f"  Servers: {new_count} new, {existing_count} already existed")
    return name_to_id


def seed_telemetry(db, name_to_id: dict[str, str], hours: int = 24) -> int:
    """
    Generate and insert 24h × 15min telemetry for all 50 servers.
    Deletes existing telemetry for these servers first.
    """
    # Delete old telemetry for these servers
    server_ids = list(name_to_id.values())
    db.query(M.ServerTelemetry).filter(
        M.ServerTelemetry.server_id.in_(server_ids)
    ).delete(synchronize_session=False)
    db.flush()

    dc = SimulatedDataCenter(seed=42)
    batch = dc.generate_telemetry_batch(hours=hours, interval_minutes=15)

    rows = []
    for rec in batch:
        sv_id = name_to_id.get(rec["server_name"])
        if not sv_id:
            continue
        rows.append(M.ServerTelemetry(
            id=str(uuid.uuid4()),
            server_id=sv_id,
            timestamp=rec["timestamp"],
            cpu_utilization=rec["cpu_utilization"],
            ram_utilization=rec["ram_utilization"],
            network_utilization=rec["network_utilization"],
            power_watts=rec["power_watts"],
            temperature=rec["temperature"],
        ))

    # Bulk insert in chunks of 500 for performance
    CHUNK = 500
    for i in range(0, len(rows), CHUNK):
        db.add_all(rows[i:i + CHUNK])
        db.flush()
        print(f"  Telemetry: inserted {min(i+CHUNK, len(rows))}/{len(rows)}")

    return len(rows)


def print_fleet_summary(name_to_id: dict[str, str]) -> None:
    """Print a summary table of the seeded fleet."""
    dc = SimulatedDataCenter(seed=42)
    summary = dc.fleet_summary()

    print(f"\n  {'─'*58}")
    print(f"  {'SIMULATED DATA CENTER — FLEET SUMMARY':^58}")
    print(f"  {'─'*58}")
    print(f"  Total servers:         {summary['total_servers']:>4}")
    print(f"  Total CPU capacity:    {summary['total_cpu_capacity']:>6} vCores")
    print(f"  Total RAM capacity:    {summary['total_ram_gb']:>6} GB")
    print(f"  Avg CPU utilization:   {summary['avg_cpu_utilization_pct']:>5.1f} %")
    print(f"  Avg RAM utilization:   {summary['avg_ram_utilization_pct']:>5.1f} %")
    print(f"  Fleet power draw:      {summary['total_fleet_power_kw']:>6.2f} kW")
    print(f"  Hourly energy:         {summary['hourly_energy_kwh']:>6.2f} kWh")
    print(f"  Wtd. carbon intensity: {summary['weighted_carbon_intensity_gco2_kwh']:>6.1f} gCO₂e/kWh")

    print(f"\n  {'─'*58}")
    print(f"  {'REGION':20}  {'SERVERS':>7}  {'POWER (W)':>10}  {'CPU %':>6}")
    print(f"  {'─'*58}")
    for region, data in sorted(summary["by_region"].items()):
        cpu_pct = (data["cpu_used"] / data["cpu_total"] * 100) if data["cpu_total"] else 0
        print(f"  {region:20}  {data['count']:>7}  {data['power_w']:>10.0f}  {cpu_pct:>5.1f}%")

    print(f"\n  {'─'*58}")
    print(f"  {'TIER':20}  {'SERVERS':>7}  {'AVG CPU%':>9}")
    print(f"  {'─'*58}")
    for tier, data in sorted(summary["by_tier"].items()):
        print(f"  {tier:20}  {data['count']:>7}  {data['avg_cpu_utilization']:>8.1f}%")
    print(f"  {'─'*58}")


def main():
    args = get_args()

    print("\nPhase 4 — Simulated Data Center Seeder")
    print("=" * 55)

    # Ensure tables exist
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        print(f"\n[1/{'2' if not args.skip_telemetry else '1'}] Seeding {len(SIMULATED_SERVERS)} servers…")
        name_to_id = seed_servers(db, wipe=args.wipe)

        if not args.skip_telemetry:
            print(f"\n[2/2] Generating {args.telemetry_hours}h telemetry "
                  f"({len(SIMULATED_SERVERS) * (args.telemetry_hours * 4)} rows)…")
            n = seed_telemetry(db, name_to_id, hours=args.telemetry_hours)
            print(f"  Telemetry rows inserted: {n:,}")

        db.commit()
        print("\n  ✓ Committed successfully.")
        print_fleet_summary(name_to_id)

    except Exception as exc:
        db.rollback()
        print(f"\n  ✗ Error: {exc}")
        import traceback; traceback.print_exc()
        sys.exit(1)
    finally:
        db.close()

    print("\nDone! Run the API server:")
    print("  uvicorn app.main:app --reload")
    print("  → GET http://localhost:8000/api/v1/datacenter/snapshot")


if __name__ == "__main__":
    main()
