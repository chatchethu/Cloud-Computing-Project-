import time
import logging
from typing import List, Dict, Optional
from pydantic import BaseModel
from dataclasses import dataclass

from app.cost.engine import CostEngine
from app.energy.engine import EnergyEngine
from app.carbon.intelligence import CarbonIntelligence
from app.models.server import Server

logger = logging.getLogger(__name__)

# --- Inputs and Outputs ---

class WorkloadInput(BaseModel):
    id: str
    name: str
    cpu_required: float
    ram_required: float
    storage_required: float
    network_required: float
    runtime_hours: float
    priority: str
    sla_level: str
    workload_type: str
    deadline: Optional[str] = None

class ServerInput(BaseModel):
    id: str
    name: str
    provider: str
    region: str
    instance_type: str
    cpu_capacity: float
    ram_capacity: float
    storage_capacity: float
    network_capacity: float
    cpu_utilization: float
    ram_utilization: float
    idle_power: float
    max_power: float
    pue: float
    cost_per_hour: float
    electricity_price: float
    carbon_intensity: Optional[float] = None

class AllocationDecision(BaseModel):
    workload_id: str
    workload_name: str
    server_id: str
    provider: str
    region: str
    instance_type: Optional[str]
    instance_count: int
    estimated_cost_usd: float
    estimated_energy_kwh: float
    estimated_carbon_gco2e: float
    objective_score: float
    sla_risk: str
    feasible: bool = True

class OptimizationResult(BaseModel):
    run_id: str
    strategy: str
    solve_time_ms: float
    status: str
    total_cost_usd: float
    total_energy_kwh: float
    total_carbon_gco2e: float
    sla_violations: int
    allocations: List[AllocationDecision]


# --- Phase 9 & 10: The Multi-Objective Optimizer ---

