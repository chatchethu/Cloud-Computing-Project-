with open('frontend/src/app/page.tsx', 'r', encoding='utf-8') as f:
    code = f.read()

idx = code.find('Dynamic Workload Consolidation &amp; Eco-Sleep Active Status Banner')
print(code[idx:idx+2500])
