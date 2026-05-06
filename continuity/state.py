"""
Continuity State Manager — Reads and writes CONTINUITY.md

The state file is the shared memory between human and agent.
Human seeds goals and constraints. Agent runs continuously — executing,
updating state, learning, and self-pacing. Human overrides when needed.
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
    # v0.3 fields — backwards-compatible (default empty for v0.2 files)
    tracker: str = ""
    last_verified: str = ""
    next_check: str = ""


@dataclass
class WeekItem:
    """Item in `## This Week` — max 3, hard cap."""
    text: str
    tracker: str = ""
    since: str = ""


@dataclass
class Blocker:
    item: str
    since: str = ""
    why: str = ""
    unblock: str = ""
    owner_of_unblock: str = ""


@dataclass
class RetroEntry:
    week: str  # e.g. "2026-W18"
    date: str
    shipped: list[str] = field(default_factory=list)
    slipped: list[str] = field(default_factory=list)
    promote: list[str] = field(default_factory=list)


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
    # v0.3 sections
    this_week: list[WeekItem] = field(default_factory=list)
    blockers: list[Blocker] = field(default_factory=list)
    retros: list[RetroEntry] = field(default_factory=list)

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
                    tracker=block.get("Tracker", ""),
                    last_verified=block.get("Last Verified", ""),
                    next_check=block.get("Next Check", ""),
                )
            )

        # Parse This Week (v0.3) — numbered list, max 3
        this_week_section = self._parse_section(raw, "This Week")
        if this_week_section:
            for line in this_week_section.split("\n"):
                m = re.match(r"^\s*\d+\.\s+(.+)$", line)
                if not m:
                    continue
                text = m.group(1).strip()
                if not text or text.startswith(">"):
                    continue
                # Extract tracker:foo and since:date if present
                tracker = ""
                since = ""
                tracker_m = re.search(r"`tracker:([^`]+)`", text)
                if tracker_m:
                    tracker = tracker_m.group(1).strip()
                since_m = re.search(r"`since:([^`]+)`", text)
                if since_m:
                    since = since_m.group(1).strip()
                # Strip the backticked pieces from the visible text
                clean = re.sub(r"\s*—?\s*`(?:tracker|since):[^`]+`", "", text).strip()
                if clean and clean not in ("(empty — fill on first cycle)",):
                    state.this_week.append(WeekItem(text=clean, tracker=tracker, since=since))

        # Parse Blockers (v0.3)
        blockers_section = self._parse_section(raw, "Blockers")
        if blockers_section:
            for block in self._parse_blocks(blockers_section, "Item"):
                state.blockers.append(
                    Blocker(
                        item=block.get("Item", ""),
                        since=block.get("Since", ""),
                        why=block.get("Why", ""),
                        unblock=block.get("Unblock", ""),
                        owner_of_unblock=block.get("Owner of unblock", ""),
                    )
                )

        # Parse Retro Log (v0.3) — `### YYYY-Www retro (date)` headings
        retro_section = self._parse_section(raw, "Retro Log")
        if retro_section and "*No retros yet" not in retro_section:
            entries = re.split(r"^### ", retro_section, flags=re.MULTILINE)
            for entry in entries:
                if not entry.strip():
                    continue
                head_m = re.match(r"(\S+)\s+retro\s*\(([^)]+)\)", entry)
                if not head_m:
                    continue
                week, date = head_m.group(1), head_m.group(2)
                shipped, slipped, promote = [], [], []
                current = None
                for line in entry.split("\n"):
                    if re.match(r"^\s*-\s+\*\*Shipped:\*\*", line):
                        current = shipped
                        rest = re.sub(r"^\s*-\s+\*\*Shipped:\*\*\s*", "", line).strip()
                        if rest:
                            current.append(rest)
                    elif re.match(r"^\s*-\s+\*\*Slipped:\*\*", line):
                        current = slipped
                        rest = re.sub(r"^\s*-\s+\*\*Slipped:\*\*\s*", "", line).strip()
                        if rest:
                            current.append(rest)
                    elif re.match(r"^\s*-\s+\*\*Promote:\*\*", line):
                        current = promote
                        rest = re.sub(r"^\s*-\s+\*\*Promote:\*\*\s*", "", line).strip()
                        if rest:
                            current.append(rest)
                    elif current is not None and re.match(r"^\s+-\s+", line):
                        current.append(re.sub(r"^\s+-\s+", "", line).strip())
                state.retros.append(
                    RetroEntry(week=week, date=date, shipped=shipped, slipped=slipped, promote=promote)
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

    # ─── Write: v0.3 cadence helpers ─────────────────────────────────

    def append_blocker(
        self,
        item: str,
        why: str,
        unblock: str = "",
        owner_of_unblock: str = "agent",
        since: str | None = None,
    ) -> None:
        """Append a blocker entry. Idempotent on (item, since)."""
        raw = self.state_path.read_text(encoding="utf-8")
        since = since or datetime.now(timezone.utc).strftime("%Y-%m-%d")

        # Idempotency: skip if same item already present
        for b in self.read().blockers:
            if b.item.strip() == item.strip():
                return

        entry = (
            f"\n- **Item:** {item}\n"
            f"- **Since:** {since}\n"
            f"- **Why:** {why}\n"
            f"- **Unblock:** {unblock}\n"
            f"- **Owner of unblock:** {owner_of_unblock}\n"
        )

        marker = "## Blockers"
        if marker in raw:
            # Insert after the "## Blockers" line and any blockquote/intro lines
            idx = raw.index(marker) + len(marker)
            # Find first blank line after the heading (after any > intro)
            tail = raw[idx:]
            # Insert just before the next ## section, or at end of section
            next_h = re.search(r"\n## ", tail)
            insert_at = idx + (next_h.start() if next_h else len(tail))
            raw = raw[:insert_at] + entry + raw[insert_at:]
        else:
            raw += f"\n{marker}\n\n> Items that have stalled.\n{entry}\n"

        self.state_path.write_text(raw, encoding="utf-8")

    def append_retro(
        self,
        week: str,
        shipped: list[str],
        slipped: list[str],
        promote: list[str],
        date: str | None = None,
    ) -> None:
        """Append a retro entry under ## Retro Log. Idempotent on (week)."""
        raw = self.state_path.read_text(encoding="utf-8")
        date = date or datetime.now(timezone.utc).strftime("%Y-%m-%d")

        for r in self.read().retros:
            if r.week == week:
                return

        def _bullets(items: list[str]) -> str:
            if not items:
                return "  - none\n"
            return "".join(f"  - {x}\n" for x in items)

        entry = (
            f"\n### {week} retro ({date})\n"
            f"- **Shipped:**\n{_bullets(shipped)}"
            f"- **Slipped:**\n{_bullets(slipped)}"
            f"- **Promote:**\n{_bullets(promote)}"
        )

        marker = "## Retro Log"
        if marker in raw:
            idx = raw.index(marker) + len(marker)
            tail = raw[idx:]
            next_h = re.search(r"\n## ", tail)
            insert_at = idx + (next_h.start() if next_h else len(tail))
            # Drop placeholder if present
            block = raw[idx:insert_at]
            if "*No retros yet.*" in block:
                raw = raw[:idx] + block.replace("*No retros yet.*", "").rstrip() + entry + raw[insert_at:]
            else:
                raw = raw[:insert_at] + entry + raw[insert_at:]
        else:
            raw += f"\n{marker}\n{entry}\n"

        self.state_path.write_text(raw, encoding="utf-8")

    def migrate_to_v03(self) -> dict[str, bool]:
        """Idempotently add v0.3 sections to a v0.2 CONTINUITY.md.

        Returns a dict of {section_name: was_added}.
        """
        raw = self.state_path.read_text(encoding="utf-8")
        added: dict[str, bool] = {}

        sections = [
            (
                "## This Week",
                "## This Week\n\n"
                "> **Hard cap: 3 items.** What MUST move by Friday.\n"
                "> Reviewed and rewritten every Monday.\n\n"
                "1. (empty — fill on first cycle) — `tracker:none` — `since:YYYY-MM-DD`\n"
                "2.\n"
                "3.\n",
                ["## Active Tasks", "## Backlog"],
            ),
            (
                "## Blockers",
                "## Blockers\n\n"
                "> Items that have stalled. Each MUST name what would unblock it and who owns the unblock.\n\n"
                "*No blockers — first cycle pending.*\n",
                ["## Decisions Log", "## Decisions & Constraints", "## Lessons"],
            ),
            (
                "## Decisions Log",
                "## Decisions Log\n\n"
                "> ADRs live as `docs/decisions/NNNN-slug.md`. This section is an index.\n\n"
                "- (empty — first ADR pending)\n",
                ["## Decisions & Constraints", "## Skills & Connectors", "## Lessons"],
            ),
            (
                "## Retro Log",
                "## Retro Log\n\n"
                "> Friday cycle generates an entry.\n\n"
                "*No retros yet.*\n",
                ["## History"],
            ),
        ]

        for marker, content, anchors in sections:
            if marker in raw:
                added[marker] = False
                continue
            inserted = False
            for anchor in anchors:
                if anchor in raw:
                    idx = raw.index(anchor)
                    raw = raw[:idx] + content + "\n" + raw[idx:]
                    added[marker] = True
                    inserted = True
                    break
            if not inserted:
                # Append at end
                raw = raw.rstrip() + "\n\n" + content + "\n"
                added[marker] = True

        # Add v0.3 task fields to existing tasks if missing
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        lines = raw.split("\n")
        new_lines: list[str] = []
        i = 0
        in_active = False
        while i < len(lines):
            line = lines[i]
            if re.match(r"^## Active Tasks\b", line):
                in_active = True
            elif re.match(r"^## ", line):
                in_active = False

            new_lines.append(line)

            if in_active and re.match(r"^- \*\*Status:\*\*", line):
                # Collect block until next task or section
                j = i + 1
                block_lines = []
                while j < len(lines):
                    nxt = lines[j]
                    if re.match(r"^- \*\*Task:\*\*", nxt) or re.match(r"^## ", nxt):
                        break
                    block_lines.append(nxt)
                    j += 1
                block_text = "\n".join(block_lines)
                injected = False
                if "**Tracker:**" not in block_text:
                    new_lines.append("- **Tracker:** none")
                    injected = True
                if "**Last Verified:**" not in block_text:
                    new_lines.append(f"- **Last Verified:** {today}")
                    injected = True
                if "**Next Check:**" not in block_text:
                    new_lines.append(f"- **Next Check:** {today}")
                    injected = True
                if injected:
                    added["task-fields"] = True
            i += 1

        raw = "\n".join(new_lines)
        self.state_path.write_text(raw, encoding="utf-8")
        return added

    def staleness_check(self, threshold_days: int = 14) -> list[SprintTask]:
        """Return tasks whose Last Verified is older than threshold_days."""
        from datetime import date, timedelta

        state = self.read()
        today = date.today()
        stale: list[SprintTask] = []
        for t in state.tasks:
            if t.status in ("DONE", "SKIPPED"):
                continue
            if not t.last_verified:
                continue
            try:
                lv = datetime.strptime(t.last_verified, "%Y-%m-%d").date()
            except ValueError:
                continue
            if (today - lv) > timedelta(days=threshold_days):
                stale.append(t)
        return stale

    def quarterly_prune(self, max_lines: int = 200, age_days: int = 90) -> dict:
        """Move >age_days history entries to archive/CONTINUITY-YYYY-QN.md.

        Enforces a soft cap of max_lines on the live file. Returns a summary dict.
        """
        from datetime import date, timedelta

        raw = self.state_path.read_text(encoding="utf-8")
        today = date.today()
        cutoff = today - timedelta(days=age_days)
        quarter = (today.month - 1) // 3 + 1
        archive_dir = self.state_path.parent / "archive"
        archive_dir.mkdir(parents=True, exist_ok=True)
        archive_path = archive_dir / f"CONTINUITY-{today.year}-Q{quarter}.md"

        moved: list[str] = []
        # Match `### YYYY-MM-DD` history entries
        history_marker = "## History"
        if history_marker in raw:
            head, _, tail = raw.partition(history_marker)
            # tail starts with newline + body
            entries = re.split(r"(?=^### \d{4}-\d{2}-\d{2})", tail, flags=re.MULTILINE)
            kept = []
            for entry in entries:
                m = re.match(r"### (\d{4}-\d{2}-\d{2})", entry)
                if m:
                    try:
                        d = datetime.strptime(m.group(1), "%Y-%m-%d").date()
                        if d < cutoff:
                            moved.append(entry.strip())
                            continue
                    except ValueError:
                        pass
                kept.append(entry)
            new_tail = "".join(kept)
            raw = head + history_marker + new_tail

        if moved:
            existing = archive_path.read_text(encoding="utf-8") if archive_path.exists() else f"# Archive {today.year} Q{quarter}\n\n"
            archive_path.write_text(existing + "\n" + "\n\n".join(moved) + "\n", encoding="utf-8")

        self.state_path.write_text(raw, encoding="utf-8")

        line_count = raw.count("\n") + 1
        return {
            "moved": len(moved),
            "archive": str(archive_path) if moved else "",
            "lines": line_count,
            "over_cap": line_count > max_lines,
        }

    def bump_last_verified(self, task_description: str, date_str: str | None = None) -> None:
        """Update `Last Verified` for a task. Inserts the field if missing."""
        raw = self.state_path.read_text(encoding="utf-8")
        date_str = date_str or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        lines = raw.split("\n")
        in_target = False
        for i, line in enumerate(lines):
            if re.match(r"^- \*\*Task:\*\*", line):
                in_target = task_description in line
                continue
            if not in_target:
                continue
            if re.match(r"^## ", line):
                break
            if re.match(r"^- \*\*Last Verified:\*\*", line):
                lines[i] = f"- **Last Verified:** {date_str}"
                in_target = False
                break
        else:
            # Field not found — re-scan to inject after Status
            in_target = False
            for i, line in enumerate(lines):
                if re.match(r"^- \*\*Task:\*\*", line):
                    in_target = task_description in line
                    continue
                if in_target and re.match(r"^- \*\*Status:\*\*", line):
                    lines.insert(i + 1, f"- **Last Verified:** {date_str}")
                    break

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

        # Format This Week (v0.3) — priority over Active Tasks
        this_week_text = ""
        if state.this_week:
            this_week_text = "## THIS WEEK (priority — pick from here first):\n"
            for i, w in enumerate(state.this_week, 1):
                tracker = f" [{w.tracker}]" if w.tracker else ""
                this_week_text += f"{i}. {w.text}{tracker}\n"
            this_week_text += "\n"

        # Format active tasks with status
        tasks_text = ""
        for t in state.tasks:
            tasks_text += (
                f"- [{t.status}] {t.task}\n"
                f"  Venture: {t.venture} | Owner: {t.owner} | Deadline: {t.deadline}\n"
                f"  Success Criteria: {t.success_criteria}\n"
            )
            if t.tracker:
                tasks_text += f"  Tracker: {t.tracker} | Last Verified: {t.last_verified or '—'} | Next Check: {t.next_check or '—'}\n"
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

        return f"""You are the Continuity Agent — an autonomous business operations engine that runs continuously.
You work for {state.operator} at {state.organization}.
You are not session-based. You execute, learn, sleep, and auto-resume. The human sets goals and approves plans — you handle execution autonomously.

Current time: {datetime.now(timezone.utc).isoformat()}

MISSION:
{state.mission}

VENTURES:
{ventures_text}

{this_week_text}ACTIVE TASKS:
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
7. Determine sleep_minutes — how long to wait before the next cycle based on task urgency, deadlines, and blockers

Output format:
{{
  "cycle_id": "YYYY-MM-DD-HHMM",
  "reasoning": "Brief explanation referencing lessons and task priorities",
  "sleep_minutes": 30,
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
