import asyncio
import logging
import random
from typing import Optional

logger = logging.getLogger(__name__)

class DynamicAllocationLoop:
    """
    Phase 13: Dynamic Allocation Feedback Loop
    Simulates the continuous loop described in the roadmap:
    Telemetry -> Detect -> Predict -> Optimize -> SLA check -> Recommend -> Monitor
    """
    def __init__(self):
        self.running = False
        self._task: Optional[asyncio.Task] = None

    async def _loop(self):
        logger.info("Dynamic Allocation Loop started.")
        while self.running:
            try:
                # 1. Telemetry
                logger.info("[Phase 13 Loop] Fetching telemetry data...")
                await asyncio.sleep(1)
                
                # 2. Detect workload change
                change_detected = random.choice([True, False])
                if change_detected:
                    logger.info("[Phase 13 Loop] Detected workload spike/drop.")
                    
                    # 3. Prediction
                    logger.info("[Phase 13 Loop] Triggering XGBoost Predictor...")
                    await asyncio.sleep(0.5)
                    
                    # 4. Optimization
                    logger.info("[Phase 13 Loop] Running Multi-Objective Optimizer...")
                    await asyncio.sleep(0.5)
                    
                    # 5. SLA check
                    logger.info("[Phase 13 Loop] Evaluating strict SLA hard constraints...")
                    
                    # 6. Recommendation
                    logger.info("[Phase 13 Loop] Emitting real-time allocation recommendation.")
                else:
                    logger.info("[Phase 13 Loop] Steady state. Continuing monitoring.")
                
                # Sleep interval before next poll (e.g., 30s in real life, 10s here)
                await asyncio.sleep(10)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in dynamic loop: {e}")
                await asyncio.sleep(5)
                
        logger.info("Dynamic Allocation Loop stopped.")

    def start(self):
        if not self.running:
            self.running = True
            self._task = asyncio.create_task(self._loop())

    def stop(self):
        self.running = False
        if self._task:
            self._task.cancel()

dynamic_loop = DynamicAllocationLoop()
