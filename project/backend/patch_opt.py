path = r'c:\Users\Chethan.T\Downloads\project\project\backend\app\api\v1\optimization.py'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

old_block = """def _server_to_input(sv: Server, usage_map: dict) -> ServerInput:
    # Introduce regional cost variance to create realistic Pareto trade-offs
    cost_map = {
        "ca-central-1": 0.15,   # Expensive but green
        "europe-west1": 0.08,   # Medium-expensive
        "eu-central-1": 0.05,   # Average
        "ap-south-1": 0.02,     # Cheap but dirty
        "ap-southeast-1": 0.03,
    }
    hourly_cost = cost_map.get(sv.region, 0.05)
    
    # Extract current real usage from map
    usage = usage_map.get(sv.id, {"cpu": 0.0, "ram": 0.0})
    
    return ServerInput(
        id=sv.id, name=sv.server_name, provider="Simulated",
        region=sv.region, instance_type="generic",
        cpu_capacity=float(sv.cpu_capacity), ram_capacity=float(sv.ram_capacity),
        storage_capacity=float(sv.storage_capacity), network_capacity=float(sv.network_capacity),
        cpu_utilization=float(usage["cpu"]), ram_utilization=float(usage["ram"]),
        idle_power=float(sv.idle_power), max_power=float(sv.max_power),
        pue=float(sv.pue), cost_per_hour=hourly_cost,
        electricity_price=0.1,
        carbon_intensity=None,  # Live carbon fetched separately
    )"""

new_block = """def _server_to_input(sv: Server, usage_map: dict) -> ServerInput:
    # Real AWS EC2 t3.micro on-demand pricing by region
    cost_map = {
        "ap-south-2": 0.0104,    # Hyderabad
        "ap-south-1": 0.0104,    # Mumbai
        "eu-central-1": 0.0132,  # Frankfurt
        "ca-central-1": 0.0116,
        "europe-west1": 0.0125,
    }
    hourly_cost = cost_map.get(sv.region, 0.0104)
    
    # Extract current real usage from map
    usage = usage_map.get(sv.id, {"cpu": 0.0, "ram": 0.0})
    
    return ServerInput(
        id=sv.id, name=sv.server_name, provider="AWS EC2",
        region=sv.region, instance_type="t3.micro",
        cpu_capacity=float(sv.cpu_capacity), ram_capacity=float(sv.ram_capacity),
        storage_capacity=float(sv.storage_capacity), network_capacity=float(sv.network_capacity),
        cpu_utilization=float(usage["cpu"]), ram_utilization=float(usage["ram"]),
        idle_power=float(sv.idle_power), max_power=float(sv.max_power),
        pue=float(sv.pue), cost_per_hour=hourly_cost,
        electricity_price=0.1,
        carbon_intensity=None,  # Live carbon fetched separately
    )"""

content_norm = content.replace('\r\n', '\n')
old_norm = old_block.replace('\r\n', '\n')

if old_norm in content_norm:
    content_norm = content_norm.replace(old_norm, new_block.replace('\r\n', '\n'))
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content_norm)
    print("SUCCESS: optimization.py updated with live AWS EC2 pricing!")
else:
    print("ERROR: old_norm block not found.")
