"""
Orchestrator State — Singleton
================================
Initialises one GlobalGreenOrchestrator with all 6 configured regions
and their EC2 instances. Call get_orchestrator() to get the shared instance.

This module is imported once at app startup; the singleton persists for the
lifetime of the FastAPI process.
"""

from app.crossregion.config import CROSSREGION_CONFIG
from app.crossregion.models import AWSInstance
from app.crossregion.region_controller import RegionController
from app.crossregion.global_orchestrator import GlobalGreenOrchestrator

# ---------------------------------------------------------------------------
# Real instance IDs from project/backend/app/aws/inventory.py TARGET_INSTANCES
# ---------------------------------------------------------------------------
_REAL_INSTANCE_IDS = {
    "ap-south-2":    "i-07cd48c11a85f8c78",   # Hyderabad (router)
    "ap-south-1":    "i-01f1e67c6e1719f60",   # Mumbai
    "eu-central-1":  "i-05d29a9481e8a30c4",   # Frankfurt
    "ap-northeast-1": "i-0db4be9413297c018",  # Tokyo (real Graviton2 ARM instance)
}

_SIMULATED_INSTANCE_IDS = {
    "ap-southeast-1": "i-sim-sg-01",    # Singapore (simulated)
    "eu-north-1":     "i-sim-eu-01",    # Stockholm (simulated)
}


def _build_orchestrator() -> GlobalGreenOrchestrator:
    orch = GlobalGreenOrchestrator()

    for region_code, cfg in CROSSREGION_CONFIG.items():
        ctrl = RegionController(
            region_name=region_code,
            carbon_intensity=cfg["carbon_gco2_kwh"],
        )

        # Determine instance ID
        if cfg["is_simulated"]:
            inst_id = _SIMULATED_INSTANCE_IDS.get(region_code, f"i-sim-{region_code[-3:]}")
        else:
            inst_id = _REAL_INSTANCE_IDS.get(region_code, f"i-real-{region_code[-3:]}")

        instance = AWSInstance(
            instance_id=inst_id,
            instance_type=cfg["instance_type"],
            max_vcpu=cfg["max_vcpu"],
            max_ram=cfg["max_ram"],
            p_idle=cfg["p_idle"],
            p_max=cfg["p_max"],
            region=region_code,
        )
        ctrl.add_instance(instance)
        orch.register_region(ctrl)

    return orch


# Module-level singleton
_ORCHESTRATOR: GlobalGreenOrchestrator = _build_orchestrator()


def get_orchestrator() -> GlobalGreenOrchestrator:
    """Return the shared GlobalGreenOrchestrator singleton."""
    return _ORCHESTRATOR