class MultiObjectiveOptimizer:
    """
    Phase 9 & 10 Engine
    Phase 9: Banerjee-inspired multi-resource constraint system.
    Phase 10: Multi-objective normalized objective function (J).
    """

    def __init__(
        self,
        strategy: str = "Balanced",
        weight_cost: float = 0.25,
        weight_energy: float = 0.25,
        weight_carbon: float = 0.25,
        weight_sla: float = 0.25,
    ):
        self.strategy = strategy
        self.weights = {
            "cost": weight_cost,
            "energy": weight_energy,
            "carbon": weight_carbon,
            "sla": weight_sla,
        }
        self.carbon_intel = CarbonIntelligence()
        # Mocking the cost engine since we don't have DB session injected here
        # and cost engine requires DB to get electricity pricing.
        # But we can calculate cost directly here if we use the same formula.

    def optimize(
        self, workloads: List[WorkloadInput], servers: List[ServerInput], run_id: str
    ) -> OptimizationResult:
        start = time.perf_counter()
        
        # Track simulated usage during sequential allocation
        server_state = {
            sv.id: {
                "cpu_used": sv.cpu_utilization,
                "ram_used": sv.ram_utilization,
                "storage_used": 0.0, # Simple tracker
                "network_used": 0.0,
            }
            for sv in servers
        }

        # Sort workloads: high priority first, then large CPU
        sorted_workloads = sorted(
            workloads,
            key=lambda w: (
                0 if w.priority.lower() == "critical" else 1 if w.priority.lower() == "high" else 2,
                -w.cpu_required
            )
        )

        allocations: List[AllocationDecision] = []

        for wl in sorted_workloads:
            best_decision: Optional[AllocationDecision] = None
            best_J = float("inf")

            # 1. Candidate Evaluation
            candidates_data = []

            for sv in servers:
                state = server_state[sv.id]
                
                # ====================================================
                # PHASE 9: Banerjee-inspired Hard Constraints
                # ====================================================
                if not self._is_feasible(wl, sv, state):
                    continue
                
                # It is feasible. Now calculate Phase 10 metrics.
                metrics = self._calculate_metrics(wl, sv, state)
                candidates_data.append({"server": sv, "metrics": metrics})

            if not candidates_data:
                # No feasible server
                allocations.append(self._create_infeasible_decision(wl))
                continue

            # ====================================================
            # PHASE 10: Multi-Objective Normalization (Min-Max)
            # J = wc*Cn + we*En + wco2*CO2n + ws*Sn
            # ====================================================
            bounds = self._compute_bounds(candidates_data)
            
            for candidate in candidates_data:
                sv = candidate["server"]
                m = candidate["metrics"]
                
                C_n = self._normalize(m["cost"], bounds["cost_min"], bounds["cost_max"])
                E_n = self._normalize(m["energy"], bounds["energy_min"], bounds["energy_max"])
                CO2_n = self._normalize(m["carbon"], bounds["carbon_min"], bounds["carbon_max"])
                S_n = self._normalize(m["sla_penalty"], bounds["sla_min"], bounds["sla_max"])
                
                J = (self.weights["cost"] * C_n) + \
                    (self.weights["energy"] * E_n) + \
                    (self.weights["carbon"] * CO2_n) + \
                    (self.weights["sla"] * S_n)
                
                if J < best_J:
                    best_J = J
                    best_decision = AllocationDecision(
                        workload_id=wl.id,
                        workload_name=wl.name,
                        server_id=sv.id,
                        provider=sv.provider,
                        region=sv.region,
                        instance_type=sv.instance_type,
                        instance_count=1,
                        estimated_cost_usd=round(m["cost"], 4),
                        estimated_energy_kwh=round(m["energy"], 4),
                        estimated_carbon_gco2e=round(m["carbon"], 2),
                        objective_score=round(J, 4),
                        sla_risk="Low" if m["sla_penalty"] < 50 else "High",
                        feasible=True
                    )

            if best_decision:
                # Commit resource usage to state
                state = server_state[best_decision.server_id]
                state["cpu_used"] += wl.cpu_required
                state["ram_used"] += wl.ram_required
                state["storage_used"] += wl.storage_required
                state["network_used"] += wl.network_required
                allocations.append(best_decision)

        elapsed_ms = (time.perf_counter() - start) * 1000
        sla_violations = sum(1 for a in allocations if not a.feasible)

        return OptimizationResult(
            run_id=run_id,
            strategy=self.strategy,
            solve_time_ms=round(elapsed_ms, 2),
            status="Completed",
            total_cost_usd=round(sum(a.estimated_cost_usd for a in allocations), 4),
            total_energy_kwh=round(sum(a.estimated_energy_kwh for a in allocations), 4),
            total_carbon_gco2e=round(sum(a.estimated_carbon_gco2e for a in allocations), 2),
            sla_violations=sla_violations,
            allocations=allocations
        )

    def generate_pareto_frontier(self, workloads: List[WorkloadInput], servers: List[ServerInput]) -> List[Dict]:
        """
        Phase 11: Generate points for the Pareto frontier (Cost vs. Carbon)
        by sweeping the weight distributions. Returns non-dominated solutions.
        """
        frontier = []
        original_weights = self.weights.copy()
        
        # Sweep cost weight from 0.0 to 1.0 (carbon weight is the inverse)
        for i in range(11):
            w_c = round(i * 0.1, 1)
            w_co2 = round(1.0 - w_c, 1)
            
            self.weights = {
                "cost": w_c,
                "energy": 0.0,
                "carbon": w_co2,
                "sla": 0.0
            }
            
            res = self.optimize(workloads, servers, run_id="pareto_eval")
            
            # Record total metrics for this configuration
            # Only include if all workloads were placed (or you can include partials, but let's just record the totals)
            frontier.append({
                "solution_name": f"Solution W(C={w_c}, CO2={w_co2})",
                "cost": round(res.total_cost_usd, 2),
                "energy": round(res.total_energy_kwh, 2),
                "carbon": round(res.total_carbon_gco2e / 1000.0, 3) # Convert gCO2e to kg
            })
            
        self.weights = original_weights
        
        # Filter strictly non-dominated solutions
        non_dominated = []
        for p1 in frontier:
            dominated = False
            for p2 in frontier:
                if p1 == p2:
                    continue
                # If p2 is better or equal in both Cost and Carbon, and strictly better in at least one
                if (p2["cost"] <= p1["cost"] and p2["carbon"] <= p1["carbon"]) and \
                   (p2["cost"] < p1["cost"] or p2["carbon"] < p1["carbon"]):
                    dominated = True
                    break
            
            if not dominated:
                # Add unique entries only
                if not any(n["cost"] == p1["cost"] and n["carbon"] == p1["carbon"] for n in non_dominated):
                    non_dominated.append(p1)
                    
        # Sort by cost ascending for clean plotting
        return sorted(non_dominated, key=lambda x: x["cost"])

    # ─── Phase 12 Logic: Strict Hard Constraints ─────────────────────────────
    def _is_feasible(self, wl: WorkloadInput, sv: ServerInput, state: Dict[str, float]) -> bool:
        """
        Phase 12 (Banerjee et al.): Strict hard constraints.
        CPU_required <= CPU_available
        RAM_required <= RAM_available
        Latency <= SLA_max
        Availability >= Availability_min
        """
        if wl.cpu_required > (sv.cpu_capacity - state["cpu_used"]):
            return False
        if wl.ram_required > (sv.ram_capacity - state["ram_used"]):
            return False
        if wl.storage_required > (sv.storage_capacity - state["storage_used"]):
            return False
        if wl.network_required > (sv.network_capacity - state["network_used"]):
            return False
        
        # 1. Latency Constraint (Simulated distance from a European user base)
        latency_map = {
            "eu-central-1": 10,
            "europe-west1": 25,
            "ca-central-1": 120,
            "ap-south-1": 150,
            "ap-southeast-1": 180,
        }
        actual_latency = latency_map.get(sv.region, 100)
        
        try:
            req_latency = int(wl.sla_level)
            if actual_latency > req_latency:
                return False  # Strict Reject
        except ValueError:
            pass
            
        # 2. Availability Constraint
        # Map priority to a required 9s availability
        req_avail = {"critical": 0.9999, "high": 0.999, "medium": 0.99}.get(wl.priority.lower(), 0.99)
        # Assume cheap regions have lower availability
        sv_avail = 0.99 if "ap-south-1" in sv.region else 0.9999
        if sv_avail < req_avail:
            return False # Strict Reject

        return True

    # ─── Phase 10 Logic ─────────────────────────────────────────────────────
    def _calculate_metrics(self, wl: WorkloadInput, sv: ServerInput, state: Dict[str, float]) -> Dict:
        """Calculate Cost, Energy, Carbon, and SLA Penalty for a feasible allocation."""
        # 1. Cost (Phase 5 emulation)
        # Use actual server hardware cost + storage cost
        compute_cost = sv.cost_per_hour * wl.cpu_required * wl.runtime_hours
        storage_cost = 0.001 * wl.storage_required * wl.runtime_hours
        cost = compute_cost + storage_cost
        
        # 2. Energy (Phase 6 emulation)
        new_cpu_util = min(100.0, ((state["cpu_used"] + wl.cpu_required) / sv.cpu_capacity) * 100.0)
        power_w = sv.idle_power + (sv.max_power - sv.idle_power) * (new_cpu_util / 100.0)
        it_energy_kwh = (power_w * wl.runtime_hours) / 1000.0
        facility_energy_kwh = it_energy_kwh * sv.pue
        
        # 3. Carbon (Phase 7 emulation)
        c_res = self.carbon_intel.calculate_for_region(facility_energy_kwh, sv.region)
        carbon = c_res.carbon_kg * 1000.0 # Convert to gCO2e
        
        # 4. SLA Penalty (Removed from soft objectives; strict hard constraints handle this now)
        sla_penalty = 0.0
            
        return {
            "cost": cost,
            "energy": facility_energy_kwh,
            "carbon": carbon,
            "sla_penalty": sla_penalty
        }

    def _compute_bounds(self, candidates_data: List[Dict]) -> Dict:
        """Finds Min-Max bounds for Phase 10 normalization."""
        costs = [d["metrics"]["cost"] for d in candidates_data]
        energies = [d["metrics"]["energy"] for d in candidates_data]
        carbons = [d["metrics"]["carbon"] for d in candidates_data]
        slas = [d["metrics"]["sla_penalty"] for d in candidates_data]
        
        return {
            "cost_min": min(costs), "cost_max": max(costs),
            "energy_min": min(energies), "energy_max": max(energies),
            "carbon_min": min(carbons), "carbon_max": max(carbons),
            "sla_min": min(slas), "sla_max": max(slas),
        }

    def _normalize(self, val: float, lo: float, hi: float) -> float:
        if hi == lo:
            return 0.0
        return (val - lo) / (hi - lo)

    def _create_infeasible_decision(self, wl: WorkloadInput) -> AllocationDecision:
        return AllocationDecision(
            workload_id=wl.id, workload_name=wl.name,
            server_id="NONE", provider="N/A", region="N/A",
            instance_type=None, instance_count=0,
            estimated_cost_usd=0, estimated_energy_kwh=0,
            estimated_carbon_gco2e=0, objective_score=1.0,
            sla_risk="Critical", feasible=False
        )
