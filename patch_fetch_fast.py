with open('frontend/src/app/page.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

old_block = """      const [srv, wkl, energy, alerts, hist] = await Promise.all([
        fetchSafe(`${apiBase}/api/v1/servers`),
        fetchSafe(`${apiBase}/api/v1/workloads`),
        fetchSafe(`${apiBase}/api/v1/aws/energy/fleet?eco_sleep=${ecoSleepRef.current}`),
        fetchSafe(`${apiBase}/api/v1/aws/alerts`),
        fetchSafe(`${apiBase}/api/v1/aws/workloads/history?limit=15`),
      ]);

      if (srv) setServers(Array.isArray(srv) ? srv : (srv.items || []));
      if (wkl) {
        const items = Array.isArray(wkl) ? wkl : (wkl.items || []);
        const total = typeof wkl.total === 'number' ? wkl.total : items.length;
        setWorkloads(items);
        setTotalWorkloadsCount(total);
      }
      if (energy) setAwsEnergy(energy);
      if (alerts) setAwsAlerts(alerts);
      if (hist?.workloads && hist.workloads.length > 0) setAwsWorkloadHistory(hist.workloads);"""

new_block = """      const [srv, wkl, energy, alerts, hist] = await Promise.all([
        fetchSafe(`${apiBase}/api/v1/servers`),
        fetchSafe(`${apiBase}/api/v1/workloads?limit=100`),
        fetchSafe(`${apiBase}/api/v1/aws/energy/fleet?eco_sleep=${ecoSleepRef.current}`),
        fetchSafe(`${apiBase}/api/v1/aws/alerts`),
        fetchSafe(`${apiBase}/api/v1/aws/workloads/history?limit=25`),
      ]);

      if (srv) setServers(Array.isArray(srv) ? srv : (srv.items || []));
      if (wkl) {
        const items = Array.isArray(wkl) ? wkl : (wkl.items || []);
        const total = typeof wkl.total === 'number' ? wkl.total : items.length;
        setWorkloads(items);
        setTotalWorkloadsCount(total);
      }
      if (energy) setAwsEnergy(energy);
      if (alerts) setAwsAlerts(alerts);
      if (hist && Array.isArray(hist.workloads)) setAwsWorkloadHistory(hist.workloads);"""

if old_block in content:
    content = content.replace(old_block, new_block, 1)
    print("Replaced fetchFastData query block")
else:
    print("old_block not found")

with open('frontend/src/app/page.tsx', 'w', encoding='utf-8') as f:
    f.write(content)
print("Updated page.tsx")
