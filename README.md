# Continuity

> **The agent that never stops.**

An autonomous, cloud-agnostic agent framework that maintains persistent, adaptive progress on any body of work — without requiring human intervention.

Created by **Gaurav** — [Mindweave Technologies](https://mindweave.tech)

---

## The Problem

Solo founders, indie hackers, and small teams share a universal bottleneck: **consistency**. Not talent. Not ideas. Not hours. Consistency.

You're juggling 4 ventures — a SaaS product, a franchise, a D2C brand, a tech company. Some days you ship. Some days life takes over. Projects stall. Momentum dies. Not because the work is hard — because no one showed up today.

**Continuity solves this.** It's the teammate that always shows up.

## How It Works

```
Fixed schedule → Read state → Decide what matters → Execute → Update state → Sleep
```

1. **CONTINUITY.md** — A markdown file containing your business state: ventures, priorities, decisions, constraints, connectors, and run history. The link between you and the agent.

2. **Core Agent** — Reads CONTINUITY.md, understands context, and produces a structured execution plan using Claude Opus 4.6.

3. **Micro-Agents** — Specialized workers (Code, Comms, Sales, Research, Docs, Ops) spawned on demand to execute tasks in parallel.

4. **Swarm Orchestrator** — Manages parallel execution, timeouts, retries, and result aggregation.

The schedule is fixed. The work is always different.

## Quick Start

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

# Check status
continuity status

# View priorities
continuity priorities
```

## GitHub Actions (Automated Daily)

The repo includes a GitHub Action that runs daily at 6:50 AM IST:

1. Add `ANTHROPIC_API_KEY` to your repo secrets
2. Push to main
3. The agent runs every morning and creates a PR with its changes

## Architecture

```
┌─────────────────────────────────────────────┐
│              CONTINUITY RUNTIME             │
│                                             │
│  Trigger → Core Agent → Swarm → State Update│
│  (Cron)    (Opus 4.6)   (Parallel)  (MD)   │
│                                             │
│  Micro-Agents:                              │
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐       │
│  │ Code │ │Comms │ │ Docs │ │Sales │ ...   │
│  └──────┘ └──────┘ └──────┘ └──────┘       │
└─────────────────────────────────────────────┘
```

## CLI Commands

| Command | Description |
|---------|-------------|
| `continuity run` | Execute one cycle |
| `continuity status` | Show current state |
| `continuity priorities` | List top priorities |
| `continuity history` | Show run history |

## Project Structure

```
continuity/
├── CONTINUITY.md              # Your business state (edit this)
├── continuity.config.yaml     # Runtime configuration
├── continuity/
│   ├── __init__.py
│   ├── cli.py                 # CLI entry point
│   ├── runtime.py             # Main execution engine
│   ├── core_agent.py          # Decision engine (Claude)
│   ├── agents.py              # Micro-agents + swarm
│   ├── connectors.py          # External service connectors
│   └── state.py               # State reader/writer
├── .github/
│   └── workflows/
│       └── continuity.yml     # Daily scheduled execution
├── tests/
├── pyproject.toml
└── README.md
```

## Key Concepts

**Fixed Rhythm, Adaptive Work** — A Benedictine monk does the same prayer at 6 AM for 1500 years. Continuity wakes at 6:50 AM and does whatever the business needs *today*.

**CONTINUITY.md as Shared Memory** — Human seeds it. Agent maintains it. Human overrides. The file is both human-readable and agent-parseable.

**Swarm, Not Monolith** — The Core Agent doesn't do the work. It orchestrates micro-agents that execute in parallel.

**Cloud-Agnostic** — Runs on your laptop, GitHub Actions, a VPS, a Raspberry Pi, or Docker. No vendor lock-in.

## Self-Building

This framework is designed to build itself. The initial spec + CONTINUITY.md is enough for a scheduled Claude instance to generate code, write tests, create docs, and iterate daily. The framework demonstrates its own value by building itself autonomously.

## Roadmap

- [x] Core framework (state, agent, runtime, CLI)
- [ ] GitHub connector (commits, PRs, issues)
- [ ] Email connector
- [ ] Telegram connector + notifications
- [ ] MiroFish integration (prediction layer)
- [ ] Dashboard / observability
- [ ] Plugin system for custom agents
- [ ] Multi-user support

## License

MIT — Fork it. Run it. Build on it.

---

*Continuity — Created by Gaurav, Mindweave Technologies*
*The agent that never stops.*
