"""
Alembic Migration: 002 — Pricing Tables (Phase 5)
====================================================
Creates two new tables:
  1. pricing_assumptions — versioned pricing configurations
  2. cost_estimates      — per-request cost breakdown records

Both tables reference Phase 3 tables (workloads, servers).
"""

from alembic import op
import sqlalchemy as sa

revision = "002_pricing"
down_revision = "001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── 1. pricing_assumptions ────────────────────────────────────────────────
    op.create_table(
        "pricing_assumptions",
        sa.Column("id",                        sa.String(36),   primary_key=True),
        sa.Column("name",                      sa.String(100),  nullable=False),
        sa.Column("version",                   sa.String(20),   nullable=False, server_default="1.0"),
        sa.Column("description",               sa.String(500),  nullable=True),
        sa.Column("currency",                  sa.String(10),   nullable=False, server_default="INR"),
        sa.Column("is_active",                 sa.Boolean(),    nullable=False, server_default="1"),
        # Compute rates
        sa.Column("cpu_rate_per_core_hour",    sa.Float(),      nullable=False, server_default="0.05"),
        sa.Column("ram_rate_per_gb_hour",      sa.Float(),      nullable=False, server_default="0.01"),
        # Storage rate
        sa.Column("storage_rate_per_gb_hour",  sa.Float(),      nullable=False, server_default="0.002"),
        # Network rate
        sa.Column("network_rate_per_gb",       sa.Float(),      nullable=False, server_default="0.001"),
        # Optional JSON
        sa.Column("region_multipliers",        sa.String(2000), nullable=True),
        # Audit
        sa.Column("created_at",                sa.String(50),   nullable=False),
        sa.Column("updated_at",                sa.String(50),   nullable=False),
    )
    op.create_index("ix_pricing_assumptions_is_active", "pricing_assumptions", ["is_active"])

    # ── 2. cost_estimates ─────────────────────────────────────────────────────
    op.create_table(
        "cost_estimates",
        sa.Column("id",                    sa.String(36),  primary_key=True),
        sa.Column("pricing_assumption_id", sa.String(36),
                  sa.ForeignKey("pricing_assumptions.id"), nullable=False),
        sa.Column("workload_id",           sa.String(36),
                  sa.ForeignKey("workloads.id", ondelete="SET NULL"), nullable=True),
        sa.Column("server_id",             sa.String(36),
                  sa.ForeignKey("servers.id"), nullable=True),
        # Input snapshot
        sa.Column("cpu_required",          sa.Float(),     nullable=False),
        sa.Column("ram_required",          sa.Float(),     nullable=False),
        sa.Column("storage_required",      sa.Float(),     nullable=False),
        sa.Column("network_required",      sa.Float(),     nullable=False),
        sa.Column("runtime_hours",         sa.Float(),     nullable=False),
        sa.Column("region",                sa.String(100), nullable=False, server_default="default"),
        # Cost components
        sa.Column("compute_cost",          sa.Float(),     nullable=False),
        sa.Column("storage_cost",          sa.Float(),     nullable=False),
        sa.Column("network_cost",          sa.Float(),     nullable=False),
        sa.Column("total_cost",            sa.Float(),     nullable=False),
        sa.Column("currency",              sa.String(10),  nullable=False, server_default="INR"),
        # Type flag
        sa.Column("estimated",             sa.Boolean(),   nullable=False, server_default="1"),
        sa.Column("status",                sa.String(20),  nullable=False, server_default="pending"),
        # Audit
        sa.Column("created_at",            sa.String(50),  nullable=False),
        sa.Column("updated_at",            sa.String(50),  nullable=False),
    )
    op.create_index("ix_cost_estimates_workload",   "cost_estimates", ["workload_id"])
    op.create_index("ix_cost_estimates_server",     "cost_estimates", ["server_id"])
    op.create_index("ix_cost_estimates_estimated",  "cost_estimates", ["estimated"])
    op.create_index("ix_cost_estimates_created",    "cost_estimates", ["created_at"])
    op.create_index("ix_cost_estimates_assumption", "cost_estimates", ["pricing_assumption_id"])


def downgrade() -> None:
    op.drop_table("cost_estimates")
    op.drop_table("pricing_assumptions")
