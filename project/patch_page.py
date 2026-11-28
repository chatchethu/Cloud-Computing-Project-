import os

file_path = 'frontend/src/app/page.tsx'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Add state variables for auto-sync
state_target = "const [optError, setOptError] = useState('');"
state_replacement = """const [optError, setOptError] = useState('');

  // Live Auto-Sync Engine States (Real-time updates without browser refresh)
  const [lastSynced, setLastSynced] = useState<Date>(new Date());
  const [isSyncing, setIsSyncing] = useState<boolean>(false);
  const [autoSyncEnabled, setAutoSyncEnabled] = useState<boolean>(true);
  const isFetchingFastRef = React.useRef(false);
  const isFetchingAwsRef = React.useRef(false);"""

if state_target in content:
    content = content.replace(state_target, state_replacement, 1)
    print("1. Added auto-sync states successfully.")
else:
    print("ERROR: state_target not found")

# 2. Replace useEffect and fetchData with dual-cadence poller
old_block_start = "useEffect(() => {\n\n    fetchData();"
if old_block_start not in content:
    # try single newlines
    old_block_start = "useEffect(() => {\r\n\r\n    fetchData();"
if old_block_start not in content:
    idx_eff = content.find("useEffect(() =>")
    idx_disp = content.find("const dispatchTestWorkload")
    old_block = content[idx_eff:idx_disp]
else:
    idx_eff = content.find(old_block_start)
    idx_disp = content.find("const dispatchTestWorkload")
    old_block = content[idx_eff:idx_disp]

new_fetch_block = """useEffect(() => {
    // Initial fetch on mount
    fetchData();

    // Auto-run initial baseline optimization so Pareto and Allocation views are immediately populated
    runOptimization({ 
      weight_cost: 0.25, 
      weight_energy: 0.2, 
      weight_carbon: 0.35, 
      weight_sla: 0.2, 
      strategy: 'Balanced' 
    }, false);

    // Fast Polling Cadence: every 3.5 seconds (Workloads, Server Utilization, Live Energy, Active Alerts, SSM History)
    const fastInterval = setInterval(() => {
      if (typeof document !== 'undefined' && !document.hidden) {
        fetchFastData();
      }
    }, 3500);

    // AWS Telemetry Cadence: every 9.0 seconds (CloudWatch CPU/Credits, Inventory, Monthly INR Spend, Carbon Compare)
    const awsInterval = setInterval(() => {
      if (typeof document !== 'undefined' && !document.hidden) {
        fetchAwsData();
      }
    }, 9000);

    // Instant proactive sync as soon as user returns to browser tab
    const handleVisibility = () => {
      if (typeof document !== 'undefined' && !document.hidden) {
        fetchFastData();
        fetchAwsData();
      }
    };
    if (typeof document !== 'undefined') {
      document.addEventListener('visibilitychange', handleVisibility);
    }

    return () => {
      clearInterval(fastInterval);
      clearInterval(awsInterval);
      if (typeof document !== 'undefined') {
        document.removeEventListener('visibilitychange', handleVisibility);
      }
    };
  }, []);

  const getApiBase = () => {
    return '';
  };

  const fetchFastData = async () => {
    if (isFetchingFastRef.current) return;
    isFetchingFastRef.current = true;
    try {
      const apiBase = getApiBase();
      const fetchSafe = async (url: string) => {
        try {
          const res = await fetch(url);
          if (res.ok) return await res.json();
        } catch (e) {
          console.warn(`Fast fetch warning for ${url}:`, e);
        }
        return null;
      };

      const [srv, wkl, energy, alerts, hist] = await Promise.all([
        fetchSafe(`${apiBase}/api/v1/servers/`),
        fetchSafe(`${apiBase}/api/v1/workloads/`),
        fetchSafe(`${apiBase}/api/v1/aws/energy/fleet`),
        fetchSafe(`${apiBase}/api/v1/aws/alerts/`),
        fetchSafe(`${apiBase}/api/v1/aws/workloads/history?limit=15`),
      ]);

      if (srv) setServers(Array.isArray(srv) ? srv : (srv.items || []));
      if (wkl) setWorkloads(Array.isArray(wkl) ? wkl : (wkl.items || []));
      if (energy) setAwsEnergy(energy);
      if (alerts) setAwsAlerts(alerts);
      if (hist?.workloads && hist.workloads.length > 0) setAwsWorkloadHistory(hist.workloads);
      setLastSynced(new Date());
    } finally {
      isFetchingFastRef.current = false;
    }
  };

  const fetchAwsData = async () => {
    if (isFetchingAwsRef.current) return;
    isFetchingAwsRef.current = true;
    try {
      const apiBase = getApiBase();
      const fetchSafe = async (url: string) => {
        try {
          const res = await fetch(url);
          if (res.ok) return await res.json();
        } catch (e) {
          console.warn(`AWS fetch warning for ${url}:`, e);
        }
        return null;
      };

      const [inv, met, bill, carb] = await Promise.all([
        fetchSafe(`${apiBase}/api/v1/aws/inventory`),
        fetchSafe(`${apiBase}/api/v1/aws/metrics`),
        fetchSafe(`${apiBase}/api/v1/aws/billing/inr`),
        fetchSafe(`${apiBase}/api/v1/aws/carbon/compare`),
      ]);

      if (inv) setAwsInventory(inv);
      if (met) setAwsMetrics(met);
      if (bill) setAwsBilling(bill);
      if (carb) setAwsCarbon(carb);
      setLastSynced(new Date());
    } finally {
      isFetchingAwsRef.current = false;
    }
  };

  const fetchData = async (showSpinner: boolean = false) => {
    if (showSpinner) setIsSyncing(true);
    await Promise.all([fetchFastData(), fetchAwsData()]);
    if (showSpinner) setIsSyncing(false);
  };

  """

