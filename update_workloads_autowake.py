with open('project/backend/app/aws/workloads.py', 'r', encoding='utf-8') as f:
    code = f.read()

old_ssm_exec = '''    # 2. Execute workload directly on chosen EC2 instance via AWS SSM
    # If the server was in 0W Eco-Sleep, AWS SSM instantly awakes it to ACTIVE with zero silent drop!
    worker_res = execute_workload_on_worker(
        region=selected_region,
        iterations=iterations,
        traffic_type=traffic_type,
    )

    w_id = str(uuid.uuid4()).replace("-", "")'''

new_ssm_exec = '''    w_id = str(uuid.uuid4()).replace("-", "")

    # If target node was in 0W Eco-Sleep or explicitly assigned, register auto-wake event!
    from app.aws.energy import register_auto_wake_event
    if was_sleeping or mode == "manual":
        register_auto_wake_event(
            region=selected_region,
            instance_id=TARGET_INSTANCES[selected_region]["instance_id"],
            workload_id=w_id,
            duration_sec=300
        )

    # 2. Execute workload directly on chosen EC2 instance via AWS SSM
    # If the server was in 0W Eco-Sleep, AWS SSM instantly awakes it to ACTIVE with zero silent drop!
    worker_res = execute_workload_on_worker(
        region=selected_region,
        iterations=iterations,
        traffic_type=traffic_type,
    )'''

assert old_ssm_exec in code, "old_ssm_exec not found"
code = code.replace(old_ssm_exec, new_ssm_exec, 1)

with open('project/backend/app/aws/workloads.py', 'w', encoding='utf-8') as f:
    f.write(code)

print("Successfully injected register_auto_wake_event into workloads.py")
