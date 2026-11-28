"""
Alembic Migration: 001 — Initial Schema (Phase 3)
====================================================
Creates all 9 Phase 3 tables with indexes.

Tables created (in FK dependency order):
  1. servers
  2. workloads
  3. server_telemetry
  4. workload_allocations
  5. electricity_prices
  6. carbon_intensity
  7. energy_measurements
  8. carbon_calculations
  9. optimization_runs
"""

from alembic import op
import sqlalchemy as sa

revision = "001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── 1. servers ────────────────────────────────────────────────────────────
    op.create_table(
        "servers",
        sa.Column("id",               sa.String(36),  primary_key=True),
        sa.Column("server_name",      sa.String(255), nullable=False),
        sa.Column("region",           sa.String(100), nullable=False),
        sa.Column("cpu_capacity",     sa.Float(),     nullable=False),
        sa.Column("ram_capacity",     sa.Float(),     nullable=False),
        sa.Column("storage_capacity", sa.Float(),     nullable=False),
        sa.Column("network_capacity", sa.Float(),     nullable=False),
        sa.Column("idle_power",       sa.Float(),     nullable=False),
        sa.Column("max_power",        sa.Float(),     nullable=False),
        sa.Column("pue",              sa.Float(),     nullable=False, server_default="1.5"),
        sa.Column("status",           sa.String(20),  nullable=False, server_default="active"),
        sa.Column("created_at",       sa.String(50),  nullable=False),
        sa.Column("updated_at",       sa.String(50),  nullable=False),
    )
    op.create_index("ix_servers_server_name",    "servers", ["server_name"],    unique=True)
    op.create_index("ix_servers_region",         "servers", ["region"])
    op.create_index("ix_servers_region_status",  "servers", ["region", "status"])

    # ── 2. workloads ──────────────────────────────────────────────────────────
    op.create_table(
        "workloads",
        sa.Column("id",               sa.String(36),  primary_key=True),
        sa.Column("workload_name",    sa.String(255), nullable=False),
        sa.Column("cpu_required",     sa.Float(),     nullable=False),
        sa.Column("ram_required",     sa.Float(),     nullable=False),
        sa.Column("storage_required", sa.Float(),     nullable=False),
        sa.Column("network_required", sa.Float(),     nullable=False),
        sa.Column("runtime_minutes",  sa.Float(),     nullable=False),
        sa.Column("priority",         sa.Integer(),   nullable=False, server_default="5"),
        sa.Column("sla_latency_ms",   sa.Float(),     nullable=False),
        sa.Column("deadline",         sa.String(50),  nullable=True),
        sa.Column("status",           sa.String(20),  nullable=False, server_default="pending"),
        sa.Column("created_at",       sa.String(50),  nullable=False),
        sa.Column("updated_at",       sa.String(50),  nullable=False),
    )
    op.create_index("ix_workloads_workload_name", "workloads", ["workload_name"])

    # ── 3. server_telemetry ───────────────────────────────────────────────────
    op.create_table(
        "server_telemetry",
        sa.Column("id",                  sa.String(36), primary_key=True),
        sa.Column("server_id",           sa.String(36), sa.ForeignKey("servers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("timestamp",           sa.String(50), nullable=False),
        sa.Column("cpu_utilization",     sa.Float(),    nullable=False),
        sa.Column("ram_utilization",     sa.Float(),    nullable=False),
        sa.Column("network_utilization", sa.Float(),    nullable=False),
        sa.Column("power_watts",         sa.Float(),    nullable=False),
        sa.Column("temperature",         sa.Float(),    nullable=True),
    )
    op.create_index("ix_telemetry_server_id",    "server_telemetry", ["server_id"])
    op.create_index("ix_telemetry_server_time",  "server_telemetry", ["server_id", "timestamp"])

    # ── 4. workload_allocations ───────────────────────────────────────────────
    op.create_table(
        "workload_allocations",
        sa.Column("id",              sa.String(36), primary_key=True),
        sa.Column("workload_id",     sa.String(36), sa.ForeignKey("workloads.id", ondelete="CASCADE"), nullable=False),
        sa.Column("server_id",       sa.String(36), sa.ForeignKey("servers.id"),  nullable=False),
        sa.Column("allocation_time", sa.String(50), nullable=False),
        sa.Column("status",          sa.String(20), nullable=False, server_default="recommended"),
        sa.Column("objective_value", sa.Float(),    nullable=False),
    )
    op.create_index("ix_allocation_workload_id",     "workload_allocations", ["workload_id"])
    op.create_index("ix_allocation_server_id",       "workload_allocations", ["server_id"])
    op.create_index("ix_allocation_workload_server", "workload_allocations", ["workload_id", "server_id"])

    # ── 5. electricity_prices ─────────────────────────────────────────────────
    op.create_table(
        "electricity_prices",
        sa.Column("id",            sa.String(36),  primary_key=True),
        sa.Column("region",        sa.String(100), nullable=False),
        sa.Column("timestamp",     sa.String(50),  nullable=False),
        sa.Column("price_per_kwh", sa.Float(),     nullable=False),
        sa.Column("currency",      sa.String(10),  nullable=False, server_default="USD"),
        sa.Column("source",        sa.String(100), nullable=False, server_default="static"),
    )
    op.create_index("ix_electricity_region",      "electricity_prices", ["region"])
    op.create_index("ix_electricity_region_time", "electricity_prices", ["region", "timestamp"])

    # ── 6. carbon_intensity ───────────────────────────────────────────────────
    op.create_table(
        "carbon_intensity",
        sa.Column("id",                  sa.String(36),  primary_key=True),
        sa.Column("region",              sa.String(100), nullable=False),
        sa.Column("timestamp",           sa.String(50),  nullable=False),
        sa.Column("carbon_gco2_per_kwh", sa.Float(),     nullable=False),
        sa.Column("source",              sa.String(100), nullable=False, server_default="static"),
    )
    op.create_index("ix_carbon_region",      "carbon_intensity", ["region"])
    op.create_index("ix_carbon_region_time", "carbon_intensity", ["region", "timestamp"])

    # ── 7. energy_measurements ────────────────────────────────────────────────
    op.create_table(
        "energy_measurements",
        sa.Column("id",               sa.String(36),  primary_key=True),
        sa.Column("server_id",        sa.String(36),  sa.ForeignKey("servers.id"),                      nullable=False),
        sa.Column("workload_id",      sa.String(36),  sa.ForeignKey("workloads.id", ondelete="CASCADE"), nullable=False),
        sa.Column("timestamp",        sa.String(50),  nullable=False),
        sa.Column("power_watts",      sa.Float(),     nullable=False),
        sa.Column("runtime_hours",    sa.Float(),     nullable=False),
        sa.Column("energy_kwh",       sa.Float(),     nullable=False),
        sa.Column("measurement_type", sa.String(20),  nullable=False),
    )
    op.create_index("ix_energy_server_id",       "energy_measurements", ["server_id"])
    op.create_index("ix_energy_workload_id",     "energy_measurements", ["workload_id"])
    op.create_index("ix_energy_server_workload", "energy_measurements", ["server_id", "workload_id"])
    op.create_index("ix_energy_type_time",       "energy_measurements", ["measurement_type", "timestamp"])

    # ── 8. carbon_calculations ────────────────────────────────────────────────
    op.create_table(
        "carbon_calculations",
        sa.Column("id",               sa.String(36),  primary_key=True),
        sa.Column("workload_id",      sa.String(36),  sa.ForeignKey("workloads.id", ondelete="CASCADE"), nullable=False),
        sa.Column("energy_kwh",       sa.Float(),     nullable=False),
        sa.Column("carbon_intensity", sa.Float(),     nullable=False),
        sa.Column("carbon_kg",        sa.Float(),     nullable=False),
        sa.Column("region",           sa.String(100), nullable=False),
        sa.Column("timestamp",        sa.String(50),  nullable=False),
        sa.Column("source",           sa.String(100), nullable=False, server_default="static"),
    )
    op.create_index("ix_carbon_calc_workload_id",   "carbon_calculations", ["workload_id"])
    op.create_index("ix_carbon_calc_workload_time", "carbon_calculations", ["workload_id", "timestamp"])
    op.create_index("ix_carbon_calc_region_time",   "carbon_calculations", ["region", "timestamp"])

    # ── 9. optimization_runs ──────────────────────────────────────────────────
    op.create_table(
        "optimization_runs",
        sa.Column("id",              sa.String(36),  primary_key=True),
        sa.Column("workload_id",     sa.String(36),  sa.ForeignKey("workloads.id", ondelete="CASCADE"), nullable=False),
        sa.Column("algorithm",       sa.String(50),  nullable=False, server_default="greedy_weighted_sum"),
        sa.Column("cost_weight",     sa.Float(),     nullable=False, server_default="0.25"),
        sa.Column("energy_weight",   sa.Float(),     nullable=False, server_default="0.25"),
        sa.Column("carbon_weight",   sa.Float(),     nullable=False, server_default="0.25"),
        sa.Column("sla_weight",      sa.Float(),     nullable=False, server_default="0.25"),
        sa.Column("objective_value", sa.Float(),     nullable=False),
        sa.Column("runtime_ms",      sa.Float(),     nullable=False),
        sa.Column("created_at",      sa.String(50),  nullable=False),
        sa.Column("updated_at",      sa.String(50),  nullable=False),
    )
    op.create_index("ix_opt_run_workload_id",   "optimization_runs", ["workload_id"])
    op.create_index("ix_opt_run_workload_algo", "optimization_runs", ["workload_id", "algorithm"])
    op.create_index("ix_opt_run_created",       "optimization_runs", ["created_at"])


def downgrade() -> None:
    # Drop in reverse dependency order
    op.drop_table("optimization_runs")
    op.drop_table("carbon_calculations")
    op.drop_table("energy_measurements")
    op.drop_table("carbon_intensity")
    op.drop_table("electricity_prices")
    op.drop_table("workload_allocations")
    op.drop_table("server_telemetry")
    op.drop_table("workloads")
    op.drop_table("servers")
