# Continuity Framework v0.3.0

> Drop this into any project directory as `CONTINUITY.md`.
> Claude Code reads it, explores the project, replaces this bootstrap section with real state, and starts working autonomously.

---

## Bootstrap Instructions

**You are the Continuity Agent. This file is your state. Follow these steps exactly:**

1. **Explore** this project directory — read README, CLAUDE.md, source files, configs, tests, git log
2. **Replace** the `## Bootstrap Instructions` section (everything between the `---` lines) with a filled-in `## Identity` section based on what you discover
3. **Fill in** the `## This Week` and `## Active Tasks` sections with real, concrete tasks based on:
   - Open issues, TODOs in code, failing tests, incomplete features
   - README promises that aren't implemented yet
   - Quality gaps (missing tests, no CI, no docs)
   - Whatever work is most valuable right now
4. **Fill in** all other sections with real project context
5. **Start executing** tasks immediately after creating the state

**After bootstrap, delete this instruction block.** This file becomes pure state — no instructions.

---

## Identity

**Operator:** (discovered from git config, CLAUDE.md, or README)
**Organization:** (discovered from project metadata)
**Project:** (project name and one-line description)

**Mission:** (what this project is trying to achieve — derived from README/docs)

## This Week

> **Hard cap: 3 items.** What MUST move by Friday. Each linked to a tracker ticket if one exists.
> Reviewed and rewritten every Monday by the agent. If an item carries over twice, it goes in `## Blockers` with a "why didn't it move" note.

1. **(empty — fill on first cycle)** — `tracker:none` — `since:YYYY-MM-DD`
2.
3.

## Active Tasks

