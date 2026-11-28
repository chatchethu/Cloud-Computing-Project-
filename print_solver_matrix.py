import urllib.request, json

req = urllib.request.Request('http://127.0.0.1:8000/api/v1/aws/energy/eco-sleep/solver')
res = urllib.request.urlopen(req)
d = json.loads(res.read().decode())

print("=== REAL-TIME MULTI-OBJECTIVE CANDIDATE EVALUATION MATRIX ===")
fmt = "{:<8} {:<12} {:<16} {:<10} {:<12} {:<12} {:<18} {:<8} {:<24}"
print(fmt.format("Rank", "Location", "Region", "CPU %", "Idle (W)", "Grid CO2", "Avoided CO2/hr", "Score", "Engine Decision"))
print("-" * 115)

for row in d.get("evaluation_matrix", []):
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
print("\nSelected Target for 0W Eco-Sleep:", d.get("selected_target", {}).get("location"))
print("Rationale:", d.get("selected_target", {}).get("rationale"))
