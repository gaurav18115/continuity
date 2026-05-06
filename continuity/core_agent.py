"""
Continuity Core Agent — The Decision Engine

Reads state, decides what to do, outputs structured execution plan.
Uses Claude Opus 4.6 by default.
"""

import json
import os
from dataclasses import dataclass, field

import anthropic

from continuity.state import StateManager


@dataclass
class Task:
    id: str
    agent_type: str
    action: str
    description: str
    connector: str
    estimated_minutes: int
    priority_rank: int
    task_ref: str = ""  # maps back to SprintTask.task for status tracking
    success_criteria: str = ""


@dataclass
class BlockedItem:
    description: str
    reason: str
    action_needed: str


@dataclass
class NewLesson:
    lesson: str
    context: str
    action: str


@dataclass
class ExecutionPlan:
    cycle_id: str
    reasoning: str
    tasks: list[Task]
    blocked: list[BlockedItem]
    flags: list[str]
    raw_response: str
    new_lessons: list[NewLesson] = field(default_factory=list)
    sleep_minutes: int = 30  # agent-determined cadence for next cycle


class CoreAgent:
    """Core decision engine powered by Claude."""

    def __init__(
        self,
        model: str = "claude-opus-4-6",
        max_tokens: int = 8192,
        temperature: float = 0.3,
    ):
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable required")

        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature

    def decide(self, state_manager: StateManager) -> ExecutionPlan:
        """Read state and produce an execution plan."""
        prompt = state_manager.get_context_prompt()

        response = self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            messages=[{"role": "user", "content": prompt}],
        )

        raw_text = response.content[0].text

        # Extract JSON from response (handle markdown code blocks)
        json_str = raw_text
        if "```json" in json_str:
            json_str = json_str.split("```json")[1].split("```")[0]
        elif "```" in json_str:
            json_str = json_str.split("```")[1].split("```")[0]

        try:
            plan_data = json.loads(json_str.strip())
        except json.JSONDecodeError:
            return ExecutionPlan(
                cycle_id="error",
                reasoning=f"Failed to parse agent response: {raw_text[:500]}",
                tasks=[],
                blocked=[],
                flags=["Agent response was not valid JSON — needs investigation"],
                raw_response=raw_text,
            )

        # Build structured plan
        tasks = []
        for t in plan_data.get("tasks", []):
            tasks.append(
                Task(
                    id=t.get("id", "unknown"),
                    agent_type=t.get("agent_type", "unknown"),
                    action=t.get("action", "unknown"),
                    description=t.get("description", ""),
                    connector=t.get("connector", "filesystem"),
                    estimated_minutes=t.get("estimated_minutes", 15),
                    priority_rank=t.get("priority_rank", 99),
                    task_ref=t.get("task_ref", ""),
                    success_criteria=t.get("success_criteria", ""),
                )
            )

        blocked = []
        for b in plan_data.get("blocked", []):
            blocked.append(
                BlockedItem(
                    description=b.get("description", ""),
                    reason=b.get("reason", ""),
                    action_needed=b.get("action_needed", "unknown"),
                )
            )

        new_lessons = []
        for nl in plan_data.get("new_lessons", []):
            new_lessons.append(
                NewLesson(
                    lesson=nl.get("lesson", ""),
                    context=nl.get("context", ""),
                    action=nl.get("action", ""),
                )
            )

        return ExecutionPlan(
            cycle_id=plan_data.get("cycle_id", "unknown"),
            reasoning=plan_data.get("reasoning", ""),
            tasks=sorted(tasks, key=lambda t: t.priority_rank),
            blocked=blocked,
            flags=plan_data.get("flags", []),
            raw_response=raw_text,
            new_lessons=new_lessons,
            sleep_minutes=plan_data.get("sleep_minutes", 30),
        )
