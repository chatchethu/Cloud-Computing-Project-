with open('project/backend/app/api/v1/aws_workloads.py', 'r', encoding='utf-8') as f:
    text = f.read()

target = """    return {
        "status": "success",
        "message": "All real AWS workloads dropped and revoked. Counter reset to 0.",
        "total": 0
    }"""

replacement = """    try:
        from app.aws.workloads import _WORKLOAD_HISTORY_CACHE
        _WORKLOAD_HISTORY_CACHE["remote_workloads"] = []
        _WORKLOAD_HISTORY_CACHE["timestamp"] = 0.0
    except Exception:
        pass

    return {
        "status": "success",
        "message": "All real AWS workloads dropped and revoked. Counter reset to 0.",
        "total": 0
    }"""

text_norm = text.replace('\r\n', '\n')
target_norm = target.replace('\r\n', '\n')

if target_norm in text_norm:
    text_norm = text_norm.replace(target_norm, replacement)
    with open('project/backend/app/api/v1/aws_workloads.py', 'w', encoding='utf-8') as f:
        f.write(text_norm)
    print('SUCCESS: patched reset_aws_workloads cache clearing')
else:
    print('Target not found')
