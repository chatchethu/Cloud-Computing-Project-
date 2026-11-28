"""
Phase 0 + Phase 1 Validation Script
=====================================
Run this directly to verify:
1. AWS credentials are working
2. All three EC2 instance IDs are discoverable in their correct regions
3. Actual instance states and types are displayed
4. The boto3 integration layer works end-to-end

Usage:
    python phase1_validate.py

Expected output: All three instances discovered with state=running
"""

import sys
import json
import time

def banner(msg: str):
    print(f"\n{'='*60}")
    print(f"  {msg}")
    print(f"{'='*60}")

def check(label: str, value, expected=None):
    if expected is not None:
        ok = value == expected
        status = "✅ PASS" if ok else "❌ FAIL"
        print(f"  {status}  {label}: {value!r}  (expected: {expected!r})")
        return ok
    else:
        print(f"  ℹ️   {label}: {value!r}")
        return True

# ---------------------------------------------------------------------------
# Step 1: Verify boto3 is importable
# ---------------------------------------------------------------------------
banner("STEP 1: Verify boto3")
try:
    import boto3
    check("boto3 version", boto3.__version__)
except ImportError as exc:
    print(f"  ❌ FAIL boto3 not available: {exc}")
    sys.exit(1)

# ---------------------------------------------------------------------------
# Step 2: Verify AWS credential chain
# ---------------------------------------------------------------------------
banner("STEP 2: Verify AWS Credentials (STS GetCallerIdentity)")
try:
    sts = boto3.client("sts", region_name="us-east-1")
    identity = sts.get_caller_identity()
    check("Account ID", identity["Account"])
    check("ARN", identity["Arn"])
    print("  ✅ PASS  AWS credentials are valid")
except Exception as exc:
    print(f"  ❌ FAIL  Cannot authenticate with AWS: {exc}")
    sys.exit(1)

# ---------------------------------------------------------------------------
# Step 3: Import and test the GreenCloud inventory module
# ---------------------------------------------------------------------------
banner("STEP 3: GreenCloud AWS Inventory Module")
sys.path.insert(0, ".")
try:
    from app.aws.inventory import get_all_instances, TARGET_INSTANCES, InventoryError
    print("  ✅ PASS  Inventory module imported successfully")
except ImportError as exc:
    print(f"  ❌ FAIL  Cannot import inventory module: {exc}")
    sys.exit(1)

# ---------------------------------------------------------------------------
# Step 4: Fetch and validate all three instances
# ---------------------------------------------------------------------------
banner("STEP 4: Fetch Live EC2 Inventory — All Three Regions")

EXPECTED = {
    "ap-south-2":  {"id": "i-07cd48c11a85f8c78", "location": "Hyderabad"},
    "ap-south-1":  {"id": "i-01f1e67c6e1719f60", "location": "Mumbai"},
    "eu-central-1": {"id": "i-05d29a9481e8a30c4", "location": "Frankfurt"},
}

all_pass = True
t0 = time.time()
try:
    instances = get_all_instances(force_refresh=True)
    elapsed = time.time() - t0
    print(f"\n  Fetched {len(instances)} instance(s) in {elapsed:.2f}s\n")
    
    for inst in instances:
        exp = EXPECTED.get(inst.region, {})
        print(f"\n  ── Region: {inst.region} ({inst.location}) ──")
        all_pass &= check("Instance ID",    inst.instance_id, exp.get("id"))
        all_pass &= check("State",          inst.state,       "running")
        check("Instance Type",  inst.instance_type)
        check("vCPU",           inst.vcpu)
        check("RAM (GB)",       inst.ram_gb)
        check("Private IP",     inst.private_ip)
        check("Public IP",      inst.public_ip)
        check("AZ",             inst.availability_zone)
        check("Power Idle (W)", inst.idle_power_w)
        check("Power Max (W)",  inst.max_power_w)
        check("Data Source",    inst.data_source)

except InventoryError as exc:
    print(f"  ❌ FAIL  InventoryError: {exc}")
    all_pass = False

# ---------------------------------------------------------------------------
# Step 5: Verify all three regions were covered
# ---------------------------------------------------------------------------
banner("STEP 5: Region Coverage Check")
found_regions = {i.region for i in instances} if 'instances' in dir() else set()
for region in EXPECTED:
    ok = region in found_regions
    status = "✅ PASS" if ok else "❌ FAIL"
    print(f"  {status}  {region}")
    all_pass &= ok

# ---------------------------------------------------------------------------
# Final result
# ---------------------------------------------------------------------------
banner("PHASE 1 VALIDATION RESULT")
if all_pass:
    print("  ✅ ALL CHECKS PASSED — Phase 1 EC2 Inventory is operational")
    print(f"\n  Raw inventory JSON:\n")
    if 'instances' in dir():
        print(json.dumps([i.to_dict() for i in instances], indent=2, default=str))
else:
    print("  ❌ SOME CHECKS FAILED — See output above for details")
    sys.exit(1)
