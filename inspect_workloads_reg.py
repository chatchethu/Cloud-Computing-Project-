with open('project/backend/app/aws/workloads.py', 'r', encoding='utf-8') as f:
    code = f.read()

idx = code.find('register_auto_wake_event')
print(code[idx-100:idx+600])
