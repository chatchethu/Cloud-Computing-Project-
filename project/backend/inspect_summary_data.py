from app.aws.workloads import _run_ssm_command
import json

cmd = """cd /home/ec2-user/cloud-sustainability-project && /home/ec2-user/cloud-sustainability-project/.venv/bin/python3 -c "
import json
from results_summary import build_results_summary
summary = build_results_summary()
print(json.dumps({
    'keys': list(summary.keys()),
    'data_sources_keys': list(summary.get('data_sources', {}).keys()),
    'inventory_summary': {
        'instance_count': summary.get('data_sources', {}).get('inventory', {}).get('instance_count'),
        'regions': [i.get('Region') for i in summary.get('data_sources', {}).get('inventory', {}).get('instances', [])]
    },
    'billing_summary': {
        'total': summary.get('data_sources', {}).get('billing', {}).get('total_cost_usd'),
        'currency': summary.get('data_sources', {}).get('billing', {}).get('currency'),
        'regional': summary.get('data_sources', {}).get('billing', {}).get('regional_totals', {})
    },
    'carbon_regions': summary.get('data_sources', {}).get('carbon', {}).get('regions', {}),
    'sustainability': summary.get('sustainability', {}),
    'recommendations': summary.get('recommendations', [])
}, indent=2, default=str))
"
"""
res = _run_ssm_command('ap-south-2', 'i-07cd48c11a85f8c78', cmd)
print("=== AWS RESULTS SUMMARY ===")
print("OUT:", res.get('Out'))
print("ERR:", res.get('Err'))
