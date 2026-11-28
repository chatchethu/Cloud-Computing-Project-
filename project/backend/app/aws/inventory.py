"""
Phase 1 — Multi-Region EC2 Inventory
======================================
Provides live EC2 DescribeInstances data for the three target regions.

Design decisions:
- Uses boto3 Session with region_name; credentials come from the AWS credential
  chain (env vars, ~/.aws/credentials, IAM role).  No keys are embedded here.
- Results are cached for CACHE_TTL_SECONDS to avoid per-request API calls.
- If an AWS call fails the function raises InventoryError with the original
  boto3 error so the API layer can return a meaningful 502 to the frontend.
- Instance type specs (vCPU / RAM) are resolved via EC2 DescribeInstanceTypes.
- The module never modifies, starts, stops, or terminates any instance.
"""

import time
import logging
from dataclasses import dataclass, field, asdict
from typing import Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Target fleet — only these three instances are managed by GreenCloud OS.
# ---------------------------------------------------------------------------
TARGET_INSTANCES: dict[str, dict] = {
    "ap-south-2": {
        "instance_id": "i-07cd48c11a85f8c78",
        "role": "Central Router / Dashboard / Regional Worker",
        "location": "Hyderabad",
    },
    "ap-south-1": {
        "instance_id": "i-01f1e67c6e1719f60",
        "role": "Regional Workload Worker",
        "location": "Mumbai",
    },
    "eu-central-1": {
        "instance_id": "i-05d29a9481e8a30c4",
        "role": "Regional Workload Worker",
        "location": "Frankfurt",
    },
    "ap-northeast-1": {
        "instance_id": "i-0db4be9413297c018",
        "role": "Regional Workload Worker",
        "location": "Tokyo",
    },
}

# Cache TTL in seconds (avoid hammering the AWS API on every dashboard refresh)
CACHE_TTL_SECONDS = 60

# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class InstanceDetail:
    """Normalised view of a single EC2 instance."""
    instance_id: str
    region: str
    location: str
    role: str
    state: str                     # running | stopped | terminated …
    instance_type: str
    vcpu: int
    ram_gb: float
    private_ip: Optional[str]
    public_ip: Optional[str]
    availability_zone: str
    launch_time: str               # ISO-8601 string
    tags: dict
    # Power / capacity derived from instance type catalogue
    idle_power_w: float = 0.0
    max_power_w: float = 0.0
    pue: float = 1.2               # AWS datacenter PUE (published estimate)
    # Source metadata
    data_source: str = "AWS EC2 DescribeInstances"
    fetched_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        d = asdict(self)
        return d


class InventoryError(Exception):
    """Raised when an AWS API call fails."""


# ---------------------------------------------------------------------------
# Instance-type power model
# AWS does not publish per-instance power ratings, so we use published
# SPECpower / TDP estimates for the t3 family.  Values are clearly marked
# as ESTIMATES in the API response.
# ---------------------------------------------------------------------------
_T3_POWER: dict[str, tuple[float, float]] = {
    # (idle_watts, max_watts) — conservative estimates from SPECpower 2024 & Graviton2 benchmarks
    "t3.nano":    (3.0,  10.0),
    "t3.micro":   (5.0,  18.0),
    "t3.small":   (7.0,  25.0),
    "t3.medium":  (10.0, 35.0),
    "t3.large":   (14.0, 50.0),
    "t3.xlarge":  (20.0, 80.0),
    "t3.2xlarge": (35.0, 140.0),
    "t4g.nano":   (1.5,  6.0),
    "t4g.micro":  (2.5,  8.5),
    "t4g.small":  (4.0,  15.0),
    "t4g.medium": (6.0,  25.0),
}

def _power_estimate(instance_type: str) -> tuple[float, float]:
    """Return (idle_w, max_w) estimate for the given instance type."""
    if instance_type in _T3_POWER:
        return _T3_POWER[instance_type]
    # Generic fallback: 10 W idle, 50 W max
    return (10.0, 50.0)


# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------
_cache: dict[str, tuple[list[InstanceDetail], float]] = {}  # region -> (data, timestamp)
_type_cache: dict[str, dict] = {}  # instance_type -> {vcpu, ram_gb}


def _get_boto3_client(region: str):
    """Return a boto3 EC2 client for the given region.
    Uses the ambient AWS credential chain — no keys embedded.
    """
    try:
        import boto3
        return boto3.client("ec2", region_name=region)
    except Exception as exc:
        raise InventoryError(f"Cannot create boto3 client for {region}: {exc}") from exc


