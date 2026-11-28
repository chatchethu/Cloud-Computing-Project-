with open('frontend/src/app/page.tsx', 'r', encoding='utf-8') as f:
    code = f.read()

# 1. Add handleResumeEcoSleep right after toggleEcoSleep
old_toggle_fn = '''  const toggleEcoSleep = async (newState: boolean) => {
    setEcoSleepEnabled(newState);
    ecoSleepRef.current = newState;
    setTogglingEcoSleep(true);
    try {
      const apiBase = getApiBase();
      await fetch(`${apiBase}/api/v1/aws/energy/eco-sleep/toggle?enabled=${newState}`, { method: 'POST' });
      const res = await fetch(`${apiBase}/api/v1/aws/energy/fleet?eco_sleep=${newState}`);
      if (res.ok) {
        const d = await res.json();
        setAwsEnergy(d);
      }
    } catch (e) {
      console.warn("Toggle eco sleep warning:", e);
    } finally {
      setTogglingEcoSleep(false);
    }
  };'''

new_toggle_fn = '''  const toggleEcoSleep = async (newState: boolean) => {
    setEcoSleepEnabled(newState);
    ecoSleepRef.current = newState;
    setTogglingEcoSleep(true);
    try {
      const apiBase = getApiBase();
      await fetch(`${apiBase}/api/v1/aws/energy/eco-sleep/toggle?enabled=${newState}`, { method: 'POST' });
      const res = await fetch(`${apiBase}/api/v1/aws/energy/fleet?eco_sleep=${newState}`);
      if (res.ok) {
        const d = await res.json();
        setAwsEnergy(d);
      }
    } catch (e) {
      console.warn("Toggle eco sleep warning:", e);
    } finally {
      setTogglingEcoSleep(false);
    }
  };

  const handleResumeEcoSleep = async () => {
    try {
      const apiBase = getApiBase();
      await fetch(`${apiBase}/api/v1/aws/energy/eco-sleep/resume`, { method: 'POST' });
      const res = await fetch(`${apiBase}/api/v1/aws/energy/fleet?eco_sleep=true`);
      if (res.ok) {
        const d = await res.json();
        setAwsEnergy(d);
      }
      setEcoSleepEnabled(true);
      ecoSleepRef.current = true;
    } catch (e) {
      console.warn("Resume eco sleep warning:", e);
    }
  };'''

assert old_toggle_fn in code, "old_toggle_fn not found"
code = code.replace(old_toggle_fn, new_toggle_fn, 1)

# 2. Update Overview top banner to handle isFleetSuspended
old_overview_banner = '''            {/* Dynamic Workload Consolidation & Eco-Sleep Active Status Banner */}
            {ecoSleepEnabled && (
              <div className="p-3.5 bg-gradient-to-r from-emerald-50 via-teal-50/60 to-indigo-50/50 border border-emerald-200/90 rounded-xl flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs shadow-2xs">
                <div className="flex items-center gap-2.5">
                  <span className="text-lg">🌿</span>
                  <div>
                    <span className="font-bold text-emerald-900">Dynamic Workload Consolidation Active: </span>
                    <span className="text-emerald-800">Fleet demand is ≤ 50%. Mumbai worker powered down into </span>
                    <span className="font-mono font-bold text-indigo-800 bg-indigo-100 px-1.5 py-0.5 rounded border border-indigo-200 text-[11px]">STANDBY (ECO-SLEEP)</span>
                    <span className="text-emerald-800"> with workloads bin-packed onto Tokyo Graviton2 ARM64 &amp; Frankfurt clean-grid.</span>
                  </div>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <span className="font-mono font-bold text-emerald-700 bg-white px-2.5 py-1 rounded-md border border-emerald-200 text-[11px] shadow-2xs">
                    Saved: +5.31W &bull; $0.0104/hr
                  </span>
                  <button 
                    onClick={() => setActivePage('servers')}
                    className="px-2.5 py-1 text-[11px] font-bold text-emerald-800 hover:text-emerald-950 bg-emerald-100 hover:bg-emerald-200 rounded-md transition-colors"
                  >
                    View Fleet &rarr;
                  </button>
                </div>
              </div>
            )}'''

