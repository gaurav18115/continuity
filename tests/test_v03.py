"""Tests for Continuity v0.3 — system maturity additions."""

import tempfile
from datetime import date, timedelta
from pathlib import Path

from continuity.state import StateManager


V03_MD = """# CONTINUITY.md (v0.3)

## Identity
**Operator:** Test User
**Mission:** Verify v0.3.

## This Week

> **Hard cap: 3 items.**

1. Ship release — `tracker:GH#1` — `since:2026-05-01`
2. Fix flaky test — `tracker:none` — `since:2026-05-03`
3.

## Active Tasks

- **Task:** Implement migrate command
- **Venture:** Continuity
- **Owner:** agent
- **Deadline:** 2026-05-10
- **Status:** TODO
- **Tracker:** GH#42
- **Last Verified:** 2026-05-01
- **Next Check:** 2026-05-08
- **Success Criteria:** Idempotent
- **Outcome:**

- **Task:** Stale task
- **Venture:** Continuity
- **Owner:** agent
- **Deadline:** None
- **Status:** TODO
- **Tracker:** none
- **Last Verified:** 2025-01-01
- **Next Check:** 2025-01-15
- **Success Criteria:** —
- **Outcome:**

## Backlog

## Blockers

> Items that have stalled.

- **Item:** Existing blocker
- **Since:** 2026-04-01
- **Why:** Waiting on vendor
- **Unblock:** Vendor confirms API access
- **Owner of unblock:** human

## Decisions Log

- (empty)

## Lessons

*No lessons yet.*

## Retro Log

*No retros yet.*

## History

*Empty.*
"""


V02_MD = """# CONTINUITY.md (v0.2 legacy)

## Identity
**Operator:** Legacy
**Mission:** Migrate me.

## Active Tasks

- **Task:** Old-shape task
- **Venture:** Legacy
- **Owner:** agent
- **Deadline:** 2026-06-01
- **Status:** TODO
- **Success Criteria:** Migrate works
- **Outcome:**

## Backlog

## Decisions & Constraints

### Standing Decisions
- Be careful

## Lessons

*No lessons yet.*

## Last Run

*No runs yet.*

## History

*Empty.*
"""


def _make(tmpdir, md):
    p = Path(tmpdir) / "CONTINUITY.md"
    p.write_text(md)
    return StateManager(state_path=str(p), backup_dir=str(Path(tmpdir) / "history"))


# ─── Parser tests ────────────────────────────────────────────────────


def test_parse_v03_task_fields():
    with tempfile.TemporaryDirectory() as tmp:
        sm = _make(tmp, V03_MD)
        state = sm.read()
        assert len(state.tasks) == 2
        t = state.tasks[0]
        assert t.tracker == "GH#42"
        assert t.last_verified == "2026-05-01"
        assert t.next_check == "2026-05-08"


def test_parse_this_week():
    with tempfile.TemporaryDirectory() as tmp:
        sm = _make(tmp, V03_MD)
        state = sm.read()
        assert len(state.this_week) == 2
        assert state.this_week[0].text == "Ship release"
        assert state.this_week[0].tracker == "GH#1"
        assert state.this_week[0].since == "2026-05-01"
        assert state.this_week[1].text == "Fix flaky test"


def test_parse_blockers():
    with tempfile.TemporaryDirectory() as tmp:
        sm = _make(tmp, V03_MD)
        state = sm.read()
        assert len(state.blockers) == 1
        assert state.blockers[0].item == "Existing blocker"
        assert state.blockers[0].owner_of_unblock == "human"


def test_v02_file_still_parses():
    """Backwards compat: v0.2 file with no v0.3 sections must not crash."""
    with tempfile.TemporaryDirectory() as tmp:
        sm = _make(tmp, V02_MD)
        state = sm.read()
        assert len(state.tasks) == 1
        assert state.tasks[0].tracker == ""
        assert state.tasks[0].last_verified == ""
        assert state.this_week == []
        assert state.blockers == []
        assert state.retros == []


# ─── Staleness check ─────────────────────────────────────────────────


def test_staleness_flags_old_tasks():
    with tempfile.TemporaryDirectory() as tmp:
        sm = _make(tmp, V03_MD)
        stale = sm.staleness_check(threshold_days=14)
        # The "Stale task" has last_verified 2025-01-01 — way >14d
        assert any(t.task == "Stale task" for t in stale)
        # The fresh task (2026-05-01) — depends on test date; skip strict assert


def test_staleness_skips_done_tasks():
    md = V03_MD.replace("- **Status:** TODO", "- **Status:** DONE", 1)
    with tempfile.TemporaryDirectory() as tmp:
        sm = _make(tmp, md)
        stale = sm.staleness_check(threshold_days=14)
        # First task now DONE → not flagged
        assert not any(t.task == "Implement migrate command" for t in stale)


# ─── Append blocker / retro ──────────────────────────────────────────


def test_append_blocker_idempotent():
    with tempfile.TemporaryDirectory() as tmp:
        sm = _make(tmp, V03_MD)
        sm.append_blocker(item="New blocker", why="Reason", unblock="Action", owner_of_unblock="agent")
        sm.append_blocker(item="New blocker", why="Reason", unblock="Action", owner_of_unblock="agent")
        state = sm.read()
        items = [b.item for b in state.blockers]
        assert items.count("New blocker") == 1


