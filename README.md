# Continuity

> **The agent that never stops.**

An autonomous agent framework built on one idea: a single markdown file is all you need for persistent, accountable, self-learning AI operations.

Drop `CONTINUITY.md` into any project. The agent reads it, does the work, updates the file, learns from mistakes, and picks up where it left off next time.

Created by **Gaurav** — [Mindweave Technologies](https://mindweave.tech)

---

## How It Works

```
CLAUDE.md (instructions)     CONTINUITY.md (state)
┌─────────────────────┐      ┌──────────────────────────────┐
│ Read state first.    │      │ Active Tasks:                │
│ Never prompt user.   │─────>│  [TODO] Build dashboard      │
│ If stuck → BLOCKED.  │      │  [BLOCKED] Send emails       │
│ Move to next task.   │      │                              │
│ Learn from mistakes. │      │ Lessons:                     │
│                      │      │  - Email connector critical  │
└─────────────────────┘      └──────────────────────────────┘
         │                              │
         └──────── Claude Code ─────────┘
                  (the engine)
```

1. **CONTINUITY.md** — Your state file. Active tasks with status/owner/deadline/criteria, a lessons section that accumulates wisdom, and an audit trail of every cycle.

2. **CLAUDE.md** — Operating instructions. Tells Claude Code to read CONTINUITY.md first, execute tasks autonomously, never prompt for input, and update state after every action.

3. **Claude Code** — The execution engine. Reads both files, picks the highest-priority task, does the work, marks it done, learns, moves to the next one.

The schedule is fixed. The work is always different.

## Quick Start

### Option 1: Bootstrap a new project

```bash
# Copy the framework template into any project
cp continuity-framework.md /path/to/your/project/CONTINUITY.md

# Add the protocol to your CLAUDE.md (or create one)
# Just add: "On every session, read CONTINUITY.md first."

# Run Claude Code — it will explore the project, fill in real state, and start working
cd /path/to/your/project && claude
```

### Option 2: Use the Python runtime

```bash
# Clone
git clone https://github.com/mindweave-tech/continuity.git
cd continuity

# Install
pip install -e .

# Configure
export ANTHROPIC_API_KEY=sk-ant-...

# Edit CONTINUITY.md with your business context

# Run one cycle
continuity run
```

## CONTINUITY.md Format

Every task is a block of key-value pairs:

```markdown
- **Task:** Follow up with 10 warm leads
- **Venture:** PlacementPilot [60%]
- **Owner:** agent
- **Deadline:** 2026-04-04
- **Status:** IN_PROGRESS
- **Success Criteria:** 10 personalized emails drafted and reviewed
- **Outcome:**
```

Status values: `TODO` → `IN_PROGRESS` → `DONE` or `BLOCKED` or `SKIPPED`

The agent fills in `Outcome` when done. If it can't proceed, it writes exactly what's missing and moves on.

### Self-Learning

The Lessons section accumulates wisdom across cycles:

```markdown
- **Lesson:** Email connector is the #1 bottleneck
- **Date:** 2026-04-03
- **Context:** 4 consecutive cycles unable to send outreach emails
- **Action:** Escalate to human — this blocks 60% of work
```

The agent reads lessons before starting any task. If a lesson says X doesn't work, it won't try X again.

## The Prime Directive

> **Never prompt the user for input. Never ask questions. Never wait.**

If the agent needs information:
1. Check Lessons — a previous cycle may have solved this
2. Check Standing Decisions — the human may have pre-decided
3. Check the codebase and available tools
4. If still stuck: mark `BLOCKED`, write why, move to next task

## Dashboard

The heartbeat dashboard shows real-time pipeline status and a bird's-eye view of all tasks, health, blockers, and lessons.

```bash
python serve.py    # http://localhost:5111
```

Health indicators:
- **RUNNING** — tasks actively being executed
- **READY** — TODO tasks waiting for next cycle
- **STUCK** — all actionable tasks are BLOCKED
- **STALE** — no cycle run in 24+ hours
- **IDLE** — no tasks at all
- **COMPLETE** — all tasks DONE

## CLI Commands

| Command | Description |
|---------|-------------|
| `continuity run` | Execute one cycle |
| `continuity status` | Show current state summary |
| `continuity tasks` | Show active tasks with status |
| `continuity lessons` | Show accumulated lessons |
| `continuity history` | Show run history |

## Project Structure

```
continuity/
├── CONTINUITY.md              # State file (the single source of truth)
├── CLAUDE.md                  # Agent operating instructions
├── continuity-framework.md    # Bootstrap template for new projects
├── continuity.config.yaml     # Runtime configuration
├── continuity/
│   ├── cli.py                 # CLI entry point
│   ├── runtime.py             # Execution engine (pipeline)
│   ├── core_agent.py          # Decision engine (Claude API)
│   ├── agents.py              # Micro-agents + swarm orchestrator
│   ├── connectors.py          # External service connectors
│   └── state.py               # State reader/writer
├── serve.py                   # Dashboard SSE server + API
├── heartbeat.html             # Live dashboard
├── tests/
└── pyproject.toml
```

## Key Concepts

**One File** — CONTINUITY.md is the entire state. Human seeds it. Agent maintains it. Human overrides. No database, no external service, no vendor lock-in.

**Action-Driven** — Every entry is a concrete task with measurable success criteria and an outcome. No vague priorities.

**Accountable** — Every task has an owner, deadline, and status. The audit trail shows exactly what happened each cycle.

**Self-Learning** — The Lessons section is an ever-growing knowledge base. The agent references it before making decisions. Mistakes get recorded so they don't repeat.

**Cloud-Agnostic** — Runs with Claude Code on your laptop, via GitHub Actions, on a VPS, or a Raspberry Pi.

## License

MIT — Fork it. Run it. Build on it.

---

*Continuity v0.2.0 — Created by Gaurav, Mindweave Technologies*
*The agent that never stops.*
