"""
Phase 2 — Worker Health Checker
=================================
Performs an HTTP reachability probe to each regional EC2 worker.

What it does:
  - Attempts an HTTP GET to port 8000 (FastAPI) on each instance's public IP.
  - Times the round-trip latency.
  - Returns structured health data: reachable, latency_ms, status_code, error.

What it does NOT do:
  - Does not SSH into instances.
  - Does not modify, restart, or reconfigure any instance.
  - Does not embed credentials.

If a worker has no HTTP listener (default for a fresh EC2 instance), the
probe returns reachable=False with the connection error — never fabricated as OK.

Ports probed: 8000 (GreenCloud worker API), 80 (fallback HTTP check).
"""

import time
import logging
import socket
from dataclasses import dataclass, field, asdict
from typing import Optional

from app.aws.inventory import TARGET_INSTANCES, get_all_instances, InventoryError

logger = logging.getLogger(__name__)

PROBE_TIMEOUT_SECONDS = 5
PROBE_PORTS = [8000, 80]   # try worker API first, then plain HTTP
CACHE_TTL_SECONDS = 30     # health checks are cheaper, refresh more often


@dataclass
class WorkerHealth:
    """Health probe result for a single regional EC2 instance."""
    region: str
    location: str
    instance_id: str
    public_ip: Optional[str]
    # Port 8000 — GreenCloud worker API
    worker_api_reachable: bool
    worker_api_latency_ms: Optional[float]
    worker_api_status_code: Optional[int]
    worker_api_error: Optional[str]
    # Port 80 — basic TCP reachability
    http_reachable: bool
    http_latency_ms: Optional[float]
    http_error: Optional[str]
    # Overall
    overall_status: str         # "online" | "api_down" | "unreachable" | "unknown"
    probe_timestamp: str = field(default_factory=lambda: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    data_source: str = "TCP/HTTP probe from central router"

    def to_dict(self) -> dict:
        return asdict(self)


class HealthCheckError(Exception):
    pass


# Cache
_cache: dict[str, tuple[WorkerHealth, float]] = {}


def _tcp_probe(host: str, port: int, timeout: float) -> tuple[bool, Optional[float], Optional[str]]:
    """TCP connect probe. Returns (reachable, latency_ms, error)."""
    t0 = time.monotonic()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            latency_ms = round((time.monotonic() - t0) * 1000, 1)
            return True, latency_ms, None
    except (socket.timeout, ConnectionRefusedError, OSError) as exc:
        return False, None, str(exc)


def _http_probe(host: str, port: int, timeout: float) -> tuple[bool, Optional[float], Optional[int], Optional[str]]:
    """HTTP GET probe. Returns (reachable, latency_ms, status_code, error)."""
    try:
        import httpx
        t0 = time.monotonic()
        url = f"http://{host}:{port}/health"
        resp = httpx.get(url, timeout=timeout, follow_redirects=True)
        latency_ms = round((time.monotonic() - t0) * 1000, 1)
        return True, latency_ms, resp.status_code, None
    except Exception as exc:
        return False, None, None, str(exc)


def _probe_worker(region: str, cfg: dict, public_ip: Optional[str]) -> WorkerHealth:
    """Run all probes for a single regional worker."""
    if not public_ip:
        return WorkerHealth(
            region=region,
            location=cfg["location"],
            instance_id=cfg["instance_id"],
            public_ip=None,
            worker_api_reachable=False,
            worker_api_latency_ms=None,
            worker_api_status_code=None,
            worker_api_error="No public IP available",
            http_reachable=False,
            http_latency_ms=None,
            http_error="No public IP available",
            overall_status="unknown",
        )

    # Probe worker API (port 8000 HTTP)
    api_ok, api_lat, api_code, api_err = _http_probe(public_ip, 8000, PROBE_TIMEOUT_SECONDS)

    # Probe basic HTTP (port 80 TCP)
    http_ok, http_lat, http_err = _tcp_probe(public_ip, 80, PROBE_TIMEOUT_SECONDS)

    if api_ok and api_code and api_code < 500:
        overall = "online"
    elif http_ok:
        overall = "api_down"    # host reachable but worker API not running
    else:
        overall = "unreachable"

    return WorkerHealth(
        region=region,
        location=cfg["location"],
        instance_id=cfg["instance_id"],
        public_ip=public_ip,
        worker_api_reachable=api_ok,
        worker_api_latency_ms=api_lat,
        worker_api_status_code=api_code,
        worker_api_error=api_err,
        http_reachable=http_ok,
        http_latency_ms=http_lat,
        http_error=http_err,
        overall_status=overall,
    )


def get_all_health(force_refresh: bool = False) -> list[WorkerHealth]:
    """
    Run health probes for all three regional workers.
    Uses EC2 inventory (Phase 1) to get the current public IPs.
    """
    # Get current public IPs from Phase 1 inventory
    try:
        instances = get_all_instances()
        ip_map = {i.region: i.public_ip for i in instances}
    except InventoryError as exc:
        logger.error("Cannot get IPs for health check: %s", exc)
        ip_map = {}

    results: list[WorkerHealth] = []
    for region, cfg in TARGET_INSTANCES.items():
        cached = _cache.get(region)
        if not force_refresh and cached and (time.time() - cached[1]) < CACHE_TTL_SECONDS:
            results.append(cached[0])
            continue

        public_ip = ip_map.get(region)
        health = _probe_worker(region, cfg, public_ip)
        _cache[region] = (health, time.time())
        results.append(health)
        logger.info("Health probe %s (%s): %s | API latency: %s ms",
                    region, public_ip, health.overall_status, health.worker_api_latency_ms)

    return results


def get_health(region: str, force_refresh: bool = False) -> Optional[WorkerHealth]:
    all_h = get_all_health(force_refresh=force_refresh)
    return next((h for h in all_h if h.region == region), None)


def invalidate_cache() -> None:
    _cache.clear()
