# Problem Statement

## Project Title
**Resource Allocation in Cloud Data Centers: Balancing Cost Optimization and Sustainability to Reduce Carbon Footprint**

---

## 1. Context

Cloud computing has become the dominant computing paradigm, with global data center energy consumption projected to exceed 1,000 TWh annually by 2030. Cloud providers operate massive data centers across multiple geographic regions, each with different electricity prices, renewable energy mixes, and real-time carbon intensities. Traditional resource allocation strategies in cloud data centers optimize for a **single objective** — typically minimizing monetary cost or maximizing server utilization. This narrow focus has two critical blind spots:

1. **Economic inefficiency**: Cost-only allocation ignores time-varying electricity prices and often schedules workloads during expensive peak periods.
2. **Environmental damage**: Ignoring carbon intensity leads to workloads running in regions powered primarily by fossil fuels, producing avoidable CO₂ emissions.

As regulatory pressure (EU Carbon Border Adjustment Mechanism, SEC climate disclosure rules) and enterprise sustainability mandates increase, cloud platforms require **multi-objective resource allocation** that balances cost, energy, carbon emissions, and Service Level Agreement (SLA) compliance simultaneously.

---

## 2. The Core Problem

Given a set of **incoming cloud workloads** (each characterized by CPU, RAM, storage, network, runtime, priority, and SLA tier) and a set of **available infrastructure** (servers/VMs characterized by capacity, current utilization, power consumption, region, and associated environmental metrics), the system must decide:

> **Which server(s) or cloud instance(s) should each workload be allocated to, and when, such that the total monetary cost, energy consumption, and carbon emissions are minimized, while all SLA constraints are satisfied?**

This is a **multi-objective combinatorial optimization problem** that is NP-hard in the general case and must be solved in near-real-time in a production cloud environment.

---

## 3. Why Existing Solutions Are Insufficient

| Approach | Limitation |
|---|---|
| First-Fit / Best-Fit (bin-packing) | No energy or carbon awareness; purely capacity-driven |
| Cost-minimization only | Ignores carbon impact; allocates to cheapest region regardless of emissions |
| Energy-aware scheduling | Reduces power consumption but ignores carbon intensity of the electricity source |
| Carbon-aware scheduling | Does not account for monetary cost or SLA constraints |
| Static threshold policies | Cannot adapt to dynamic workload patterns or real-time carbon data |

No existing production system jointly optimizes all four dimensions: **cost, energy, carbon, and SLA**.

---

## 4. System Inputs

### 4.1 Workload Inputs
| Field | Type | Unit | Description |
|---|---|---|---|
| `cpu_required` | Float | vCores | Number of virtual CPU cores the workload needs |
| `ram_required` | Float | GB | RAM memory required |
| `storage_required` | Float | GB | Persistent storage required |
| `network_required` | Float | Gbps | Network bandwidth required |
| `runtime_estimate` | Float | Hours | Expected execution duration |
| `priority` | Integer | 1–10 | Business priority (10 = highest) |
| `sla_level` | Enum | — | `Critical`, `High`, `Medium`, `Low` |
| `deadline` | Timestamp | UTC | Hard deadline for completion (optional) |
| `workload_type` | Enum | — | `Batch`, `Interactive`, `Streaming`, `Stateful` |

### 4.2 Infrastructure Inputs
| Field | Type | Unit | Description |
|---|---|---|---|
| `server_id` | UUID | — | Unique identifier for the physical or virtual server |
| `cpu_capacity` | Float | vCores | Total CPU capacity |
| `ram_capacity` | Float | GB | Total RAM capacity |
| `storage_capacity` | Float | GB | Total storage capacity |
| `network_capacity` | Float | Gbps | Total network capacity |
| `cpu_utilization` | Float | % | Current CPU utilization (0–100) |
| `ram_utilization` | Float | % | Current RAM utilization (0–100) |
| `idle_power` | Float | Watts | Power drawn by server at zero load |
| `max_power` | Float | Watts | Power drawn by server at full load |
| `region` | String | — | Cloud region identifier (e.g., `ap-south-1`, `westeurope`) |
| `provider` | Enum | — | `AWS`, `Azure`, `GCP`, `Private` |

### 4.3 Environmental Inputs
| Field | Type | Unit | Description |
|---|---|---|---|
| `electricity_price` | Float | USD/kWh | Real-time or forecasted electricity price at the data center |
| `carbon_intensity` | Float | gCO₂e/kWh | Real-time grid carbon intensity for the region |
| `pue` | Float | Ratio | Power Usage Effectiveness of the data center (≥ 1.0) |

---

## 5. System Outputs

For each workload, the system produces a **concrete allocation recommendation**:

| Output Field | Example Value | Description |
|---|---|---|
| `provider` | `AWS` | Recommended cloud provider |
| `region` | `ap-south-1` (Mumbai) | Recommended deployment region |
| `instance_type` | `c7i.large` | Recommended instance type |
| `instance_count` | `4` | Number of instances to provision |
| `estimated_cost` | `₹342/hour` | Projected monetary cost |
| `energy_kwh` | `2.4 kWh` | Estimated energy consumption |
| `carbon_gco2e` | `810 gCO₂e` | Estimated carbon emissions |
| `sla_risk` | `Low` | SLA violation risk assessment |
| `allocation_score` | `0.87` | Composite optimization objective score |
| `alternative_allocations` | `[...]` | Pareto-optimal alternative recommendations |

---

## 6. Problem Scope

**In scope:**
- Multi-objective resource allocation across multiple cloud regions and providers
- Real-time carbon intensity integration
- SLA-constrained scheduling
- Cost, energy, and carbon trade-off analysis
- Workload types: Batch, Interactive, Streaming

**Out of scope (for this phase):**
- Intra-server process scheduling (OS-level)
- Network routing optimization
- Auto-scaling of individual microservices
- Hardware procurement decisions

---

## 7. Impact Statement

A system that successfully solves this problem would enable cloud operators and tenants to:
- **Reduce carbon emissions** by routing workloads to low-carbon regions during clean energy windows
- **Lower operational costs** by 15–30% through time-shifted batch workload scheduling
- **Meet SLA commitments** reliably through constraint-driven allocation
- **Demonstrate compliance** with ESG reporting requirements using auditable allocation decisions
