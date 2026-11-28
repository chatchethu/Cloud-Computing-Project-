with open('project/backend/app/aws/energy.py', 'r', encoding='utf-8') as f:
    code = f.read()

idx = code.find('WOKEN_INSTANCES')
print(code[idx:idx+1200])
