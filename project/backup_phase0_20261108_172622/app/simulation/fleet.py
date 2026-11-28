"""
Phase 4 — Simulated Data Center: 50-Server Fleet
==================================================
50 servers across 5 cloud regions and 5 server tiers.

Tier distribution:
  Tier-S  Small           (8–16 vCPU,   32–64 GB)     × 10   ap-south-1 (2), ap-southeast-1 (2), eu-central-1 (2), europe-west1 (2), ca-central-1 (2)
  Tier-M  Medium          (16–32 vCPU,  64–128 GB)    × 15   spread across all regions
  Tier-L  Large           (32–64 vCPU, 128–256 GB)    × 10   spread across all regions
  Tier-HM High-Memory     (16–32 vCPU, 256–512 GB)    × 10   spread across all regions
  Tier-CO Compute-Optimized (64–128 vCPU, 256 GB)     × 5    low-carbon regions only

Carbon intensity (gCO₂e/kWh):
  ap-south-1    = 708   India (coal-heavy grid)
  ap-southeast-1= 408   Singapore
  eu-central-1  = 311   Frankfurt
  europe-west1  =  76   Belgium (nuclear-heavy)
  ca-central-1  =  19   Canada QC (hydro)

Power model: P(u) = P_idle + (P_max - P_idle) × u   [Barroso & Hölzle, 2007]
"""

