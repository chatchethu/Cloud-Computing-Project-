"""
Phase 3 — Deploy worker agent to all 3 EC2 instances via SSM.
No SSH, no port changes required. Uses SSM RunShellScript.

Steps per instance:
  1. pip3 install --user fastapi uvicorn httpx
  2. Write worker_agent.py to the instance
  3. Kill any existing agent process
  4. Start uvicorn as a background daemon
  5. Verify it responded to /health
"""

import sys, time, textwrap
sys.path.insert(0, r'c:\Users\Chethan.T\Downloads\project\project\backend')
from ssm_helper import run_ssm

# Read the worker agent source
with open(r'c:\Users\Chethan.T\Downloads\project\project\backend\worker_agent.py', 'r') as f:
    agent_src = f.read()

# Escape single quotes for shell embedding
agent_escaped = agent_src.replace("'", "'\"'\"'")

REGIONS = [
    ("ap-south-2",  "Hyderabad"),
    ("ap-south-1",  "Mumbai"),
    ("eu-central-1","Frankfurt"),
]

DEPLOY_CMD = r"""
set -e
echo "=== Installing dependencies ==="
pip3 install --user --quiet fastapi uvicorn httpx 2>&1 | tail -5

echo "=== Writing worker agent ==="
cat > /home/ec2-user/worker_agent.py << 'PYEOF'
""" + agent_src + r"""
PYEOF

echo "=== Stopping existing agent (if any) ==="
pkill -f "worker_agent" 2>/dev/null || true
sleep 1

echo "=== Starting worker agent ==="
export PATH=$PATH:$HOME/.local/bin
nohup python3 -m uvicorn worker_agent:app --host 0.0.0.0 --port 8000 \
  > /home/ec2-user/worker_agent.log 2>&1 &
echo "PID=$!"
sleep 4

echo "=== Health check ==="
curl -sf http://localhost:8000/health || echo "HEALTH_FAIL"
echo ""
echo "=== Tail log ==="
tail -10 /home/ec2-user/worker_agent.log
"""

print("=" * 60)
print("PHASE 3: Deploying worker agent to all 3 EC2 instances via SSM")
print("=" * 60)

for region, label in REGIONS:
    print(f"\n--- Deploying to {label} ({region}) ---")
    result = run_ssm(region, DEPLOY_CMD, timeout=120)
    print(f"SSM Status: {result['status']}")
    print("STDOUT:", result['stdout'][:2000])
    if result['stderr']:
        print("STDERR:", result['stderr'][:500])
    print()