new_overview_banner = '''            {/* Dynamic Workload Consolidation & Eco-Sleep / Auto-Wake Active Status Banner */}
            {(() => {
              const isSuspended = Boolean(awsEnergy?.eco_sleep_suspended || (awsEnergy?.woken_nodes_count && awsEnergy.woken_nodes_count > 0));
              if (isSuspended) {
                return (
                  <div className="p-3.5 bg-gradient-to-r from-amber-50 via-yellow-50/60 to-emerald-50/50 border border-amber-300 rounded-xl flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs shadow-2xs">
                    <div className="flex items-center gap-2.5">
                      <span className="text-lg">⚡</span>
                      <div>
                        <span className="font-bold text-amber-950">Auto-Wake Active: </span>
                        <span className="text-amber-900">Mumbai worker was woken from 0W Eco-Sleep to execute a manual workload directive. </span>
                        <span className="font-mono font-bold text-amber-900 bg-amber-100 px-1.5 py-0.5 rounded border border-amber-300 text-[11px]">ACTIVE (WOKEN)</span>
                        <span className="text-amber-900"> operating at 5.31W. All 4 EC2 nodes are 100% operational.</span>
                      </div>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <span className="font-mono font-bold text-amber-800 bg-white px-2.5 py-1 rounded-md border border-amber-200 text-[11px] shadow-2xs">
                        Operational: 18.59W
                      </span>
                      <button 
                        onClick={handleResumeEcoSleep}
                        className="px-2.5 py-1 text-[11px] font-bold text-emerald-800 hover:text-emerald-950 bg-emerald-100 hover:bg-emerald-200 rounded-md border border-emerald-300 transition-colors shadow-2xs"
                      >
                        🌿 Resume 0W Eco-Sleep &rarr;
                      </button>
                    </div>
                  </div>
                );
              }
              if (ecoSleepEnabled) {
                return (
                  <div className="p-3.5 bg-gradient-to-r from-emerald-50 via-teal-50/60 to-indigo-50/50 border border-emerald-200/90 rounded-xl flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs shadow-2xs">
                    <div className="flex items-center gap-2.5">
                      <span className="text-lg">🌿</span>
                      <div>
                        <span className="font-bold text-emerald-900">Dynamic Workload Consolidation Active: </span>
                        <span className="text-emerald-800">Fleet demand is ≤ 50%. Mumbai worker powered down into </span>
                        <span className="font-mono font-bold text-indigo-800 bg-indigo-100 px-1.5 py-0.5 rounded border border-indigo-200 text-[11px]">STANDBY (ECO-SLEEP)</span>
                        <span className="text-emerald-800"> with workloads bin-packed onto Tokyo Graviton2 ARM64 &amp; Frankfurt clean-grid.</span>
                      </div>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <span className="font-mono font-bold text-emerald-700 bg-white px-2.5 py-1 rounded-md border border-emerald-200 text-[11px] shadow-2xs">
                        Saved: +5.31W &bull; $0.0104/hr
                      </span>
                      <button 
                        onClick={() => setActivePage('servers')}
                        className="px-2.5 py-1 text-[11px] font-bold text-emerald-800 hover:text-emerald-950 bg-emerald-100 hover:bg-emerald-200 rounded-md transition-colors"
                      >
                        View Fleet &rarr;
                      </button>
                    </div>
                  </div>
                );
              }
              return null;
            })()}'''

assert old_overview_banner in code, "old_overview_banner not found"
code = code.replace(old_overview_banner, new_overview_banner, 1)

# 3. Update Overview Active Workers KPI and Fleet Power Draw KPI
old_overview_kpis = '''              <div className="bg-white p-6 rounded-xl border shadow-sm">

                <p className="text-gray-500 text-sm font-medium">Active Workers</p>

                <p className="text-3xl font-bold mt-2 text-green-600">
                  {ecoSleepEnabled ? '3 Active / 1 Standby' : (safeServers.filter(s => s.status?.toLowerCase() === 'active').length || awsInventory?.instance_count || 4)}
                </p>

                <p className="text-xs text-green-600 mt-1 font-medium">
                  {ecoSleepEnabled ? '🌿 1 Node in 0W Eco-Sleep' : '100% Operational (4/4 Nodes)'}
                </p>

              </div>'''

