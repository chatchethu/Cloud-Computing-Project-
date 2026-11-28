import json

with open(r'C:\Users\Chethan.T\.aws\login\cache\bd2c010457e7eff14511e243adc2be53c5a9db144b3583fc0987eedf0e5aa1ca.json', 'r') as f:
    d = json.load(f)

for k, v in d.items():
    if k in ['accessToken', 'refreshToken', 'idToken', 'dpopKey']:
        print(k, str(v)[:20] + '...')
    else:
        print(k, v)
