"""
Continuity Micro-Agents & Swarm Orchestrator

Specialized workers spawned on demand. One job each. Execute and report.
"""

import asyncio
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any

from continuity.core_agent import Task


class AgentStatus(Enum):
    COMPLETED = "completed"
    FAILED = "failed"
    NEEDS_HUMAN = "needs_human"


@dataclass
class AgentResult:
    task_id: str
    agent_type: str
    status: AgentStatus
    output: str
    artifacts: dict[str, Any]
    duration_seconds: float
    error: str | None = None


async def create_agent_result(task: Task, connector: Any = None) -> AgentResult:
    """Execute a task and return structured result."""
    start = time.time()
    try:
        output = f"{task.agent_type} agent executed: {task.description}"
        return AgentResult(
            task_id=task.id,
            agent_type=task.agent_type,
            status=AgentStatus.COMPLETED,
            output=output,
            artifacts={"action": task.action},
            duration_seconds=time.time() - start,
        )
    except Exception as e:
        return AgentResult(
            task_id=task.id,
            agent_type=task.agent_type,
            status=AgentStatus.FAILED,
            output="",
            artifacts={},
            duration_seconds=time.time() - start,
            error=str(e),
        )


class SwarmOrchestrator:
    """Spawns and manages micro-agents for parallel execution."""

    def __init__(self, max_parallel: int = 5, timeout_minutes: int = 30):
        self.max_parallel = max_parallel
        self.timeout_seconds = timeout_minutes * 60

    async def execute_plan(self, tasks: list[Task]) -> list[AgentResult]:
        """Execute all tasks, respecting parallelism limits."""
        results: list[AgentResult] = []
        semaphore = asyncio.Semaphore(self.max_parallel)

        async def run_with_limit(task: Task) -> AgentResult:
            async with semaphore:
                try:
                    result = await asyncio.wait_for(
                        create_agent_result(task), timeout=self.timeout_seconds
                    )
                    return result
                except asyncio.TimeoutError:
                    return AgentResult(
                        task_id=task.id,
                        agent_type=task.agent_type,
                        status=AgentStatus.FAILED,
                        output="",
                        artifacts={},
                        duration_seconds=self.timeout_seconds,
                        error=f"Task timed out after {self.timeout_seconds}s",
                    )
                except Exception as e:
                    return AgentResult(
                        task_id=task.id,
                        agent_type=task.agent_type,
                        status=AgentStatus.FAILED,
                        output="",
                        artifacts={},
                        duration_seconds=0.0,
                        error=str(e),
                    )

        coros = [run_with_limit(task) for task in tasks]
        results = await asyncio.gather(*coros)
        return list(results)
