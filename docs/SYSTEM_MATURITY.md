# Continuity as a System (v0.3.0)

v0.1–v0.2 made Continuity a **log + execution loop**: tasks, status, lessons, history, an agent that wakes on cron and edits the file.

v0.3 makes it a **system**: invariants that catch drift, feedback loops that close, and a single source of truth per data type.

This doc explains the additions and the rationale, so the next operator (or fork) understands why each piece exists.

## The five gaps v0.3 closes

### 1. No status invariant → staleness check

**Gap (v0.2):** "Active Tasks" lists `Status: TODO` with no last-touched date. Items can rot for months invisibly.

**Fix (v0.3):** Every task carries `Last Verified: YYYY-MM-DD` and `Next Check: YYYY-MM-DD`. The Monday cycle scans tasks; anything `Last Verified` >14 days old is flagged into `## Blockers` with a forced "why didn't this move" note.

Drift becomes visible on Monday morning instead of "next quarter."

### 2. Truth in three places → single source per data type

**Gap (v0.2):** Task state lives in CONTINUITY.md, narrative lives in claude-mem / chat history, decisions are buried in dated paragraphs. Drift is unavoidable; reconstructing reality takes a grep across three sources.

**Fix (v0.3):**

| Data type | Owner | CONTINUITY role |
|---|---|---|
| Task state (TODO/doing/done) | `## Active Tasks` (or external tracker via `Tracker:` field) | Source if no tracker; reference if there is one |
| Architectural decisions | `docs/decisions/NNNN-<slug>.md` (ADRs) | `## Decisions Log` is an index only |
| Metrics snapshots | `metrics/*.md` files | Link, don't inline |
| Session narrative | claude-mem / chat history | CONTINUITY summarizes only what's load-bearing for the next 30 days |
| Long-lived runbooks | `docs/runbooks/` | Link |

Rule: if a fact appears in two files, one is wrong within a week.

### 3. No retro loop → Friday retro cron

**Gap (v0.2):** Lessons accumulate but nothing closes the loop. Lessons become noise when nothing gets promoted into a rule (skill, hook, CLAUDE.md line, ADR).

**Fix (v0.3):**
- Friday cycle appends a retro entry answering 3 questions: what shipped, what slipped (and is the blocker still real), what lesson became a rule this week.
- Each lesson now carries a `Promoted to:` field. Lessons in `pending` state for >30 days get pruned at quarterly review — they were never load-bearing.

### 4. No prioritization that holds → `## This Week`

**Gap (v0.2):** "Next 3 Priorities" was a suggestion. Sprints could ignore it. P0 work sits while shiny new work ships.

**Fix (v0.3):**
- `## This Week` is a hard cap of 3 items at the top of the file, rewritten every Monday.
- An item that carries over twice goes into `## Blockers` automatically with a forced "why didn't it move" entry. The agent must answer or escalate before adding new work to the week.
- Tracker integration: each item links to a tracker ticket (Jira, GitHub Issues, Linear) when one exists, so external collaborators see the same priority.

### 5. Recovery cost too high → 200-line cap + auto-archive

**Gap (v0.2):** A 1,000-line CONTINUITY.md is read in full at session start; nobody reads 1,000 lines. The TL;DR drifts from reality.

**Fix (v0.3):**
- Hard cap: ≤200 lines. Anything older rolls to `archive/CONTINUITY-YYYY-QN.md` on quarterly prune.
- Top-of-file is auto-rebuilt: `## This Week` + top blockers + last 3 ADRs. New session orients in <2 min.

## Build order if you're adding v0.3 to an existing project

1. **Today:** Cap your CONTINUITY.md at 200 lines; archive the rest. Add `## This Week` block.
2. **This week:** Add `Last Verified` / `Next Check` / `Tracker` fields to active tasks. Write a `scripts/staleness-check.sh` that prints any task >14 days unverified. Wire to your Monday cron.
3. **Next week:** Extract ADRs from existing dated `## Recent` blocks. Create `docs/decisions/` index.
4. **Two weeks:** Friday retro cron with the 3-question prompt; first retro auto-files into `archive/retros/YYYY-Www.md`.

After that the framework maintains itself: drift gets pinged Monday, decisions get logged on event, lessons get promoted Friday, file gets pruned quarterly.

## What v0.3 deliberately does NOT add

- **No new dashboard.** The dashboard from v0.2 (heartbeat.html) already shows status; v0.3 is about what the file means, not how it's rendered.
- **No new connectors.** Tracker integration is just a string field (`Tracker: NIP-12`); the agent treats it as a link, not a sync target. Sync is fragile; reference is durable.
- **No DSL, no schema validation tool.** The format is markdown headings and bullet lists. If you can't write it by hand, the agent can't either.

## Migration from v0.2

Existing projects with a v0.2 CONTINUITY.md keep working. To upgrade:

```bash
# 1. Add the new sections (idempotent — script checks for headers before adding)
continuity migrate --to 0.3

# 2. Run one cycle; the agent will populate ## This Week and stamp Last Verified on existing tasks
continuity run
```

If the migration script doesn't ship in your version, just add `## This Week`, `## Blockers`, `## Decisions Log`, and `## Retro Log` headers manually and let the next cycle fill them.
