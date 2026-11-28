"""
Cross-Region Configuration
===========================
Defines regions, carbon intensities, instance specs, and inter-region latencies
for the Global Green Orchestrator (Phase 3 / 5 of Implementation Plan).
"""

# Region configuration: 4 Live AWS Regions used in GreenCloud OS
CROSSREGION_CONFIG = {
    "ap-south-1": {
        "name": "Mumbai",
        "carbon_gco2_kwh": 708,
        "is_simulated": False,
        "instance_type": "t3.micro",
        "max_vcpu": 2.0,
        "max_ram": 1.0,      # GB
        "p_idle": 5.0,       # Watts idle
        "p_max": 18.0,       # Watts max
    },
    "eu-central-1": {
        "name": "Frankfurt",
        "carbon_gco2_kwh": 311,
        "is_simulated": False,
        "instance_type": "t3.micro",
        "max_vcpu": 2.0,
        "max_ram": 1.0,
        "p_idle": 5.0,
        "p_max": 18.0,
    },
    "ap-northeast-1": {
        "name": "Tokyo",
        "carbon_gco2_kwh": 437,
        "is_simulated": False,
        "instance_type": "t4g.micro",
        "max_vcpu": 2.0,
        "max_ram": 1.0,
        "p_idle": 2.5,
        "p_max": 8.5,
    },
    "ap-south-2": {
        "name": "Hyderabad",
        "carbon_gco2_kwh": 708,
        "is_simulated": False,
        "instance_type": "t3.micro",
        "max_vcpu": 2.0,
        "max_ram": 1.0,
        "p_idle": 5.0,
        "p_max": 18.0,
    },
}

# Inter-region network latency in ms (symmetric)
INTER_REGION_LATENCY_MS = {
    ("ap-south-1", "ap-southeast-1"): 65,
    ("ap-south-1", "eu-north-1"): 145,
    ("ap-south-1", "eu-central-1"): 155,
    ("ap-south-1", "ap-northeast-1"): 92,
    ("ap-south-1", "ap-south-2"): 18,
    ("ap-southeast-1", "eu-north-1"): 160,
    ("ap-southeast-1", "eu-central-1"): 158,
    ("ap-southeast-1", "ap-northeast-1"): 73,
    ("ap-southeast-1", "ap-south-2"): 70,
    ("eu-north-1", "eu-central-1"): 25,
    ("eu-north-1", "ap-northeast-1"): 230,
    ("eu-north-1", "ap-south-2"): 148,
    ("eu-central-1", "ap-northeast-1"): 230,
    ("eu-central-1", "ap-south-2"): 160,
    ("ap-northeast-1", "ap-south-2"): 85,
}

# Default primary region for user workloads
DEFAULT_PRIMARY_REGION = "ap-south-1"
