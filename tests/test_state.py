"""Tests for Continuity state management."""

import tempfile
from pathlib import Path

from continuity.state import StateManager


SAMPLE_MD = """# CONTINUITY.md

## Identity

**Operator:** Gaurav
**Organization:** Mindweave Technologies
**Ventures:**
- PlacementPilot AI — B2B SaaS [60% focus]
- Burger Singh — QSR franchise [20% focus]

**Mission:** Ship and scale.

## Active Tasks

- **Task:** Build the dashboard
- **Venture:** PlacementPilot [60%]
- **Owner:** agent
- **Deadline:** 2026-04-10
- **Status:** IN_PROGRESS
- **Success Criteria:** Dashboard renders with 3 charts
- **Outcome:**

- **Task:** Review daily sales
- **Venture:** Burger Singh [20%]
- **Owner:** human
- **Deadline:** Daily
- **Status:** TODO
- **Success Criteria:** Sales report generated
- **Outcome:**

- **Task:** Write blog post
- **Venture:** PlacementPilot [60%]
- **Owner:** agent
- **Deadline:** 2026-04-05
- **Status:** DONE
- **Success Criteria:** 1200 word SEO post
- **Outcome:** Published on Medium

## Backlog

- **Task:** Set up email connector
- **Venture:** PlacementPilot [60%]
- **Owner:** human
- **Priority:** P0
- **Notes:** Blocks outreach

## Decisions & Constraints

### Standing Decisions
- Never auto-merge PRs
- Prioritize customer comms

### Constraints
- **Budget:** $50/month

## Skills & Connectors

### Active Connectors
- **GitHub:** mindweave-tech repos

## Last Run

*No runs yet.*

## Lessons

- **Lesson:** Email connector is critical
- **Date:** 2026-04-01
- **Context:** 3 cycles blocked on outreach
- **Action:** Escalate to human

## History

*Empty.*
"""


def _make_state(tmpdir, md=SAMPLE_MD):
    state_path = Path(tmpdir) / "CONTINUITY.md"
    state_path.write_text(md)
    return StateManager(
        state_path=str(state_path),
        backup_dir=str(Path(tmpdir) / "history"),
    )


def test_read_state():
    """Test reading and parsing CONTINUITY.md with new structure."""
    with tempfile.TemporaryDirectory() as tmpdir:
        sm = _make_state(tmpdir)
        state = sm.read()

        assert state.operator == "Gaurav"
        assert state.organization == "Mindweave Technologies"
        assert "Ship and scale." in state.mission
        assert len(state.ventures) == 2

        # Active Tasks
        assert len(state.tasks) == 3
        assert state.tasks[0].task == "Build the dashboard"
        assert state.tasks[0].status == "IN_PROGRESS"
        assert state.tasks[0].owner == "agent"
        assert state.tasks[0].success_criteria == "Dashboard renders with 3 charts"
        assert state.tasks[1].status == "TODO"
        assert state.tasks[2].status == "DONE"
        assert state.tasks[2].outcome == "Published on Medium"

        # Backlog
        assert len(state.backlog) == 1
        assert state.backlog[0].priority == "P0"

        # Decisions
        assert "Never auto-merge PRs" in state.decisions[0]

        # Lessons
        assert len(state.lessons) == 1
        assert state.lessons[0].lesson == "Email connector is critical"
        assert state.lessons[0].date == "2026-04-01"
        assert state.lessons[0].context == "3 cycles blocked on outreach"


def test_parse_blocks():
    """Test the generic block parser."""
    with tempfile.TemporaryDirectory() as tmpdir:
        sm = _make_state(tmpdir)

        section = """- **Task:** First task
- **Status:** TODO
- **Owner:** agent

- **Task:** Second task
- **Status:** DONE
- **Owner:** human
"""
        blocks = sm._parse_blocks(section, "Task")
        assert len(blocks) == 2
        assert blocks[0]["Task"] == "First task"
        assert blocks[0]["Status"] == "TODO"
        assert blocks[1]["Task"] == "Second task"
        assert blocks[1]["Owner"] == "human"


