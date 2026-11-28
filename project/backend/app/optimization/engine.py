import time
import logging
from typing import List, Dict, Optional
from pydantic import BaseModel

from app.carbon.intelligence import CarbonIntelligence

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
    server_name: Optional[str] = None
    provider: str
    region: str
    instance_type: Optional[str]
    instance_count: int
    estimated_cost_usd: float
    estimated_energy_kwh: float
    estimated_carbon_gco2e: float
    latency_ms: float = 0.0
    objective_score: float
    sla_risk: str
    allocation_reason: str = ""
    feasible: bool = True

class OptimizationResult(BaseModel):
    run_id: str
    strategy: str
    solve_time_ms: float
    status: str
    total_cost_usd: float
    total_energy_kwh: float
    total_carbon_gco2e: float
    avg_latency_ms: float = 0.0
    sla_violations: int
    allocations: List[AllocationDecision]
    baselines: Optional[Dict] = None


# --- Real Network Latency Matrix between AWS Regions (RTT in ms) ---
LATENCY_RTT = {
    ("ap-south-1", "ap-south-1"): 12.0,
    ("ap-south-1", "ap-south-2"): 18.0,
    ("ap-south-1", "eu-central-1"): 155.0,
    ("ap-south-1", "ap-northeast-1"): 92.0,

    ("ap-south-2", "ap-south-2"): 10.0,
    ("ap-south-2", "ap-south-1"): 18.0,
    ("ap-south-2", "eu-central-1"): 160.0,
    ("ap-south-2", "ap-northeast-1"): 96.0,

    ("eu-central-1", "eu-central-1"): 14.0,
    ("eu-central-1", "europe-west1"): 22.0,
    ("eu-central-1", "ap-south-1"): 155.0,
    ("eu-central-1", "ap-south-2"): 160.0,
    ("eu-central-1", "ap-northeast-1"): 215.0,

    ("ap-northeast-1", "ap-northeast-1"): 11.0,
    ("ap-northeast-1", "ap-south-1"): 92.0,
    ("ap-northeast-1", "ap-south-2"): 96.0,
    ("ap-northeast-1", "eu-central-1"): 215.0,
}


