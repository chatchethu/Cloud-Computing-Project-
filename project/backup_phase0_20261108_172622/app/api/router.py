from fastapi import APIRouter
from app.api.v1 import workloads, servers, optimization, carbon, datacenter, cost, energy, milestone, prediction

api_router = APIRouter()

api_router.include_router(workloads.router)
api_router.include_router(servers.router)
api_router.include_router(optimization.router)
api_router.include_router(carbon.router)
api_router.include_router(datacenter.router)
api_router.include_router(cost.router)
api_router.include_router(energy.router)
api_router.include_router(milestone.router)
api_router.include_router(prediction.router)
