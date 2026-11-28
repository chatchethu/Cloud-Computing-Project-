# Research Questions

## Project: Resource Allocation in Cloud Data Centers

**Version**: 1.0  
**Status**: Approved  
**Last Updated**: 2026-10-02

---

## Overview

These five research questions constitute the scientific core of this project. Each question is formally stated, grounded in the literature gap, and mapped to the experimental evaluation strategy that will be used to answer it in later phases of the project.

---

## RQ1: How can cloud resources be allocated while jointly considering cost, energy, and carbon emissions?

### Background
Traditional cloud schedulers (e.g., Kubernetes default scheduler, AWS auto-scaling groups) optimize for a single objective — typically CPU utilization or monetary cost. A multi-objective formulation that jointly minimizes cost $C$, energy consumption $E$, and carbon emissions $CO_2$ is mathematically more complex because the objectives may be contradictory: the cheapest region is not always the least energy-intensive, and the lowest-energy allocation may not have the lowest carbon intensity.

### Research Gap
While multi-objective optimization (MOO) has been studied in high-performance computing (HPC) scheduling, its application to **cloud resource allocation with real-time carbon data** remains limited. Most existing work treats carbon as a post-hoc metric, not a real-time optimization variable.

### Hypothesis
A weighted-sum multi-objective formulation with normalized objectives and constraint-based SLA enforcement can produce allocations that Pareto-dominate single-objective baselines on all three dimensions simultaneously.

### Evaluation Strategy
- Formulate the MOO problem as a weighted-sum linear program
- Solve using OR-Tools CP-SAT solver
- Benchmark on a synthetic workload trace (n = 500 workloads, 50 servers across 5 regions)
- Compare allocation outcomes (cost, energy, carbon) against 4 baselines under the same workload

### Expected Output
- Mathematical proof of the feasibility of joint optimization
- Empirical Pareto frontier showing trade-off curves between all three objectives
- Table: average cost, energy, carbon reduction vs. each baseline strategy

---

## RQ2: How does time-varying carbon intensity affect allocation decisions?

### Background
Carbon intensity of electricity grids varies significantly over time (day/night cycle, renewable generation) and geography. For example, the UK grid carbon intensity varies from ~30 gCO₂e/kWh (windy night) to ~250 gCO₂e/kWh (peak demand, gas peakers). A system unaware of this variation will schedule workloads uniformly and miss opportunities to shift load to cleaner windows.

### Research Gap
Time-shifting strategies have been studied for demand-response energy management but have not been systematically evaluated for their impact on **cloud workload carbon footprint** under SLA constraints.

### Hypothesis
For `Batch` and `Low`-priority workloads with non-immediate deadlines, exploiting time-varying carbon intensity can reduce carbon emissions by ≥15% compared to immediate-scheduling baselines, without SLA violations.

### Evaluation Strategy
- Use 30 days of historical carbon intensity data for 5 cloud regions (UK, Germany, India, US-East, Singapore)
- Simulate batch workload arrivals with deadlines of 4–24 hours
- Compare: (a) immediate allocation, (b) carbon-optimal time-shifted allocation
- Measure: carbon savings, cost impact, SLA compliance rate
- Use the system's time-shift scheduling module (FR-4.5)

### Expected Output
- Time-series chart: carbon intensity vs. scheduled workload count across 24 hours
- Bar chart: average carbon per workload under immediate vs. time-shifted scheduling
- Sensitivity analysis: carbon savings vs. allowed delay window (1h, 4h, 8h, 24h)

---

## RQ3: How can sustainability objectives be optimized without violating SLA constraints?

### Background
The core tension in sustainable cloud scheduling is that carbon-optimal decisions (run workloads during off-peak, low-carbon windows) conflict with performance objectives (run workloads immediately, in the nearest region). The system must navigate this tension without degrading service quality.

### Research Gap
Existing SLA-aware energy schedulers (e.g., GreenCloud, iGreen) focus on energy reduction but do not incorporate carbon intensity as a first-class constraint. No existing production system treats SLA as a **hard constraint** while jointly minimizing energy and carbon.

### Hypothesis
By formulating SLA constraints as hard constraints in the optimization problem (infeasible solutions are rejected) and applying weighted SLA penalties for soft constraints, the system can achieve near-optimal sustainability without exceeding a 1% SLA violation rate for High-tier workloads and 0% for Critical-tier workloads.

### Evaluation Strategy
- Run the optimizer with 3 weight configurations: balanced, carbon-maximized, SLA-critical
- Measure SLA violation rate per configuration across 1,000 simulated workloads
- Vary the ratio of Critical:High:Medium:Low workloads (10%, 30%, 40%, 20%)
- Stress-test with sudden workload spikes (2× normal arrival rate for 10 minutes)

