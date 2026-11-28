"""
Alembic Migration: 004 — Carbon Estimates Table (Phase 7)
===========================================================
Creates: carbon_estimates
Records every on-demand carbon estimation call, including provenance
and temporal optimization fields for RQ2/RQ4.
"""

from alembic import op
import sqlalchemy as sa

revision = "004_carbon"
down_revision = "003_energy"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        "carbon_estimates",
        sa.Column("id",                        sa.String(36), primary_key=True),
        sa.Column("workload_id",               sa.String(36), sa.ForeignKey("workloads.id", ondelete="SET NULL"), nullable=True),
        sa.Column("server_id",                 sa.String(36), sa.ForeignKey("servers.id"), nullable=True),
        # Inputs
        sa.Column("energy_kwh",                sa.Float(), nullable=False),
        sa.Column("carbon_intensity_gco2_kwh", sa.Float(), nullable=False),
        sa.Column("region",                    sa.String(100), nullable=False, server_default="default"),
        sa.Column("hour_of_day",               sa.Float(), nullable=True),
        # Results
        sa.Column("carbon_gco2",               sa.Float(), nullable=False),
        sa.Column("carbon_kg",                 sa.Float(), nullable=False),
        # Temporal optimization
        sa.Column("temporal_optimized",        sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("best_hour",                 sa.Float(), nullable=True),
        sa.Column("potential_saving_gco2",     sa.Float(), nullable=True),
        sa.Column("potential_saving_pct",      sa.Float(), nullable=True),
        # Flags
        sa.Column("estimated",                 sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("source",                    sa.String(20), nullable=False, server_default="static"),
        # Audit
        sa.Column("created_at",                sa.String(50), nullable=False),
        sa.Column("updated_at",                sa.String(50), nullable=False),
    )
    op.create_index("ix_carbon_estimates_workload", "carbon_estimates", ["workload_id"])
    op.create_index("ix_carbon_estimates_server",   "carbon_estimates", ["server_id"])
    op.create_index("ix_carbon_estimates_region",   "carbon_estimates", ["region"])
    op.create_index("ix_carbon_estimates_estimated","carbon_estimates", ["estimated"])
    op.create_index("ix_carbon_estimates_created",  "carbon_estimates", ["created_at"])

def downgrade() -> None:
    op.drop_table("carbon_estimates")
