"""
Continuity State Manager — Reads and writes CONTINUITY.md

The state file is the shared memory between human and agent.
Human seeds it. Agent maintains it. Human overrides.
"""

import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from dataclasses import dataclass, field


@dataclass
class SprintTask:
    task: str
    venture: str
    owner: str  # "agent" | "human" | name
    deadline: str
    status: str  # TODO | IN_PROGRESS | BLOCKED | DONE | SKIPPED
    success_criteria: str
    outcome: str = ""


@dataclass
class BacklogTask:
    task: str
    venture: str
    owner: str
    priority: str  # P0 | P1 | P2 | P3
    notes: str = ""


@dataclass
class Lesson:
    lesson: str
    date: str
    context: str
    action: str


# Keep Priority for backward compat with CLI
@dataclass
class Priority:
    rank: int
    description: str
    venture: str
    focus_pct: str
    deadline: str


@dataclass
class LastRun:
    timestamp: str
    cycle_id: str
    duration_minutes: float
    mode: str
    tasks_attempted: int
    tasks_completed: int
    tasks_failed: int
    actions: list[str] = field(default_factory=list)
    blockers: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass
class ContinuityState:
    raw: str
    operator: str = ""
    organization: str = ""
    ventures: list[str] = field(default_factory=list)
    mission: str = ""
    tasks: list[SprintTask] = field(default_factory=list)
    backlog: list[BacklogTask] = field(default_factory=list)
    decisions: list[str] = field(default_factory=list)
    constraints: dict[str, str] = field(default_factory=dict)
    active_connectors: list[str] = field(default_factory=list)
    skills: list[str] = field(default_factory=list)
    lessons: list[Lesson] = field(default_factory=list)
    last_run: LastRun | None = None
    history: list[str] = field(default_factory=list)

    # Backward compat: priorities derived from tasks
    @property
    def priorities(self) -> list[Priority]:
        return [
            Priority(
                rank=i + 1,
                description=t.task,
                venture=t.venture,
                focus_pct="",
                deadline=t.deadline,
            )
            for i, t in enumerate(self.tasks)
            if t.status in ("TODO", "IN_PROGRESS", "BLOCKED")
        ]