new_overview_kpis = '''              <div className="bg-white p-6 rounded-xl border shadow-sm">

                <p className="text-gray-500 text-sm font-medium">Active Workers</p>

                <p className="text-3xl font-bold mt-2 text-green-600">
                  {awsEnergy?.eco_sleep_suspended || (awsEnergy?.woken_nodes_count && awsEnergy.woken_nodes_count > 0)
                    ? '4 Active (100%)'
                    : ecoSleepEnabled 
                    ? '3 Active / 1 Standby' 
                    : (safeServers.filter(s => s.status?.toLowerCase() === 'active').length || awsInventory?.instance_count || 4)}
                </p>

                <p className="text-xs text-green-600 mt-1 font-medium">
                  {awsEnergy?.eco_sleep_suspended || (awsEnergy?.woken_nodes_count && awsEnergy.woken_nodes_count > 0)
                    ? '⚡ Mumbai Woken • 100% Operational'
                    : ecoSleepEnabled 
                    ? '🌿 1 Node in 0W Eco-Sleep' 
                    : '100% Operational (4/4 Nodes)'}
                </p>

              </div>'''

assert old_overview_kpis in code, "old_overview_kpis not found"
code = code.replace(old_overview_kpis, new_overview_kpis, 1)

# 4. Update Overview regional cards for woken state
old_reg_card_sleeping = '''                  const dynamicTargetRegion = awsEnergy?.eco_sleep_target_region || 'ap-south-1';
                  const isOverviewSleeping = ecoSleepEnabled && node.region === dynamicTargetRegion;
                  const cpuUsage = isOverviewSleeping 
                    ? 0.0 
                    : (cw?.cpu_utilization_avg_pct !== undefined 
                      ? cw.cpu_utilization_avg_pct 
                      : energy?.cloudwatch_cpu_pct !== undefined 
                        ? energy.cloudwatch_cpu_pct 
                        : node.defaultCpu);
                  const creditBalance = cw?.cpu_credit_balance !== undefined 
                    ? Math.min(cw.cpu_credit_balance, node.maxCredits) 
                    : node.defaultCredits;
                  const powerWatts = isOverviewSleeping 
                    ? 0.0 
                    : (energy?.power_draw_watts !== undefined 
                      ? energy.power_draw_watts 
                      : inv?.idle_power_w !== undefined 
                        ? inv.idle_power_w 
                        : node.defaultPower);
                  const displayRoleTag = isOverviewSleeping ? 'STANDBY (ECO-SLEEP)' : node.roleTag;
                  const displayRoleBadgeClass = isOverviewSleeping ? 'bg-indigo-100 text-indigo-800 border-indigo-200' : node.roleBadgeClass;
                  const displayRoleSub = isOverviewSleeping ? '0W Sleep • Consolidated' : node.roleSub;'''

new_reg_card_sleeping = '''                  const dynamicTargetRegion = awsEnergy?.eco_sleep_target_region || 'ap-south-1';
                  const isSuspended = Boolean(awsEnergy?.eco_sleep_suspended || (awsEnergy?.woken_nodes_count && awsEnergy.woken_nodes_count > 0));
                  const isNodeWoken = isSuspended && node.region === dynamicTargetRegion;
                  const isOverviewSleeping = ecoSleepEnabled && !isNodeWoken && node.region === dynamicTargetRegion;

                  const cpuUsage = isOverviewSleeping 
                    ? 0.0 
                    : (cw?.cpu_utilization_avg_pct !== undefined 
                      ? cw.cpu_utilization_avg_pct 
                      : energy?.cloudwatch_cpu_pct !== undefined 
                        ? energy.cloudwatch_cpu_pct 
                        : node.defaultCpu);
                  const creditBalance = cw?.cpu_credit_balance !== undefined 
                    ? Math.min(cw.cpu_credit_balance, node.maxCredits) 
                    : node.defaultCredits;
                  const powerWatts = isOverviewSleeping 
                    ? 0.0 
                    : (energy?.power_draw_watts !== undefined 
                      ? energy.power_draw_watts 
                      : inv?.idle_power_w !== undefined 
                        ? inv.idle_power_w 
                        : node.defaultPower);

                  const displayRoleTag = isNodeWoken ? 'ACTIVE (WOKEN)' : isOverviewSleeping ? 'STANDBY (ECO-SLEEP)' : node.roleTag;
                  const displayRoleBadgeClass = isNodeWoken ? 'bg-amber-100 text-amber-800 border-amber-300' : isOverviewSleeping ? 'bg-indigo-100 text-indigo-800 border-indigo-200' : node.roleBadgeClass;
                  const displayRoleSub = isNodeWoken ? 'Woken by Manual Workload' : isOverviewSleeping ? '0W Sleep • Consolidated' : node.roleSub;'''

assert old_reg_card_sleeping in code, "old_reg_card_sleeping not found"
code = code.replace(old_reg_card_sleeping, new_reg_card_sleeping, 1)