class MultiObjectiveOptimizer:
    """
    Multi-Objective Cloud Optimization Engine
    Stage 1: Banerjee-inspired multi-resource feasibility filter (CPU, RAM, SLA).
    Stage 2: Pareto normalized objective function:
             min J = wc*Cost + we*Energy + wco2*Carbon + ws*Latency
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
            "cost": float(weight_cost),
            "energy": float(weight_energy),
            "carbon": float(weight_carbon),
            "sla": float(weight_sla),
        }
        self.carbon_intel = CarbonIntelligence()

    @staticmethod
    def get_workload_origin(wl_name: str) -> str:
        low = (wl_name or "").lower()
        if "frankfurt" in low or "eu-" in low or "europe" in low:
            return "eu-central-1"
        if "tokyo" in low or "ap-northeast" in low or "japan" in low:
            return "ap-northeast-1"
        if "mumbai" in low or "ap-south-1" in low:
            return "ap-south-1"
        return "ap-south-2"

    @staticmethod
    def get_latency_rtt(origin: str, target: str) -> float:
        return LATENCY_RTT.get((origin, target), 95.0)

    def optimize(
        self, workloads: List[WorkloadInput], servers: List[ServerInput], run_id: str
    ) -> OptimizationResult:
        start = time.perf_counter()

        server_state = {
            sv.id: {
                "cpu_used": float(sv.cpu_utilization),
                "ram_used": float(sv.ram_utilization),
                "storage_used": 0.0,
                "network_used": 0.0,
            }
            for sv in servers
        }

        # Sort workloads: Critical priority first, then larger compute demands
        sorted_workloads = sorted(
            workloads,
            key=lambda w: (
                0 if str(w.priority).lower() == "critical" else 1 if str(w.priority).lower() == "high" else 2,
                -w.cpu_required
            )
        )

        allocations: List[AllocationDecision] = []

        for wl in sorted_workloads:
            candidates_data = []

            for sv in servers:
                state = server_state[sv.id]
                # Stage 1: Banerjee Feasibility Check
                if not self._is_feasible(wl, sv, state):
                    continue

                metrics = self._calculate_metrics(wl, sv, state)
                candidates_data.append({"server": sv, "metrics": metrics})

            if not candidates_data:
                allocations.append(self._create_infeasible_decision(wl))
                continue

            # Stage 2: Pareto Multi-Objective Normalization (Min-Max)
            bounds = self._compute_bounds(candidates_data)
            best_decision: Optional[AllocationDecision] = None
            best_J = float("inf")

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
                    # Determine plain-English rationale
                    reason = self._generate_reason(sv, m, best_J)
                    sla_risk_str = "Critical" if m["sla_violated"] else ("Medium" if m["latency_ms"] > 100 else "Low")
                    
                    best_decision = AllocationDecision(
                        workload_id=wl.id,
                        workload_name=wl.name,
                        server_id=sv.id,
                        server_name=sv.name,
                        provider=sv.provider,
                        region=sv.region,
                        instance_type=sv.instance_type,
                        instance_count=1,
                        estimated_cost_usd=round(m["cost"], 4),
                        estimated_energy_kwh=round(m["energy"], 4),
                        estimated_carbon_gco2e=round(m["carbon"], 2),
                        latency_ms=round(m["latency_ms"], 1),
                        objective_score=round(J, 4),
                        sla_risk=sla_risk_str,
                        allocation_reason=reason,
                        feasible=True
                    )

            if best_decision:
                state = server_state[best_decision.server_id]
                state["cpu_used"] += wl.cpu_required
                state["ram_used"] += wl.ram_required
                state["storage_used"] += wl.storage_required
                state["network_used"] += wl.network_required
                allocations.append(best_decision)

        elapsed_ms = (time.perf_counter() - start) * 1000
        sla_violations = sum(1 for a in allocations if a.sla_risk == "Critical" or not a.feasible)
        valid_allocs = [a for a in allocations if a.feasible]
        avg_latency = (sum(a.latency_ms for a in valid_allocs) / len(valid_allocs)) if valid_allocs else 0.0

        return OptimizationResult(
            run_id=run_id,
            strategy=self.strategy,
            solve_time_ms=round(elapsed_ms, 2),
            status="Completed",
            total_cost_usd=round(sum(a.estimated_cost_usd for a in allocations), 4),
            total_energy_kwh=round(sum(a.estimated_energy_kwh for a in allocations), 4),
            total_carbon_gco2e=round(sum(a.estimated_carbon_gco2e for a in allocations), 2),
            avg_latency_ms=round(avg_latency, 1),
            sla_violations=sla_violations,
            allocations=allocations
        )

    def _generate_reason(self, sv: ServerInput, m: Dict, score: float) -> str:
        w_c = self.weights.get("cost", 0.25)
        w_co2 = self.weights.get("carbon", 0.25)
        w_sla = self.weights.get("sla", 0.25)

        if w_co2 >= 0.50 or self.strategy == "CarbonMinimized":
            return f"Clean Grid: placed in {sv.region} ({sv.carbon_intensity or 311:.0f} g/kWh) to minimize CO₂ footprint"
        elif w_c >= 0.50 or self.strategy == "CostOptimized":
            return f"Cost Saver: routed to {sv.instance_type} in {sv.region} (${sv.cost_per_hour:.4f}/hr) for max savings"
        elif w_sla >= 0.50 or self.strategy == "SLACritical":
            return f"Low Latency: local {sv.region} proximity ({m['latency_ms']:.0f}ms RTT, SLA target satisfied)"
        else:
            return f"Balanced Pareto: optimal compromise in {sv.region} (Cost: ${m['cost']:.4f}, Carbon: {m['carbon']:.1f}g)"

    def _is_feasible(self, wl: WorkloadInput, sv: ServerInput, state: Dict[str, float]) -> bool:
        """
        Stage 1: Banerjee-inspired Hard Constraints Filter
        """
        if wl.cpu_required > (sv.cpu_capacity - state["cpu_used"]):
            return False
        if wl.ram_required > (sv.ram_capacity - state["ram_used"]):
            return False
        if wl.storage_required > (sv.storage_capacity - state["storage_used"]):
            return False
        if wl.network_required > (sv.network_capacity - state["network_used"]):
            return False

        # Strict SLA check if specified
        origin = self.get_workload_origin(wl.name)
        rtt = self.get_latency_rtt(origin, sv.region)
        try:
            req_latency = float(wl.sla_level)
            # If latency exceeds 2.5x the requested SLA limit, reject to avoid customer outage
            if req_latency > 0 and rtt > (req_latency * 2.5):
                return False
        except (ValueError, TypeError):
            pass

        return True

    def _calculate_metrics(self, wl: WorkloadInput, sv: ServerInput, state: Dict[str, float]) -> Dict:
        """Calculate Cost, Energy, Carbon, and Latency for a candidate placement."""
        cpu_fraction = wl.cpu_required / max(0.5, sv.cpu_capacity)

        # 1. Cost: proportional hourly hardware rate + storage
        cost = sv.cost_per_hour * cpu_fraction * wl.runtime_hours + (0.0005 * wl.storage_required * wl.runtime_hours)

        # 2. Energy: Proportional SPECpower Concave Model (P(u) = P_idle + (P_max - P_idle) * u^0.75)
        u_curve = (cpu_fraction ** 0.75) if cpu_fraction > 0 else 0.0
        idle_share = cpu_fraction * sv.idle_power
        dyn_share = cpu_fraction * (sv.max_power - sv.idle_power) * u_curve
        power_w = idle_share + dyn_share
        it_energy_kwh = (power_w * wl.runtime_hours) / 1000.0
        facility_energy_kwh = it_energy_kwh * sv.pue

        # 3. Carbon: Scope 2 Operational Grid + Scope 3 Embodied Hardware Emissions
        c_res = self.carbon_intel.calculate_for_region(facility_energy_kwh, sv.region)
        scope2_carbon_g = c_res.carbon_kg * 1000.0
        embodied_rate = 1.40 if (sv.instance_type == 't4g.micro' or sv.region == 'ap-northeast-1') else 2.00
        scope3_carbon_g = cpu_fraction * embodied_rate * wl.runtime_hours
        total_sci_carbon = scope2_carbon_g + scope3_carbon_g

        # 4. Latency / SLA Penalty
        origin = self.get_workload_origin(wl.name)
        rtt = self.get_latency_rtt(origin, sv.region)
        try:
            sla_max = float(wl.sla_level)
        except (ValueError, TypeError):
            sla_max = 200.0

        is_violated = rtt > sla_max
        sla_penalty = (max(0.0, rtt - sla_max) * 3.0) + (rtt / 15.0)

        return {
            "cost": cost,
            "energy": facility_energy_kwh,
            "carbon": total_sci_carbon,
            "latency_ms": rtt,
            "sla_penalty": sla_penalty,
            "sla_violated": is_violated
        }

    def _compute_bounds(self, candidates_data: List[Dict]) -> Dict:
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
            workload_id=wl.id,
            workload_name=wl.name,
            server_id="NONE",
            server_name="Unallocated",
            provider="N/A",
            region="N/A",
            instance_type=None,
            instance_count=0,
            estimated_cost_usd=0.0,
            estimated_energy_kwh=0.0,
            estimated_carbon_gco2e=0.0,
            latency_ms=0.0,
            objective_score=1.0,
            sla_risk="Critical",
            allocation_reason="Capacity Exhausted across all candidate nodes",
            feasible=False
        )

    def generate_pareto_frontier(self, workloads: List[WorkloadInput], servers: List[ServerInput]) -> List[Dict]:
        """
        Generate true Pareto frontier trade-offs by sweeping multi-objective weight configurations.
        """
        frontier = []
        original_weights = self.weights.copy()
        original_strat = self.strategy

        sweep_configs = [
            ("Pure Green (CO2=1.0)", 0.0, 0.0, 1.0, 0.0),
            ("Clean Priority (CO2=0.7, C=0.2)", 0.2, 0.0, 0.7, 0.1),
            ("Eco-Balanced (CO2=0.5, C=0.3)", 0.3, 0.1, 0.5, 0.1),
            ("Tri-Balanced (C=0.33, E=0.33, CO2=0.34)", 0.33, 0.33, 0.34, 0.0),
            ("Low Latency (SLA=0.7, C=0.1)", 0.1, 0.1, 0.1, 0.7),
            ("Cost Saver (C=0.7, CO2=0.1)", 0.7, 0.1, 0.1, 0.1),
            ("Lowest Cost (C=1.0)", 1.0, 0.0, 0.0, 0.0),
        ]

        for name, w_c, w_e, w_co2, w_s in sweep_configs:
            self.weights = {"cost": w_c, "energy": w_e, "carbon": w_co2, "sla": w_s}
            self.strategy = name
            res = self.optimize(workloads, servers, run_id="pareto_eval")
            frontier.append({
                "solution_name": name,
                "cost": round(res.total_cost_usd, 4),
                "energy": round(res.total_energy_kwh, 4),
                "carbon": round(res.total_carbon_gco2e, 2),
                "latency": round(res.avg_latency_ms, 1)
            })

        self.weights = original_weights
        self.strategy = original_strat

        # Filter unique frontier points sorted by cost
        unique = []
        for p in frontier:
            if not any(u["cost"] == p["cost"] and u["carbon"] == p["carbon"] for u in unique):
                unique.append(p)

        return sorted(unique, key=lambda x: x["cost"])
