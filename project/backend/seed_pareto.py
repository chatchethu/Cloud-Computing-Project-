"""
Replaced legacy seeded script with real AWS workload synchronization.
Pulls genuine workload execution traces from Hyderabad router (ap-south-2).
"""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from sync_real_workloads import sync_real_workloads_to_db

if __name__ == "__main__":
    print("Syncing real AWS workloads from Hyderabad central router...")
    sync_real_workloads_to_db()