def test_append_retro_idempotent():
    with tempfile.TemporaryDirectory() as tmp:
        sm = _make(tmp, V03_MD)
        sm.append_retro(week="2026-W18", shipped=["A"], slipped=["B"], promote=["C"])
        sm.append_retro(week="2026-W18", shipped=["A"], slipped=["B"], promote=["C"])
        text = (Path(tmp) / "CONTINUITY.md").read_text()
        assert text.count("2026-W18 retro") == 1
        assert "*No retros yet.*" not in text


def test_append_retro_appears_in_state():
    with tempfile.TemporaryDirectory() as tmp:
        sm = _make(tmp, V03_MD)
        sm.append_retro(
            week="2026-W18",
            shipped=["Dashboard live", "Tests green"],
            slipped=["Docs lagging"],
            promote=["Use canary"],
        )
        state = sm.read()
        assert len(state.retros) == 1
        r = state.retros[0]
        assert r.week == "2026-W18"
        assert "Dashboard live" in r.shipped
        assert "Docs lagging" in r.slipped
        assert "Use canary" in r.promote


# ─── Migrate ─────────────────────────────────────────────────────────


def test_migrate_v02_to_v03():
    with tempfile.TemporaryDirectory() as tmp:
        sm = _make(tmp, V02_MD)
        added = sm.migrate_to_v03()
        assert added["## This Week"] is True
        assert added["## Blockers"] is True
        assert added["## Decisions Log"] is True
        assert added["## Retro Log"] is True

        text = (Path(tmp) / "CONTINUITY.md").read_text()
        assert "## This Week" in text
        assert "## Blockers" in text
        assert "## Decisions Log" in text
        assert "## Retro Log" in text
        # Task fields injected
        assert "**Tracker:** none" in text
        assert "**Last Verified:**" in text


def test_migrate_idempotent():
    with tempfile.TemporaryDirectory() as tmp:
        sm = _make(tmp, V02_MD)
        sm.migrate_to_v03()
        first = (Path(tmp) / "CONTINUITY.md").read_text()
        added2 = sm.migrate_to_v03()
        second = (Path(tmp) / "CONTINUITY.md").read_text()
        # Second run should not add sections
        assert all(v is False for k, v in added2.items() if k.startswith("## "))
        assert first == second


def test_migrate_preserves_existing_v03():
    with tempfile.TemporaryDirectory() as tmp:
        sm = _make(tmp, V03_MD)
        added = sm.migrate_to_v03()
        # All v0.3 sections already present → nothing added
        assert all(v is False for k, v in added.items() if k.startswith("## "))


# ─── Quarterly prune ─────────────────────────────────────────────────


def test_quarterly_prune_moves_old_history():
    """Old (>90 day) history entries move to archive."""
    today = date.today()
    old_date = (today - timedelta(days=120)).strftime("%Y-%m-%d")
    fresh_date = (today - timedelta(days=10)).strftime("%Y-%m-%d")
    md = (
        V03_MD.replace(
            "## History\n\n*Empty.*\n",
            f"## History\n\n### {old_date} (Cycle old)\n- **Cycle:** old\n- **Result:** 1/1\n\n### {fresh_date} (Cycle new)\n- **Cycle:** new\n- **Result:** 1/1\n",
        )
    )
    with tempfile.TemporaryDirectory() as tmp:
        sm = _make(tmp, md)
        result = sm.quarterly_prune(max_lines=200, age_days=90)
        text = (Path(tmp) / "CONTINUITY.md").read_text()
        assert old_date not in text  # moved
        assert fresh_date in text  # kept
        assert result["moved"] == 1
        archive_files = list((Path(tmp) / "archive").glob("CONTINUITY-*.md"))
        assert len(archive_files) == 1
        assert old_date in archive_files[0].read_text()


def test_quarterly_prune_no_op_when_all_fresh():
    today = date.today()
    fresh = (today - timedelta(days=10)).strftime("%Y-%m-%d")
    md = V03_MD.replace(
        "## History\n\n*Empty.*\n",
        f"## History\n\n### {fresh} (Cycle x)\n- **Cycle:** x\n- **Result:** 1/1\n",
    )
    with tempfile.TemporaryDirectory() as tmp:
        sm = _make(tmp, md)
        result = sm.quarterly_prune()
        assert result["moved"] == 0
        # No archive file created when nothing to move
        archive_dir = Path(tmp) / "archive"
        if archive_dir.exists():
            assert not list(archive_dir.glob("CONTINUITY-*.md"))


# ─── bump_last_verified ──────────────────────────────────────────────


def test_bump_last_verified():
    with tempfile.TemporaryDirectory() as tmp:
        sm = _make(tmp, V03_MD)
        sm.bump_last_verified("Implement migrate command", date_str="2026-05-07")
        state = sm.read()
        t = next(x for x in state.tasks if "migrate" in x.task)
        assert t.last_verified == "2026-05-07"


# ─── Context prompt v0.3 ─────────────────────────────────────────────


def test_context_prompt_surfaces_this_week():
    with tempfile.TemporaryDirectory() as tmp:
        sm = _make(tmp, V03_MD)
        prompt = sm.get_context_prompt()
        assert "THIS WEEK" in prompt
        assert "Ship release" in prompt
        # tracker info threads through
        assert "GH#42" in prompt or "GH#1" in prompt
