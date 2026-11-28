with open('project/backend/app/aws/workloads.py', 'r', encoding='utf-8') as f:
    code = f.read()

idx = code.find('was_sleeping = bool(')
print(code[idx:idx+900])
