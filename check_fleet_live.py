import urllib.request, json
req = urllib.request.Request('http://127.0.0.1:8000/api/v1/aws/energy/fleet?eco_sleep=true')
res = urllib.request.urlopen(req)
d = json.loads(res.read().decode())
print('Current fleet status:')
print('eco_sleep_active:', d.get('eco_sleep_active'))
print('woken_nodes:', d.get('woken_nodes'))
print('eco_sleep_suspended:', d.get('eco_sleep_suspended'))
for n in d.get('regional_breakdown', []):
    print(n['location'], n['region'], 'status=' + str(n['status']), 'power=' + str(n['power_draw_watts']) + 'W')
