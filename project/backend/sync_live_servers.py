"""
Synchronize real AWS EC2 Inventory into greencloud.db
- Adds the 3 verified EC2 instances (Hyderabad, Mumbai, Frankfurt) with real specs (t3.micro: 2 vCPU, 1 GB RAM).
- Marks any legacy simulated servers as INACTIVE (preserving foreign key history).
"""
import sys, uuid
sys.path.insert(0, ".")

from app.database.session import SessionLocal
from app.models.server import Server, ServerStatus
from app.aws.inventory import get_all_instances

db = SessionLocal()

print("Fetching live EC2 inventory from AWS...")
live_instances = get_all_instances(force_refresh=True)

# Managed instance IDs
real_instance_map = {
    "ap-south-2": {
        "id": "i-07cd48c11a85f8c78",
        "name": "Hyderabad-Sustainability-Worker",
    },
    "ap-south-1": {
        "id": "i-01f1e67c6e1719f60",
        "name": "Mumbai-Sustainability-Worker",
    },
    "eu-central-1": {
        "id": "i-05d29a9481e8a30c4",
        "name": "Frankfurt-Sustainability-Worker",
    },
}

# 1. Deactivate old simulated servers
existing_servers = db.query(Server).all()
for s in existing_servers:
    if s.server_name not in [v["name"] for v in real_instance_map.values()] and s.id not in [v["id"] for v in real_instance_map.values()]:
        s.status = ServerStatus.INACTIVE
        print(f"Deactivated legacy simulated server: {s.server_name} ({s.region})")

# 2. Add or update real AWS EC2 servers
for inst in live_instances:
    meta = real_instance_map.get(inst.region, {})
    srv_name = meta.get("name", f"EC2-{inst.region}-{inst.instance_id[:8]}")
    
    existing = db.query(Server).filter(
        (Server.id == inst.instance_id) | (Server.server_name == srv_name)
    ).first()

    if existing:
        existing.id = inst.instance_id
        existing.server_name = srv_name
        existing.region = inst.region
        existing.cpu_capacity = float(inst.vcpu)
        existing.ram_capacity = float(inst.ram_gb)
        existing.storage_capacity = 8.0  # EBS root volume
        existing.network_capacity = 5.0  # Up to 5 Gbps for t3.micro
        existing.idle_power = inst.idle_power_w
        existing.max_power = inst.max_power_w
        existing.pue = inst.pue
        existing.status = ServerStatus.ACTIVE if inst.state == "running" else ServerStatus.INACTIVE
        print(f"Updated live server: {srv_name} ({inst.instance_id}) -> {existing.status.value}")
    else:
        new_srv = Server(
            id=inst.instance_id,
            server_name=srv_name,
            region=inst.region,
            cpu_capacity=float(inst.vcpu),
            ram_capacity=float(inst.ram_gb),
            storage_capacity=8.0,
            network_capacity=5.0,
            idle_power=inst.idle_power_w,
            max_power=inst.max_power_w,
            pue=inst.pue,
            status=ServerStatus.ACTIVE if inst.state == "running" else ServerStatus.INACTIVE,
        )
        db.add(new_srv)
        print(f"Created live server: {srv_name} ({inst.instance_id}) -> {new_srv.status.value}")

db.commit()

active = db.query(Server).filter(Server.status == ServerStatus.ACTIVE).all()
print(f"\nActive servers in greencloud.db ({len(active)}):")
for a in active:
    print(f"  {a.server_name} ({a.id}) | Region: {a.region} | {a.cpu_capacity} vCPU | {a.ram_capacity} GB RAM | PUE: {a.pue}")