SIMULATED_SERVERS = [

    # ══════════════════════════════════════════════════════════════════════════
    # TIER-S — SMALL (10 servers)  |  8–16 vCPU, 32–64 GB RAM
    # ══════════════════════════════════════════════════════════════════════════
    {
        "server_name": "S1-MUM-01",  "tier": "Small",
        "region": "ap-south-1",
        "cpu_capacity": 8,   "ram_capacity": 32,  "storage_capacity": 500,  "network_capacity": 1.0,
        "idle_power": 80,    "max_power": 200,    "pue": 1.45,  "status": "active",
    },
    {
        "server_name": "S2-MUM-02",  "tier": "Small",
        "region": "ap-south-1",
        "cpu_capacity": 16,  "ram_capacity": 64,  "storage_capacity": 1000, "network_capacity": 1.0,
        "idle_power": 120,   "max_power": 280,    "pue": 1.45,  "status": "active",
    },
    {
        "server_name": "S3-SIN-01",  "tier": "Small",
        "region": "ap-southeast-1",
        "cpu_capacity": 8,   "ram_capacity": 32,  "storage_capacity": 500,  "network_capacity": 1.0,
        "idle_power": 85,    "max_power": 210,    "pue": 1.35,  "status": "active",
    },
    {
        "server_name": "S4-SIN-02",  "tier": "Small",
        "region": "ap-southeast-1",
        "cpu_capacity": 16,  "ram_capacity": 64,  "storage_capacity": 1000, "network_capacity": 1.0,
        "idle_power": 115,   "max_power": 270,    "pue": 1.35,  "status": "active",
    },
    {
        "server_name": "S5-FRA-01",  "tier": "Small",
        "region": "eu-central-1",
        "cpu_capacity": 8,   "ram_capacity": 32,  "storage_capacity": 500,  "network_capacity": 1.0,
        "idle_power": 80,    "max_power": 200,    "pue": 1.30,  "status": "active",
    },
    {
        "server_name": "S6-FRA-02",  "tier": "Small",
        "region": "eu-central-1",
        "cpu_capacity": 16,  "ram_capacity": 64,  "storage_capacity": 1000, "network_capacity": 1.0,
        "idle_power": 120,   "max_power": 280,    "pue": 1.30,  "status": "active",
    },
    {
        "server_name": "S7-BEL-01",  "tier": "Small",
        "region": "europe-west1",
        "cpu_capacity": 8,   "ram_capacity": 32,  "storage_capacity": 500,  "network_capacity": 1.0,
        "idle_power": 75,    "max_power": 195,    "pue": 1.10,  "status": "active",
    },
    {
        "server_name": "S8-BEL-02",  "tier": "Small",
        "region": "europe-west1",
        "cpu_capacity": 16,  "ram_capacity": 64,  "storage_capacity": 1000, "network_capacity": 1.0,
        "idle_power": 110,   "max_power": 265,    "pue": 1.10,  "status": "active",
    },
    {
        "server_name": "S9-CAN-01",  "tier": "Small",
        "region": "ca-central-1",
        "cpu_capacity": 8,   "ram_capacity": 32,  "storage_capacity": 500,  "network_capacity": 1.0,
        "idle_power": 78,    "max_power": 198,    "pue": 1.20,  "status": "active",
    },
    {
        "server_name": "S10-CAN-02", "tier": "Small",
        "region": "ca-central-1",
        "cpu_capacity": 16,  "ram_capacity": 64,  "storage_capacity": 1000, "network_capacity": 1.0,
        "idle_power": 118,   "max_power": 275,    "pue": 1.20,  "status": "active",
    },

    # ══════════════════════════════════════════════════════════════════════════
    # TIER-M — MEDIUM (15 servers)  |  16–32 vCPU, 64–128 GB RAM
    # ══════════════════════════════════════════════════════════════════════════
    {
        "server_name": "M1-MUM-01",  "tier": "Medium",
        "region": "ap-south-1",
        "cpu_capacity": 16,  "ram_capacity": 64,  "storage_capacity": 1000, "network_capacity": 2.0,
        "idle_power": 120,   "max_power": 300,    "pue": 1.45,  "status": "active",
    },
    {
        "server_name": "M2-MUM-02",  "tier": "Medium",
        "region": "ap-south-1",
        "cpu_capacity": 32,  "ram_capacity": 128, "storage_capacity": 2000, "network_capacity": 2.0,
        "idle_power": 180,   "max_power": 450,    "pue": 1.45,  "status": "active",
    },
    {
        "server_name": "M3-MUM-03",  "tier": "Medium",
        "region": "ap-south-1",
        "cpu_capacity": 24,  "ram_capacity": 96,  "storage_capacity": 1500, "network_capacity": 2.0,
        "idle_power": 150,   "max_power": 370,    "pue": 1.45,  "status": "active",
    },
    {
        "server_name": "M4-SIN-01",  "tier": "Medium",
        "region": "ap-southeast-1",
        "cpu_capacity": 16,  "ram_capacity": 64,  "storage_capacity": 1000, "network_capacity": 2.0,
        "idle_power": 125,   "max_power": 310,    "pue": 1.35,  "status": "active",
    },
    {
        "server_name": "M5-SIN-02",  "tier": "Medium",
        "region": "ap-southeast-1",
        "cpu_capacity": 32,  "ram_capacity": 128, "storage_capacity": 2000, "network_capacity": 2.0,
        "idle_power": 185,   "max_power": 460,    "pue": 1.35,  "status": "active",
    },
    {
        "server_name": "M6-SIN-03",  "tier": "Medium",
        "region": "ap-southeast-1",
        "cpu_capacity": 24,  "ram_capacity": 96,  "storage_capacity": 1500, "network_capacity": 2.0,
        "idle_power": 155,   "max_power": 380,    "pue": 1.35,  "status": "active",
    },
    {
        "server_name": "M7-FRA-01",  "tier": "Medium",
        "region": "eu-central-1",
        "cpu_capacity": 16,  "ram_capacity": 64,  "storage_capacity": 1000, "network_capacity": 2.0,
        "idle_power": 120,   "max_power": 300,    "pue": 1.30,  "status": "active",
    },
    {
        "server_name": "M8-FRA-02",  "tier": "Medium",
        "region": "eu-central-1",
        "cpu_capacity": 32,  "ram_capacity": 128, "storage_capacity": 2000, "network_capacity": 2.0,
        "idle_power": 180,   "max_power": 450,    "pue": 1.30,  "status": "active",
    },
    {
        "server_name": "M9-FRA-03",  "tier": "Medium",
        "region": "eu-central-1",
        "cpu_capacity": 24,  "ram_capacity": 96,  "storage_capacity": 1500, "network_capacity": 2.0,
        "idle_power": 148,   "max_power": 368,    "pue": 1.30,  "status": "active",
    },
    {
        "server_name": "M10-BEL-01", "tier": "Medium",
        "region": "europe-west1",
        "cpu_capacity": 16,  "ram_capacity": 64,  "storage_capacity": 1000, "network_capacity": 2.0,
        "idle_power": 118,   "max_power": 295,    "pue": 1.10,  "status": "active",
    },
    {
        "server_name": "M11-BEL-02", "tier": "Medium",
        "region": "europe-west1",
        "cpu_capacity": 32,  "ram_capacity": 128, "storage_capacity": 2000, "network_capacity": 2.0,
        "idle_power": 175,   "max_power": 440,    "pue": 1.10,  "status": "active",
    },
    {
        "server_name": "M12-BEL-03", "tier": "Medium",
        "region": "europe-west1",
        "cpu_capacity": 24,  "ram_capacity": 96,  "storage_capacity": 1500, "network_capacity": 2.0,
        "idle_power": 145,   "max_power": 362,    "pue": 1.10,  "status": "active",
    },
    {
        "server_name": "M13-CAN-01", "tier": "Medium",
        "region": "ca-central-1",
        "cpu_capacity": 16,  "ram_capacity": 64,  "storage_capacity": 1000, "network_capacity": 2.0,
        "idle_power": 120,   "max_power": 300,    "pue": 1.20,  "status": "active",
    },
    {
        "server_name": "M14-CAN-02", "tier": "Medium",
        "region": "ca-central-1",
        "cpu_capacity": 32,  "ram_capacity": 128, "storage_capacity": 2000, "network_capacity": 2.0,
        "idle_power": 178,   "max_power": 445,    "pue": 1.20,  "status": "active",
    },
    {
        "server_name": "M15-CAN-03", "tier": "Medium",
        "region": "ca-central-1",
        "cpu_capacity": 24,  "ram_capacity": 96,  "storage_capacity": 1500, "network_capacity": 2.0,
        "idle_power": 148,   "max_power": 370,    "pue": 1.20,  "status": "active",
    },

    # ══════════════════════════════════════════════════════════════════════════
    # TIER-L — LARGE (10 servers)  |  32–64 vCPU, 128–256 GB RAM
    # ══════════════════════════════════════════════════════════════════════════
    {
        "server_name": "L1-MUM-01",  "tier": "Large",
        "region": "ap-south-1",
        "cpu_capacity": 32,  "ram_capacity": 128, "storage_capacity": 2000, "network_capacity": 4.0,
        "idle_power": 200,   "max_power": 500,    "pue": 1.45,  "status": "active",
    },
    {
        "server_name": "L2-MUM-02",  "tier": "Large",
        "region": "ap-south-1",
        "cpu_capacity": 64,  "ram_capacity": 256, "storage_capacity": 4000, "network_capacity": 4.0,
        "idle_power": 280,   "max_power": 650,    "pue": 1.45,  "status": "active",
    },
    {
        "server_name": "L3-SIN-01",  "tier": "Large",
        "region": "ap-southeast-1",
        "cpu_capacity": 32,  "ram_capacity": 128, "storage_capacity": 2000, "network_capacity": 4.0,
        "idle_power": 195,   "max_power": 490,    "pue": 1.35,  "status": "active",
    },
    {
        "server_name": "L4-SIN-02",  "tier": "Large",
        "region": "ap-southeast-1",
        "cpu_capacity": 64,  "ram_capacity": 256, "storage_capacity": 4000, "network_capacity": 4.0,
        "idle_power": 275,   "max_power": 640,    "pue": 1.35,  "status": "active",
    },
    {
        "server_name": "L5-FRA-01",  "tier": "Large",
        "region": "eu-central-1",
        "cpu_capacity": 32,  "ram_capacity": 128, "storage_capacity": 2000, "network_capacity": 4.0,
        "idle_power": 200,   "max_power": 500,    "pue": 1.30,  "status": "active",
    },
    {
        "server_name": "L6-FRA-02",  "tier": "Large",
        "region": "eu-central-1",
        "cpu_capacity": 64,  "ram_capacity": 256, "storage_capacity": 4000, "network_capacity": 4.0,
        "idle_power": 280,   "max_power": 650,    "pue": 1.30,  "status": "active",
    },
    {
        "server_name": "L7-BEL-01",  "tier": "Large",
        "region": "europe-west1",
        "cpu_capacity": 32,  "ram_capacity": 128, "storage_capacity": 2000, "network_capacity": 4.0,
        "idle_power": 190,   "max_power": 480,    "pue": 1.10,  "status": "active",
    },
    {
        "server_name": "L8-BEL-02",  "tier": "Large",
        "region": "europe-west1",
        "cpu_capacity": 64,  "ram_capacity": 256, "storage_capacity": 4000, "network_capacity": 4.0,
        "idle_power": 270,   "max_power": 635,    "pue": 1.10,  "status": "active",
    },
    {
        "server_name": "L9-CAN-01",  "tier": "Large",
        "region": "ca-central-1",
        "cpu_capacity": 32,  "ram_capacity": 128, "storage_capacity": 2000, "network_capacity": 4.0,
        "idle_power": 200,   "max_power": 500,    "pue": 1.20,  "status": "active",
    },
    {
        "server_name": "L10-CAN-02", "tier": "Large",
        "region": "ca-central-1",
        "cpu_capacity": 64,  "ram_capacity": 256, "storage_capacity": 4000, "network_capacity": 4.0,
        "idle_power": 280,   "max_power": 650,    "pue": 1.20,  "status": "active",
    },

    # ══════════════════════════════════════════════════════════════════════════
    # TIER-HM — HIGH-MEMORY (10 servers)  |  16–32 vCPU, 256–512 GB RAM
    # ══════════════════════════════════════════════════════════════════════════
    {
        "server_name": "HM1-MUM-01", "tier": "HighMemory",
        "region": "ap-south-1",
        "cpu_capacity": 16,  "ram_capacity": 256, "storage_capacity": 2000, "network_capacity": 2.0,
        "idle_power": 220,   "max_power": 540,    "pue": 1.45,  "status": "active",
    },
    {
        "server_name": "HM2-MUM-02", "tier": "HighMemory",
        "region": "ap-south-1",
        "cpu_capacity": 32,  "ram_capacity": 512, "storage_capacity": 4000, "network_capacity": 2.0,
        "idle_power": 290,   "max_power": 700,    "pue": 1.45,  "status": "active",
    },
    {
        "server_name": "HM3-SIN-01", "tier": "HighMemory",
        "region": "ap-southeast-1",
        "cpu_capacity": 16,  "ram_capacity": 256, "storage_capacity": 2000, "network_capacity": 2.0,
        "idle_power": 215,   "max_power": 530,    "pue": 1.35,  "status": "active",
    },
    {
        "server_name": "HM4-FRA-01", "tier": "HighMemory",
        "region": "eu-central-1",
        "cpu_capacity": 32,  "ram_capacity": 512, "storage_capacity": 4000, "network_capacity": 2.0,
        "idle_power": 285,   "max_power": 690,    "pue": 1.30,  "status": "active",
    },
    {
        "server_name": "HM5-FRA-02", "tier": "HighMemory",
        "region": "eu-central-1",
        "cpu_capacity": 16,  "ram_capacity": 256, "storage_capacity": 2000, "network_capacity": 2.0,
        "idle_power": 218,   "max_power": 535,    "pue": 1.30,  "status": "active",
    },
    {
        "server_name": "HM6-BEL-01", "tier": "HighMemory",
        "region": "europe-west1",
        "cpu_capacity": 16,  "ram_capacity": 256, "storage_capacity": 2000, "network_capacity": 2.0,
        "idle_power": 210,   "max_power": 520,    "pue": 1.10,  "status": "active",
    },
    {
        "server_name": "HM7-BEL-02", "tier": "HighMemory",
        "region": "europe-west1",
        "cpu_capacity": 32,  "ram_capacity": 512, "storage_capacity": 4000, "network_capacity": 2.0,
        "idle_power": 280,   "max_power": 680,    "pue": 1.10,  "status": "active",
    },
    {
        "server_name": "HM8-CAN-01", "tier": "HighMemory",
        "region": "ca-central-1",
        "cpu_capacity": 16,  "ram_capacity": 256, "storage_capacity": 2000, "network_capacity": 2.0,
        "idle_power": 212,   "max_power": 522,    "pue": 1.20,  "status": "active",
    },
    {
        "server_name": "HM9-CAN-02", "tier": "HighMemory",
        "region": "ca-central-1",
        "cpu_capacity": 32,  "ram_capacity": 512, "storage_capacity": 4000, "network_capacity": 2.0,
        "idle_power": 282,   "max_power": 685,    "pue": 1.20,  "status": "active",
    },
    {
        "server_name": "HM10-BEL-03","tier": "HighMemory",
        "region": "europe-west1",
        "cpu_capacity": 32,  "ram_capacity": 384, "storage_capacity": 3000, "network_capacity": 2.0,
        "idle_power": 270,   "max_power": 660,    "pue": 1.10,  "status": "active",
    },

    # ══════════════════════════════════════════════════════════════════════════
    # TIER-CO — COMPUTE-OPTIMIZED (5 servers)  |  64–128 vCPU, 256 GB RAM
    # Placed in low-carbon regions only (RQ2: carbon-aware placement)
    # ══════════════════════════════════════════════════════════════════════════
    {
        "server_name": "CO1-BEL-01", "tier": "ComputeOptimized",
        "region": "europe-west1",
        "cpu_capacity": 64,  "ram_capacity": 256, "storage_capacity": 4000, "network_capacity": 8.0,
        "idle_power": 320,   "max_power": 800,    "pue": 1.10,  "status": "active",
    },
    {
        "server_name": "CO2-BEL-02", "tier": "ComputeOptimized",
        "region": "europe-west1",
        "cpu_capacity": 128, "ram_capacity": 256, "storage_capacity": 4000, "network_capacity": 8.0,
        "idle_power": 420,   "max_power": 1000,   "pue": 1.10,  "status": "active",
    },
    {
        "server_name": "CO3-CAN-01", "tier": "ComputeOptimized",
        "region": "ca-central-1",
        "cpu_capacity": 64,  "ram_capacity": 256, "storage_capacity": 4000, "network_capacity": 8.0,
        "idle_power": 315,   "max_power": 790,    "pue": 1.20,  "status": "active",
    },
    {
        "server_name": "CO4-CAN-02", "tier": "ComputeOptimized",
        "region": "ca-central-1",
        "cpu_capacity": 128, "ram_capacity": 256, "storage_capacity": 4000, "network_capacity": 8.0,
        "idle_power": 415,   "max_power": 990,    "pue": 1.20,  "status": "active",
    },
    {
        "server_name": "CO5-FRA-01", "tier": "ComputeOptimized",
        "region": "eu-central-1",
        "cpu_capacity": 64,  "ram_capacity": 256, "storage_capacity": 4000, "network_capacity": 8.0,
        "idle_power": 318,   "max_power": 795,    "pue": 1.30,  "status": "active",
    },
]

assert len(SIMULATED_SERVERS) == 50, f"Expected 50 servers, got {len(SIMULATED_SERVERS)}"
