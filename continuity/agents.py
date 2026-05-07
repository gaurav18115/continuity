"""
Continuity Micro-Agents & Swarm Orchestrator

Specialized workers spawned on demand. One job each. Execute and report.
"""

import asyncio
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any

from continuity.core_agent import Task


class AgentStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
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


class MicroAgent(ABC):
    """Base class for all micro-agents."""

    name: str = "base"
    description: str = "Base micro-agent"
    required_connectors: list[str] = []

    def __init__(self, task: Task, connector: Any = None):
        self.task = task
        self.connector = connector
        self.status = AgentStatus.PENDING

    @abstractmethod
    async def execute(self) -> AgentResult:
        """Execute the task and return structured result."""
        pass

    def _result(
        self,
        status: AgentStatus,
        output: str,
        artifacts: dict | None = None,
        error: str | None = None,
        duration: float = 0.0,
    ) -> AgentResult:
        return AgentResult(
            task_id=self.task.id,
            agent_type=self.task.agent_type,
            status=status,
            output=output,
            artifacts=artifacts or {},
            duration_seconds=duration,
            error=error,
        )


class CodeAgent(MicroAgent):
    """Writes, refactors, tests, and commits code."""

    name = "code"
    description = "Code operations — write, refactor, test, commit"
    required_connectors = ["github", "filesystem"]

    async def execute(self) -> AgentResult:
        start = time.time()
        try:
            # Placeholder: actual implementation will use GitHub connector
            output = f"Code agent executed: {self.task.description}"
            return self._result(
                AgentStatus.COMPLETED,
                output,
                {"action": self.task.action},
                duration=time.time() - start,
            )
        except Exception as e:
            return self._result(
                AgentStatus.FAILED, "", error=str(e), duration=time.time() - start
            )


class CommsAgent(MicroAgent):
    """Handles email, messaging, and communication tasks."""

    name = "comms"
    description = "Communication — email, Telegram, Slack"
    required_connectors = ["email", "telegram"]

    async def execute(self) -> AgentResult:
        start = time.time()
        try:
            output = f"Comms agent executed: {self.task.description}"
            return self._result(
                AgentStatus.COMPLETED,
                output,
                {"action": self.task.action},
                duration=time.time() - start,
            )
        except Exception as e:
            return self._result(
                AgentStatus.FAILED, "", error=str(e), duration=time.time() - start
            )


class DocsAgent(MicroAgent):
    """Writes and maintains documentation."""

    name = "docs"
    description = "Documentation — specs, READMEs, blog drafts"
    required_connectors = ["filesystem"]

    async def execute(self) -> AgentResult:
        start = time.time()
        try:
            output = f"Docs agent executed: {self.task.description}"
            return self._result(
                AgentStatus.COMPLETED,
                output,
                {"action": self.task.action},
                duration=time.time() - start,
            )
        except Exception as e:
            return self._result(
                AgentStatus.FAILED, "", error=str(e), duration=time.time() - start
            )


class ResearchAgent(MicroAgent):
    """Web research, competitive analysis, market intelligence."""

    name = "research"
    description = "Research — web search, analysis, reports"
    required_connectors = ["web_search"]

    async def execute(self) -> AgentResult:
        start = time.time()
        try:
            output = f"Research agent executed: {self.task.description}"
            return self._result(
                AgentStatus.COMPLETED,
                output,
                {"action": self.task.action},
                duration=time.time() - start,
            )
        except Exception as e:
            return self._result(
                AgentStatus.FAILED, "", error=str(e), duration=time.time() - start
            )


class SalesAgent(MicroAgent):
    """Outbound outreach, lead management, pipeline tracking."""

    name = "sales"
    description = "Sales — outreach, follow-ups, proposals"
    required_connectors = ["email", "web_search"]

    async def execute(self) -> AgentResult:
        start = time.time()
        try:
            output = f"Sales agent executed: {self.task.description}"
            return self._result(
                AgentStatus.COMPLETED,
                output,
                {"action": self.task.action},
                duration=time.time() - start,
            )
        except Exception as e:
            return self._result(
                AgentStatus.FAILED, "", error=str(e), duration=time.time() - start
            )


class OpsAgent(MicroAgent):
    """Business operations — reports, admin tasks."""

    name = "ops"
    description = "Operations — invoices, reports, admin"
    required_connectors = ["filesystem"]

    async def execute(self) -> AgentResult:
        start = time.time()
        try:
            output = f"Ops agent executed: {self.task.description}"
            return self._result(
                AgentStatus.COMPLETED,
                output,
                {"action": self.task.action},
                duration=time.time() - start,
            )
        except Exception as e:
            return self._result(
                AgentStatus.FAILED, "", error=str(e), duration=time.time() - start
            )


# Agent registry. Aliases map to the closest existing executor so the
# core agent's planning vocabulary doesn't crash the swarm dispatcher.
AGENT_REGISTRY: dict[str, type[MicroAgent]] = {
    "code": CodeAgent,
    "comms": CommsAgent,
    "campaign": CommsAgent,   # marketing/outbound — same shape as comms
    "marketing": CommsAgent,
    "docs": DocsAgent,
    "content": DocsAgent,
    "research": ResearchAgent,
    "sales": SalesAgent,
    "ops": OpsAgent,
    "design": CodeAgent,      # UI work routes through code agent
}


def get_agent(task: Task, connector: Any = None) -> MicroAgent:
    """Get the appropriate micro-agent for a task."""
    agent_class = AGENT_REGISTRY.get(task.agent_type)
    if not agent_class:
        raise ValueError(f"Unknown agent type: {task.agent_type}")
    return agent_class(task, connector)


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
                agent = get_agent(task)
                try:
                    result = await asyncio.wait_for(
                        agent.execute(), timeout=self.timeout_seconds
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
