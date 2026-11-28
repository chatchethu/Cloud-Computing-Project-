"""
Cross-Region Models — Task & AWSInstance Capacity Logic
=========================================================
Implements:
  - Task: workload descriptor with vCPU, RAM, exec time, SLA latency
  - AWSInstance: capacity node with SPECpower u² power curve, 80% green cap,
    can_fit() (hardware + SLA check), allocate(), release(), eco-sleep.

Power curve: P(u) = p_idle + (p_max - p_idle) * u²
  where u = used_vcpu / max_vcpu
Standby sleep power: 5 W when no active tasks.
"""

from dataclasses import dataclass, field
from typing import List, Tuple


@dataclass
class Task:
    """Represents a workload task to be dispatched."""
    task_id: str
    req_vcpu: float          # vCPUs required
    req_ram: float           # GB RAM required
    exec_time_ms: float      # Estimated execution time (ms)
    sla_limit_ms: float      # Maximum end-to-end latency allowed (ms)


class AWSInstance:
    """
    Represents a single AWS EC2 instance node with green utilization cap.

    Green Cap: 80% — instance will not accept tasks beyond 80% CPU/RAM.
    Power Curve: SPECpower u² model (u = CPU utilization fraction).
    Eco Sleep: When no active tasks, instance enters standby at 5 W.
    """
    GREEN_CAP = 0.80
    SLEEP_POWER_W = 5.0

    def __init__(
        self,
        instance_id: str,
        instance_type: str,
        max_vcpu: float,
        max_ram: float,
        p_idle: float,
        p_max: float,
        region: str = "",
    ):
        self.instance_id = instance_id
        self.instance_type = instance_type
        self.max_vcpu = max_vcpu
        self.max_ram = max_ram
        self.p_idle = p_idle
        self.p_max = p_max
        self.region = region

        self.used_vcpu: float = 0.0
        self.used_ram: float = 0.0
        self.queue_latency_ms: float = 0.0
        self.active_tasks: List[Task] = []
        self.is_sleeping: bool = True

    # ------------------------------------------------------------------
    # Capacity helpers
    # ------------------------------------------------------------------

    def get_available_space(self) -> Tuple[float, float]:
        """Return (avail_vcpu, avail_ram) under the 80% green cap."""
        avail_vcpu = max(0.0, (self.max_vcpu * self.GREEN_CAP) - self.used_vcpu)
        avail_ram = max(0.0, (self.max_ram * self.GREEN_CAP) - self.used_ram)
        return avail_vcpu, avail_ram

    def utilization_pct(self) -> float:
        """CPU utilization as a percentage of max vCPU."""
        if self.max_vcpu == 0:
            return 0.0
        return round((self.used_vcpu / self.max_vcpu) * 100, 1)

    def ram_utilization_pct(self) -> float:
        """RAM utilization as a percentage of max RAM."""
        if self.max_ram == 0:
            return 0.0
        return round((self.used_ram / self.max_ram) * 100, 1)

    def is_green_capped(self) -> bool:
        """True if either CPU or RAM is at or above 80% green cap."""
        avail_vcpu, avail_ram = self.get_available_space()
        return avail_vcpu <= 0.0 or avail_ram <= 0.0

    # ------------------------------------------------------------------
    # Power model — SPECpower u² curve
    # ------------------------------------------------------------------

    def get_sleep_power(self) -> float:
        """Standby power draw: idle power is upper bound, max 5W."""
        return min(self.p_idle * 0.25, self.SLEEP_POWER_W)

    def calculate_power(self, extra_vcpu: float = 0.0) -> float:
        """
        Returns current power draw in Watts.
        If sleeping and no load, returns standby sleep power.
        Uses: P(u) = p_idle + (p_max - p_idle) * u²
        """
        total_vcpu = self.used_vcpu + extra_vcpu
        if self.is_sleeping and total_vcpu == 0:
            return self.get_sleep_power()
        u = min(1.0, total_vcpu / self.max_vcpu)
        return self.p_idle + (self.p_max - self.p_idle) * (u ** 2)

    def delta_power(self, extra_vcpu: float) -> float:
        """Marginal power increase (Watts) for adding extra_vcpu load."""
        p_with = self.calculate_power(extra_vcpu)
        p_without = self.calculate_power(0.0)
        return max(0.01, p_with - p_without)

    # ------------------------------------------------------------------
    # Dual-layer fit check: hardware capacity AND SLA latency
    # ------------------------------------------------------------------

    def can_fit(self, task: Task, extra_network_ms: float = 0.0) -> Tuple[bool, str]:
        """
        Returns (fits: bool, reason: str).
        Checks:
          1. Hardware: req_vcpu ≤ avail_vcpu AND req_ram ≤ avail_ram
          2. SLA: queue_latency + exec_time + network_delay ≤ sla_limit
        """
        avail_vcpu, avail_ram = self.get_available_space()
        if task.req_vcpu > avail_vcpu or task.req_ram > avail_ram:
            return False, "FULL_HARDWARE"
        end_to_end_ms = self.queue_latency_ms + task.exec_time_ms + extra_network_ms
        if end_to_end_ms > task.sla_limit_ms:
            return False, "FULL_SLA_LATENCY"
        return True, "AVAILABLE"

    # ------------------------------------------------------------------
    # Allocation & Release
    # ------------------------------------------------------------------

    def allocate(self, task: Task, extra_network_ms: float = 0.0) -> None:
        """Accept a task onto this instance and wake from eco-sleep if needed."""
        self.is_sleeping = False
        self.used_vcpu += task.req_vcpu
        self.used_ram += task.req_ram
        self.queue_latency_ms += task.exec_time_ms + extra_network_ms
        self.active_tasks.append(task)

    def release(self, task_id: str) -> bool:
        """
        Release resources used by a completed task.
        Re-enters eco-sleep if no tasks remain.
        Returns True if the task was found and released.
        """
        for t in self.active_tasks:
            if t.task_id == task_id:
                self.used_vcpu = max(0.0, self.used_vcpu - t.req_vcpu)
                self.used_ram = max(0.0, self.used_ram - t.req_ram)
                self.queue_latency_ms = max(0.0, self.queue_latency_ms - t.exec_time_ms)
                self.active_tasks.remove(t)
                if not self.active_tasks:
                    self.is_sleeping = True
                return True
        return False

    def to_dict(self) -> dict:
        """Serialise state for API responses."""
        avail_vcpu, avail_ram = self.get_available_space()
        return {
            "instance_id": self.instance_id,
            "instance_type": self.instance_type,
            "region": self.region,
            "max_vcpu": self.max_vcpu,
            "max_ram": self.max_ram,
            "used_vcpu": round(self.used_vcpu, 3),
            "used_ram": round(self.used_ram, 3),
            "avail_vcpu": round(avail_vcpu, 3),
            "avail_ram": round(avail_ram, 3),
            "cpu_utilization_pct": self.utilization_pct(),
            "ram_utilization_pct": self.ram_utilization_pct(),
            "is_sleeping": self.is_sleeping,
            "is_green_capped": self.is_green_capped(),
            "queue_latency_ms": round(self.queue_latency_ms, 1),
            "active_task_count": len(self.active_tasks),
            "current_power_w": round(self.calculate_power(), 2),
        }
