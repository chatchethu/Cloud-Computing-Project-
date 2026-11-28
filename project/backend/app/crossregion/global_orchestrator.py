"""
Global Green Orchestrator — Cross-Region Migration Engine
===========================================================
Implements the 3-layer carbon-aware workload placement algorithm:

  1. Try primary region  → LOCAL placement (lowest delta-power server)
  2. Primary full        → evaluate backup regions by carbon score
                           carbon_score = delta_watts × region_carbon_intensity
                           (lower = greener), filtered by SLA feasibility
  3. All regions full    → DROPPED

Maintains running stats: local_count, migrated_count, dropped_count.
Thread-safe via threading.Lock for concurrent API calls.
"""

import threading
import time
from typing import Dict, Optional, List, Tuple, Any

from app.crossregion.models import AWSInstance, Task
from app.crossregion.region_controller import RegionController
from app.crossregion.config import INTER_REGION_LATENCY_MS


class DispatchResult:
    """Structured result of a single task dispatch decision."""

    def __init__(
        self,
        status: str,           # "LOCAL" | "MIGRATED" | "DROPPED"
        task_id: str,
        primary_region: str,
        placed_region: Optional[str] = None,
        placed_instance: Optional[str] = None,
        network_delay_ms: float = 0.0,
        reject_reason: Optional[str] = None,
        carbon_score: Optional[float] = None,
        power_draw_w: Optional[float] = None,
        carbon_saved_gco2: float = 0.0,
    ):
        self.status = status
        self.task_id = task_id
        self.primary_region = primary_region
        self.placed_region = placed_region
        self.placed_instance = placed_instance
        self.network_delay_ms = network_delay_ms
        self.reject_reason = reject_reason
        self.carbon_score = carbon_score
        self.power_draw_w = power_draw_w
        self.carbon_saved_gco2 = carbon_saved_gco2
        self.timestamp = time.time()

    def to_dict(self) -> dict:
        label_map = {"LOCAL": "✅ LOCAL", "MIGRATED": "🔀 MIGRATED", "DROPPED": "❌ DROPPED"}
        return {
            "status": self.status,
            "label": label_map.get(self.status, self.status),
            "task_id": self.task_id,
            "primary_region": self.primary_region,
            "placed_region": self.placed_region,
            "placed_instance": self.placed_instance,
            "network_delay_ms": self.network_delay_ms,
            "reject_reason": self.reject_reason,
            "carbon_score": self.carbon_score,
            "power_draw_w": self.power_draw_w,
            "carbon_saved_gco2": round(self.carbon_saved_gco2, 4),
            "timestamp": self.timestamp,
        }

    def __str__(self) -> str:
        if self.status == "LOCAL":
            return (
                f"[LOCAL] {self.task_id} → {self.primary_region} "
                f"({self.placed_instance})"
            )
        elif self.status == "MIGRATED":
            return (
                f"[MIGRATED] {self.primary_region} FULL → {self.task_id} "
                f"moved to {self.placed_region} ({self.placed_instance}) "
                f"+{self.network_delay_ms}ms"
            )
        else:
            return f"[DROPPED] {self.task_id}: All regions full or SLA exceeded. ({self.reject_reason})"


