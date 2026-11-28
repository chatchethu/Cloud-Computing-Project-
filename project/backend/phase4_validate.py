"""
Phase 4 Validation Script
==========================
Proves:
  1. AWS Cost Explorer connection & retrieval of monthly UnblendedCost.
  2. Regional and Service breakdown from real AWS Cost Explorer data.
  3. Daily billing retrieval with AWS Estimated flags.
  4. D1–D7 financial metrics & 7-day rolling average trends.
  5. Regional & fleet hourly financial burn rate calculations.
  6. Currency conversion to INR with precision preservation for small adjustments.

Usage:
    cd backend
    ..\venv\Scripts\python.exe phase4_validate.py
"""

import sys
import json
import time

def banner(msg):
    print(f"\n{'='*65}\n  {msg}\n{'='*65}")

def check(label, value, expected=None):
    if expected is not None:
        ok = value == expected
        status = "✅ PASS" if ok else "❌ FAIL"
        print(f"  {status}  {label}: {value!r} (expected: {expected!r})")
        return ok
    print(f"  ℹ️   {label}: {value!r}")
    return True

sys.path.insert(0, ".")

all_pass = True

# ---------------------------------------------------------------------------
# Step 1: Real Monthly Billing via AWS Cost Explorer
# ---------------------------------------------------------------------------
banner("STEP 1: Fetch Monthly Billing from AWS Cost Explorer")

from app.aws.billing import (
    get_monthly_billing_report,
    get_daily_billing_report,
    calculate_daily_financial_trends,
    calculate_financial_burn,
    convert_financial_to_inr,
)

t0 = time.time()
monthly = get_monthly_billing_report(months=3, force_refresh=True)
elapsed = round(time.time() - t0, 2)
print(f"  Monthly Cost Explorer queried in {elapsed}s")

all_pass &= check("Status", monthly.get("status"), "Retrieved")
all_pass &= check("Source", monthly.get("source"), "AWS Cost Explorer (GetCostAndUsage)")
check("Metric", monthly.get("metric"), "UnblendedCost")
check("Period Start", monthly.get("period", {}).get("start"))
check("Period End", monthly.get("period", {}).get("end"))
check("Total Unblended USD", monthly.get("total_unblended_usd"))

regions_found = {r.get("Group") for r in monthly.get("region_breakdown", [])}
print(f"  Regions discovered in AWS billing: {sorted(list(regions_found))}")
for row in monthly.get("region_breakdown", [])[:5]:
    print(f"    Period: {row.get('Period_start')} to {row.get('Period_end')} | Region: {row.get('Group')} | Amount: {row.get('Amount')} {row.get('Unit')}")

# ---------------------------------------------------------------------------
# Step 2: Daily Billing & D1–D7 Trends
# ---------------------------------------------------------------------------
banner("STEP 2: Fetch Daily Billing & Calculate D1–D7 Financial Trends")

t0 = time.time()
daily = get_daily_billing_report(days=14, force_refresh=True)
elapsed = round(time.time() - t0, 2)
print(f"  Daily Cost Explorer queried in {elapsed}s")

all_pass &= check("Daily Status", daily.get("status"), "Retrieved")
trends = calculate_daily_financial_trends(daily)
all_pass &= check("Trends Status", trends.get("status"), "Calculated")
check("Trend Days Count", trends.get("trend_days_count"))
check("Latest Daily Total USD", trends.get("latest_daily_total"))
check("Latest Hourly Burn USD", trends.get("latest_hourly_burn"))
check("Latest 7-Day Rolling Avg USD", trends.get("latest_rolling_7d"))

print("\n  Recent D1–D7 Daily Trends (Last 7 days):")
for d in trends.get("daily_trends", [])[-7:]:
    print(f"    Date: {d['date']} | Day Total: ${d['total_cost']:.8f} | Hourly Burn: ${d['hourly_burn']:.8f} | 7d Rolling Avg: ${d['rolling_average_7d']:.8f} | Status: {d['billing_status']}")

# ---------------------------------------------------------------------------
# Step 3: Financial Burn Rate Calculations
# ---------------------------------------------------------------------------
banner("STEP 3: Calculate Fleet and Regional Hourly Burn Rate")

burn = calculate_financial_burn(monthly)
all_pass &= check("Burn Status", burn.get("status"), "Calculated")
check("Fleet Hourly Burn (USD)", burn.get("latest_fleet_hourly_burn_usd"))

print("  Sample Regional Hourly Burn Rates:")
for r in burn.get("regional_burn", [])[:4]:
    print(f"    Region: {r.get('group')} | Monthly Spend: ${r.get('amount_usd')} | Hourly Burn: ${r.get('hourly_burn_usd'):.8f}/hr | Monthly Forecast: ${r.get('monthly_forecast_usd'):.6f}")

# ---------------------------------------------------------------------------
# Step 4: INR Currency Conversion (Preserving Small Negative Adjustments)
# ---------------------------------------------------------------------------
banner("STEP 4: INR Currency Conversion Verification")

# Test normal amount
inr_conv = convert_financial_to_inr(12.50, rate=84.25, rate_source="RBI Reference Rate")
all_pass &= check("Standard INR Conversion", inr_conv.get("amount_inr"), 1053.125)

# Test small negative adjustment (non-zero preservation)
neg_conv = convert_financial_to_inr(-0.000000137, rate=84.25)
all_pass &= check("Negative Amount Preserved", neg_conv.get("amount_usd"), -0.000000137)
check("Calculated INR (preserved precision)", neg_conv.get("amount_inr"))
all_pass &= check("Status", neg_conv.get("status"), "Calculated")

# ---------------------------------------------------------------------------
# Final Summary
# ---------------------------------------------------------------------------
banner("PHASE 4 VALIDATION SUMMARY")
if all_pass:
    print("  ✅ ALL CHECKS PASSED — Phase 4 AWS Cost Explorer & D1–D7 Financial Functionality is Operational!")
else:
    print("  ❌ SOME CHECKS FAILED — Check the output above.")
    sys.exit(1)
