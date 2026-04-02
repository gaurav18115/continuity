# CONTINUITY.md

## Identity

**Operator:** Gaurav
**Organization:** Mindweave Technologies Pvt Ltd
**Ventures:**
- PlacementPilot AI — B2B SaaS for college placement officers [60% focus]
- Burger Singh Franchise — QSR franchise outlet operations under GR Kitchens [20% focus]
- Pahadi Source — Himalayan honey, ghee, and natural products [10% focus]
- Mindweave Technologies — Parent company, Continuity framework, AI infrastructure [10% focus]

**Mission:** 100 PlacementPilot demo signups. Burger Singh ops running autonomously. Pahadi Source profitable. Continuity framework live and public. All within 90 days.

## Active Tasks

- **Task:** Follow up with 10 warm TPO leads (ICFAI, JIIT, Bharati Vidya + 7 others)
- **Venture:** PlacementPilot [60%]
- **Owner:** agent
- **Deadline:** 2026-04-04
- **Status:** BLOCKED
- **Success Criteria:** 10 personalized follow-up emails drafted, reviewed, and sent
- **Outcome:** Drafts created but cannot send — email connector not configured

- **Task:** Review daily sales and inventory for Burger Singh
- **Venture:** Burger Singh [20%]
- **Owner:** agent
- **Deadline:** Daily
- **Status:** BLOCKED
- **Success Criteria:** Daily report generated with revenue, inventory levels, and anomalies flagged
- **Outcome:** No POS data source connected — template created but no real data

- **Task:** Initialize Continuity GitHub repo and deploy first scheduled agent
- **Venture:** Mindweave [10%]
- **Owner:** human
- **Deadline:** 2026-04-06
- **Status:** IN_PROGRESS
- **Success Criteria:** Repo public on GitHub, CI running daily, first automated PR created
- **Outcome:**

- **Task:** Write 1 SEO blog post for Pahadi Source (target: "clarified butter vs ghee")
- **Venture:** Pahadi Source [10%]
- **Owner:** agent
- **Deadline:** None
- **Status:** DONE
- **Success Criteria:** 1200-1500 word SEO-optimized blog post ready for publishing
- **Outcome:** Draft completed 2026-03-29, awaiting human review

- **Task:** Publish Continuity concept article on Medium
- **Venture:** Mindweave [10%]
- **Owner:** agent
- **Deadline:** 2026-04-13
- **Status:** DONE
- **Success Criteria:** Article drafted with framework overview, architecture diagram, and use cases
- **Outcome:** Draft completed 2026-03-29, awaiting human review and publishing

- **Task:** Add bird's-eye state panel to heartbeat dashboard
- **Venture:** Mindweave [10%]
- **Owner:** agent
- **Deadline:** 2026-04-04
- **Status:** DONE
- **Success Criteria:** heartbeat.html shows tasks with statuses, health indicator, blockers, lessons count — all parsed from CONTINUITY.md via /api/state
- **Outcome:** State panel added below pipeline visualization. Shows health badge (color-coded), task list with status pills, cycle stats, blockers, lessons. Auto-refreshes every 10s via /api/state.

- **Task:** Add /api/state JSON endpoint to serve.py
- **Venture:** Mindweave [10%]
- **Owner:** agent
- **Deadline:** 2026-04-04
- **Status:** DONE
- **Success Criteria:** GET /api/state returns parsed CONTINUITY.md as structured JSON (tasks, blockers, lessons, last run timestamp, health status)
- **Outcome:** Endpoint live at /api/state. Returns identity, health status (RUNNING/STUCK/READY/STALE/IDLE/COMPLETE), tasks, blockers, lessons, last_run, status_counts. Staleness detection: >24h since last run = STALE.

- **Task:** Update README.md for v0.2.0 architecture
- **Venture:** Mindweave [10%]
- **Owner:** agent
- **Deadline:** 2026-04-04
- **Status:** DONE
- **Success Criteria:** README reflects CONTINUITY.md + CLAUDE.md architecture, self-learning loop, Active Tasks format, bootstrap framework
- **Outcome:** README rewritten for v0.2.0. Shows CLAUDE.md + CONTINUITY.md architecture diagram, Prime Directive, self-learning loop, dashboard health indicators, bootstrap quick start, CLI reference.

## Backlog

- **Task:** Set up email connector for automated outreach
- **Venture:** PlacementPilot [60%]
- **Owner:** human
- **Priority:** P0
- **Notes:** Blocks all PlacementPilot outreach. Highest-leverage setup task.

- **Task:** Connect POS data source for Burger Singh
- **Venture:** Burger Singh [20%]
- **Owner:** human
- **Priority:** P1
- **Notes:** Without POS data, ops agent cannot generate meaningful reports