# 5. Servers Tab: Control Panel updates for woken state
old_servers_panel_head = '''                      <div className="flex items-center gap-2">
                        <h3 className="font-bold text-gray-900 text-base">
                          Dynamic Workload Consolidation &amp; Eco-Sleep (Server Power-Down)
                        </h3>
                        <span className={`text-[10px] font-mono px-2 py-0.5 rounded-full font-bold uppercase tracking-wider ${
                          ecoSleepEnabled 
                            ? 'bg-emerald-100 text-emerald-800 border border-emerald-300' 
                            : 'bg-gray-100 text-gray-600 border border-gray-300'
                        }`}>
                          {ecoSleepEnabled ? 'ACTIVE (Consolidation ON)' : 'OFF (Conventional Cloud)'}
                        </span>
                      </div>
                      <p className="text-xs text-gray-600 mt-1 max-w-2xl leading-relaxed">
                        {ecoSleepEnabled
                          ? 'Intelligent Bin-Packing: When fleet demand is ≤ 50%, workloads are bin-packed onto green nodes (Tokyo Graviton2 ARM64 & Frankfurt clean grid). The redundant node (Mumbai) enters 0W STANDBY to eradicate the 5.0W idle power penalty.'
                          : 'Conventional Cloud Allocation: Workloads are spread across all 4 instances. All instances remain running with active idle power penalty (5.0W baseline each).'}
                      </p>'''

new_servers_panel_head = '''                      {(() => {
                        const isSuspended = Boolean(awsEnergy?.eco_sleep_suspended || (awsEnergy?.woken_nodes_count && awsEnergy.woken_nodes_count > 0));
                        return (
                          <>
                            <div className="flex items-center gap-2 flex-wrap">
                              <h3 className="font-bold text-gray-900 text-base">
                                Dynamic Workload Consolidation &amp; Eco-Sleep (Server Power-Down)
                              </h3>
                              <span className={`text-[10px] font-mono px-2 py-0.5 rounded-full font-bold uppercase tracking-wider ${
                                isSuspended
                                  ? 'bg-amber-100 text-amber-800 border border-amber-300'
                                  : ecoSleepEnabled 
                                  ? 'bg-emerald-100 text-emerald-800 border border-emerald-300' 
                                  : 'bg-gray-100 text-gray-600 border border-gray-300'
                              }`}>
                                {isSuspended ? '⚡ AUTO-WAKE ACTIVE (MUMBAI WOKEN)' : ecoSleepEnabled ? 'ACTIVE (Consolidation ON)' : 'OFF (Conventional Cloud)'}
                              </span>
                              {isSuspended && (
                                <button
                                  onClick={handleResumeEcoSleep}
                                  className="px-2.5 py-0.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-md text-[11px] font-bold shadow-xs transition-colors flex items-center gap-1 cursor-pointer"
                                >
                                  <span>🌿</span> Resume 0W Eco-Sleep
                                </button>
                              )}
                            </div>
                            <p className="text-xs text-gray-600 mt-1 max-w-2xl leading-relaxed">
                              {isSuspended
                                ? 'Auto-Wake Event Active: Mumbai worker was explicitly assigned a manual workload. Instance was woken to ACTIVE, power draw restored to 5.31W with zero silent drops. Click "Resume 0W Eco-Sleep" to return to consolidation.'
                                : ecoSleepEnabled
                                ? 'Intelligent Bin-Packing: When fleet demand is ≤ 50%, workloads are bin-packed onto green nodes (Tokyo Graviton2 ARM64 & Frankfurt clean grid). The redundant node (Mumbai) enters 0W STANDBY to eradicate the 5.0W idle power penalty.'
                                : 'Conventional Cloud Allocation: Workloads are spread across all 4 instances. All instances remain running with active idle power penalty (5.0W baseline each).'}
                            </p>
                          </>
                        );
                      })()}'''

assert old_servers_panel_head in code, "old_servers_panel_head not found"
code = code.replace(old_servers_panel_head, new_servers_panel_head, 1)

# 6. Servers Table rows: Handle isNodeWoken
old_table_is_sleeping = '''                      const dynamicTargetRegion = awsEnergy?.eco_sleep_target_region || 'ap-south-1';
                      const dynamicTargetInstance = awsEnergy?.eco_sleep_target_instance_id || 'i-01f1e67c6e1719f60';
                      const isSleeping = ecoSleepEnabled && (s.region === dynamicTargetRegion || instanceId === dynamicTargetInstance);'''

