import sys, os
sys.path.insert(0, os.path.abspath('project/backend'))

from collections import namedtuple
from app.aws.energy import evaluate_fleet_consolidation_candidates

MockMetrics = namedtuple('MockMetrics', ['instance_id', 'region', 'location', 'cpu_utilization_avg_pct'])

# Scenario: Mumbai is under heavy CPU load (12.0% CPU), while Frankfurt is idle (0.4% CPU)
busy_mumbai_metrics = [
    MockMetrics("i-07cd48c11a85f8c78", "ap-south-2", "Hyderabad", 0.68),
    MockMetrics("i-01f1e67c6e1719f60", "ap-south-1", "Mumbai", 12.00),    # Busy!
    MockMetrics("i-05d29a9481e8a30c4", "eu-central-1", "Frankfurt", 0.40), # Completely Idle!
    MockMetrics("i-0db4be9413297c018", "ap-northeast-1", "Tokyo", 0.50),
]

result = evaluate_fleet_consolidation_candidates(busy_mumbai_metrics)

print("=== SCENARIO: MUMBAI HAS WORKLOAD (12% CPU) vs FRANKFURT IDLE ===")
fmt = "{:<8} {:<12} {:<16} {:<10} {:<10} {:<12} {:<18} {:<8} {:<24}"
print(fmt.format("Rank", "Location", "Region", "CPU %", "Idle (W)", "Grid CO2", "Avoided CO2/hr", "Score", "Engine Decision"))
print("-" * 115)

for row in result.get("evaluation_matrix", []):
    rank_str = "ROUTER" if row["is_protected"] else f"#{row['rank']}"
    print(fmt.format(
        rank_str,
        row["location"],
        row["region"],
        f"{row['cloudwatch_cpu_pct']:.2f}%",
        f"{row['idle_watts']:.1f} W",
        f"{row['grid_carbon_gco2_per_kwh']:.0f}",
        f"{row['carbon_avoided_gco2_hr']:.3f} g/hr",
        f"{row['score']:.1f}",
        row["status"]
    ))

print("\nNew Winner for 0W Eco-Sleep:", result["selected_target"]["location"])
print("Winner Score:", result["selected_target"]["score"])
print("Mumbai Score:", [r for r in result["evaluation_matrix"] if r["location"] == "Mumbai"][0]["score"])
