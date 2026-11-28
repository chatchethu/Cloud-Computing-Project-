"""
Region Controller — Single-Region Scheduler
=============================================
Manages a cluster of AWSInstance nodes inside one AWS region.
Implements Delta Power consolidation: tasks go to the server whose
marginal power increase (delta_power) is smallest — minimising energy waste.
"""

from typing import Optional, List, Dict, Any

from app.crossregion.models import AWSInstance, Task


class RegionController:
    """
    Controls all EC2 instances within a single AWS region.

    Scheduling policy: Lowest Delta Power
      delta_power = P(used_vcpu + req_vcpu) - P(used_vcpu)
    This consolidates load onto already-warm servers instead of
    spinning up cold ones unnecessarily.
    """

    def __init__(self, region_name: str, carbon_intensity: float):
        """
        Args:
            region_name: AWS region code, e.g. 'ap-south-1'
            carbon_intensity: Carbon intensity in gCO₂/kWh for this region's grid
        """
        self.region_name = region_name
        self.carbon_intensity = carbon_intensity  # gCO₂/kWh
        self.instances: List[AWSInstance] = []

    def add_instance(self, instance: AWSInstance) -> None:
        """Register an EC2 instance with this region."""
        instance.region = self.region_name
        self.instances.append(instance)

    def find_best_local_server(
        self, task: Task, extra_network_ms: float = 0.0
    ) -> Optional[AWSInstance]:
        """
        Return the instance with the lowest marginal power increase that
        can still fit the task (hardware + SLA check).
        Returns None if no instance can accommodate the task.
        """
        candidates = []
        for server in self.instances:
            fits, _reason = server.can_fit(task, extra_network_ms)
            if fits:
                dp = server.delta_power(task.req_vcpu)
                candidates.append((dp, server))

        if not candidates:
            return None

        # Sort ascending by delta power — lowest marginal cost wins
        candidates.sort(key=lambda x: x[0])
        return candidates[0][1]

    def get_region_utilization(self) -> Dict[str, Any]:
        """Return aggregate utilisation statistics for this region."""
        total_vcpu = sum(s.max_vcpu for s in self.instances)
        used_vcpu = sum(s.used_vcpu for s in self.instances)
        total_ram = sum(s.max_ram for s in self.instances)
        used_ram = sum(s.used_ram for s in self.instances)
        sleeping = sum(1 for s in self.instances if s.is_sleeping)
        capped = sum(1 for s in self.instances if s.is_green_capped())

        return {
            "region": self.region_name,
            "carbon_intensity_gco2_kwh": self.carbon_intensity,
            "instance_count": len(self.instances),
            "sleeping_count": sleeping,
            "green_capped_count": capped,
            "total_vcpu": total_vcpu,
            "used_vcpu": round(used_vcpu, 3),
            "total_ram_gb": total_ram,
            "used_ram_gb": round(used_ram, 3),
            "cpu_utilization_pct": round((used_vcpu / total_vcpu * 100) if total_vcpu else 0, 1),
            "ram_utilization_pct": round((used_ram / total_ram * 100) if total_ram else 0, 1),
            "instances": [s.to_dict() for s in self.instances],
        }

    def __repr__(self) -> str:
        return f"<RegionController {self.region_name} instances={len(self.instances)}>"
