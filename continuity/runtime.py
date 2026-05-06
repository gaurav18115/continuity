"""
Continuity Runtime — The engine that reads state, decides, executes, and loops.

This is the heartbeat. The agent never stops. It decides its own cadence. The work is always different.
"""

import asyncio
import json
import logging
import time
from datetime import date, datetime, timezone
from pathlib import Path

import yaml
from rich.columns import Columns
from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.tree import Tree

from continuity.agents import AgentStatus, SwarmOrchestrator
from continuity.core_agent import CoreAgent
from continuity.state import StateManager

PULSE_FILE = Path(__file__).parent.parent / "pulse.json"

logger = logging.getLogger("continuity")
console = Console()

# ─── Visual constants ────────────────────────────────────────────────────────

STAGES = ["TRIGGER", "READ", "DECIDE", "SWARM", "UPDATE", "SLEEP"]

STAGE_ICONS = {
    "TRIGGER": "⚡",
    "READ": "📖",
    "DECIDE": "🧠",
    "SWARM": "🐝",
    "UPDATE": "💾",
    "SLEEP": "😴",
}

STAGE_COLORS = {
    "TRIGGER": "bright_yellow",
    "READ": "bright_cyan",
    "DECIDE": "bright_magenta",
    "SWARM": "bright_green",
    "UPDATE": "bright_blue",
    "SLEEP": "dim",
}

STATUS_MARK = {
    "pending": ("○", "dim"),
    "active": ("●", "bold bright_white"),
    "done": ("✓", "green"),
    "error": ("✗", "red"),
    "skipped": ("⊘", "dim"),
}


def _flowchart(current_stage: str, stage_status: dict[str, str]) -> Panel:
    """Render a horizontal flowchart of the pipeline stages."""
    parts = []
    for i, stage in enumerate(STAGES):
        status = stage_status.get(stage, "pending")
        mark, mark_style = STATUS_MARK[status]
        icon = STAGE_ICONS[stage]
        color = STAGE_COLORS[stage]

        if status == "active":
            label = Text(f" {icon} {mark} {stage} ", style=f"bold {color} on grey23")
        elif status == "done":
            label = Text(f" {icon} {mark} {stage} ", style=f"green")
        elif status == "error":
            label = Text(f" {icon} {mark} {stage} ", style=f"red")
        else:
            label = Text(f" {icon} {mark} {stage} ", style="dim")

        parts.append(label)

        if i < len(STAGES) - 1:
            if status == "done":
                parts.append(Text(" ━━▶ ", style="green"))
            elif status == "active":
                parts.append(Text(" ━━▶ ", style="bright_white"))
            else:
                parts.append(Text(" ──▶ ", style="dim"))

    combined = Text()
    for p in parts:
        combined.append_text(p)

    return Panel(
        combined,
        title="[bold]Pipeline[/bold]",
        border_style="bright_black",
        padding=(0, 1),
    )


def _detail_panel(title: str, content: str | Text | Group, border: str = "cyan", subtitle: str = "") -> Panel:
    """Consistent detail panel."""
    return Panel(
        content,
        title=title,
        subtitle=subtitle if subtitle else None,
        border_style=border,
        padding=(0, 1),
    )


def _elapsed(start: float) -> str:
    """Format elapsed seconds."""
    s = time.time() - start
    if s < 1:
        return f"{s*1000:.0f}ms"
    elif s < 60:
        return f"{s:.1f}s"
    else:
        return f"{s/60:.1f}min"


