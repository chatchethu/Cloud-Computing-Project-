import sys
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

regions = [
    ("ap-south-2",  "Hyderabad"),
    ("ap-south-1",  "Mumbai"),
    ("eu-central-1","Frankfurt"),
]

cmd = "ls /home/ec2-user/ && echo '---PROJECT---' && ls /home/ec2-user/cloud-sustainability-project/ 2>/dev/null && echo '---PACKAGES---' && pip3 list 2>/dev/null | grep -iE 'fastapi|uvicorn|boto' && echo '---PY---' && python3 --version"

for region, label in regions:
    print(f"\n=== {label} ({region}) ===")
    r = run_ssm(region, cmd, timeout=45)
    print("Status:", r["status"])
    print(r["stdout"][:1000])
    if r["stderr"]:
        print("STDERR:", r["stderr"][:300])
