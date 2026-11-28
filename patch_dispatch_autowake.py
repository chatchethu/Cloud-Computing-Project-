with open('frontend/src/app/page.tsx', 'r', encoding='utf-8') as f:
    code = f.read()

old_dispatch_check = '''        if (d.auto_wake_event?.auto_wake_triggered) {
          setDispatchMsg(`⚡ AUTO-WAKE TRIGGERED: ${regionLabel} (${instId}) was in 0W Eco-Sleep. Orchestrator auto-woke instance to ACTIVE and executed workload in ${latText} with zero silent drops!`);
        } else {
          setDispatchMsg(`Real AWS workload executed on ${regionLabel} (${instId}) in ${latText}!`);
        }'''

new_dispatch_check = '''        if (d.auto_wake_event?.auto_wake_triggered) {
          setEcoSleepEnabled(false);
          ecoSleepRef.current = false;
          setDispatchMsg(`⚡ AUTO-WAKE TRIGGERED: ${regionLabel} (${instId}) was in 0W Eco-Sleep. Orchestrator auto-woke instance to ACTIVE and executed workload in ${latText} with zero silent drops!`);
          // Immediately fetch active operational energy with eco_sleep=false so Mumbai shows ACTIVE across Overview and Servers
          fetch(`${apiBase}/api/v1/aws/energy/fleet?eco_sleep=false`)
            .then(r => r.ok ? r.json() : null)
            .then(eData => { if (eData) setAwsEnergy(eData); })
            .catch(() => {});
        } else {
          setDispatchMsg(`Real AWS workload executed on ${regionLabel} (${instId}) in ${latText}!`);
        }'''

assert old_dispatch_check in code, "old_dispatch_check not found"
code = code.replace(old_dispatch_check, new_dispatch_check, 1)

with open('frontend/src/app/page.tsx', 'w', encoding='utf-8') as f:
    f.write(code)

print("Successfully injected immediate state update on auto-wake into page.tsx")