class Runtime:
    """The Continuity Agent Runtime."""

    def __init__(self, config_path: str = "./continuity.config.yaml"):
        self.config = self._load_config(config_path)
        state_config = self.config["state"]
        self.state_manager = StateManager(
            state_path=state_config.get("file", "./CONTINUITY.md"),
            backup_dir=state_config.get("backup_dir", "./history"),
        )
        self.core_agent = CoreAgent(
            model=self.config["agent"].get("model", "claude-opus-4-6"),
            max_tokens=self.config["agent"].get("max_tokens", 8192),
            temperature=self.config["agent"].get("temperature", 0.3),
        )
        self.orchestrator = SwarmOrchestrator(
            max_parallel=self.config["swarm"].get("max_parallel_agents", 5),
            timeout_minutes=self.config["swarm"].get("max_task_duration_minutes", 30),
        )

    def _load_config(self, path: str) -> dict:
        config_path = Path(path)
        if not config_path.exists():
            raise FileNotFoundError(f"Config not found: {config_path}")
        with open(config_path, encoding="utf-8") as f:
            return yaml.safe_load(f)

    def _cadence_checks(self, today: date, results, plan, new_lesson_strs: list[str]) -> dict:
        """Run weekday-/quarter-based maintenance after UPDATE.

        - Monday: staleness sweep — flag tasks with Last Verified >14 days into ## Blockers.
        - Friday: append a Retro Log entry derived from this cycle's outcomes.
        - First cycle of Jan/Apr/Jul/Oct (day-of-month ≤7, only once per quarter): quarterly prune.

        Returns a summary dict for logging.
        """
        from continuity.agents import AgentStatus

        summary: dict = {"staleness": [], "retro": None, "prune": None}
        weekday = today.weekday()  # Mon=0, Fri=4

        # Monday: staleness sweep
        if weekday == 0:
            stale = self.state_manager.staleness_check(threshold_days=14)
            for t in stale:
                self.state_manager.append_blocker(
                    item=t.task,
                    why=f"Stale — Last Verified {t.last_verified} (>14 days)",
                    unblock="Re-verify task or close it",
                    owner_of_unblock="agent",
                )
                summary["staleness"].append(t.task)

        # Friday: retro append
        if weekday == 4:
            iso = today.isocalendar()
            week_label = f"{iso[0]}-W{iso[1]:02d}"
            shipped = [
                f"{r.agent_type}: {(r.output or '')[:80]}"
                for r in results
                if r.status == AgentStatus.COMPLETED
            ]
            slipped = [b.description for b in plan.blocked] + [
                f"{r.agent_type}: {(r.error or '')[:80]}"
                for r in results
                if r.status == AgentStatus.FAILED
            ]
            promote = new_lesson_strs[:5]
            self.state_manager.append_retro(
                week=week_label,
                shipped=shipped or ["nothing notable"],
                slipped=slipped,
                promote=promote,
            )
            summary["retro"] = week_label

        # First-week-of-quarter prune (Jan/Apr/Jul/Oct, day <=7, idempotent via archive existence)
        if today.month in (1, 4, 7, 10) and today.day <= 7:
            quarter = (today.month - 1) // 3 + 1
            archive_path = Path(self.state_manager.state_path).parent / "archive" / f"CONTINUITY-{today.year}-Q{quarter}.md"
            if not archive_path.exists():
                summary["prune"] = self.state_manager.quarterly_prune()

        return summary

    def _pulse(self, step: str, cycle_id: str = "", **extra):
        """Write a pulse — the nervous system of Continuity."""
        pulse = {
            "cycle_id": cycle_id,
            "step": step,
            "agents_active": extra.get("agents_active", []),
            "agents_done": extra.get("agents_done", []),
            "reasoning": extra.get("reasoning", ""),
            "flags": extra.get("flags", []),
            "ts": datetime.now(timezone.utc).isoformat(),
        }
        PULSE_FILE.write_text(json.dumps(pulse), encoding="utf-8")

    async def run_cycle(self) -> dict:
        """Execute one complete cycle: read → decide → execute → update."""
        cycle_start = time.time()
        cycle_id = datetime.now(timezone.utc).strftime("%Y-%m-%d-%H%M")
        stage_status: dict[str, str] = {s: "pending" for s in STAGES}
        step_times: dict[str, float] = {}

        # ─── HEADER ──────────────────────────────────────────────────────
        console.print()
        console.rule("[bold bright_cyan]CONTINUITY[/bold bright_cyan]", style="bright_cyan")
        console.print()

        header_text = Text()
        header_text.append("  Cycle        ", style="dim")
        header_text.append(cycle_id, style="bold bright_white")
        header_text.append("\n  Runtime      ", style="dim")
        header_text.append(f"{self.config['runtime']['name']} v{self.config['runtime']['version']}", style="white")
        header_text.append("\n  Model        ", style="dim")
        header_text.append(self.config['agent'].get('model', 'claude-opus-4-6'), style="bright_magenta")
        header_text.append("\n  Max Parallel ", style="dim")
        header_text.append(str(self.config['swarm'].get('max_parallel_agents', 5)), style="white")
        header_text.append("\n  Operator     ", style="dim")
        header_text.append(self.config['runtime'].get('author', 'Unknown'), style="bright_yellow")

        console.print(Panel(
            header_text,
            title="[bold]⚙ Runtime Config[/bold]",
            border_style="bright_black",
            padding=(0, 1),
        ))
        console.print()

        # ═══════════════════════════════════════════════════════════════════
        # STAGE 1: TRIGGER
        # ═══════════════════════════════════════════════════════════════════
        stage_status["TRIGGER"] = "active"
        console.print(_flowchart("TRIGGER", stage_status))
        self._pulse("trigger", cycle_id)

        trigger_text = Text()
        trigger_text.append("  Source   ", style="dim")
        trigger_text.append("CLI invocation", style="white")
        trigger_text.append("\n  Time     ", style="dim")
        trigger_text.append(datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"), style="white")
        trigger_text.append("\n  Config   ", style="dim")
        trigger_text.append(str(Path(self.config["state"]["file"]).resolve()), style="bright_cyan")

        console.print(_detail_panel(
            "⚡ [bold]TRIGGER[/bold]",
            trigger_text,
            border="bright_yellow",
        ))

        stage_status["TRIGGER"] = "done"
        step_times["TRIGGER"] = time.time() - cycle_start
        console.print()

        # ═══════════════════════════════════════════════════════════════════
        # STAGE 2: READ
        # ═══════════════════════════════════════════════════════════════════
        stage_status["READ"] = "active"
        console.print(_flowchart("READ", stage_status))
        self._pulse("read", cycle_id)
        read_start = time.time()

        try:
            state = self.state_manager.read()
        except Exception as e:
            stage_status["READ"] = "error"
            console.print(_flowchart("READ", stage_status))
            console.print(f"  [red bold]ERROR reading state:[/red bold] {e}")
            self._pulse("sleep", cycle_id, flags=[str(e)])
            return {"status": "error", "error": str(e)}

        step_times["READ"] = time.time() - read_start

        # Identity block
        id_text = Text()
        id_text.append("  Operator       ", style="dim")
        id_text.append(state.operator or "—", style="bold bright_white")
        id_text.append("\n  Organization   ", style="dim")
        id_text.append(state.organization or "—", style="white")
        id_text.append("\n  Mission        ", style="dim")
        id_text.append(state.mission[:120] + "..." if len(state.mission) > 120 else state.mission, style="italic bright_yellow")

        console.print(_detail_panel(
            "📖 [bold]READ — Identity[/bold]",
            id_text,
            border="bright_cyan",
            subtitle=f"[dim]{_elapsed(read_start)}[/dim]",
        ))

        # Ventures tree
        ventures_tree = Tree("[bold]Ventures[/bold]", guide_style="bright_cyan")
        for v in state.ventures:
            ventures_tree.add(f"[white]{v}[/white]")
        if not state.ventures:
            ventures_tree.add("[dim]No ventures found[/dim]")
        console.print(Panel(ventures_tree, border_style="bright_cyan", padding=(0, 1)))

        # Active Tasks table
        if state.tasks:
            STATUS_STYLE = {
                "TODO": "white", "IN_PROGRESS": "bright_yellow",
                "BLOCKED": "red", "DONE": "green", "SKIPPED": "dim",
            }
            task_table = Table(
                show_header=True, header_style="bold bright_cyan",
                border_style="bright_black", pad_edge=True, expand=True,
            )
            task_table.add_column("#", style="bold", width=3, justify="center")
            task_table.add_column("Task", style="white", ratio=4)
            task_table.add_column("Venture", style="bright_magenta", ratio=2)
            task_table.add_column("Owner", style="bright_yellow", width=7, justify="center")
            task_table.add_column("Status", ratio=1)
            task_table.add_column("Deadline", style="dim", ratio=1)

            for i, t in enumerate(state.tasks, 1):
                st_style = STATUS_STYLE.get(t.status, "white")
                task_table.add_row(
                    str(i),
                    t.task[:80],
                    t.venture,
                    t.owner,
                    f"[{st_style}]{t.status}[/{st_style}]",
                    t.deadline,
                )
            console.print(Panel(task_table, title="[bold]📋 Active Tasks[/bold]", border_style="bright_cyan"))

        # Lessons count
        if state.lessons:
            console.print(f"[dim]  📚 {len(state.lessons)} lesson(s) accumulated[/dim]")

        # Connectors
        if state.active_connectors:
            conn_text = Text()
            for c in state.active_connectors:
                conn_text.append("  ● ", style="green")
                conn_text.append(c, style="white")
                conn_text.append("\n")
            console.print(_detail_panel("🔌 [bold]Active Connectors[/bold]", conn_text, border="bright_cyan"))

        # Decisions
        if state.decisions:
            dec_tree = Tree("[bold]Standing Decisions[/bold]", guide_style="bright_yellow")
            for d in state.decisions:
                dec_tree.add(f"[white]{d}[/white]")
            console.print(Panel(dec_tree, border_style="bright_yellow", padding=(0, 1)))

        stage_status["READ"] = "done"
        console.print()

        # ═══════════════════════════════════════════════════════════════════
        # STAGE 3: DECIDE
        # ═══════════════════════════════════════════════════════════════════
        stage_status["DECIDE"] = "active"
        console.print(_flowchart("DECIDE", stage_status))
        self._pulse("decide", cycle_id)
        decide_start = time.time()

        console.print("[dim]  Sending state to Core Agent (Claude)...[/dim]")

        try:
            plan = self.core_agent.decide(self.state_manager)
        except Exception as e:
            stage_status["DECIDE"] = "error"
            console.print(_flowchart("DECIDE", stage_status))
            console.print(f"  [red bold]ERROR in decision:[/red bold] {e}")
            self._pulse("sleep", cycle_id, flags=[str(e)])
            return {"status": "error", "error": str(e)}

        step_times["DECIDE"] = time.time() - decide_start

        # Full reasoning
        console.print(_detail_panel(
            "🧠 [bold]DECIDE — Reasoning[/bold]",
            Text(plan.reasoning, style="italic white"),
            border="bright_magenta",
            subtitle=f"[dim]{_elapsed(decide_start)}[/dim]",
        ))

        # Tasks planned
        if plan.tasks:
            task_tree = Tree(f"[bold]Execution Plan — {len(plan.tasks)} task(s)[/bold]", guide_style="bright_green")
            for t in plan.tasks:
                branch = task_tree.add(
                    f"[bold bright_green]{t.id}[/bold bright_green]  "
                    f"[bright_magenta]{t.agent_type}[/bright_magenta] agent"
                )
                branch.add(f"[white]Action:[/white]      {t.action}")
                branch.add(f"[white]Description:[/white] {t.description[:100]}")
                branch.add(f"[white]Connector:[/white]   {t.connector}")
                branch.add(f"[white]Est. time:[/white]   {t.estimated_minutes} min")
                branch.add(f"[white]Priority:[/white]    #{t.priority_rank}")
            console.print(Panel(task_tree, border_style="bright_green", padding=(0, 1)))

        # Blocked items
        if plan.blocked:
            blocked_tree = Tree(f"[bold]Blocked — {len(plan.blocked)} item(s)[/bold]", guide_style="red")
            for b in plan.blocked:
                branch = blocked_tree.add(f"[bold red]⛔ {b.description}[/bold red]")
                branch.add(f"[white]Reason:[/white]  {b.reason}")
                branch.add(f"[white]Action:[/white]  [bright_yellow]{b.action_needed}[/bright_yellow]")
            console.print(Panel(blocked_tree, border_style="red", padding=(0, 1)))

        # Flags
        if plan.flags:
            flags_text = Text()
            for f in plan.flags:
                if f.startswith("🔴") or "OVERDUE" in f.upper() or "URGENT" in f.upper():
                    flags_text.append("  🔴 ", style="red")
                    flags_text.append(f.lstrip("🔴 "), style="red")
                elif f.startswith("🟡") or "WARNING" in f.upper() or "REVIEW" in f.upper():
                    flags_text.append("  🟡 ", style="yellow")
                    flags_text.append(f.lstrip("🟡 "), style="yellow")
                elif f.startswith("🟢"):
                    flags_text.append("  🟢 ", style="green")
                    flags_text.append(f.lstrip("🟢 "), style="green")
                else:
                    flags_text.append("  🚩 ", style="bright_yellow")
                    flags_text.append(f, style="white")
                flags_text.append("\n")
            console.print(_detail_panel(
                f"🚩 [bold]Flags — {len(plan.flags)} item(s)[/bold]",
                flags_text,
                border="bright_yellow",
            ))

        stage_status["DECIDE"] = "done"
        console.print()

        # ═══════════════════════════════════════════════════════════════════
        # STAGE 4: SWARM
        # ═══════════════════════════════════════════════════════════════════
        stage_status["SWARM"] = "active"
        console.print(_flowchart("SWARM", stage_status))
        agent_types = [t.agent_type for t in plan.tasks]
        self._pulse("swarm", cycle_id, agents_active=agent_types, reasoning=plan.reasoning[:200])
        swarm_start = time.time()

        if plan.tasks:
            console.print(f"[dim]  Spawning {len(plan.tasks)} micro-agent(s) (max parallel: {self.orchestrator.max_parallel})...[/dim]")

            results = await self.orchestrator.execute_plan(plan.tasks)
            step_times["SWARM"] = time.time() - swarm_start

            # Results tree — one branch per agent with full output
            results_tree = Tree(
                f"[bold]Swarm Results — {len(results)} agent(s)[/bold]",
                guide_style="bright_green",
            )
            for r in results:
                if r.status == AgentStatus.COMPLETED:
                    icon, color = "✅", "green"
                elif r.status == AgentStatus.FAILED:
                    icon, color = "❌", "red"
                elif r.status == AgentStatus.NEEDS_HUMAN:
                    icon, color = "⏸️", "yellow"
                else:
                    icon, color = "○", "dim"

                branch = results_tree.add(
                    f"{icon} [bold {color}]{r.task_id}[/bold {color}]  "
                    f"[bright_magenta]{r.agent_type}[/bright_magenta]  "
                    f"[dim]({r.duration_seconds:.2f}s)[/dim]"
                )
                if r.output:
                    # Wrap long output nicely
                    for line in r.output.split("\n"):
                        branch.add(f"[white]{line[:120]}[/white]")
                if r.error:
                    branch.add(f"[red]Error: {r.error}[/red]")
                if r.artifacts:
                    art_branch = branch.add("[dim]Artifacts:[/dim]")
                    for k, v in r.artifacts.items():
                        art_branch.add(f"[dim]{k}:[/dim] {v}")

            console.print(Panel(
                results_tree,
                title="🐝 [bold]SWARM — Execution[/bold]",
                border_style="bright_green",
                subtitle=f"[dim]{_elapsed(swarm_start)}[/dim]",
                padding=(0, 1),
            ))

            # Summary table
            result_table = Table(
                show_header=True, header_style="bold",
                border_style="bright_black", pad_edge=True, expand=True,
            )
            result_table.add_column("Task", style="cyan", ratio=1)
            result_table.add_column("Agent", style="bright_magenta", ratio=1)
            result_table.add_column("Status", ratio=1)
            result_table.add_column("Duration", style="dim", width=10, justify="right")
            result_table.add_column("Output", style="white", ratio=3)

            for r in results:
                if r.status == AgentStatus.COMPLETED:
                    st = "[green]✅ DONE[/green]"
                elif r.status == AgentStatus.FAILED:
                    st = "[red]❌ FAIL[/red]"
                elif r.status == AgentStatus.NEEDS_HUMAN:
                    st = "[yellow]⏸ HUMAN[/yellow]"
                else:
                    st = f"[dim]{r.status.value}[/dim]"

                result_table.add_row(
                    r.task_id,
                    r.agent_type,
                    st,
                    f"{r.duration_seconds:.2f}s",
                    (r.output[:80] + "..." if len(r.output) > 80 else r.output) or r.error or "—",
                )

            console.print(result_table)
        else:
            console.print("[dim]  No tasks to execute — cycle is observation-only.[/dim]")
            results = []
            step_times["SWARM"] = time.time() - swarm_start

        stage_status["SWARM"] = "done"
        console.print()

        # ═══════════════════════════════════════════════════════════════════
        # STAGE 5: UPDATE
        # ═══════════════════════════════════════════════════════════════════
        stage_status["UPDATE"] = "active"
        console.print(_flowchart("UPDATE", stage_status))
        agents_done = [r.agent_type for r in (results if plan.tasks else [])]
        self._pulse("update", cycle_id, agents_done=agents_done, flags=plan.flags)
        update_start = time.time()

        duration_minutes = (time.time() - cycle_start) / 60

        completed_count = sum(1 for r in results if r.status == AgentStatus.COMPLETED)
        failed_count = sum(1 for r in results if r.status == AgentStatus.FAILED)

        actions = [
            f"[DONE] {r.agent_type}: {r.output[:100]}"
            for r in results
            if r.status == AgentStatus.COMPLETED
        ] + [
            f"[FAILED] {r.agent_type}: {r.error[:100]}"
            for r in results
            if r.status == AgentStatus.FAILED
        ]
        blockers = [
            f"{b.description} — {b.reason}" for b in plan.blocked
        ]
        new_lesson_strs = [
            nl.lesson for nl in plan.new_lessons
        ]
        notes = plan.flags + [
            f"Failed: {r.task_id} — {r.error}"
            for r in results
            if r.status == AgentStatus.FAILED
        ]

        try:
            # 1. Update cycle (Last Run + History)
            self.state_manager.update_cycle(
                cycle_id=cycle_id,
                duration_minutes=duration_minutes,
                tasks_attempted=len(plan.tasks),
                tasks_completed=completed_count,
                tasks_failed=failed_count,
                actions=actions or ["No actions completed"],
                blockers=blockers,
                new_lessons=new_lesson_strs,
                notes=notes or ["Cycle completed normally"],
            )

            # 2. Update task statuses + bump Last Verified
            for r in results:
                task_obj = next((t for t in plan.tasks if t.id == r.task_id), None)
                if task_obj and task_obj.task_ref:
                    if r.status == AgentStatus.COMPLETED:
                        self.state_manager.update_task_status(
                            task_obj.task_ref, "DONE", outcome=r.output[:200]
                        )
                    elif r.status == AgentStatus.FAILED:
                        self.state_manager.update_task_status(
                            task_obj.task_ref, "BLOCKED", outcome=f"Failed: {r.error[:150]}"
                        )
                    # v0.3: bump Last Verified on every touch
                    try:
                        self.state_manager.bump_last_verified(task_obj.task_ref)
                    except Exception:
                        pass

            # 3. Append new lessons
            for nl in plan.new_lessons:
                self.state_manager.append_lesson(
                    lesson=nl.lesson,
                    context=nl.context,
                    action=nl.action,
                )

            update_text = Text()
            update_text.append("  State file     ", style="dim")
            update_text.append("CONTINUITY.md", style="bright_cyan")
            update_text.append("  ✓ updated\n", style="green")
            update_text.append("  Backup         ", style="dim")
            update_text.append("history/", style="bright_cyan")
            update_text.append("  ✓ saved\n", style="green")
            update_text.append("  Actions logged ", style="dim")
            update_text.append(str(len(actions)), style="white")
            update_text.append("\n  Blockers       ", style="dim")
            update_text.append(str(len(blockers)), style="white" if not blockers else "red")
            update_text.append("\n  Lessons        ", style="dim")
            update_text.append(str(len(plan.new_lessons)), style="bright_magenta" if plan.new_lessons else "white")
            update_text.append("\n  Notes          ", style="dim")
            update_text.append(str(len(notes)), style="white")

            console.print(_detail_panel(
                "💾 [bold]UPDATE — State Persisted[/bold]",
                update_text,
                border="bright_blue",
                subtitle=f"[dim]{_elapsed(update_start)}[/dim]",
            ))
        except Exception as e:
            stage_status["UPDATE"] = "error"
            console.print(f"  [red bold]ERROR updating state:[/red bold] {e}")

        # ─── Cadence checks (Mon staleness, Fri retro, quarterly prune) ──
        try:
            cadence = self._cadence_checks(
                today=date.today(),
                results=results if plan.tasks else [],
                plan=plan,
                new_lesson_strs=new_lesson_strs,
            )
            if cadence["staleness"]:
                console.print(f"  [yellow]🟡 Staleness sweep: {len(cadence['staleness'])} task(s) flagged into Blockers[/yellow]")
            if cadence["retro"]:
                console.print(f"  [bright_cyan]📝 Retro appended for {cadence['retro']}[/bright_cyan]")
            if cadence["prune"]:
                p = cadence["prune"]
                console.print(f"  [bright_blue]🗄  Quarterly prune: moved {p['moved']} entr(ies); state file {p['lines']} lines[/bright_blue]")
        except Exception as e:
            console.print(f"  [yellow]⚠ cadence checks skipped: {e}[/yellow]")

        step_times["UPDATE"] = time.time() - update_start
        stage_status["UPDATE"] = "done"
        console.print()

        # ═══════════════════════════════════════════════════════════════════
        # STAGE 6: SLEEP (self-paced)
        # ═══════════════════════════════════════════════════════════════════
        stage_status["SLEEP"] = "done"
        console.print(_flowchart("SLEEP", stage_status))
        self._pulse("sleep", cycle_id, agents_done=agents_done)

        sleep_text = Text()
        sleep_text.append("  Next cycle in  ", style="dim")
        sleep_text.append(f"{plan.sleep_minutes} minutes", style="bold bright_cyan")
        sleep_text.append("\n  Determined by  ", style="dim")
        sleep_text.append("agent (based on task urgency and deadlines)", style="white")
        console.print(_detail_panel(
            "😴 [bold]SLEEP — Self-Paced[/bold]",
            sleep_text,
            border="dim",
        ))

        # ─── FINAL SUMMARY ───────────────────────────────────────────────
        completed = sum(1 for r in results if r.status == AgentStatus.COMPLETED)
        failed = sum(1 for r in results if r.status == AgentStatus.FAILED)
        human_needed = sum(1 for r in results if r.status == AgentStatus.NEEDS_HUMAN)

        # Timing breakdown
        timing_table = Table(
            show_header=True, header_style="bold dim",
            border_style="bright_black", pad_edge=True, expand=True,
        )
        timing_table.add_column("Stage", style="white", ratio=2)
        timing_table.add_column("Duration", style="bright_cyan", ratio=1, justify="right")
        timing_table.add_column("", ratio=4)

        total_secs = time.time() - cycle_start
        for stage in STAGES:
            t = step_times.get(stage, 0)
            pct = (t / total_secs * 100) if total_secs > 0 else 0
            bar_len = int(pct / 2.5)
            bar = "█" * bar_len + "░" * (40 - bar_len)
            color = STAGE_COLORS[stage]
            timing_table.add_row(
                f"{STAGE_ICONS[stage]} {stage}",
                f"{t:.2f}s",
                f"[{color}]{bar}[/{color}] [dim]{pct:.0f}%[/dim]",
            )

        timing_table.add_row(
            "[bold]TOTAL[/bold]",
            f"[bold]{total_secs:.2f}s[/bold]",
            "",
        )

        # Final summary panel
        summary_text = Text()
        summary_text.append("  Cycle ID       ", style="dim")
        summary_text.append(cycle_id, style="bold bright_white")
        summary_text.append("\n  Duration       ", style="dim")
        summary_text.append(f"{duration_minutes:.1f} min ({total_secs:.1f}s)", style="white")
        summary_text.append("\n")
        summary_text.append("\n  Tasks          ", style="dim")
        summary_text.append(f"{completed} completed", style="bold green")
        if failed:
            summary_text.append(f"  {failed} failed", style="bold red")
        if human_needed:
            summary_text.append(f"  {human_needed} need human", style="bold yellow")
        summary_text.append("\n  Blocked        ", style="dim")
        summary_text.append(str(len(plan.blocked)), style="red" if plan.blocked else "green")
        summary_text.append("\n  Flags          ", style="dim")
        summary_text.append(str(len(plan.flags)), style="yellow" if plan.flags else "green")
        summary_text.append("\n  State          ", style="dim")
        summary_text.append("✓ persisted", style="green")

        console.print(Panel(
            Group(summary_text, Text(), timing_table),
            title="[bold green]✅ CYCLE COMPLETE[/bold green]",
            border_style="green",
            padding=(1, 2),
        ))

        console.print()
        console.rule("[dim]End of cycle[/dim]", style="bright_black")
        console.print()

        return {
            "status": "completed",
            "cycle_id": cycle_id,
            "duration_minutes": duration_minutes,
            "completed": completed,
            "failed": failed,
            "blocked": len(plan.blocked),
        }

    def run(self) -> dict:
        """Synchronous wrapper for run_cycle."""
        return asyncio.run(self.run_cycle())
