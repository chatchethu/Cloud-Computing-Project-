"""
Alembic Migration: 003 — Energy Estimates Table (Phase 6)
===========================================================
Creates: energy_estimates

Separate from energy_measurements (Phase 3, telemetry) —
this table stores on-demand API-driven energy calculations.
"""

from alembic import op
import sqlalchemy as sa

revision = "003_energy"
down_revision = "002_pricing"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "energy_estimates",
        sa.Column("id",                  sa.String(36),   primary_key=True),
        # FKs (nullable — estimates can be ad-hoc without linked entities)
        sa.Column("server_id",           sa.String(36),
                  sa.ForeignKey("servers.id"),              nullable=True),
        sa.Column("workload_id",         sa.String(36),
                  sa.ForeignKey("workloads.id",
                                ondelete="SET NULL"),        nullable=True),
        # Input snapshot
        sa.Column("idle_power_w",        sa.Float(),        nullable=False),
        sa.Column("max_power_w",         sa.Float(),        nullable=False),
        sa.Column("utilization_percent", sa.Float(),        nullable=False),
        sa.Column("power_w",             sa.Float(),        nullable=False),
        sa.Column("runtime_hours",       sa.Float(),        nullable=False),
        sa.Column("region",              sa.String(100),    nullable=False,
                  server_default="default"),
        # Results
        sa.Column("it_energy_kwh",       sa.Float(),        nullable=False),
        sa.Column("pue",                 sa.Float(),        nullable=False),
        sa.Column("facility_energy_kwh", sa.Float(),        nullable=False),
        # Flags
        sa.Column("estimated",           sa.Boolean(),      nullable=False,
                  server_default="1"),
        sa.Column("source",              sa.String(30),     nullable=False,
                  server_default="power_model"),
        # Audit
        sa.Column("created_at",          sa.String(50),     nullable=False),
        sa.Column("updated_at",          sa.String(50),     nullable=False),
    )
    op.create_index("ix_energy_estimates_workload",  "energy_estimates", ["workload_id"])
    op.create_index("ix_energy_estimates_server",    "energy_estimates", ["server_id"])
    op.create_index("ix_energy_estimates_estimated", "energy_estimates", ["estimated"])
    op.create_index("ix_energy_estimates_created",   "energy_estimates", ["created_at"])


def downgrade() -> None:
    op.drop_table("energy_estimates")
