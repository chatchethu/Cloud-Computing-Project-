import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List

_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_DB_PATH = os.path.join(_BACKEND_DIR, "greencloud.db").replace("\\", "/")

class Settings(BaseSettings):
    # ── Project ────────────────────────────────────────────────────────────
    PROJECT_NAME: str = "Green Cloud Optimizer"
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    API_V1_STR: str = "/api/v1"

    # ── Database ───────────────────────────────────────────────────────────
    DATABASE_URL: str = f"sqlite:///{_DB_PATH}"

    # ── Redis ──────────────────────────────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"

    # ── Security ───────────────────────────────────────────────────────────
    SECRET_KEY: str = "CHANGE_ME_IN_PRODUCTION_USE_LONG_RANDOM_STRING"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ── CORS ───────────────────────────────────────────────────────────────
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        # Render production URLs
        "https://greencloud-frontend.onrender.com",
        "https://greencloud-backend.onrender.com",
    ]

    # ── Carbon Intelligence ────────────────────────────────────────────────
    # Set your Electricity Maps API key here
    ELECTRICITY_MAPS_API_KEY: str = ""
    CARBON_DATA_REFRESH_INTERVAL_MINUTES: int = 5

    # ── Optimization ───────────────────────────────────────────────────────
    OPTIMIZER_TIMEOUT_SECONDS: int = 30
    MAX_PARETO_SOLUTIONS: int = 10

    # ── Default Optimization Weights ──────────────────────────────────────
    DEFAULT_WEIGHT_COST: float = 0.25
    DEFAULT_WEIGHT_ENERGY: float = 0.25
    DEFAULT_WEIGHT_CARBON: float = 0.25
    DEFAULT_WEIGHT_SLA: float = 0.25

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore",
    )

settings = Settings()
