with open('project/backend/app/api/v1/aws_energy.py', 'r', encoding='utf-8') as f:
    code = f.read()

resume_endpoint = '''
@router.post("/eco-sleep/resume")
def resume_eco_sleep():
    """
    Clears any auto-wake state overrides and resumes 0W Eco-Sleep consolidation immediately.
    """
    from app.aws.energy import clear_auto_wake, set_eco_sleep_mode, get_live_fleet_energy
    clear_auto_wake()
    set_eco_sleep_mode(True)
    return {
        "status": "success",
        "message": "Eco-Sleep consolidation resumed. Redundant idle node placed back into 0W sleep.",
        "fleet_energy": get_live_fleet_energy(eco_sleep=True)
    }
'''

if '/eco-sleep/resume' not in code:
    code += '\n' + resume_endpoint
    with open('project/backend/app/api/v1/aws_energy.py', 'w', encoding='utf-8') as f:
        f.write(code)
    print("Added /eco-sleep/resume to aws_energy.py")
else:
    print("Already present")