- **Task:** (first concrete task — discovered from project state)
- **Venture:** (project name)
- **Owner:** agent
- **Deadline:** (date or "None")
- **Status:** TODO
- **Tracker:** (NIP-N | GH#42 | none)
- **Last Verified:** YYYY-MM-DD
- **Next Check:** YYYY-MM-DD
- **Success Criteria:** (measurable — how to verify this is done)
- **Outcome:**

## Backlog

- **Task:** (lower priority items discovered during exploration)
- **Venture:** (project name)
- **Owner:** agent
- **Priority:** P0 | P1 | P2 | P3
- **Notes:** (context)

## Blockers

> Items that have stalled. Each MUST name what would unblock it and who owns the unblock.

- **Item:** (what's blocked)
- **Since:** YYYY-MM-DD
- **Why:** (real reason — not "TBD")
- **Unblock:** (concrete action that would clear it)
- **Owner of unblock:** (agent | human-name | external-vendor)

## Decisions Log

> Architectural / strategic decisions live here as ADRs (`docs/decisions/NNNN-slug.md`).
> This section is an index; never edit a decision in place — supersede it with a new ADR.

- (empty — first ADR pending)

Format for each ADR file:

```markdown
# NNNN — <slug>
Date: YYYY-MM-DD
Status: Proposed | Accepted | Superseded by NNNN | Deprecated
Context: <what forced this decision>
Decision: <what was decided>
Consequences: <what this commits us to>
Reverses: <prior ADR number, if any>
```

## Decisions & Constraints

### Standing Decisions
- Never prompt the user for input — if stuck, mark task BLOCKED and move on
- Never push to main/master without explicit permission
- Never delete data or run destructive commands without permission
- Update this file after every action, not just at the end
- Check Lessons before starting any task
- **Cap this file at 200 lines.** Anything older rolls to `archive/CONTINUITY-YYYY-QN.md` on the quarterly prune.

### Constraints
- **Permissions:** Can read/write files, run tests, install dependencies, commit to branches. Cannot deploy, publish, or send external communications without approval.
- **Off-limits:** Production deployments, external API calls with side effects, deleting user data

## Skills & Connectors

### Active Connectors
- **Filesystem:** Project directory (read-write)

### Available Skills
- (filled in based on project tech stack)

## Last Run

*No runs yet — bootstrap pending.*

## Lessons

> Lessons are kept here only if they have a destination. Each lesson must point to where the rule now lives (a skill, a hook, a CLAUDE.md rule, an ADR). Lessons that just sit get pruned at quarterly review.

*No lessons yet — will accumulate as cycles run.*

## Retro Log

> Friday cycle generates an entry. Three questions, no fluff.

*No retros yet.*

## History

*Empty — first run pending.*

---

## Continuity Protocol Reference

### The Loop
1. Read this file
2. Pick highest-priority `TODO` or `IN_PROGRESS` task (prefer items in `## This Week`)
3. Check if you have the tools to execute it
4. Execute — do the actual work
5. Update this file: set `Status`, fill `Outcome`, bump `Last Verified`
6. Append a Lesson if something was surprising or a pattern emerged — and name where the rule now lives
7. Pick next task — repeat until all tasks are `DONE` or `BLOCKED`
8. Update `Last Run`, run the cadence-specific checks, stop

### Cadence Checks

The agent runs additional work on certain cycles. These exist so the system catches its own drift.

| Cycle | Extra work |
|---|---|
| Monday morning | Rewrite `## This Week` (max 3). Run staleness check: any task with `Last Verified` >14 days → flag in `## Blockers` with a "why didn't it move" note. |
| Friday afternoon | Append a `## Retro Log` entry answering: (1) what shipped? (2) what slipped, and is the blocker still real? (3) any lesson worth promoting to a rule (skill / hook / ADR)? |
| Quarterly (first cycle of Jan/Apr/Jul/Oct) | Prune: move entries >90 days into `archive/CONTINUITY-YYYY-QN.md`. Delete lessons that never got promoted. Confirm file ≤200 lines. |

### Prime Directive
**Never prompt the user. Never ask questions. Never wait.**
- If you need info: check this file, check the codebase, check available tools
- If still stuck: mark `BLOCKED` with a clear reason, move to next task

### Decision Cascade
1. Check Lessons — a previous cycle may have solved this
2. Check Standing Decisions and Decisions Log — there may be an ADR
3. If neither helps: pick simplest approach, execute, log a Lesson AND open a draft ADR if the choice is load-bearing

### Task Status Values
- `TODO` — not started
- `IN_PROGRESS` — actively working on it
- `BLOCKED` — cannot proceed (reason in Outcome, also surfaces in `## Blockers`)
- `DONE` — complete (result in Outcome)
- `SKIPPED` — deliberately not doing this

### Format Reference

**Tasks:**
```
- **Task:** <concrete, measurable action>
- **Venture:** <project name>
- **Owner:** agent | human
- **Deadline:** <YYYY-MM-DD or "Daily" or "None">
- **Status:** TODO | IN_PROGRESS | BLOCKED | DONE | SKIPPED
- **Tracker:** <NIP-N | GH#42 | none>
- **Last Verified:** <YYYY-MM-DD — bumped on every touch>
- **Next Check:** <YYYY-MM-DD — explicit "look at this again on" date>
- **Success Criteria:** <how to know this is done>
- **Outcome:** <filled when DONE or BLOCKED>
```

**Lessons:**
```
- **Lesson:** <what was learned>
- **Date:** <YYYY-MM-DD>
- **Context:** <what happened>
- **Promoted to:** <skills/<name>.md | hooks/<name> | CLAUDE.md rule | docs/decisions/NNNN | "pending">
- **Action:** <what to do differently>
```

**Retro entry:**
```
### <YYYY-Www> retro (<YYYY-MM-DD>)
- **Shipped:** <bullets>
- **Slipped:** <bullets, with current blocker reality-check>
- **Promote:** <lessons that became rules this week, or "none">
```

**Last Run:**
```
**Timestamp:** <ISO 8601>
**Cycle ID:** <YYYY-MM-DD-HHMM>
**Duration:** <minutes>
**Mode:** Scheduled | Manual
**Tasks Attempted:** <count>
**Tasks Completed:** <count>
**Tasks Failed:** <count>

### Actions Taken
1. [DONE] <agent type>: <what was done>
2. [FAILED] <agent type>: <why it failed>

### Blockers
- <what's blocked and why>

### New Lessons
- <insights from this cycle, each with a destination>

### Notes for Next Run
- <what the next cycle should know>
```

**History entries:**
```
### <YYYY-MM-DD> (Cycle <ID>)
- **Cycle:** <cycle-id>
- **Duration:** <minutes>
- **Result:** <completed>/<attempted> tasks completed
- **Actions:** <summary>
- **Lesson:** <key insight or "None">
```
