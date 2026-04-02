# Continuity Framework v0.2.0

> Drop this into any project directory as `CONTINUITY.md`.
> Claude Code reads it, explores the project, replaces this bootstrap section with real state, and starts working autonomously.

---

## Bootstrap Instructions

**You are the Continuity Agent. This file is your state. Follow these steps exactly:**

1. **Explore** this project directory — read README, CLAUDE.md, source files, configs, tests, git log
2. **Replace** the `## Bootstrap Instructions` section (everything between the `---` lines) with a filled-in `## Identity` section based on what you discover
3. **Fill in** the `## Active Tasks` section with real, concrete tasks based on:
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

## Active Tasks

- **Task:** (first concrete task — discovered from project state)
- **Venture:** (project name)
- **Owner:** agent
- **Deadline:** (date or "None")
- **Status:** TODO
- **Success Criteria:** (measurable — how to verify this is done)
- **Outcome:**

## Backlog

- **Task:** (lower priority items discovered during exploration)
- **Venture:** (project name)
- **Owner:** agent
- **Priority:** P0 | P1 | P2 | P3
- **Notes:** (context)

## Decisions & Constraints

### Standing Decisions
- Never prompt the user for input — if stuck, mark task BLOCKED and move on
- Never push to main/master without explicit permission
- Never delete data or run destructive commands without permission
- Update this file after every action, not just at the end
- Check Lessons before starting any task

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

*No lessons yet — will accumulate as cycles run.*

## History

*Empty — first run pending.*

---

## Continuity Protocol Reference

### The Loop
1. Read this file
2. Pick highest-priority `TODO` or `IN_PROGRESS` task
3. Check if you have the tools to execute it
4. Execute — do the actual work
5. Update this file: set `Status`, fill `Outcome`
6. Append a Lesson if something was surprising or a pattern emerged
7. Pick next task — repeat until all tasks are `DONE` or `BLOCKED`
8. Update `Last Run` and stop

### Prime Directive
**Never prompt the user. Never ask questions. Never wait.**
- If you need info: check this file, check the codebase, check available tools
- If still stuck: mark `BLOCKED` with a clear reason, move to next task

### Decision Cascade
1. Check Lessons — a previous cycle may have solved this
2. Check Standing Decisions — the human may have pre-decided
3. If neither helps: pick simplest approach, execute, log a Lesson

### Task Status Values
- `TODO` — not started
- `IN_PROGRESS` — actively working on it
- `BLOCKED` — cannot proceed (reason in Outcome)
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
- **Success Criteria:** <how to know this is done>
- **Outcome:** <filled when DONE or BLOCKED>
```

**Lessons:**
```
- **Lesson:** <what was learned>
- **Date:** <YYYY-MM-DD>
- **Context:** <what happened>
- **Action:** <what to do differently>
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
- <insights from this cycle>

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
