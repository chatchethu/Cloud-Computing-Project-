# Functional Requirements

## Project: Resource Allocation in Cloud Data Centers

**Version**: 1.0  
**Status**: Approved  
**Last Updated**: 2026-10-02

---

## FR-1: Workload Management

### FR-1.1 — Workload Submission
The system **shall** accept workload submission via a REST API with the following required fields:
- `name` (string)
- `cpu_required` (float, vCores)
- `ram_required` (float, GB)
- `storage_required` (float, GB)
- `network_required` (float, Gbps)
- `runtime_estimate` (float, hours)
- `priority` (integer, 1–10)
- `sla_level` (enum: Critical / High / Medium / Low)
- `workload_type` (enum: Batch / Interactive / Streaming / Stateful)
- `deadline` (timestamp, optional)

### FR-1.2 — Workload Listing & Filtering
The system **shall** allow listing all workloads with filtering by: status, SLA level, priority, workload type, and date range.

### FR-1.3 — Workload Status Tracking
The system **shall** track the lifecycle of each workload:
`PENDING → QUEUED → RUNNING → COMPLETED | FAILED | CANCELLED`

### FR-1.4 — Workload Cancellation
The system **shall** allow cancellation of `PENDING` or `QUEUED` workloads and shall attempt graceful shutdown for `RUNNING` workloads.

---

## FR-2: Infrastructure Management

### FR-2.1 — Server/Instance Registration
The system **shall** allow registration of infrastructure resources (physical servers or cloud VM pools) with:
- `server_id`, `provider`, `region`
- `cpu_capacity`, `ram_capacity`, `storage_capacity`, `network_capacity`
- `idle_power` (Watts), `max_power` (Watts)
- `instance_type` (for cloud VMs)

### FR-2.2 — Real-Time Utilization Monitoring
The system **shall** ingest real-time utilization metrics (CPU %, RAM %, network I/O) from registered servers at a minimum interval of **60 seconds**.

### FR-2.3 — Utilization History
The system **shall** retain time-series utilization data for at least **90 days** for trend analysis and ML model training.

### FR-2.4 — Cloud Provider Adapters
The system **shall** support adapters for:
- **AWS** (EC2, ECS)
- **Azure** (VMs, AKS nodes)
- **GCP** (Compute Engine, GKE nodes)
- **Private Cloud** (via generic API)

---

## FR-3: Environmental Data Integration

### FR-3.1 — Carbon Intensity Ingestion
The system **shall** ingest real-time carbon intensity data (gCO₂e/kWh) per cloud region from at least one external source (e.g., Electricity Maps API, WattTime, or equivalent), updated at least every **5 minutes**.

### FR-3.2 — Electricity Price Ingestion
The system **shall** store electricity pricing data per region. Prices may be:
- Static (manually configured)
- Dynamic (fetched from provider pricing APIs)

### FR-3.3 — PUE Configuration
The system **shall** allow PUE (Power Usage Effectiveness) to be configured per data center. Default PUE = 1.5 if not specified.

### FR-3.4 — Carbon Intensity History
The system **shall** store historical carbon intensity data per region for at least **365 days** to support time-shift scheduling decisions and ML forecasting.

---

## FR-4: Optimization Engine

### FR-4.1 — Multi-Objective Allocation
The system **shall** compute resource allocation recommendations that minimize a weighted composite of:
- Monetary cost ($C$)
- Energy consumption ($E$, kWh)
- Carbon emissions ($CO_2$, gCO₂e)
- SLA violation penalty ($P_{SLA}$)

Subject to:
- Resource capacity constraints (CPU, RAM, storage, network)
- SLA deadline constraints
- Server availability constraints

### FR-4.2 — Configurable Weights
The system **shall** allow users to configure objective weights ($w_c, w_e, w_{co2}, w_s$) via the API and UI. Preconfigured profiles **shall** include:
- `COST_OPTIMIZED`: $w_c = 0.7, w_e = 0.1, w_{co2} = 0.1, w_s = 0.1$
- `CARBON_MINIMIZED`: $w_c = 0.1, w_e = 0.2, w_{co2} = 0.6, w_s = 0.1$
- `BALANCED`: $w_c = 0.25, w_e = 0.25, w_{co2} = 0.25, w_s = 0.25$
- `SLA_CRITICAL`: $w_c = 0.1, w_e = 0.1, w_{co2} = 0.1, w_s = 0.7$

### FR-4.3 — Pareto Frontier
The system **shall** generate a set of **Pareto-optimal allocations** (minimum 3, up to 10) for user review before committing an allocation.

### FR-4.4 — SLA Enforcement
The system **shall** treat SLA constraints for `Critical` workloads as **hard constraints** that must never be violated. For `High` workloads, a configurable soft penalty applies.

### FR-4.5 — Time-Shift Scheduling
For `Batch` and `Low`-priority workloads with a deadline, the system **shall** evaluate delaying allocation to a time window with lower carbon intensity or electricity price.

### FR-4.6 — Optimization Algorithms
The system **shall** implement at least two optimization algorithms:
1. **Weighted-sum linear program** (baseline, fast)
2. **Metaheuristic** (Genetic Algorithm or Simulated Annealing) for larger problem instances

### FR-4.7 — Allocation Output
For each optimization run, the system **shall** output:
- Recommended `provider`, `region`, `instance_type`, `instance_count`
- Estimated `cost` (₹/hr or $/hr), `energy_kwh`, `carbon_gco2e`
- `sla_risk` assessment (Low / Medium / High)
- `allocation_score` (0–1 composite objective)
- List of alternative Pareto-optimal allocations

---

## FR-5: Monitoring & Observability

### FR-5.1 — Real-Time Dashboard
The system **shall** provide a real-time web dashboard showing:
- Current workload queue and status
- Server utilization heatmap by region
- Live carbon intensity by region (map or table)
- Active allocation recommendations
- Historical cost, energy, and carbon trends (charts)

### FR-5.2 — Metrics Export
The system **shall** export metrics in Prometheus format at `/metrics` endpoint for integration with Grafana dashboards.

### FR-5.3 — Alerts
The system **shall** generate alerts for:
- Server utilization exceeding 85% threshold
- Carbon intensity exceeding user-defined threshold (gCO₂e/kWh)
- SLA deadline approaching within configurable warning window
- Optimizer failing to find a feasible solution

---

## FR-6: User & Access Management

### FR-6.1 — Authentication
The system **shall** support JWT-based authentication. All API endpoints **shall** require a valid token except `/health` and `/docs`.

### FR-6.2 — Role-Based Access Control (RBAC)
The system **shall** enforce the following roles:

| Role | Permissions |
|---|---|
| `Admin` | Full access: users, config, allocations, data |
| `Operator` | View infrastructure, trigger allocations, view reports |
| `Viewer` | Read-only access to dashboards and reports |

### FR-6.3 — Audit Log
The system **shall** maintain an immutable audit log of all: user logins, allocation triggers, configuration changes, and cancellations — with timestamp and actor identity.

---

## FR-7: Reporting & Export

### FR-7.1 — Allocation Reports
The system **shall** generate reports summarizing allocation decisions over a configurable time range, including:
- Total cost incurred
- Total energy consumed (kWh)
- Total carbon emitted (gCO₂e)
- Number of SLA violations

### FR-7.2 — Comparison Reports
The system **shall** generate a **strategy comparison report** comparing the multi-objective optimizer against:
1. Static (round-robin) allocation
2. Cost-only allocation
3. Energy-aware allocation
4. Carbon-aware allocation

### FR-7.3 — Export Formats
Reports **shall** be exportable as CSV and PDF.
