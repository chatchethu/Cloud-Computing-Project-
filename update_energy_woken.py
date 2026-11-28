with open('project/backend/app/aws/energy.py', 'r', encoding='utf-8') as f:
    code = f.read()

woken_defs = '''
# In-memory tracking of auto-woken instances
WOKEN_INSTANCES: Dict[str, Dict[str, Any]] = {}

def register_auto_wake_event(region: str, instance_id: str, workload_id: str, duration_sec: int = 300) -> Dict[str, Any]:
    import time
    expiry = time.time() + duration_sec
    WOKEN_INSTANCES[region] = {
        "region": region,
        "instance_id": instance_id,
        "workload_id": workload_id,
        "woken_at": time.time(),
        "woken_until": expiry,
        "status": "ACTIVE_WOKEN",
        "reason": f"Manually woken by operator to execute workload #{workload_id[:8]}"
    }
    return WOKEN_INSTANCES[region]

def clear_auto_wake(region: Optional[str] = None):
    if region:
        WOKEN_INSTANCES.pop(region, None)
    else:
        WOKEN_INSTANCES.clear()
'''

if 'WOKEN_INSTANCES' not in code:
    code = code.replace(
        'def set_eco_sleep_mode(enabled: bool) -> Dict[str, Any]:\n    ECO_SLEEP_CONFIG["enabled"] = bool(enabled)\n    return ECO_SLEEP_CONFIG',
        'def set_eco_sleep_mode(enabled: bool) -> Dict[str, Any]:\n    ECO_SLEEP_CONFIG["enabled"] = bool(enabled)\n    if not enabled:\n        clear_auto_wake()\n    return ECO_SLEEP_CONFIG\n' + woken_defs
    )

old_loop_prep = '''    # Update global config dynamically
    ECO_SLEEP_CONFIG["target_region"] = target_region
    ECO_SLEEP_CONFIG["target_instance_id"] = target_instance_id
    ECO_SLEEP_CONFIG["target_name"] = f"{target_node['location']}-Sustainability-Worker" if target_node else "Mumbai-Sustainability-Worker"

    regional_energy = []
    total_power_watts = 0.0
    total_hourly_kwh = 0.0

    saved_watts_total = 0.0
    for m in metrics:
        cpu = m.cpu_utilization_avg_pct if m.cpu_utilization_avg_pct is not None else 0.5
        itype = "t4g.micro" if m.region == "ap-northeast-1" else "t3.micro"
        est = estimate_instance_energy(
            cpu_percent=cpu,
            runtime_hours=1.0,  # 1 hour baseline burn rate
            instance_type=itype,
        )

        is_sleeping = bool(active_eco_sleep and (m.region == target_region or m.instance_id == target_instance_id))
        node_power = 0.0 if is_sleeping else est["power_draw_watts"]
        node_hourly_kwh = 0.0 if is_sleeping else est["facility_energy_kwh"]
        node_status = "STANDBY (ECO-SLEEP)" if is_sleeping else est["status"]
        if is_sleeping:
            saved_watts_total += est["power_draw_watts"]'''

new_loop_prep = '''    # Update global config dynamically
    ECO_SLEEP_CONFIG["target_region"] = target_region
    ECO_SLEEP_CONFIG["target_instance_id"] = target_instance_id
    ECO_SLEEP_CONFIG["target_name"] = f"{target_node['location']}-Sustainability-Worker" if target_node else "Mumbai-Sustainability-Worker"

    import time
    current_time = time.time()
    active_woken_regions = {r: d for r, d in WOKEN_INSTANCES.items() if d.get("woken_until", 0) > current_time}

    regional_energy = []
    total_power_watts = 0.0
    total_hourly_kwh = 0.0

    saved_watts_total = 0.0
    for m in metrics:
        cpu = m.cpu_utilization_avg_pct if m.cpu_utilization_avg_pct is not None else 0.5
        itype = "t4g.micro" if m.region == "ap-northeast-1" else "t3.micro"
        est = estimate_instance_energy(
            cpu_percent=cpu,
            runtime_hours=1.0,  # 1 hour baseline burn rate
            instance_type=itype,
        )

        is_node_woken = (m.region in active_woken_regions or m.instance_id in [d.get("instance_id") for d in active_woken_regions.values()])
        is_sleeping = bool(active_eco_sleep and not is_node_woken and (m.region == target_region or m.instance_id == target_instance_id))
        
        node_power = 0.0 if is_sleeping else est["power_draw_watts"]
        node_hourly_kwh = 0.0 if is_sleeping else est["facility_energy_kwh"]
        
        if is_node_woken:
            node_status = "ACTIVE (WOKEN)"
        elif is_sleeping:
            node_status = "STANDBY (ECO-SLEEP)"
        else:
            node_status = est["status"]
            
        if is_sleeping:
            saved_watts_total += est["power_draw_watts"]'''

assert old_loop_prep in code, "old_loop_prep not found"
code = code.replace(old_loop_prep, new_loop_prep, 1)

old_return_solver = '''        "eco_sleep_target_region": target_region,
        "eco_sleep_target_name": ECO_SLEEP_CONFIG["target_name"],
        "eco_sleep_target_instance_id": target_instance_id,
        "eco_sleep_is_dynamic": True,
        "eco_sleep_calculation_solver": {'''

new_return_solver = '''        "eco_sleep_target_region": target_region,
        "eco_sleep_target_name": ECO_SLEEP_CONFIG["target_name"],
        "eco_sleep_target_instance_id": target_instance_id,
        "eco_sleep_is_dynamic": True,
        "woken_nodes_count": len(active_woken_regions),
        "woken_nodes": list(active_woken_regions.values()),
        "eco_sleep_suspended": bool(len(active_woken_regions) > 0),
        "eco_sleep_calculation_solver": {'''

assert old_return_solver in code, "old_return_solver not found"
code = code.replace(old_return_solver, new_return_solver, 1)

with open('project/backend/app/aws/energy.py', 'w', encoding='utf-8') as f:
    f.write(code)

print("Successfully updated energy.py with auto-wake tracking")
