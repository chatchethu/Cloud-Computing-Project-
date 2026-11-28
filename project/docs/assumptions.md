# Assumptions

## Project: Resource Allocation in Cloud Data Centers

**Version**: 1.0  
**Status**: Approved  
**Last Updated**: 2026-10-02

---

## Overview

The following assumptions bound the scope of the system and represent decisions made in the absence of full real-world constraints. Each assumption is documented along with its justification and potential impact if it proves invalid.

---

## A-1: Workload Resource Requirements Are Known In Advance

**Assumption**: The CPU, RAM, storage, and network requirements for each workload are provided at submission time and are accurate estimates.

**Justification**: Realistic for batch and analytical workloads. Operators submitting scheduled jobs typically know resource requirements (or can estimate via profiling).

**Impact if Invalid**: Allocation decisions may over- or under-provision resources. A future phase will incorporate ML-based workload profiling to predict requirements from historical runs.

---

## A-2: Runtime Estimates Are Reasonably Accurate (±30%)

**Assumption**: The `runtime_estimate` provided for each workload is within ±30% of the actual runtime.

**Justification**: This bound is consistent with commonly reported profiling accuracy for batch and data processing workloads. Runtime accuracy directly impacts energy and carbon estimates.

**Impact if Invalid**: Cost and carbon emissions predictions will be inaccurate. SLA deadlines may be missed if execution is significantly longer than estimated. Monitoring will trigger SLA warnings to compensate.

---

## A-3: Carbon Intensity Data Is Available per Region

**Assumption**: Real-time or near-real-time carbon intensity data (gCO₂e/kWh) is available for all cloud regions used, via external APIs such as Electricity Maps or WattTime.

**Justification**: Both APIs provide global coverage including major cloud regions in the US, EU, India, and Asia Pacific.

**Impact if Invalid**: For regions where live data is unavailable, the system will fall back to static annual average carbon intensity figures from publicly available sources (IEA, EPA eGrid, CEA India). This fallback reduces the precision of carbon estimates but does not break the system.

---

## A-4: Server Power Consumption Follows a Linear Model

**Assumption**: Server power consumption scales **linearly** between `idle_power` (at 0% utilization) and `max_power` (at 100% utilization):

$$P(u) = P_{\text{idle}} + (P_{\text{max}} - P_{\text{idle}}) \cdot u$$

where $u \in [0, 1]$ is the CPU utilization fraction.

**Justification**: The linear model is widely used in data center energy research (Barroso & Hölzle, 2007) and provides a good approximation for most server classes. Non-linear fan power draw at high utilization is considered negligible for this model.

**Impact if Invalid**: Energy consumption estimates may deviate from actuals. A polynomial or measured power curve can be substituted in Phase 4 using server-specific calibration data.

---

## A-5: PUE Is Static per Data Center

**Assumption**: The Power Usage Effectiveness (PUE) of each data center is a **constant value** (not time-varying).

**Justification**: PUE values reported by cloud providers (AWS, Azure, GCP publish annual average PUEs between 1.1 and 1.5) are stable approximations. Seasonal variation exists but is small relative to inter-region carbon intensity differences.

**Impact if Invalid**: Energy estimates will be slightly off during seasonal extremes. Future versions can ingest time-varying PUE if provider APIs support it.

---

## A-6: One Workload Maps to One Server/Instance Pool

**Assumption**: Each workload is allocated to a **single** server or instance type in a single region. Workloads are not split across multiple servers or regions.

**Justification**: Simplifies the optimization formulation to a well-studied assignment problem. This assumption holds for most batch and analytical workloads.

**Impact if Invalid**: Distributed or microservice-based workloads that naturally span multiple nodes are not optimally handled. Distributed workload support is planned for Phase 7.

---

## A-7: Cloud Provider Pricing Is Available via API or Static Lookup

**Assumption**: Instance pricing data is either fetched from cloud provider pricing APIs (AWS Pricing API, Azure Retail Prices API) or stored as static lookup tables updated monthly.

**Justification**: All three major providers publish pricing via APIs. Spot/preemptible pricing volatility is handled by allowing a configurable uncertainty margin.

**Impact if Invalid**: Cost estimates will be inaccurate if pricing tables are stale. An alert will be triggered if price data is older than 24 hours.

---

## A-8: The System Produces Recommendations, Not Automatic Deployment

**Assumption**: In its initial version, the system **recommends** allocations; a human operator approves before actual cloud resources are provisioned.

**Justification**: Fully autonomous provisioning requires trusted cloud credentials and thorough testing. Human-in-the-loop approval reduces risk during the research and validation phase.

**Impact if Invalid**: No direct impact on system correctness. Automatic approval mode will be introduced in Phase 10 as an optional feature with configurable auto-approve thresholds.

---

## A-9: SLA is Expressed as a Deadline and Performance Tier

**Assumption**: SLA for this system is defined as:
1. A **deadline** (the workload must complete by time $T$)
2. A **performance tier** (Critical / High / Medium / Low) that determines the penalty weight for deadline violations

**Justification**: This is the simplest tractable SLA formulation for resource allocation. More complex SLAs (e.g., response time percentile targets for interactive workloads) are deferred to a later phase.

**Impact if Invalid**: Interactive and streaming workloads with latency-based SLAs are not fully modeled in Phase 1. A latency SLA model will be added in Phase 5.

---

## A-10: Development and Testing Use SQLite; Production Uses PostgreSQL

**Assumption**: Local development and automated testing use SQLite for simplicity. All production deployments use PostgreSQL 15+ with TimescaleDB extension for time-series data.

**Justification**: Reduces developer environment setup complexity. SQLAlchemy's dialect abstraction makes this switch transparent in application code.

**Impact if Invalid**: None for production correctness. Developers must run PostgreSQL for full feature testing (e.g., TimescaleDB-specific time-bucket queries).

---

## A-11: Network Latency Between Cloud Regions Is Not Modeled

**Assumption**: This system does not model cross-region network latency or data transfer costs as allocation constraints.

**Justification**: These factors are workload-specific and require detailed network topology knowledge. They will be incorporated as optional constraint inputs in a later phase.

**Impact if Invalid**: For latency-sensitive distributed workloads, co-location constraints may be violated. Operators can manually filter to a preferred region as a workaround.
