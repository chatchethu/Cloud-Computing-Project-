import json

cache_path = r'C:\Users\Chethan.T\.aws\login\cache\bd2c010457e7eff14511e243adc2be53c5a9db144b3583fc0987eedf0e5aa1ca.json'
with open(cache_path, 'r') as f:
    d = json.load(f)

# Backup first
with open(cache_path + '.bak', 'w') as f:
    json.dump(d, f, indent=2)

print('Current accessToken expiresAt:', d['accessToken'].get('expiresAt'))
d['accessToken']['expiresAt'] = '2026-11-10T18:00:00Z'

with open(cache_path, 'w') as f:
    json.dump(d, f, indent=2)

print('Set accessToken expiresAt to 18:00:00Z!')
