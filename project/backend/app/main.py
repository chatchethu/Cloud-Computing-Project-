from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from app.core.config import settings
from app.api.router import api_router
from app.database.session import engine
from app.database.base import Base
# Import all models to register them with SQLAlchemy metadata
import app.models  # noqa: F401

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s — %(message)s")
logger = logging.getLogger(__name__)


from app.core.loop import dynamic_loop

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create all DB tables on startup and start dynamic loop."""
    logger.info("Starting Green Cloud Optimizer API…")
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables ready.")
    dynamic_loop.start()
    yield
    dynamic_loop.stop()
    logger.info("Shutting down.")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description=(
        "Multi-objective cloud resource allocation optimizer. "
        "Balances cost, energy, carbon emissions, and SLA compliance."
    ),
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ── CORS ───────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Prometheus Metrics ─────────────────────────────────────────────────────────
try:
    from prometheus_fastapi_instrumentator import Instrumentator
    Instrumentator().instrument(app).expose(app)
    logger.info("Prometheus metrics exposed at /metrics")
except ImportError:
    logger.warning("prometheus_fastapi_instrumentator not installed — metrics disabled")

# ── Routers ────────────────────────────────────────────────────────────────────
app.include_router(api_router, prefix=settings.API_V1_STR)


# ── Health & Root ──────────────────────────────────────────────────────────────
@app.get("/", tags=["Root"])
def root():
    return {
        "project": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok", "environment": settings.ENVIRONMENT}
