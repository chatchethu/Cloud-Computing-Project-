with open('frontend/src/app/page.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. State declarations
old_state = """  const [workloads, setWorkloads] = useState<any[]>([]);

  const [servers, setServers] = useState<any[]>([]);"""

new_state = """  const [workloads, setWorkloads] = useState<any[]>([]);
  const [totalWorkloadsCount, setTotalWorkloadsCount] = useState<number>(0);
  const [isPurgingWorkloads, setIsPurgingWorkloads] = useState<boolean>(false);
  const [purgeMsg, setPurgeMsg] = useState<string>('');

  const [servers, setServers] = useState<any[]>([]);"""

if old_state in content:
    content = content.replace(old_state, new_state, 1)
    print("1. Replaced state declarations")
else:
    print("1. old_state not found")

# 2. Add handleResetAllWorkloads
old_resume = """  const handleResumeEcoSleep = async () => {"""
new_resume = """  const handleResetAllWorkloads = async () => {
    setIsPurgingWorkloads(true);
    setPurgeMsg('');
    try {
      const apiBase = getApiBase();
      await Promise.all([
        fetch(`${apiBase}/api/v1/workloads/reset`, { method: 'POST' }).catch(() => {}),
        fetch(`${apiBase}/api/v1/aws/workloads/reset`, { method: 'POST' }).catch(() => {})
      ]);
      setWorkloads([]);
      setTotalWorkloadsCount(0);
      setAwsWorkloadHistory([]);
      setLastExecutionResult(null);
      setPurgeMsg('All workloads successfully dropped & revoked. Counter reset to 0.');
      setTimeout(() => setPurgeMsg(''), 5000);
    } catch (e: any) {
      setPurgeMsg(`Reset error: ${e.message}`);
    } finally {
      setIsPurgingWorkloads(false);
    }
  };

  const handleResumeEcoSleep = async () => {"""

if old_resume in content:
    content = content.replace(old_resume, new_resume, 1)
    print("2. Added handleResetAllWorkloads")
else:
    print("2. old_resume not found")

# 3. fetchFastData wkl setter
old_fast_wkl = """      if (srv) setServers(Array.isArray(srv) ? srv : (srv.items || []));
      if (wkl) setWorkloads(Array.isArray(wkl) ? wkl : (wkl.items || []));"""

new_fast_wkl = """      if (srv) setServers(Array.isArray(srv) ? srv : (srv.items || []));
      if (wkl) {
        const items = Array.isArray(wkl) ? wkl : (wkl.items || []);
        const total = typeof wkl.total === 'number' ? wkl.total : items.length;
        setWorkloads(items);
        setTotalWorkloadsCount(total);
      }"""

if old_fast_wkl in content:
    content = content.replace(old_fast_wkl, new_fast_wkl, 1)
    print("3. Replaced fetchFastData wkl setter")
else:
    print("3. old_fast_wkl not found")

# 4. dispatchTestWorkload immediate update and wData fetch
old_dispatch_hist = """        setAwsWorkloadHistory((prev: any) => [newRecord, ...(Array.isArray(prev) ? prev : [])]);"""

new_dispatch_hist = """        setAwsWorkloadHistory((prev: any) => [newRecord, ...(Array.isArray(prev) ? prev : [])]);

        // Instant reactive UI update: increment counter and record workload without refresh
        setTotalWorkloadsCount((prev: number) => (prev || 0) + 1);
        const immediateWkld = {
          id: d.workload_id || ('wkld-' + Date.now().toString(36)),
          workload_name: payload.workload_name,
          cpu_required: orchestratorCpu,
          ram_required: orchestratorRam,
          status: 'COMPLETED',
          allocated_server_name: regionLabel,
          allocated_server_id: instId,
          created_at: new Date().toISOString()
        };
        setWorkloads((prev: any[]) => [immediateWkld, ...(Array.isArray(prev) ? prev : [])]);"""

if old_dispatch_hist in content:
    content = content.replace(old_dispatch_hist, new_dispatch_hist, 1)
    print("4. Replaced dispatchTestWorkload immediate update")
else:
    print("4. old_dispatch_hist not found")

# 5. dispatchTestWorkload wData setter
old_dispatch_wdata = """        fetch(`${apiBase}/api/v1/workloads`)
          .then(r => r.ok ? r.json() : null)
          .then(wData => {
            if (wData) setWorkloads(Array.isArray(wData) ? wData : (wData?.items || []));
            // Trigger instant multi-region sync so CloudWatch and fleet energy reflect load
            fetchFastData();
            fetchAwsData();
          })
          .catch(() => {});"""

new_dispatch_wdata = """        fetch(`${apiBase}/api/v1/workloads?limit=100`)
          .then(r => r.ok ? r.json() : null)
          .then(wData => {
            if (wData) {
              const items = Array.isArray(wData) ? wData : (wData?.items || []);
              const total = typeof wData.total === 'number' ? wData.total : items.length;
              setWorkloads(items);
              setTotalWorkloadsCount(total);
            }
            // Trigger instant multi-region sync so CloudWatch and fleet energy reflect load
            fetchFastData();
            fetchAwsData();
          })
          .catch(() => {});"""

if old_dispatch_wdata in content:
    content = content.replace(old_dispatch_wdata, new_dispatch_wdata, 1)
    print("5. Replaced dispatchTestWorkload wData setter")
else:
    print("5. old_dispatch_wdata not found")

# 6. Overview Total Workloads Card
old_overview_card = """              <div className="bg-white p-6 rounded-xl border shadow-sm">

                <p className="text-gray-500 text-sm font-medium">Total Workloads</p>

                <p className="text-3xl font-bold mt-2">{safeWorkloads.length}</p>

                <p className="text-xs text-gray-400 mt-1">Real AWS Executions</p>

              </div>"""

new_overview_card = """              <div className="bg-white p-6 rounded-xl border shadow-sm flex flex-col justify-between">
                <div>
                  <div className="flex justify-between items-center">
                    <p className="text-gray-500 text-sm font-medium">Total Workloads</p>
                    {totalWorkloadsCount > 0 && (
                      <button
                        onClick={handleResetAllWorkloads}
                        disabled={isPurgingWorkloads}
                        className="text-[10px] text-rose-600 hover:text-rose-800 bg-rose-50 hover:bg-rose-100 px-2 py-0.5 rounded border border-rose-200 font-semibold transition-colors cursor-pointer"
                        title="Drop and revoke all workloads (reset to 0)"
                      >
                        {isPurgingWorkloads ? 'Resetting...' : 'Reset to 0'}
                      </button>
                    )}
                  </div>
                  <p className="text-3xl font-bold mt-2 text-gray-900">{totalWorkloadsCount}</p>
                  <p className="text-xs text-gray-400 mt-1">
                    {totalWorkloadsCount === 0 ? '0 Recorded • Ready for Execution' : 'Real AWS Executions'}
                  </p>
                </div>
              </div>"""

if old_overview_card in content:
    content = content.replace(old_overview_card, new_overview_card, 1)
    print("6. Replaced Overview Total Workloads Card")
else:
    print("6. old_overview_card not found")

# 7. Workloads history table badge and purge button
old_hist_header = """                <span className="text-xs font-mono font-medium text-gray-500 bg-gray-200/60 px-2 py-1 rounded">
                  {safeAwsWorkloadHistory.length || safeWorkloads.length} executions recorded
                </span>
              </div>"""

new_hist_header = """                <div className="flex items-center gap-2">
                  <span className="text-xs font-mono font-medium text-gray-500 bg-gray-200/60 px-2 py-1 rounded">
                    {safeAwsWorkloadHistory.length || totalWorkloadsCount || safeWorkloads.length} executions recorded
                  </span>
                  <button
                    onClick={handleResetAllWorkloads}
                    disabled={isPurgingWorkloads}
                    className="px-2.5 py-1 bg-rose-50 hover:bg-rose-100 text-rose-700 hover:text-rose-900 border border-rose-200 rounded text-xs font-semibold transition-colors flex items-center gap-1 shadow-2xs cursor-pointer"
                    title="Drop and revoke all workloads to restart from 0"
                  >
                    <span>🗑️</span> {isPurgingWorkloads ? 'Revoking...' : 'Drop All Workloads (Reset to 0)'}
                  </button>
                </div>
              </div>"""

if old_hist_header in content:
    content = content.replace(old_hist_header, new_hist_header, 1)
    print("7. Replaced Workloads history table header with purge button")
else:
    print("7. old_hist_header not found")

# 8. Workloads history table empty state
old_table_body = """                <tbody className="divide-y font-mono text-xs">
                  {(safeAwsWorkloadHistory.length > 0 ? awsWorkloadHistory : workloads).map((hw: any, i: number) => {"""

new_table_body = """                <tbody className="divide-y font-mono text-xs">
                  {(safeAwsWorkloadHistory.length > 0 ? awsWorkloadHistory : workloads).length === 0 && (
                    <tr>
                      <td colSpan={7} className="p-8 text-center text-gray-400 font-sans">
                        <div className="flex flex-col items-center justify-center gap-1.5">
                          <span className="text-2xl">⚡</span>
                          <p className="text-sm font-semibold text-gray-600">No active workloads in queue</p>
                          <p className="text-xs text-gray-400">All previous workloads revoked. Run a new workload above to record real-time AWS telemetry.</p>
                        </div>
                      </td>
                    </tr>
                  )}
                  {(safeAwsWorkloadHistory.length > 0 ? awsWorkloadHistory : workloads).map((hw: any, i: number) => {"""

if old_table_body in content:
    content = content.replace(old_table_body, new_table_body, 1)
    print("8. Added empty state to Workloads history table")
else:
    print("8. old_table_body not found")

with open('frontend/src/app/page.tsx', 'w', encoding='utf-8') as f:
    f.write(content)
print("Finished patching page.tsx!")
