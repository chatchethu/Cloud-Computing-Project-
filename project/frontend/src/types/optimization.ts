// Optimization types

export type OptimizationStrategy =
  | 'Balanced'
  | 'CostOptimized'
  | 'CarbonMinimized'
  | 'SLACritical'
  | 'Custom';

export type SLARisk = 'Low' | 'Medium' | 'High';

export interface OptimizationRequest {
  workload_ids?: string[];
  strategy: OptimizationStrategy;
  weight_cost: number;
  weight_energy: number;
  weight_carbon: number;
  weight_sla: number;
}

export interface AllocationResult {
  workload_id: string;
  workload_name: string;
  provider: string;
  region: string;
  instance_type?: string;
  instance_count: number;
  estimated_cost_usd: number;
  estimated_energy_kwh: number;
  estimated_carbon_gco2e: number;
  objective_score: number;
  sla_risk: SLARisk;
}

export interface OptimizationResponse {
  run_id: string;
  strategy: string;
  status: string;
  solve_time_ms?: number;
  workload_count: number;
  total_cost_usd: number;
  total_energy_kwh: number;
  total_carbon_gco2e: number;
  sla_violations: number;
  allocations: AllocationResult[];
  pareto_solutions?: unknown[];
}

export interface OptimizationRun {
  id: string;
  strategy: string;
  status: string;
  weight_cost: number;
  weight_energy: number;
  weight_carbon: number;
  weight_sla: number;
  solve_time_ms?: number;
  workload_count: number;
  total_cost_usd?: number;
  total_energy_kwh?: number;
  total_carbon_gco2e?: number;
  sla_violations: number;
  created_at: string;
}