- **Task:** Set up Telegram bot connector for notifications
- **Venture:** Mindweave [10%]
- **Owner:** human
- **Priority:** P2
- **Notes:** Bot token: mw_thinkclaw_bot — pending integration

- **Task:** LinkedIn API access for TPO outreach sequence step 2
- **Venture:** PlacementPilot [60%]
- **Owner:** human
- **Priority:** P2
- **Notes:** Outreach sequence: email → LinkedIn → WhatsApp

## Decisions & Constraints

### Standing Decisions
- Prioritize customer communication over internal docs
- Never auto-merge PRs without human review
- Never auto-send emails without human review (until trust is established)
- Use Claude Opus 4.6 for Core Agent decisions
- PlacementPilot outreach sequence: email → LinkedIn → WhatsApp
- Burger Singh: flag any inventory below 2-day threshold

### Constraints
- **Budget:** $50/month for API calls
- **Permissions:** Can commit code, draft emails, generate reports. Cannot deploy to production, send emails, make purchases, or post publicly without approval.
- **Off-limits:** Financial transactions, legal documents, production deployments

## Skills & Connectors

### Active Connectors
- **GitHub:** mindweave-tech repos (read-write, claude/* branches only)
- **Filesystem:** Local workspace (read-write)

### Planned Connectors
- **Email:** Business email (pending setup)
- **Telegram:** mw_thinkclaw_bot (pending integration)
- **LinkedIn:** API access (pending setup)
- **Web Search:** Enabled

### Available Skills
- Code: Python, TypeScript, Next.js, FastAPI, Supabase, React
- Writing: Technical blogs, SEO content, LinkedIn posts, sales copy
- Research: EdTech market, QSR operations, competitor analysis
- Sales: Email sequences, cold outreach, TPO engagement

## Last Run

**Timestamp:** 2026-03-29T18:30:59.188812+00:00
**Cycle ID:** 2026-03-29-1830
**Duration:** 0.4 minutes
**Mode:** Scheduled
**Tasks Attempted:** 3
**Tasks Completed:** 3
**Tasks Failed:** 0

### Actions Taken
1. [DONE] code: Pulled open PR on mindweave-tech/continuity, generated structured review summary
2. [DONE] sales: Compiled all 10 TPO follow-up email drafts (ICFAI, JIIT, Bharati Vidya + 7 others)
3. [DONE] ops: Created Google Sheets-ready CSV template for Burger Singh daily tracking

### Blockers
- Email connector not set up — cannot send TPO follow-up emails (PlacementPilot 60% focus)
- No POS data source — cannot generate Burger Singh ops reports with real data
- LinkedIn/WhatsApp connectors pending — outreach sequence steps 2-3 blocked

### Notes for Next Run
- Email connector setup is the single highest-leverage action — unblocks 60% of work
- Burger Singh: need Gaurav to share POS end-of-day report or import CSV template
- Medium article and Pahadi Source blog post both ready for human review

## Lessons

- **Lesson:** CONTINUITY.md must stay a single file — splitting into 3 files kills the simplicity that makes it powerful
- **Date:** 2026-04-02
- **Context:** Initially planned GOAL.md + PLAN.md + CLAUDE.md split, user pushed back correctly
- **Action:** Keep one state file. Supporting files (CLAUDE.md) are fine but state is always one file.

- **Lesson:** DOTALL regex with \s* eats newlines across block boundaries — use line-based iteration instead
- **Date:** 2026-04-02
- **Context:** update_task_status failed because DOTALL regex matched Status line from wrong task block
- **Action:** For multi-line markdown edits, iterate lines and track block context instead of cross-line regex



## History

### 2026-03-29 (Cycle 4)
- **Cycle:** 2026-03-29-1830
- **Duration:** 0.4min
- **Result:** 3/3 tasks completed
- **Actions:** code: PR review summary, sales: 10 TPO email drafts, ops: BS CSV template
- **Lesson:** None

### 2026-03-29 (Cycle 3)
- **Cycle:** 2026-03-29-1800
- **Duration:** 0.5min
- **Result:** 3/3 tasks completed
- **Actions:** code: Checked continuity PR status, sales: Compiled TPO email drafts, docs: Pahadi Source SEO blog post reviewed
- **Lesson:** None

### 2026-03-29 (Cycle 2)
- **Cycle:** 2026-03-29-1730
- **Duration:** 0.5min
- **Result:** 3/3 tasks completed
- **Actions:** sales: Drafted remaining 7 TPO follow-up emails, code: Verified continuity PR, docs: Wrote Pahadi Source SEO blog post
- **Lesson:** None

### 2026-03-29 (Cycle 1)
- **Cycle:** 2026-03-29-1700
- **Duration:** 0.5min
- **Result:** 3/3 tasks completed
- **Actions:** code: Initialized continuity GitHub repo, sales: Drafted 3 warm lead emails, docs: Drafted Medium article
- **Lesson:** None