class StateManager:
    """Reads, parses, and updates CONTINUITY.md."""

    def __init__(self, state_path: str = "./CONTINUITY.md", backup_dir: str = "./history"):
        self.state_path = Path(state_path)
        self.backup_dir = Path(backup_dir)
        self.backup_dir.mkdir(parents=True, exist_ok=True)

    # ─── Generic Parsers ─────────────────────────────────────────────

    def _parse_section(self, raw: str, heading: str) -> str:
        """Extract text between a ## heading and the next ## heading (or EOF)."""
        pattern = re.compile(
            rf"^## {re.escape(heading)}\s*\n(.*?)(?=\n## |\Z)",
            re.DOTALL | re.MULTILINE,
        )
        match = pattern.search(raw)
        return match.group(1).strip() if match else ""

    def _parse_subsection(self, raw: str, heading: str) -> str:
        """Extract text between a ### heading and the next ### or ## heading (or EOF)."""
        pattern = re.compile(
            rf"^### {re.escape(heading)}\s*\n(.*?)(?=\n### |\n## |\Z)",
            re.DOTALL | re.MULTILINE,
        )
        match = pattern.search(raw)
        return match.group(1).strip() if match else ""

    def _parse_blocks(self, section_text: str, start_key: str) -> list[dict[str, str]]:
        """Parse blank-line-separated bullet blocks.

        Each block starts with `- **{start_key}:** ...` and contains
        consecutive `- **Key:** Value` lines. Sub-items (`  - value`)
        are appended to the current key's value.
        """
        blocks: list[dict[str, str]] = []
        current_block: dict[str, str] | None = None
        current_key: str | None = None

        for line in section_text.split("\n"):
            kv_match = re.match(r"^- \*\*(.+?):\*\*\s*(.*)", line)
            sub_match = re.match(r"^  - (.+)", line)

            if kv_match:
                key, value = kv_match.group(1), kv_match.group(2).strip()
                if key == start_key:
                    if current_block is not None:
                        blocks.append(current_block)
                    current_block = {key: value}
                    current_key = key
                elif current_block is not None:
                    current_block[key] = value
                    current_key = key
            elif sub_match and current_block is not None and current_key is not None:
                existing = current_block.get(current_key, "")
                sep = "\n" if existing else ""
                current_block[current_key] = existing + sep + sub_match.group(1).strip()

        if current_block is not None:
            blocks.append(current_block)

        return blocks

    def _parse_bullet_list(self, section_text: str) -> list[str]:
        """Parse a simple bullet list (- item) from a section, ignoring bold key-value lines."""
        return [
            line.lstrip("- ").strip()
            for line in section_text.split("\n")
            if line.strip().startswith("- ")
            and not re.match(r"^- \*\*", line.strip())
        ]

    def _parse_kv_lines(self, section_text: str) -> dict[str, str]:
        """Parse lines of the form `- **Key:** Value` into a dict."""
        result = {}
        for line in section_text.split("\n"):
            kv_match = re.match(r"^- \*\*(.+?):\*\*\s*(.*)", line)
            if kv_match:
                result[kv_match.group(1)] = kv_match.group(2).strip()
        return result

    # ─── Read ────────────────────────────────────────────────────────

    def read(self) -> ContinuityState:
        """Read and parse CONTINUITY.md into structured state."""
        if not self.state_path.exists():
            raise FileNotFoundError(f"State file not found: {self.state_path}")

        raw = self.state_path.read_text(encoding="utf-8")
        state = ContinuityState(raw=raw)

        # Parse Identity
        identity_match = re.search(r"\*\*Operator:\*\*\s*(.+)", raw)
        if identity_match:
            state.operator = identity_match.group(1).strip()

        org_match = re.search(r"\*\*Organization:\*\*\s*(.+)", raw)
        if org_match:
            state.organization = org_match.group(1).strip()

        mission_match = re.search(r"\*\*Mission:\*\*\s*(.+)", raw)
        if mission_match:
            state.mission = mission_match.group(1).strip()

        # Parse ventures (lines with — in Identity section)
        venture_pattern = re.findall(r"^- (.+?—.+?)$", raw, re.MULTILINE)
        state.ventures = [v.strip() for v in venture_pattern][:10]

        # Parse Active Tasks
        tasks_section = self._parse_section(raw, "Active Tasks")
        for block in self._parse_blocks(tasks_section, "Task"):
            state.tasks.append(
                SprintTask(
                    task=block.get("Task", ""),
                    venture=block.get("Venture", ""),
                    owner=block.get("Owner", ""),
                    deadline=block.get("Deadline", ""),
                    status=block.get("Status", "TODO"),
                    success_criteria=block.get("Success Criteria", ""),
                    outcome=block.get("Outcome", ""),
                )
            )

        # Parse Backlog
        backlog_section = self._parse_section(raw, "Backlog")
        for block in self._parse_blocks(backlog_section, "Task"):
            state.backlog.append(
                BacklogTask(
                    task=block.get("Task", ""),
                    venture=block.get("Venture", ""),
                    owner=block.get("Owner", ""),
                    priority=block.get("Priority", "P2"),
                    notes=block.get("Notes", ""),
                )
            )

        # Parse standing decisions
        decisions_section = self._parse_subsection(raw, "Standing Decisions")
        if decisions_section:
            state.decisions = self._parse_bullet_list(decisions_section)

        # Parse constraints
        constraints_section = self._parse_subsection(raw, "Constraints")
        if constraints_section:
            state.constraints = self._parse_kv_lines(constraints_section)

        # Parse active connectors
        connectors_section = self._parse_subsection(raw, "Active Connectors")
        if connectors_section:
            state.active_connectors = [
                line.lstrip("- ").strip()
                for line in connectors_section.split("\n")
                if line.strip().startswith("- ")
            ]

        # Parse lessons
        lessons_section = self._parse_section(raw, "Lessons")
        if lessons_section and "*No lessons yet" not in lessons_section:
            for block in self._parse_blocks(lessons_section, "Lesson"):
                state.lessons.append(
                    Lesson(
                        lesson=block.get("Lesson", ""),
                        date=block.get("Date", ""),
                        context=block.get("Context", ""),
                        action=block.get("Action", ""),
                    )
                )

        return state

    # ─── Backup ──────────────────────────────────────────────────────

    def backup(self) -> Path:
        """Create a timestamped backup of current state."""
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        backup_path = self.backup_dir / f"CONTINUITY_{timestamp}.md"
        shutil.copy2(self.state_path, backup_path)
        return backup_path

    # ─── Write: Update Cycle ─────────────────────────────────────────

    def update_cycle(
        self,
        cycle_id: str,
        duration_minutes: float,
        tasks_attempted: int,
        tasks_completed: int,
        tasks_failed: int,
        actions: list[str],
        blockers: list[str],
        new_lessons: list[str],
        notes: list[str],
        mode: str = "Scheduled",
    ) -> None:
        """Update the Last Run section and append to History."""
        self.backup()

        raw = self.state_path.read_text(encoding="utf-8")
        timestamp = datetime.now(timezone.utc).isoformat()

        # Build actions with status tags
        actions_str = "\n".join(f"{i+1}. {a}" for i, a in enumerate(actions))
        blockers_str = (
            "\n".join(f"- {b}" for b in blockers) if blockers else "- None"
        )
        new_lessons_str = (
            "\n".join(f"- {l}" for l in new_lessons) if new_lessons else "- None"
        )
        notes_str = (
            "\n".join(f"- {n}" for n in notes) if notes else "- None"
        )

        last_run_content = f"""## Last Run

**Timestamp:** {timestamp}
**Cycle ID:** {cycle_id}
**Duration:** {duration_minutes:.1f} minutes
**Mode:** {mode}
**Tasks Attempted:** {tasks_attempted}
**Tasks Completed:** {tasks_completed}
**Tasks Failed:** {tasks_failed}

### Actions Taken
{actions_str}

### Blockers
{blockers_str}

### New Lessons
{new_lessons_str}

### Notes for Next Run
{notes_str}"""

        # Replace existing Last Run section
        last_run_pattern = re.compile(
            r"## Last Run.*?(?=\n## Lessons|\n## History|\Z)", re.DOTALL
        )
        if last_run_pattern.search(raw):
            raw = last_run_pattern.sub(last_run_content + "\n\n", raw)
        else:
            raw += f"\n\n{last_run_content}\n"

        # Append to history
        date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        actions_summary = ", ".join(a[:60] for a in actions[:3])
        lesson_summary = new_lessons[0][:60] if new_lessons else "None"
        history_entry = (
            f"\n### {date_str} (Cycle {cycle_id.split('-')[-1] if '-' in cycle_id else cycle_id})\n"
            f"- **Cycle:** {cycle_id}\n"
            f"- **Duration:** {duration_minutes:.1f}min\n"
            f"- **Result:** {tasks_completed}/{tasks_attempted} tasks completed"
            f"{f', {tasks_failed} failed' if tasks_failed else ''}\n"
            f"- **Actions:** {actions_summary}\n"
            f"- **Lesson:** {lesson_summary}\n"
        )

        history_marker = "## History"
        if history_marker in raw:
            idx = raw.index(history_marker) + len(history_marker)
            next_newline = raw.index("\n", idx)
            raw = raw[: next_newline + 1] + history_entry + raw[next_newline + 1:]
        else:
            raw += f"\n{history_marker}\n{history_entry}\n"

        self.state_path.write_text(raw, encoding="utf-8")

    # ─── Write: Append Lesson ────────────────────────────────────────

    def append_lesson(
        self,
        lesson: str,
        context: str,
        action: str,
    ) -> None:
        """Append a new lesson to the Lessons section."""
        raw = self.state_path.read_text(encoding="utf-8")
        date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        entry = (
            f"\n- **Lesson:** {lesson}\n"
            f"- **Date:** {date_str}\n"
            f"- **Context:** {context}\n"
            f"- **Action:** {action}\n"
        )

        # Replace placeholder if present
        raw = raw.replace(
            "*No lessons yet — will accumulate as cycles run.*",
            "",
        )

        lessons_marker = "## Lessons"
        if lessons_marker in raw:
            idx = raw.index(lessons_marker) + len(lessons_marker)
            next_newline = raw.index("\n", idx)
            raw = raw[: next_newline + 1] + entry + raw[next_newline + 1:]
        else:
            raw += f"\n{lessons_marker}\n{entry}\n"

        self.state_path.write_text(raw, encoding="utf-8")

    # ─── Write: Update Task Status ───────────────────────────────────

    def update_task_status(
        self,
        task_description: str,
        new_status: str,
        outcome: str = "",
    ) -> None:
        """Update the Status (and optionally Outcome) of a task in Active Tasks."""
        raw = self.state_path.read_text(encoding="utf-8")
        lines = raw.split("\n")
        in_target_block = False

        for i, line in enumerate(lines):
            # Detect start of the target task block
            if re.match(r"^- \*\*Task:\*\*", line) and task_description in line:
                in_target_block = True
                continue

            # Detect start of a different task block (end of target)
            if in_target_block and re.match(r"^- \*\*Task:\*\*", line):
                break

            if in_target_block:
                # Update Status
                status_match = re.match(r"^(- \*\*Status:\*\*\s*)(.*)", line)
                if status_match:
                    lines[i] = f"- **Status:** {new_status}"

                # Update Outcome
                if outcome:
                    outcome_match = re.match(r"^(- \*\*Outcome:\*\*\s*)(.*)", line)
                    if outcome_match:
                        lines[i] = f"- **Outcome:** {outcome}"

        self.state_path.write_text("\n".join(lines), encoding="utf-8")

    # ─── Queries ─────────────────────────────────────────────────────

    def get_top_priorities(self, n: int = 3) -> list[Priority]:
        """Get top N active tasks as Priority objects (backward compat)."""
        state = self.read()
        return state.priorities[:n]

    def get_active_tasks(self, n: int | None = None) -> list[SprintTask]:
        """Get active tasks (TODO or IN_PROGRESS)."""
        state = self.read()
        active = [t for t in state.tasks if t.status in ("TODO", "IN_PROGRESS")]
        return active[:n] if n else active

    def get_context_prompt(self) -> str:
        """Generate the full context prompt for the Core Agent."""
        state = self.read()

        # Format ventures
        ventures_text = "\n".join(f"- {v}" for v in state.ventures) or "- None"

        # Format active tasks with status
        tasks_text = ""
        for t in state.tasks:
            tasks_text += (
                f"- [{t.status}] {t.task}\n"
                f"  Venture: {t.venture} | Owner: {t.owner} | Deadline: {t.deadline}\n"
                f"  Success Criteria: {t.success_criteria}\n"
            )
            if t.outcome:
                tasks_text += f"  Outcome: {t.outcome}\n"
        tasks_text = tasks_text or "- No active tasks"

        # Format backlog
        backlog_text = "\n".join(
            f"- [{b.priority}] {b.task} ({b.venture}, owner: {b.owner})"
            for b in state.backlog
        ) or "- Empty"

        # Format decisions
        decisions_text = "\n".join(f"- {d}" for d in state.decisions) or "- None"

        # Format constraints
        constraints_text = "\n".join(
            f"- {k}: {v}" for k, v in state.constraints.items()
        ) or "- None"

        # Format connectors
        connectors_text = "\n".join(
            f"- {c}" for c in state.active_connectors
        ) or "- None"

        # Self-learning: format lessons
        lessons_text = ""
        if state.lessons:
            recent = state.lessons[-10:]
            lessons_text = (
                "LESSONS FROM PREVIOUS CYCLES (you MUST consider these):\n"
            )
            for l in recent:
                lessons_text += (
                    f"- [{l.date}] {l.lesson}\n"
                    f"  Context: {l.context}\n"
                    f"  Action: {l.action}\n"
                )

        return f"""You are the Continuity Agent — an autonomous business operations engine.
You work for {state.operator} at {state.organization}.

Current time: {datetime.now(timezone.utc).isoformat()}

MISSION:
{state.mission}

VENTURES:
{ventures_text}

ACTIVE TASKS:
{tasks_text}

BACKLOG:
{backlog_text}

STANDING DECISIONS:
{decisions_text}

CONSTRAINTS:
{constraints_text}

AVAILABLE CONNECTORS:
{connectors_text}

{lessons_text}

Based on this state:
1. Select 1-3 tasks from Active Tasks that are TODO or IN_PROGRESS
2. For each task, check whether connectors exist to execute it
3. Respect all decisions and constraints
4. Apply lessons learned — if a lesson says X doesn't work, don't attempt X
5. If a task requires human judgment, flag it — don't execute
6. If you identify a new lesson from this cycle, include it in new_lessons

Output format:
{{
  "cycle_id": "YYYY-MM-DD-HHMM",
  "reasoning": "Brief explanation referencing lessons and task priorities",
  "tasks": [
    {{
      "id": "task-001",
      "agent_type": "code|comms|campaign|sales|research|docs|ops|feedback",
      "action": "specific_action_name",
      "description": "What to do",
      "task_ref": "Exact task description from Active Tasks for status tracking",
      "connector": "github|email|telegram|filesystem|web_search",
      "estimated_minutes": 15,
      "priority_rank": 1,
      "success_criteria": "How to verify this is done"
    }}
  ],
  "blocked": [
    {{
      "description": "What's blocked",
      "reason": "Why",
      "action_needed": "human_review|connector_setup|dependency"
    }}
  ],
  "flags": ["Items needing human attention"],
  "new_lessons": [
    {{
      "lesson": "What was learned",
      "context": "What happened that produced this insight",
      "action": "What to do differently going forward"
    }}
  ]
}}
"""
