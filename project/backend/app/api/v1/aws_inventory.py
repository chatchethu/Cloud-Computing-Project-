"""
Phase 1 — AWS EC2 Inventory API endpoint
=========================================
Exposes live EC2 instance data for the three GreenCloud OS target regions.
All data is sourced from AWS DescribeInstances.  No synthetic values are
injected.  Unavailable data is returned as null, never fabricated.
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Optional

from app.aws.inventory import get_all_instances, get_instance, invalidate_cache, InventoryError, TARGET_INSTANCES

router = APIRouter(prefix="/aws", tags=["AWS Infrastructure"])


@router.get("/inventory")
def get_ec2_inventory(
    force_refresh: bool = Query(False, description="Bypass cache and fetch fresh data from AWS"),
):
    """
    Return live EC2 inventory for all three target regions.

    Data source: AWS EC2 DescribeInstances + DescribeInstanceTypes
    Cache TTL: 60 seconds
    """
    try:
        instances = get_all_instances(force_refresh=force_refresh)
        return {
            "data_source": "AWS EC2 DescribeInstances",
            "regions_queried": list(TARGET_INSTANCES.keys()),
            "instance_count": len(instances),
            "instances": [i.to_dict() for i in instances],
        }
    except InventoryError as exc:
        raise HTTPException(status_code=502, detail=f"AWS API error: {exc}")


@router.get("/inventory/{region}")
def get_ec2_instance_by_region(region: str):
    """
    Return live EC2 detail for a single region.

    Valid regions: ap-south-2, ap-south-1, eu-central-1
    """
    if region not in TARGET_INSTANCES:
        raise HTTPException(
            status_code=400,
            detail=f"Region '{region}' is not a managed GreenCloud OS region. "
                   f"Valid: {list(TARGET_INSTANCES.keys())}",
        )
    try:
        instance = get_instance(region)
        if instance is None:
            raise HTTPException(
                status_code=404,
                detail=f"No running instance found in {region}",
            )
        return {
            "data_source": "AWS EC2 DescribeInstances",
            "instance": instance.to_dict(),
        }
    except InventoryError as exc:
        raise HTTPException(status_code=502, detail=f"AWS API error: {exc}")


@router.post("/inventory/refresh")
def refresh_ec2_inventory():
    """
    Force a cache invalidation and return fresh EC2 inventory.
    Use sparingly — AWS API calls are not free.
    """
    invalidate_cache()
    try:
        instances = get_all_instances(force_refresh=True)
        return {
            "message": "Cache refreshed",
            "data_source": "AWS EC2 DescribeInstances",
            "instance_count": len(instances),
            "instances": [i.to_dict() for i in instances],
        }
    except InventoryError as exc:
        raise HTTPException(status_code=502, detail=f"AWS API error: {exc}")
