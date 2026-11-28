# Objectives

## Project: Resource Allocation in Cloud Data Centers

---

## 1. Primary Research Objective

To design, implement, and empirically evaluate a **multi-objective resource allocation system** for cloud data centers that simultaneously minimizes monetary cost, energy consumption, and carbon emissions, while guaranteeing adherence to workload Service Level Agreement (SLA) constraints.

---

## 2. Optimization Objective Function

The system minimizes a weighted composite objective:

$$
\text{Minimize } \mathcal{F}(x) = w_c \cdot \hat{C}(x) + w_e \cdot \hat{E}(x) + w_{co2} \cdot \widehat{CO_2}(x) + w_s \cdot \hat{P}_{SLA}(x)
$$

Where:

| Symbol | Meaning | Formula |
|---|---|---|
| $\hat{C}(x)$ | Normalized monetary cost | $\sum_{i} \sum_{j} x_{ij} \cdot \text{price}_{j} \cdot \text{runtime}_{i}$ |
| $\hat{E}(x)$ | Normalized energy consumption (kWh) | $\sum_{j} \left(P_{\text{idle},j} + (P_{\text{max},j} - P_{\text{idle},j}) \cdot u_j\right) \cdot \text{PUE}_j / 1000$ |
| $\widehat{CO_2}(x)$ | Normalized carbon emissions (gCO₂e) | $\hat{E}(x) \cdot \text{CI}_j$ where $\text{CI}_j$ is carbon intensity of region $j$ |
| $\hat{P}_{SLA}(x)$ | Normalized SLA penalty | $\sum_{i} \delta_i \cdot \text{sla\_weight}_i$ where $\delta_i = 1$ if SLA violated |
| $w_c, w_e, w_{co2}, w_s$ | Configurable weights | User-defined; $w_c + w_e + w_{co2} + w_s = 1$ |

The normalization $\hat{\cdot}$ maps each objective to $[0, 1]$ for comparability.

**Binary decision variable**: $x_{ij} \in \{0, 1\}$ — workload $i$ is assigned to server/instance $j$.

---

## 3. Specific Objectives

### 3.1 Technical Objectives

| ID | Objective | Success Criterion |
|---|---|---|
| OBJ-T1 | Implement multi-objective optimizer | Optimizer produces Pareto-optimal allocations for given workload sets |
| OBJ-T2 | Integrate real-time carbon intensity data | System consumes and stores live gCO₂e/kWh per region with <5-minute granularity |
| OBJ-T3 | Enforce SLA constraints | Zero Critical-SLA violations in steady-state operation; <2% for High-SLA |
| OBJ-T4 | Model server energy consumption | Energy model using idle/max power and PUE accurate to within ±10% of measured values |
| OBJ-T5 | Support multi-cloud and multi-region | System covers at least AWS, Azure, GCP, and private cloud infrastructure |
| OBJ-T6 | Produce allocation recommendations in <2 seconds | p95 response latency for allocation API ≤ 2,000ms for up to 100 simultaneous workloads |

### 3.2 Research Objectives

| ID | Objective |
|---|---|
| OBJ-R1 | Quantify the cost-carbon trade-off curve across 5 weight configurations |
| OBJ-R2 | Demonstrate that carbon-aware allocation reduces emissions by ≥20% vs. cost-only baseline |
| OBJ-R3 | Show that time-varying carbon intensity exploitation reduces average allocation carbon by ≥15% |
| OBJ-R4 | Establish that SLA violation rate remains ≤1% under multi-objective optimization vs. single-objective |
| OBJ-R5 | Provide comparative evaluation against 4 baseline strategies |

### 3.3 System Objectives

| ID | Objective |
|---|---|
| OBJ-S1 | Build production-ready REST API with authentication and RBAC |
| OBJ-S2 | Provide real-time monitoring dashboard (Prometheus + Grafana) |
| OBJ-S3 | Persist all allocation decisions with full audit trail |
| OBJ-S4 | Support Kubernetes deployment with horizontal scaling |

---

## 4. Secondary Objectives

- Enable **configurable weight profiles** (cost-optimized, carbon-minimized, balanced) via the UI
- Expose Pareto frontier visualizations for trade-off analysis
- Log every optimization run with full provenance for reproducibility
- Provide a REST API that external orchestration tools (e.g., Kubernetes schedulers) can integrate with

---

## 5. Objective Priority Ordering

When objectives conflict (which they will), the system resolves them in this order:

1. **SLA compliance** — Hard constraint; never violated for Critical workloads
2. **Capacity constraints** — Cannot allocate beyond physical limits
3. **Weighted objective** $\mathcal{F}(x)$ — Minimized subject to constraints 1 and 2
4. **Cost** — Acts as tiebreaker when objective scores are equal

---

## 6. Non-Goals (Explicit)

- This system does **not** auto-scale individual application replicas
- This system does **not** perform OS-level CPU scheduling
- This system does **not** replace cloud provider native schedulers — it produces recommendations
- Carbon offset purchasing is **not** in scope
