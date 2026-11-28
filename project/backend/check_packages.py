import sys
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

# Check pip packages on all 3
for region, label in [("ap-south-2","Hyderabad"),("ap-south-1","Mumbai"),("eu-central-1","Frankfurt")]:
    print(f"\n=== {label} ({region}) pip packages ===")
    r = run_ssm(region, "pip3 list 2>/dev/null | head -40", timeout=30)
    print(r["stdout"][:600])
