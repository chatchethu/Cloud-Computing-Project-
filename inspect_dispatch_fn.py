with open('frontend/src/app/page.tsx', 'r', encoding='utf-8') as f:
    code = f.read()

idx = code.find('const dispatchTestWorkload')
print(code[idx:idx+1500])