class GlobalGreenOrchestrator:
    """
    Cross-region workload dispatcher with carbon-aware failover.

    Routing Algorithm:
      Step 1 — Primary region: find_best_local_server(task, network_ms=0)
      Step 2 — Backup regions: score = delta_watts × carbon_intensity
               pick lowest score that satisfies SLA (queue + exec + network ≤ SLA)
      Step 3 — All full: DROPPED
    """

    def __init__(self):
        self.regions: Dict[str, RegionController] = {}
        self._lock = threading.Lock()

        # Running statistics
        self.stats = {
            "local": 0,
            "migrated": 0,
            "dropped": 0,
            "total_carbon_saved_gco2": 0.0,
        }

        # Dispatch history (last 50 decisions)
        self._history: List[DispatchResult] = []
        self._max_history = 50

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------

    def register_region(self, region_controller: RegionController) -> None:
        """Add a region to the orchestrator."""
        self.regions[region_controller.region_name] = region_controller

    # ------------------------------------------------------------------
    # Latency lookup (symmetric)
    # ------------------------------------------------------------------

    def get_latency(self, src: str, dst: str) -> float:
        if src == dst:
            return 0.0
        key = (src, dst)
        alt = (dst, src)
        return float(
            INTER_REGION_LATENCY_MS.get(key)
            or INTER_REGION_LATENCY_MS.get(alt)
            or 150  # conservative default
        )

    # ------------------------------------------------------------------
    # Core dispatch
    # ------------------------------------------------------------------

    def dispatch_task(self, task: Task, primary_region: str) -> DispatchResult:
        """
        Carbon-aware workload placement.
        Thread-safe via internal lock.
        """
        with self._lock:
            if primary_region not in self.regions:
                result = DispatchResult(
                    status="DROPPED",
                    task_id=task.task_id,
                    primary_region=primary_region,
                    reject_reason=f"Unknown region: {primary_region}",
                )
                self._record(result)
                return result

            # --- Step 1: Try primary region ---
            primary_ctrl = self.regions[primary_region]
            best_local = primary_ctrl.find_best_local_server(task, extra_network_ms=0.0)

            if best_local is not None:
                pw_before = best_local.calculate_power()
                best_local.allocate(task, extra_network_ms=0.0)
                pw_after = best_local.calculate_power()
                self.stats["local"] += 1

                result = DispatchResult(
                    status="LOCAL",
                    task_id=task.task_id,
                    primary_region=primary_region,
                    placed_region=primary_region,
                    placed_instance=best_local.instance_id,
                    network_delay_ms=0.0,
                    carbon_score=None,
                    power_draw_w=round(pw_after, 2),
                    carbon_saved_gco2=0.0,
                )
                self._record(result)
                return result

            # --- Step 2: Primary full — search backup regions by carbon score ---
            backup_options: List[Tuple[float, str, AWSInstance, float]] = []

            for reg_name, reg_ctrl in self.regions.items():
                if reg_name == primary_region:
                    continue
                net_delay = self.get_latency(primary_region, reg_name)
                candidate = reg_ctrl.find_best_local_server(task, extra_network_ms=net_delay)
                if candidate is not None:
                    dp = candidate.delta_power(task.req_vcpu)
                    carbon_score = dp * reg_ctrl.carbon_intensity
                    backup_options.append((carbon_score, reg_name, candidate, net_delay))

            if backup_options:
                # Greenest valid backup (lowest carbon_score)
                backup_options.sort(key=lambda x: x[0])
                best_carbon_score, target_reg, target_srv, delay = backup_options[0]

                pw_before = target_srv.calculate_power()
                target_srv.allocate(task, extra_network_ms=delay)
                pw_after = target_srv.calculate_power()

                # Carbon saved = what primary region would have emitted minus target region
                primary_carbon = primary_ctrl.carbon_intensity
                target_carbon = self.regions[target_reg].carbon_intensity
                delta_w = max(1.0, pw_after - pw_before)
                exec_h = task.exec_time_ms / 3_600_000.0
                kwh = (delta_w * exec_h) / 1000.0
                carbon_saved = max(0.0, (primary_carbon - target_carbon) * kwh)

                self.stats["migrated"] += 1
                self.stats["total_carbon_saved_gco2"] += carbon_saved

                result = DispatchResult(
                    status="MIGRATED",
                    task_id=task.task_id,
                    primary_region=primary_region,
                    placed_region=target_reg,
                    placed_instance=target_srv.instance_id,
                    network_delay_ms=delay,
                    carbon_score=round(best_carbon_score, 4),
                    power_draw_w=round(pw_after, 2),
                    carbon_saved_gco2=carbon_saved,
                )
                self._record(result)
                return result

            # --- Step 3: All regions saturated ---
            self.stats["dropped"] += 1
            result = DispatchResult(
                status="DROPPED",
                task_id=task.task_id,
                primary_region=primary_region,
                reject_reason="All regions full or SLA limit exceeded",
            )
            self._record(result)
            return result

    # ------------------------------------------------------------------
    # Task release
    # ------------------------------------------------------------------

    def release_task(self, task_id: str, region: str) -> bool:
        """
        Release a completed task from a specific region.
        Returns True if found and released.
        """
        with self._lock:
            if region not in self.regions:
                return False
            ctrl = self.regions[region]
            for srv in ctrl.instances:
                if srv.release(task_id):
                    return True
            return False

    # ------------------------------------------------------------------
    # Status & Metrics
    # ------------------------------------------------------------------

    def get_status(self) -> List[dict]:
        """Return per-region utilization snapshots."""
        with self._lock:
            return [ctrl.get_region_utilization() for ctrl in self.regions.values()]

    def get_stats(self) -> dict:
        """Return Phase 5 metrics."""
        with self._lock:
            total = self.stats["local"] + self.stats["migrated"] + self.stats["dropped"]
            local_ratio = round(self.stats["local"] / total * 100, 1) if total else 0.0
            migrated_ratio = round(self.stats["migrated"] / total * 100, 1) if total else 0.0

            # Average CPU utilisation across all instances
            all_instances = [
                srv for ctrl in self.regions.values() for srv in ctrl.instances
            ]
            avg_util = (
                round(sum(s.utilization_pct() for s in all_instances) / len(all_instances), 1)
                if all_instances else 0.0
            )

            # SLA violation reduction: migrations preserve SLA compliance
            # (baseline: all tasks to primary → some would exceed SLA due to queue)
            sla_reduction_pct = round(
                (self.stats["migrated"] / total * 100) if total else 0.0, 1
            )

            return {
                "local_count": self.stats["local"],
                "migrated_count": self.stats["migrated"],
                "dropped_count": self.stats["dropped"],
                "total_dispatched": total,
                "local_ratio_pct": local_ratio,
                "migrated_ratio_pct": migrated_ratio,
                "carbon_saved_gco2": round(self.stats["total_carbon_saved_gco2"], 6),
                "sla_violation_reduction_pct": sla_reduction_pct,
                "avg_utilization_pct": avg_util,
            }

    def get_history(self, limit: int = 20) -> List[dict]:
        """Return the last N dispatch decisions."""
        with self._lock:
            return [r.to_dict() for r in self._history[-limit:]]

    def reset(self) -> None:
        """Reset all stats and release all allocations (for testing)."""
        with self._lock:
            self.stats = {
                "local": 0,
                "migrated": 0,
                "dropped": 0,
                "total_carbon_saved_gco2": 0.0,
            }
            self._history.clear()
            for ctrl in self.regions.values():
                for srv in ctrl.instances:
                    srv.used_vcpu = 0.0
                    srv.used_ram = 0.0
                    srv.queue_latency_ms = 0.0
                    srv.active_tasks.clear()
                    srv.is_sleeping = True

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _record(self, result: DispatchResult) -> None:
        self._history.append(result)
        if len(self._history) > self._max_history:
            self._history.pop(0)
