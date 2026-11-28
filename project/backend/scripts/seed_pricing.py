"""
  — Seed Pricing Assumptions
=====================================
Seeds the default pricing assumptions into pricing_assumptions table
and creates sample cost estimates for the 4 seed workloads.

Run from backend/:
    python scripts/seed_pricing.py
"""

import sys, os, uuid, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from datetime import datetime, timezone
from app.database.session import engine, SessionLocal
from app.database.base import Base
import app.models as M
from app.cost.engine import CostEngine, DEFAULT_PRICING, save_estimate


def _now():
    return datetime.now(timezone.utc).isoformat()


def seed_pricing_assumptions(db):
    """Seed 3 versioned pricing assumption records."""
    existing = db.query(M.PricingAssumption).count()
    if existing > 0:
        print(f"  Pricing assumptions already exist ({existing} records) — skipping")
        return

    now = _now()
    records = [
        # v1 — Initial simulation pricing (INR, Phase 5)
        M.PricingAssumption(
            id=str(uuid.uuid4()),
            name="Phase5-Default-INR-v1",
            version="1.0",
            description=(
                "Default simulation pricing for Phase 5. "
                "INR rates based on approximate cloud compute costs. "
                "Assumptions: CPU=₹0.05/core-hr, RAM=₹0.01/GB-hr, "
                "Storage=₹0.002/GB-hr, Network=₹0.001/GB."
            ),
            currency="INR",
            is_active=False,
            cpu_rate_per_core_hour=0.05,
            ram_rate_per_gb_hour=0.01,
            storage_rate_per_gb_hour=0.002,
            network_rate_per_gb=0.001,
            region_multipliers=json.dumps({
                "ap-south-1":    1.00,
                "ap-southeast-1":1.15,
                "eu-central-1":  1.30,
                "europe-west1":  1.35,
                "ca-central-1":  1.10,
                "default":       1.20,
            }),
            created_at=now, updated_at=now,
        ),
        # v1.1 — Slightly higher storage rate after review
        M.PricingAssumption(
            id=str(uuid.uuid4()),
            name="Phase5-Revised-INR-v1.1",
            version="1.1",
            description=(
                "Revised simulation pricing after Phase 5 review. "
                "Storage rate updated from ₹0.002 to ₹0.003/GB-hr "
                "to better reflect SSD vs HDD tiering."
            ),
            currency="INR",
            is_active=False,
            cpu_rate_per_core_hour=0.05,
            ram_rate_per_gb_hour=0.01,
            storage_rate_per_gb_hour=0.003,
            network_rate_per_gb=0.001,
            region_multipliers=json.dumps({
                "ap-south-1":    1.00,
                "ap-southeast-1":1.15,
                "eu-central-1":  1.30,
                "europe-west1":  1.35,
                "ca-central-1":  1.10,
                "default":       1.20,
            }),
            created_at=now, updated_at=now,
        ),
        # v2 — Current active version
        M.PricingAssumption(
            id=str(uuid.uuid4()),
            name="Phase5-Current-INR-v2",
            version="2.0",
            description=(
                "Current active pricing for Phase 5 demonstration. "
                "Network rate increased to ₹0.0015/GB to reflect "
                "inter-region data transfer costs. This is the "
                "active assumption used for all new estimates."
            ),
            currency="INR",
            is_active=True,         # <-- Only this one is active
            cpu_rate_per_core_hour=0.05,
            ram_rate_per_gb_hour=0.01,
            storage_rate_per_gb_hour=0.002,
            network_rate_per_gb=0.0015,
            region_multipliers=json.dumps({
                "ap-south-1":    1.00,
                "ap-southeast-1":1.15,
                "eu-central-1":  1.30,
                "europe-west1":  1.35,
                "ca-central-1":  1.10,
                "default":       1.20,
            }),
            created_at=now, updated_at=now,
        ),
    ]
    db.add_all(records)
    db.flush()
    print(f"  Created {len(records)} pricing assumption versions")
    return records[-1]  # Return the active one