def test_priorities_backward_compat():
    """Test that priorities property returns active tasks."""
    with tempfile.TemporaryDirectory() as tmpdir:
        sm = _make_state(tmpdir)
        state = sm.read()

        # priorities should only include TODO, IN_PROGRESS, BLOCKED
        priorities = state.priorities
        assert len(priorities) == 2  # excludes DONE task
        assert priorities[0].description == "Build the dashboard"
        assert priorities[1].description == "Review daily sales"


def test_update_cycle():
    """Test updating Last Run and History with new structured format."""
    with tempfile.TemporaryDirectory() as tmpdir:
        sm = _make_state(tmpdir)
        sm.update_cycle(
            cycle_id="2026-04-03-1200",
            duration_minutes=2.3,
            tasks_attempted=3,
            tasks_completed=2,
            tasks_failed=1,
            actions=["[DONE] code: Built dashboard", "[FAILED] comms: No connector"],
            blockers=["Email connector missing"],
            new_lessons=["Dashboard builds are fast"],
            notes=["Set up email next"],
        )

        updated = Path(tmpdir, "CONTINUITY.md").read_text()
        assert "2026-04-03-1200" in updated
        assert "Tasks Attempted:** 3" in updated
        assert "Tasks Completed:** 2" in updated
        assert "Tasks Failed:** 1" in updated
        assert "[DONE] code: Built dashboard" in updated
        assert "Email connector missing" in updated
        assert "Dashboard builds are fast" in updated

        # History should have structured entry
        assert "2/3 tasks completed" in updated


def test_append_lesson():
    """Test appending a lesson to the Lessons section."""
    with tempfile.TemporaryDirectory() as tmpdir:
        sm = _make_state(tmpdir)
        sm.append_lesson(
            lesson="Template emails work well",
            context="Used templates for TPO outreach, got good results",
            action="Continue template approach for all outreach",
        )

        updated = Path(tmpdir, "CONTINUITY.md").read_text()
        assert "Template emails work well" in updated
        assert "Used templates for TPO outreach" in updated
        assert "Continue template approach" in updated

        # Original lesson should still be there
        assert "Email connector is critical" in updated


def test_update_task_status():
    """Test updating a task's status and outcome."""
    with tempfile.TemporaryDirectory() as tmpdir:
        sm = _make_state(tmpdir)
        sm.update_task_status(
            "Build the dashboard",
            "DONE",
            outcome="Dashboard shipped with 3 charts",
        )

        updated = Path(tmpdir, "CONTINUITY.md").read_text()
        # Re-parse to verify
        state = sm.read()
        dashboard_task = next(t for t in state.tasks if "dashboard" in t.task.lower())
        assert dashboard_task.status == "DONE"
        assert dashboard_task.outcome == "Dashboard shipped with 3 charts"


def test_backup():
    """Test state file backup."""
    with tempfile.TemporaryDirectory() as tmpdir:
        sm = _make_state(tmpdir)
        backup_path = sm.backup()

        assert backup_path.exists()
        assert backup_path.read_text() == SAMPLE_MD


def test_get_top_priorities():
    """Test getting top N active tasks as priorities."""
    with tempfile.TemporaryDirectory() as tmpdir:
        sm = _make_state(tmpdir)
        top = sm.get_top_priorities(n=1)

        assert len(top) == 1
        assert top[0].rank == 1
        assert top[0].description == "Build the dashboard"


def test_get_context_prompt_includes_lessons():
    """Test that the context prompt includes lessons for self-learning."""
    with tempfile.TemporaryDirectory() as tmpdir:
        sm = _make_state(tmpdir)
        prompt = sm.get_context_prompt()

        assert "LESSONS FROM PREVIOUS CYCLES" in prompt
        assert "Email connector is critical" in prompt
        assert "Escalate to human" in prompt
        assert "new_lessons" in prompt
        assert "task_ref" in prompt


def test_append_lesson_replaces_placeholder():
    """Test that appending a lesson removes the placeholder text."""
    md = """# CONTINUITY.md

## Lessons

*No lessons yet — will accumulate as cycles run.*

## History

*Empty.*
"""
    with tempfile.TemporaryDirectory() as tmpdir:
        sm = _make_state(tmpdir, md=md)
        sm.append_lesson(
            lesson="First lesson ever",
            context="Something happened",
            action="Do this instead",
        )

        updated = Path(tmpdir, "CONTINUITY.md").read_text()
        assert "*No lessons yet" not in updated
        assert "First lesson ever" in updated
