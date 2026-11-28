with open(r"c:\Users\Chethan.T\Downloads\project\backend\app\api\v1\optimization.py", "r", encoding="utf-8") as f:
    code = f.read()

# Replace _server_to_input signature and usage
old_server_input = """def _server_to_input(sv: Server) -> ServerInput:
    # Introduce regional cost variance to create realistic Pareto trade-offs
    cost_map = {
        "ca-central-1": 0.15,   # Expensive but green
        "europe-west1": 0.08,   # Medium-expensive
        "eu-central-1": 0.05,   # Average
        "ap-south-1": 0.02,     # Cheap but dirty
        "ap-southeast-1": 0.03,
    }
    hourly_cost = cost_map.get(sv.region, 0.05)
    
    return ServerInput(
        id=sv.id, name=sv.server_name, provider="Simulated",
        region=sv.region, instance_type="generic",
        cpu_capacity=float(sv.cpu_capacity), ram_capacity=float(sv.ram_capacity),
        storage_capacity=float(sv.storage_capacity), network_capacity=float(sv.network_capacity),
        cpu_utilization=0.0, ram_utilization=0.0,
        idle_power=float(sv.idle_power), max_power=float(sv.max_power),
        pue=float(sv.pue), cost_per_hour=hourly_cost,
        electricity_price=0.1,
        carbon_intensity=None,  # Live carbon fetched separately
    )"""

new_server_input = """def _server_to_input(sv: Server, usage_map: dict) -> ServerInput:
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

code = code.replace(old_server_input, new_server_input)

# Now find where _server_to_input is called and inject the usage mapping logic
old_list_comp = """    wl_inputs = [_workload_to_input(w) for w in workloads]
    sv_inputs = [_server_to_input(s) for s in servers]"""

new_list_comp = """    # Calculate real-time server utilization from RUNNING workloads
    running_workloads = db.query(Workload).filter(Workload.status == "running").all()
    usage_map = {}
    for rw in running_workloads:
        if rw.allocations:
            # Get the target server of the most recent allocation
            alloc = rw.allocations[-1]
            if alloc.server_id not in usage_map:
                usage_map[alloc.server_id] = {"cpu": 0.0, "ram": 0.0}
            usage_map[alloc.server_id]["cpu"] += rw.cpu_required
            usage_map[alloc.server_id]["ram"] += rw.ram_required

    wl_inputs = [_workload_to_input(w) for w in workloads]
    sv_inputs = [_server_to_input(s, usage_map) for s in servers]"""

code = code.replace(old_list_comp, new_list_comp)

with open(r"c:\Users\Chethan.T\Downloads\project\backend\app\api\v1\optimization.py", "w", encoding="utf-8") as f:
    f.write(code)

print("Engine now tracks cross-run capacity!")
