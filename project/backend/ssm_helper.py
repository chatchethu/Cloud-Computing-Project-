"""
SSM helper — sends a shell command to an EC2 instance via SSM and returns stdout.
No SSH, no port changes required.
"""
import subprocess, json, time, sys, os

INSTANCES = {
    "ap-south-2": "i-07cd48c11a85f8c78",
    "ap-south-1": "i-01f1e67c6e1719f60",
    "eu-central-1": "i-05d29a9481e8a30c4",
}

PARAMS_FILE = os.path.join(os.path.dirname(__file__), "ssm_params.json")

def run_ssm(region: str, command: str, timeout: int = 30) -> dict:
    """Run a shell command on the target instance via SSM. Returns {status, stdout, stderr}."""
    instance_id = INSTANCES[region]
    params = {"commands": [command]}
    with open(PARAMS_FILE, "w", encoding="ascii") as f:
        json.dump(params, f)

    r = subprocess.run([
        "aws", "ssm", "send-command",
        "--region", region,
        "--instance-ids", instance_id,
        "--document-name", "AWS-RunShellScript",
        "--parameters", f"file://{PARAMS_FILE}",
        "--query", "Command.CommandId",
        "--output", "text"
    ], capture_output=True, text=True)

    cmd_id = r.stdout.strip()
    if not cmd_id:
        return {"status": "SendFailed", "stdout": "", "stderr": r.stderr}

    deadline = time.time() + timeout
    while time.time() < deadline:
        time.sleep(3)
        r2 = subprocess.run([
            "aws", "ssm", "get-command-invocation",
            "--region", region,
            "--command-id", cmd_id,
            "--instance-id", instance_id,
            "--query", "{Status:Status,Out:StandardOutputContent,Err:StandardErrorContent}",
            "--output", "json"
        ], capture_output=True, text=True)
        try:
            d = json.loads(r2.stdout)
            if d["Status"] in ("Success", "Failed", "TimedOut", "Cancelled"):
                return {"status": d["Status"], "stdout": d["Out"], "stderr": d["Err"]}
        except Exception:
            pass

    return {"status": "Timeout", "stdout": "", "stderr": "SSM poll timed out"}


if __name__ == "__main__":
    region = sys.argv[1] if len(sys.argv) > 1 else "ap-south-2"
    cmd = sys.argv[2] if len(sys.argv) > 2 else "echo hello"
    result = run_ssm(region, cmd)
    print(f"Status: {result['status']}")
    print(f"STDOUT:\n{result['stdout']}")
    if result["stderr"]:
        print(f"STDERR:\n{result['stderr']}")