new_table_is_sleeping = '''                      const dynamicTargetRegion = awsEnergy?.eco_sleep_target_region || 'ap-south-1';
                      const dynamicTargetInstance = awsEnergy?.eco_sleep_target_instance_id || 'i-01f1e67c6e1719f60';
                      const isSuspended = Boolean(awsEnergy?.eco_sleep_suspended || (awsEnergy?.woken_nodes_count && awsEnergy.woken_nodes_count > 0));
                      const isNodeWoken = isSuspended && (s.region === dynamicTargetRegion || instanceId === dynamicTargetInstance);
                      const isSleeping = ecoSleepEnabled && !isNodeWoken && (s.region === dynamicTargetRegion || instanceId === dynamicTargetInstance);'''

assert old_table_is_sleeping in code, "old_table_is_sleeping not found"
code = code.replace(old_table_is_sleeping, new_table_is_sleeping, 1)

# In the table row status cell: render ACTIVE (WOKEN) if isNodeWoken
old_status_cell = '''                          <td className="p-4 text-center">
                            {isSleeping ? (
                              <>
                                <span className="px-2.5 py-1 bg-indigo-50 text-indigo-700 text-xs font-bold font-mono rounded-full border border-indigo-200 inline-flex items-center gap-1.5 shadow-2xs">
                                  <span className="w-1.5 h-1.5 rounded-full bg-indigo-500 animate-pulse"></span>
                                  STANDBY (ECO-SLEEP)
                                </span>
                                <p className="text-[10px] text-indigo-600 mt-1 font-mono font-bold">EC2: ECO POWER-DOWN</p>
                              </>
                            ) : (
                              <>
                                <span className="px-2.5 py-1 bg-green-50 text-green-700 text-xs font-bold font-mono rounded-full border border-green-200 inline-flex items-center gap-1.5 shadow-2xs">
                                  <span className="w-1.5 h-1.5 rounded-full bg-green-500 animate-pulse"></span>
                                  ACTIVE
                                </span>
                                <p className="text-[10px] text-gray-400 mt-1 font-mono">
                                  {ecoSleepEnabled ? 'EC2: RUNNING' : 'EC2: RUNNING (5W Idle Penalty)'}
                                </p>
                              </>
                            )}
                          </td>'''

new_status_cell = '''                          <td className="p-4 text-center">
                            {isNodeWoken ? (
                              <>
                                <span className="px-2.5 py-1 bg-amber-50 text-amber-800 text-xs font-bold font-mono rounded-full border border-amber-300 inline-flex items-center gap-1.5 shadow-2xs">
                                  <span className="w-1.5 h-1.5 rounded-full bg-amber-500 animate-pulse"></span>
                                  ACTIVE (WOKEN)
                                </span>
                                <p className="text-[10px] text-amber-700 mt-1 font-mono font-bold">WOKEN BY USER DIRECTIVE</p>
                              </>
                            ) : isSleeping ? (
                              <>
                                <span className="px-2.5 py-1 bg-indigo-50 text-indigo-700 text-xs font-bold font-mono rounded-full border border-indigo-200 inline-flex items-center gap-1.5 shadow-2xs">
                                  <span className="w-1.5 h-1.5 rounded-full bg-indigo-500 animate-pulse"></span>
                                  STANDBY (ECO-SLEEP)
                                </span>
                                <p className="text-[10px] text-indigo-600 mt-1 font-mono font-bold">EC2: ECO POWER-DOWN</p>
                              </>
                            ) : (
                              <>
                                <span className="px-2.5 py-1 bg-green-50 text-green-700 text-xs font-bold font-mono rounded-full border border-green-200 inline-flex items-center gap-1.5 shadow-2xs">
                                  <span className="w-1.5 h-1.5 rounded-full bg-green-500 animate-pulse"></span>
                                  ACTIVE
                                </span>
                                <p className="text-[10px] text-gray-400 mt-1 font-mono">
                                  {ecoSleepEnabled ? 'EC2: RUNNING' : 'EC2: RUNNING (5W Idle Penalty)'}
                                </p>
                              </>
                            )}
                          </td>'''

assert old_status_cell in code, "old_status_cell not found"
code = code.replace(old_status_cell, new_status_cell, 1)

with open('frontend/src/app/page.tsx', 'w', encoding='utf-8') as f:
    f.write(code)

print("Successfully applied frontend auto-wake synchronization to page.tsx")
