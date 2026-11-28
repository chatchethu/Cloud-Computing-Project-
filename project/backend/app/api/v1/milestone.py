"""
Phase 30% Milestone API Router
==============================
Provides the ad-hoc "Candidate Measurement" endpoint requested
for the 30% project milestone demonstration.

No optimization is performed here — it simply evaluates a workload
against all available servers using the Cost, Energy, and Carbon engines.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from app.database.session import get_db
from app.models.server import Server
from app.schemas.milestone import MilestoneWorkloadRequest, MilestoneDemoResponse, MilestoneCandidateResponse

from app.cost.engine import get_active_engine as get_cost_engine
from app.energy.engine import EnergyEngine
from app.carbon.intelligence import CarbonIntelligence

router = APIRouter(prefix="/milestone", tags=["Milestone Demonstrations"])
carbon_intel = CarbonIntelligence()


@router.post("/evaluate-candidates", response_model=MilestoneDemoResponse)
def evaluate_candidates(
    request: MilestoneWorkloadRequest,
    db: Session = Depends(get_db)
):
    """
    Evaluate an ad-hoc workload against the server catalog.
    Runs Phase 5 (Cost), Phase 6 (Energy), and Phase 7 (Carbon) engines
    on each candidate server to produce exact measurements.
    """
    servers = db.query(Server).filter(Server.status == "active").all()
    
    # Sort servers nicely or limit them so the demo is snappy (e.g. 5-10 servers)
    # We will pick a representative mix of regions for the demo.
    demo_servers = servers[:10] if len(servers) > 10 else servers
    
    cost_engine = get_cost_engine(db)
    
    candidates = []
    
    for sv in demo_servers:
        # 1. Cost Measurement (Phase 5)
        cost_bd = cost_engine.estimate(
            cpu_required=request.cpu_required,
            ram_required=request.ram_required,
            storage_required=request.storage_required,
            network_required=0, # Simplifying for demo
            runtime_hours=request.runtime_hours,
            region=sv.region
        )
        
        # 2. Energy Measurement (Phase 6)
        # Utilization = CPU required / Server CPU capacity
        u = min(100.0, (request.cpu_required / sv.cpu_capacity) * 100.0)
        energy_eng = EnergyEngine.from_server(sv)
        energy_bd = energy_eng.estimate(
            utilization_percent=u,
            runtime_hours=request.runtime_hours
        )
        
        # 3. Carbon Measurement (Phase 7)
        # Using the spec formulation with temporal tracking
        carbon_res = carbon_intel.calculate_for_region(
            energy_kwh=energy_bd.facility_energy_kwh,
            region=sv.region
        )
        carbon_api = carbon_res.to_api_response()
        
        # Inject exact detailed fields requested by user for the UI panel
        carbon_api["timestamp"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
        carbon_api["status"] = "Estimated"
        
        candidates.append(
            MilestoneCandidateResponse(
                server_id=sv.id,
                server_name=sv.server_name,
                region=sv.region,
                cpu_capacity=sv.cpu_capacity,
                ram_capacity=sv.ram_capacity,
                total_cost_inr=cost_bd.total_cost,
                total_energy_kwh=energy_bd.facility_energy_kwh,
                total_carbon_kg=carbon_res.carbon_kg,
                cost_breakdown=cost_bd.to_api_response(),
                energy_breakdown=energy_bd.to_api_response(),
                carbon_breakdown=carbon_api
            )
        )
        
    # Sort by carbon just for a sensible default presentation
    candidates.sort(key=lambda x: x.total_carbon_kg)

    return MilestoneDemoResponse(
        workload=request,
        candidates=candidates
    )
