with open('project/backend/app/aws/energy.py', 'r', encoding='utf-8') as f:
    code = f.read()

idx = code.find('active_woken_regions =')
print(code[idx:idx+1200])
