# Phase 1: Problem Definition & Requirements

## Goal
Define exactly what the optimizer is expected to optimize for resource allocation in cloud data centers, balancing cost optimization and sustainability to reduce the carbon footprint.

## Inputs
- CPU demand
- Memory demand
- Storage demand
- Network demand
- Workload type
- Expected execution time
- SLA requirements
- Cloud provider
- Region
- Instance type
- Current utilization
- Electricity/carbon intensity
- Pricing

## Outputs
For every workload, the system will output a recommendation:
- **Provider:** e.g., AWS, Azure, GCP
- **Region:** e.g., Mumbai, us-east-1
- **Instance:** e.g., c7i.large
- **Instances:** Number of instances required
- **Estimated Cost:** Monetary cost per hour
- **Energy:** Estimated energy consumption (kWh)
- **Carbon:** Estimated carbon emissions (gCO₂e)
- **SLA Risk:** Low, Medium, High

## Objectives
The optimization function is defined as:

$$ Objective = w_c C + w_e E + w_{carbon} CO_2 + w_s SLA_{penalty} $$

Where:
- $C$ = monetary cost
- $E$ = energy consumption
- $CO_2$ = carbon emissions
- $SLA_{penalty}$ = performance violation penalty
- weights ($w_c$, $w_e$, $w_{carbon}$, $w_s$) are configurable by the user/admin.