def seed_sample_estimates(db, active_assumption):
    """Create sample cost estimates for the 4 seed workloads across all regions."""
    workloads = db.query(M.Workload).all()
    if not workloads:
        print("  No workloads found — skipping sample estimates")
        return

    now = _now()
    engine = CostEngine.from_db_record(active_assumption)

    estimate_count = 0
    for wl in workloads:
        runtime_hours = wl.runtime_minutes / 60.0

        # Estimate for ap-south-1 (India, baseline)
        bd = engine.estimate(
            cpu_required=wl.cpu_required,
            ram_required=wl.ram_required,
            storage_required=wl.storage_required,
            network_required=wl.network_required,
            runtime_hours=runtime_hours,
            region="ap-south-1",
        )
        bd.assumption_id = active_assumption.id
        record = M.CostEstimate(
            id=str(uuid.uuid4()),
            pricing_assumption_id=active_assumption.id,
            workload_id=wl.id,
            server_id=None,
            cpu_required=bd.cpu_required,
            ram_required=bd.ram_required,
            storage_required=bd.storage_required,
            network_required=bd.network_required,
            runtime_hours=bd.runtime_hours,
            region=bd.region,
            compute_cost=bd.compute_cost,
            storage_cost=bd.storage_cost,
            network_cost=bd.network_cost,
            total_cost=bd.total_cost,
            currency=bd.currency,
            estimated=True,
            status="pending",
            created_at=now, updated_at=now,
        )
        db.add(record)
        estimate_count += 1

        # Also estimate for europe-west1 (Belgium, best carbon) for comparison
        bd2 = engine.estimate(
            cpu_required=wl.cpu_required,
            ram_required=wl.ram_required,
            storage_required=wl.storage_required,
            network_required=wl.network_required,
            runtime_hours=runtime_hours,
            region="europe-west1",
        )
        record2 = M.CostEstimate(
            id=str(uuid.uuid4()),
            pricing_assumption_id=active_assumption.id,
            workload_id=wl.id,
            server_id=None,
            cpu_required=bd2.cpu_required,
            ram_required=bd2.ram_required,
            storage_required=bd2.storage_required,
            network_required=bd2.network_required,
            runtime_hours=bd2.runtime_hours,
            region=bd2.region,
            compute_cost=bd2.compute_cost,
            storage_cost=bd2.storage_cost,
            network_cost=bd2.network_cost,
            total_cost=bd2.total_cost,
            currency=bd2.currency,
            estimated=True,
            status="pending",
            created_at=now, updated_at=now,
        )
        db.add(record2)
        estimate_count += 1

    db.flush()
    print(f"  Created {estimate_count} sample cost estimates ({len(workloads)} workloads × 2 regions)")
    return estimate_count


def print_estimate_table(db):
    """Print a summary table of cost estimates."""
    estimates = (
        db.query(M.CostEstimate, M.Workload)
        .join(M.Workload, M.CostEstimate.workload_id == M.Workload.id)
        .all()
    )
    if not estimates:
        return
    print(f"\n  {'─'*75}")
    print(f"  {'SAMPLE COST ESTIMATES (estimated=True)':^75}")
    print(f"  {'─'*75}")
    print(f"  {'Workload':25} {'Region':16} {'Compute':>9} {'Storage':>9} {'Network':>9} {'TOTAL':>9}")
    print(f"  {'─'*75}")
    for est, wl in estimates:
        print(f"  {wl.workload_name:25} {est.region:16} "
              f"₹{est.compute_cost:>8.4f} ₹{est.storage_cost:>8.4f} "
              f"₹{est.network_cost:>8.4f} ₹{est.total_cost:>8.4f}")
    print(f"  {'─'*75}")


def main():
    print("\nPhase 5 — Pricing & Cost Estimate Seeder")
    print("=" * 50)

    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        print("\n[1/2] Seeding pricing assumptions…")
        active = seed_pricing_assumptions(db)

        if active:
            print("\n[2/2] Generating sample cost estimates…")
            seed_sample_estimates(db, active)

        db.commit()
        print("\n  ✓ Committed.")
        print_estimate_table(db)

    except Exception as exc:
        db.rollback()
        import traceback; traceback.print_exc()
        print(f"\n  ✗ Error: {exc}")
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    main()
