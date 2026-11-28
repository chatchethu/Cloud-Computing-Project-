with open('frontend/src/app/page.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Define isSuspended at the top of the Servers tab
old_server_head = """          // Real dynamic power calculation with Eco-Sleep deduction
          const rawPower = awsEnergy?.fleet_total_power_watts !== undefined 
            ? Number(awsEnergy.fleet_total_power_watts) 
            : (ecoSleepEnabled ? 13.25 : 18.59);
          const totalPower = rawPower.toFixed(2);"""

new_server_head = """          const isSuspended = Boolean(awsEnergy?.eco_sleep_suspended || (awsEnergy?.woken_nodes_count && awsEnergy.woken_nodes_count > 0));

          // Real dynamic power calculation with Eco-Sleep deduction
          const rawPower = awsEnergy?.fleet_total_power_watts !== undefined 
            ? Number(awsEnergy.fleet_total_power_watts) 
            : (ecoSleepEnabled && !isSuspended ? 13.25 : 18.59);
          const totalPower = rawPower.toFixed(2);"""

if old_server_head in content:
    content = content.replace(old_server_head, new_server_head, 1)
    print("1. Replaced server head")
else:
    print("1. old_server_head not found")

# 2. Update toggle text
old_toggle_text = """                    <div className="text-right">
                      <p className="text-xs font-bold text-gray-800">
                        {ecoSleepEnabled ? 'Eco-Sleep Enabled' : 'Eco-Sleep Disabled'}
                      </p>
                      <p className="text-[11px] font-mono text-gray-500">
                        {ecoSleepEnabled ? '1 Node in 0W Deep Sleep' : 'All 4 Nodes Active'}
                      </p>
                    </div>"""

new_toggle_text = """                    <div className="text-right">
                      <p className="text-xs font-bold text-gray-800">
                        {isSuspended ? '⚡ Auto-Wake Active (Mumbai Woken)' : ecoSleepEnabled ? 'Eco-Sleep Enabled' : 'Eco-Sleep Disabled'}
                      </p>
                      <p className="text-[11px] font-mono text-gray-500">
                        {isSuspended ? 'All 4 Nodes Active (100% Operational)' : ecoSleepEnabled ? '1 Node in 0W Deep Sleep' : 'All 4 Nodes Active'}
                      </p>
                    </div>"""

if old_toggle_text in content:
    content = content.replace(old_toggle_text, new_toggle_text, 1)
    print("2. Replaced toggle text")
else:
    print("2. old_toggle_text not found")

# 3. Update the 4 KPI cards in Eco-Sleep panel
old_kpi_cards = """                {/* Live Real Savings KPIs */}
                {ecoSleepEnabled && (
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-4 pt-3.5 border-t border-emerald-200/60">
                    <div className="bg-white/95 rounded-lg p-2.5 border border-emerald-100 shadow-2xs">
                      <p className="text-[10px] uppercase font-bold text-gray-500 tracking-wider">Power Saved (0W Sleep)</p>
                      <p className="text-base font-bold font-mono text-emerald-700 mt-0.5">
                        +{Number(awsEnergy?.regional_breakdown?.find((r: any) => r.region === 'ap-south-1')?.saved_power_watts || 5.31).toFixed(2)} W
                      </p>
                      <p className="text-[10px] text-gray-400 font-mono mt-0.5">Eliminates 5.0W Idle Penalty</p>
                    </div>

                    <div className="bg-white/95 rounded-lg p-2.5 border border-emerald-100 shadow-2xs">
                      <p className="text-[10px] uppercase font-bold text-gray-500 tracking-wider">Hourly Cost Saved</p>
                      <p className="text-base font-bold font-mono text-emerald-700 mt-0.5">$0.0104 / hr</p>
                      <p className="text-[10px] text-gray-400 font-mono mt-0.5">~$7.49 / month avoided</p>
                    </div>

                    <div className="bg-white/95 rounded-lg p-2.5 border border-emerald-100 shadow-2xs">
                      <p className="text-[10px] uppercase font-bold text-gray-500 tracking-wider">Sleeping Instance</p>
                      <p className="text-xs font-bold text-indigo-700 truncate mt-0.5" title="Mumbai i-01f1e67c6e1719f60">
                        🇮🇳 Mumbai Worker
                      </p>
                      <p className="text-[10px] text-indigo-500 font-mono mt-0.5 font-semibold">STANDBY (ECO-SLEEP)</p>
                    </div>

                    <div className="bg-white/95 rounded-lg p-2.5 border border-emerald-100 shadow-2xs">
                      <p className="text-[10px] uppercase font-bold text-gray-500 tracking-wider">Workloads Packed Onto</p>
                      <p className="text-xs font-bold text-gray-800 truncate mt-0.5">
                        🇯🇵 Tokyo ARM64 &amp; 🇩🇪 Frankfurt
                      </p>
                      <p className="text-[10px] text-emerald-600 font-medium mt-0.5">PUE 1.15 &amp; Clean Grid</p>
                    </div>
                  </div>
                )}"""

new_kpi_cards = """                {/* Live Real Savings KPIs */}
                {ecoSleepEnabled && (
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-4 pt-3.5 border-t border-emerald-200/60">
                    <div className="bg-white/95 rounded-lg p-2.5 border border-emerald-100 shadow-2xs">
                      <p className="text-[10px] uppercase font-bold text-gray-500 tracking-wider">
                        {isSuspended ? 'Active Fleet Power' : 'Power Saved (0W Sleep)'}
                      </p>
                      <p className={`text-base font-bold font-mono mt-0.5 ${isSuspended ? 'text-amber-700' : 'text-emerald-700'}`}>
                        {isSuspended 
                          ? `${totalPower} W` 
                          : `+${Number(awsEnergy?.regional_breakdown?.find((r: any) => r.region === 'ap-south-1')?.saved_power_watts || 5.31).toFixed(2)} W`}
                      </p>
                      <p className="text-[10px] text-gray-400 font-mono mt-0.5">
                        {isSuspended ? '5.31W Active Operating Power' : 'Eliminates 5.0W Idle Penalty'}
                      </p>
                    </div>

                    <div className="bg-white/95 rounded-lg p-2.5 border border-emerald-100 shadow-2xs">
                      <p className="text-[10px] uppercase font-bold text-gray-500 tracking-wider">
                        {isSuspended ? 'Active Hourly Cost' : 'Hourly Cost Saved'}
                      </p>
                      <p className={`text-base font-bold font-mono mt-0.5 ${isSuspended ? 'text-gray-800' : 'text-emerald-700'}`}>
                        {isSuspended ? '$0.0424 / hr' : '$0.0104 / hr'}
                      </p>
                      <p className="text-[10px] text-gray-400 font-mono mt-0.5">
                        {isSuspended ? 'Full 4-Region Capacity' : '~$7.49 / month avoided'}
                      </p>
                    </div>

                    <div className={`rounded-lg p-2.5 border shadow-2xs ${isSuspended ? 'bg-amber-50/90 border-amber-200' : 'bg-white/95 border-emerald-100'}`}>
                      <p className={`text-[10px] uppercase font-bold tracking-wider ${isSuspended ? 'text-amber-700' : 'text-gray-500'}`}>
                        {isSuspended ? 'Woken Instance' : 'Sleeping Instance'}
                      </p>
                      <p className={`text-xs font-bold truncate mt-0.5 ${isSuspended ? 'text-amber-900' : 'text-indigo-700'}`} title="Mumbai i-01f1e67c6e1719f60">
                        🇮🇳 Mumbai Worker
                      </p>
                      <p className={`text-[10px] font-mono mt-0.5 font-semibold ${isSuspended ? 'text-amber-700' : 'text-indigo-500'}`}>
                        {isSuspended ? '⚡ ACTIVE (WOKEN)' : 'STANDBY (ECO-SLEEP)'}
                      </p>
                    </div>

                    <div className="bg-white/95 rounded-lg p-2.5 border border-emerald-100 shadow-2xs">
                      <p className="text-[10px] uppercase font-bold text-gray-500 tracking-wider">
                        {isSuspended ? 'Workload Routing' : 'Workloads Packed Onto'}
                      </p>
                      <p className="text-xs font-bold text-gray-800 truncate mt-0.5">
                        {isSuspended ? 'All 4 Regions Active' : '🇯🇵 Tokyo ARM64 & 🇩🇪 Frankfurt'}
                      </p>
                      <p className="text-[10px] text-emerald-600 font-medium mt-0.5">
                        {isSuspended ? 'Direct User Workload Override' : 'PUE 1.15 & Clean Grid'}
                      </p>
                    </div>
                  </div>
                )}"""

if old_kpi_cards in content:
    content = content.replace(old_kpi_cards, new_kpi_cards, 1)
    print("3. Replaced KPI cards")
else:
    print("3. old_kpi_cards not found")

# 4. Update Compute Capacity card
old_compute_card = """              {/* Fleet Summary Stats */}
              <div className="grid grid-cols-4 gap-4">
                <div className="bg-white p-4 rounded-xl border shadow-sm">
                  <p className="text-xs font-bold text-gray-500 uppercase tracking-wider">Compute Capacity</p>
                  <p className="text-2xl font-bold mt-1 text-gray-800">
                    {ecoSleepEnabled ? 6 : activeServersList.reduce((a, s) => a + (s.cpu_capacity || 2), 0)} <span className="text-sm font-normal text-gray-500">vCPUs</span>
                  </p>
                  <p className="text-xs text-gray-400 mt-0.5">
                    {ecoSleepEnabled ? '3 Active Nodes • 1 in Eco-Sleep' : `${activeServersList.length} Active Multi-Region EC2 Nodes`}
                  </p>
                </div>"""

new_compute_card = """              {/* Fleet Summary Stats */}
              <div className="grid grid-cols-4 gap-4">
                <div className="bg-white p-4 rounded-xl border shadow-sm">
                  <p className="text-xs font-bold text-gray-500 uppercase tracking-wider">Compute Capacity</p>
                  <p className="text-2xl font-bold mt-1 text-gray-800">
                    {ecoSleepEnabled && !isSuspended ? 6 : 8} <span className="text-sm font-normal text-gray-500">vCPUs</span>
                  </p>
                  <p className="text-xs text-gray-400 mt-0.5">
                    {isSuspended 
                      ? '8 vCPUs (All 4 Nodes Active • Mumbai Woken)' 
                      : ecoSleepEnabled 
                      ? '3 Active Nodes • 1 in Eco-Sleep' 
                      : `${activeServersList.length} Active Multi-Region EC2 Nodes`}
                  </p>
                </div>"""

if old_compute_card in content:
    content = content.replace(old_compute_card, new_compute_card, 1)
    print("4. Replaced Compute Capacity card")
else:
    print("4. old_compute_card not found")

# 5. Update Fleet Power Draw subtext in Fleet Summary Stats
old_fleet_power_sub = """                <div className="bg-white p-4 rounded-xl border shadow-sm">
                  <p className="text-xs font-bold text-gray-500 uppercase tracking-wider">Fleet Power Draw</p>
                  <p className="text-2xl font-bold mt-1 text-amber-600">{totalPower} <span className="text-sm font-normal text-gray-500">W</span></p>
                  <p className="text-xs text-gray-400 mt-0.5">
                    {ecoSleepEnabled 
                      ? '🌿 -5.31W saved via 0W Eco-Sleep' 
                      : 'Live SPECpower Concave Load (Envelope: 62.5W)'}
                  </p>
                </div>"""

new_fleet_power_sub = """                <div className="bg-white p-4 rounded-xl border shadow-sm">
                  <p className="text-xs font-bold text-gray-500 uppercase tracking-wider">Fleet Power Draw</p>
                  <p className="text-2xl font-bold mt-1 text-amber-600">{totalPower} <span className="text-sm font-normal text-gray-500">W</span></p>
                  <p className="text-xs text-gray-400 mt-0.5">
                    {isSuspended
                      ? '⚡ 18.59W Operational • Mumbai Woken'
                      : ecoSleepEnabled 
                      ? '🌿 -5.31W saved via 0W Eco-Sleep' 
                      : 'Live SPECpower Concave Load (Envelope: 62.5W)'}
                  </p>
                </div>"""

if old_fleet_power_sub in content:
    content = content.replace(old_fleet_power_sub, new_fleet_power_sub, 1)
    print("5. Replaced Fleet Power Draw subtext")
else:
    print("5. old_fleet_power_sub not found")

with open('frontend/src/app/page.tsx', 'w', encoding='utf-8') as f:
    f.write(content)
print("Finished updating page.tsx!")