### Expected Output
- Table: SLA violation rate vs. weight configuration vs. workload tier
- Chart: SLA violation rate over time during a simulated demand spike
- Finding: the minimum carbon weight $w_{co2}$ achievable while maintaining SLA violation rate ≤ 1%

---

## RQ4: What trade-offs exist between cost, energy, and carbon reduction?

### Background
In a multi-objective system, improving one objective typically degrades others. Understanding the **shape of the Pareto frontier** between cost, energy, and carbon is critical for operators to make informed decisions about which trade-offs are acceptable for their use case.

### Research Gap
Pareto frontier analysis for cloud resource allocation has been explored in academic simulators (CloudSim, GreenCloud) but not validated on real cloud pricing data and real-time carbon intensity datasets for multiple providers.

### Hypothesis
The cost–carbon trade-off is non-linear: the first 20% of carbon reduction from the cost-optimal baseline is achievable at <5% cost increase, while reducing carbon by 40% requires a disproportionately larger cost premium (>15%). The energy–carbon correlation is strong (Pearson r > 0.8) but not perfect due to regional carbon intensity variation.

### Evaluation Strategy
- Generate the full 3-objective Pareto frontier by solving the optimization with 50 uniformly sampled weight vectors $w \in \Delta^3$
- Plot the frontier as a 3D scatter plot (cost vs. energy vs. carbon)
- Project pairwise 2D frontiers: cost–carbon, cost–energy, energy–carbon
- Compute the hypervolume indicator of the Pareto set as a single quality measure
- Repeat for 3 cloud provider configurations: AWS-only, GCP-only, multi-cloud

### Expected Output
- 3D Pareto frontier visualization (interactive in the dashboard)
- Table: % change in each objective vs. the cost-only baseline for each weight profile
- Finding: optimal weight configuration for a "balanced" operator who wants <10% cost premium for maximum carbon savings

---

## RQ5: How does the proposed multi-objective strategy compare with static, cost-only, energy-aware, and carbon-aware allocation?

### Background
To establish the value of the multi-objective approach, it must be rigorously compared against simpler baselines that represent the current state of practice and prior research approaches.

### Research Gap
Most papers evaluate their scheduling algorithm against only 1–2 baselines. A comprehensive 5-way comparison covering cost-only, energy-aware, carbon-aware, and static strategies against a multi-objective optimizer is needed to quantify the cumulative benefit of each additional optimization dimension.

### Hypothesis
The multi-objective optimizer will achieve Pareto improvement (better or equal on all objectives, strictly better on at least one) compared to each single-objective baseline on a standard workload trace.

### Baseline Strategies Defined

| # | Strategy | Description |
|---|---|---|
| B1 | **Static (Round-Robin)** | Workloads assigned cyclically to servers regardless of capacity or objectives |
| B2 | **Cost-Only** | Minimize monetary cost; ignore energy and carbon |
| B3 | **Energy-Aware** | Minimize energy consumption using server power model; ignore carbon intensity |
| B4 | **Carbon-Aware** | Allocate to region with lowest current carbon intensity; ignore cost |
| B5 | **Multi-Objective (Proposed)** | Minimize weighted composite of cost + energy + carbon + SLA |

### Evaluation Strategy
- Use a standardized workload trace: 1,000 workloads sampled from a Google Cluster Trace distribution
- Run all 5 strategies on identical infrastructure and environmental data
- Measure for each: total cost, total energy (kWh), total carbon (kgCO₂e), SLA violation count, allocation time (ms)
- Statistical significance: run 10 independent trials per strategy; report mean ± standard deviation
- Use Wilcoxon signed-rank test (non-parametric) to confirm significance of differences

### Expected Output
- Table 1: Mean ± SD for all metrics across all 5 strategies
- Table 2: Percentage improvement of B5 vs. each baseline
- Figure: Radar chart comparing all 5 strategies across all 5 metrics
- Finding: quantitative statement of the improvement achieved by multi-objective optimization

---

## Summary Table

| RQ | Question Summary | Evaluation Method | Primary Metric |
|---|---|---|---|
| RQ1 | Joint cost-energy-carbon optimization feasibility | MOO LP + Pareto analysis | Pareto hypervolume |
| RQ2 | Impact of time-varying carbon intensity | Time-shift simulation on 30-day carbon trace | Carbon saved (gCO₂e) |
| RQ3 | Sustainability without SLA violation | Constraint-based stress test | SLA violation rate (%) |
| RQ4 | Cost–energy–carbon trade-off structure | Pareto frontier with 50 weight vectors | Hypervolume indicator |
| RQ5 | Multi-objective vs. 4 baselines comparison | 1,000 workload trace benchmark | Cost, energy, carbon, SLA |