content = content[:idx_eff] + new_fetch_block + content[idx_disp:]
print("2. Replaced fetchData and useEffect with dual-cadence live poller.")

# 3. Update dispatchTestWorkload to trigger immediate sync
old_dispatch_tail = """fetch(`${apiBase}/api/v1/workloads/`)
          .then(r => r.ok ? r.json() : null)
          .then(wData => {
            if (wData) setWorkloads(Array.isArray(wData) ? wData : (wData?.items || []));
          })
          .catch(() => {});"""

new_dispatch_tail = """fetch(`${apiBase}/api/v1/workloads/`)
          .then(r => r.ok ? r.json() : null)
          .then(wData => {
            if (wData) setWorkloads(Array.isArray(wData) ? wData : (wData?.items || []));
            // Trigger instant multi-region sync so CloudWatch and fleet energy reflect load
            fetchFastData();
            fetchAwsData();
          })
          .catch(() => {});"""

if old_dispatch_tail in content:
    content = content.replace(old_dispatch_tail, new_dispatch_tail, 1)
    print("3. Updated dispatchTestWorkload to proactively sync on completion.")
else:
    print("Note: old_dispatch_tail not exact match, skipping.")

# 4. Update the Overview header to show Live Real-Time Auto-Sync badge
header_target_fragment = "<h2 className=\"text-2xl font-bold\">System Overview</h2>"
idx_hdr = content.find(header_target_fragment)
if idx_hdr != -1:
    # Find enclosing div
    idx_btn_end = content.find("</button>", idx_hdr) + len("</button>")
    idx_div_start = content.rfind("<div className=\"flex justify-between items-center\">", 0, idx_hdr)
    
    new_header = """<div className="flex flex-col sm:flex-row sm:justify-between sm:items-center gap-3">
              <div>
                <h2 className="text-2xl font-bold text-gray-900">System Overview</h2>
                <p className="text-sm text-gray-500 mt-1">Live Multi-Region AWS Fleet &amp; Resource Telemetry</p>
              </div>

              <div className="flex items-center gap-3">
                <div className="inline-flex items-center gap-2 bg-emerald-50 text-emerald-800 border border-emerald-200/90 px-3 py-1.5 rounded-full text-xs font-medium shadow-xs">
                  <span className="relative flex h-2.5 w-2.5">
                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                    <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-500"></span>
                  </span>
                  <span className="font-semibold text-emerald-900">Live Auto-Sync Active</span>
                  <span className="text-emerald-700/80 font-mono text-[11px] hidden md:inline">
                    • Refreshes every 3.5s (no browser reload needed)
                  </span>
                </div>

                <button 
                  onClick={() => fetchData(true)} 
                  disabled={isSyncing}
                  className="text-xs bg-white hover:bg-gray-50 border border-gray-200 px-3 py-1.5 rounded-lg font-medium text-gray-700 flex items-center gap-1.5 shadow-xs transition-colors disabled:opacity-60"
                  title="Force an instant sync across all AWS regions now"
                >
                  <span className={isSyncing ? "animate-spin" : ""}>↻</span>
                  <span>{isSyncing ? "Syncing..." : "Sync Now"}</span>
                </button>
              </div>
            </div>"""
    content = content[:idx_div_start] + new_header + content[idx_btn_end+11:] # +11 to close div
    print("4. Replaced Overview header with Live Auto-Sync badge.")

# 5. In node cards, add the SPECpower concave badge & Scope 3 embodied carbon rate
card_metric_target = """<div className="flex justify-between items-center">
                            <span className="text-gray-500">Modeled Power</span>
                            <span className="font-mono font-bold text-amber-700 text-xs">
                              {Number(powerWatts).toFixed(2)} W
                            </span>
                          </div>"""

card_metric_replacement = """<div className="flex justify-between items-center">
                            <div className="flex items-center gap-1">
                              <span className="text-gray-500">Modeled Power</span>
                              <span className="text-[10px] font-mono text-amber-600 bg-amber-50 px-1 rounded border border-amber-200" title="Non-linear SPECpower concave curve u^0.75">u^0.75</span>
                            </div>
                            <span className="font-mono font-bold text-amber-700 text-xs">
                              {Number(powerWatts).toFixed(2)} W
                            </span>
                          </div>"""

if card_metric_target in content:
    content = content.replace(card_metric_target, card_metric_replacement, 1)
    print("5. Added SPECpower u^0.75 indicator to Modeled Power.")

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print("Saved patched page.tsx successfully!")