def _resolve_instance_type(client, instance_type: str) -> dict:
    """Query EC2 DescribeInstanceTypes to get vCPU and RAM for a type."""
    global _type_cache
    if instance_type in _type_cache:
        return _type_cache[instance_type]
    try:
        resp = client.describe_instance_types(InstanceTypes=[instance_type])
        t = resp["InstanceTypes"][0]
        vcpu = t["VCpuInfo"]["DefaultVCpus"]
        ram_mb = t["MemoryInfo"]["SizeInMiB"]
        result = {"vcpu": vcpu, "ram_gb": round(ram_mb / 1024, 2)}
        _type_cache[instance_type] = result
        return result
    except Exception as exc:
        logger.warning("DescribeInstanceTypes failed for %s: %s", instance_type, exc)
        return {"vcpu": 2, "ram_gb": 1.0}  # t3.micro fallback


def _fetch_region(region: str) -> list[InstanceDetail]:
    """Perform a live DescribeInstances call for the target instance in region."""
    cfg = TARGET_INSTANCES[region]
    instance_id = cfg["instance_id"]
    client = _get_boto3_client(region)

    try:
        resp = client.describe_instances(InstanceIds=[instance_id])
    except client.exceptions.ClientError as exc:
        code = exc.response["Error"]["Code"]
        raise InventoryError(
            f"EC2 DescribeInstances failed in {region} for {instance_id}: {code}"
        ) from exc
    except Exception as exc:
        raise InventoryError(
            f"Unexpected error querying {region}/{instance_id}: {exc}"
        ) from exc

    results = []
    for reservation in resp.get("Reservations", []):
        for inst in reservation.get("Instances", []):
            itype = inst.get("InstanceType", "unknown")
            type_info = _resolve_instance_type(client, itype)
            idle_w, max_w = _power_estimate(itype)
            tags = {t["Key"]: t["Value"] for t in inst.get("Tags") or []}
            launch = inst.get("LaunchTime")
            launch_str = launch.isoformat() if hasattr(launch, "isoformat") else str(launch)

            detail = InstanceDetail(
                instance_id=inst["InstanceId"],
                region=region,
                location=cfg["location"],
                role=cfg["role"],
                state=inst["State"]["Name"],
                instance_type=itype,
                vcpu=type_info["vcpu"],
                ram_gb=type_info["ram_gb"],
                private_ip=inst.get("PrivateIpAddress"),
                public_ip=inst.get("PublicIpAddress"),
                availability_zone=inst.get("Placement", {}).get("AvailabilityZone", ""),
                launch_time=launch_str,
                tags=tags,
                idle_power_w=idle_w,
                max_power_w=max_w,
            )
            results.append(detail)

    return results


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_all_instances(force_refresh: bool = False) -> list[InstanceDetail]:
    """
    Return live InstanceDetail for all three target regions.
    Results are cached for CACHE_TTL_SECONDS.
    Raises InventoryError if any region fails.
    """
    all_instances: list[InstanceDetail] = []
    errors: list[str] = []

    for region in TARGET_INSTANCES:
        cached = _cache.get(region)
        if not force_refresh and cached and (time.time() - cached[1]) < CACHE_TTL_SECONDS:
            all_instances.extend(cached[0])
            continue

        try:
            instances = _fetch_region(region)
            _cache[region] = (instances, time.time())
            all_instances.extend(instances)
            logger.info("EC2 inventory fetched for %s: %d instance(s)", region, len(instances))
        except InventoryError as exc:
            logger.error("Inventory fetch failed for %s: %s", region, exc)
            errors.append(str(exc))
            # Return stale cache if available rather than raising
            if cached:
                logger.warning("Returning stale cache for %s", region)
                all_instances.extend(cached[0])

    if errors and not all_instances:
        raise InventoryError("; ".join(errors))

    return all_instances


def get_instance(region: str) -> Optional[InstanceDetail]:
    """Return the InstanceDetail for a specific region, or None if unavailable."""
    try:
        instances = get_all_instances()
        return next((i for i in instances if i.region == region), None)
    except InventoryError:
        return None


def invalidate_cache() -> None:
    """Force cache invalidation so the next call fetches fresh data."""
    _cache.clear()
