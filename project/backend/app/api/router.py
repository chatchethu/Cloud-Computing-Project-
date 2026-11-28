from fastapi import APIRouter
from app.api.v1 import workloads, servers, optimization, carbon, datacenter, cost, energy, milestone, prediction
from app.api.v1 import aws_inventory  # Phase 1 — Live AWS EC2 Inventory
from app.api.v1 import aws_metrics    # Phase 2 — CloudWatch + Worker Health
from app.api.v1 import aws_workloads  # Phase 3 — Real Workload Execution & Routing
from app.api.v1 import aws_billing    # Phase 4 — AWS Cost Explorer & D1–D7 Financials
from app.api.v1 import aws_energy     # Phase 5 — Validated Energy Measurement & Modeling
from app.api.v1 import aws_carbon     # Phase 6 — Live Carbon & Sustainability (LBM/MBM)
from app.api.v1 import aws_alerts     # Phase 10 — Monitoring & Operational Alerts
from app.api.v1 import crossregion    # Cross-Region Green Orchestrator (Phases 3–5)
from app.api.v1 import metrics_ingestion  # Phase 1 — Agent Telemetry Ingestion
from app.api.v1 import capacity           # Phase 2 — Capacity & Server Classification
from app.api.v1 import allocation_router   # Phase 3 — Workload Allocator Module

api_router = APIRouter()

api_router.include_router(workloads.router)
api_router.include_router(servers.router)
api_router.include_router(optimization.router)
api_router.include_router(carbon.router)
api_router.include_router(datacenter.router)
api_router.include_router(cost.router)
api_router.include_router(energy.router)
api_router.include_router(milestone.router)
api_router.include_router(prediction.router)
# Phase 1: Live AWS EC2 inventory (DescribeInstances)
api_router.include_router(aws_inventory.router)
# Phase 2: CloudWatch metrics + Worker health probes
api_router.include_router(aws_metrics.router)
# Phase 3: Real Workload Execution & Routing
api_router.include_router(aws_workloads.router)
# Phase 4: AWS Cost Explorer & D1–D7 Financials
api_router.include_router(aws_billing.router)
# Phase 5: Validated Energy Measurement & Modeling
api_router.include_router(aws_energy.router)
# Phase 6: Live Carbon & Sustainability (LBM/MBM)
api_router.include_router(aws_carbon.router)
# Phase 10: Monitoring & Operational Alerts
api_router.include_router(aws_alerts.router)
# Cross-Region Green Orchestrator (Phases 3–5 of Implementation Plan)
api_router.include_router(crossregion.router)
# Phase 1: Real-Time Server Metrics Agent Ingestion
api_router.include_router(metrics_ingestion.router)
# Phase 2: Capacity Calculation Engine & Server Classification
api_router.include_router(capacity.router)
# Phase 3: Sustainable Workload Allocator
api_router.include_router(allocation_router.router)
