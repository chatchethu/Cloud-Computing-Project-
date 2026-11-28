import sys

with open('frontend/src/app/page.tsx', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Update runOptimization wRes handling to update setTotalWorkloadsCount
old_run_opt = '''      try {

        const wRes = await fetch(`${getApiBase()}/api/v1/workloads`);

      if (wRes.ok) {
        const wData = await wRes.json();
        setWorkloads(Array.isArray(wData) ? wData : (wData.items || []));
      }

      } catch (_) {}'''

new_run_opt = '''      try {
        const wRes = await fetch(`${getApiBase()}/api/v1/workloads`);
        if (wRes.ok) {
          const wData = await wRes.json();
          const items = Array.isArray(wData) ? wData : (wData.items || []);
          const total = typeof wData.total === 'number' ? wData.total : items.length;
          setWorkloads(items);
          setTotalWorkloadsCount((prev: number) => Math.max(prev || 0, total));
        }
      } catch (_) {}'''

text_norm = text.replace('\r\n', '\n')
old_norm = old_run_opt.replace('\r\n', '\n')

if old_norm in text_norm:
    text_norm = text_norm.replace(old_norm, new_run_opt)
    print("SUCCESS: patched runOptimization workloads counter in page.tsx")
else:
    print("Could not find old_run_opt in page.tsx")

with open('frontend/src/app/page.tsx', 'w', encoding='utf-8') as f:
    f.write(text_norm)
