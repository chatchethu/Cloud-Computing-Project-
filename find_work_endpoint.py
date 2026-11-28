import glob

for p in glob.glob('project/backend/**/*.py', recursive=True):
    with open(p, 'r', encoding='utf-8', errors='ignore') as f:
        c = f.read()
        if '/work ' in c or '"/work"' in c or "('/work" in c or '("/work' in c:
            print(p)
