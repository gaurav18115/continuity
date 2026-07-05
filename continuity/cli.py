"""
Continuity CLI — Command-line interface for the Continuity Agent.

Usage:
    continuity run              Run one cycle
    continuity status           Show current state summary
    continuity tasks            Show active tasks with status
    continuity lessons          Show accumulated lessons
    continuity history          Show run history
"""

import logging
import sys

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()


@click.group()
@click.option("--config", default="./continuity.config.yaml", help="Config file path")
@click.option("--verbose", is_flag=True, help="Enable debug logging")
@click.pass_context
def cli(ctx, config, verbose):
    """Continuity — The agent that never stops."""
    ctx.ensure_object(dict)
    ctx.obj["config"] = config

    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


@cli.command()
@click.pass_context
def run(ctx):
    """Run one Continuity cycle."""
    from continuity.runtime import Runtime

    console.print(
        Panel(
            "[bold]Continuity Agent[/bold]\n"
            "The agent that never stops.\n"
            "Created by Gaurav — Mindweave Technologies",
            border_style="cyan",
        )
    )

    try:
        runtime = Runtime(config_path=ctx.obj["config"])
        result = runtime.run()

        if result["status"] == "error":
            console.print(f"\n[red]Cycle failed: {result.get('error')}[/red]")
            sys.exit(1)

        console.print("\n[green]Cycle completed successfully.[/green]")

    except FileNotFoundError as e:
        console.print(f"\n[red]File not found: {e}[/red]")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n[red]Unexpected error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.pass_context
def status(ctx):
    """Show current state summary."""
    from continuity.state import StateManager

    try:
        sm = StateManager()
        state = sm.read()

        # Count tasks by status
        status_counts = {}
        for t in state.tasks:
            status_counts[t.status] = status_counts.get(t.status, 0) + 1
        status_str = ", ".join(f"{v} {k}" for k, v in status_counts.items())

        console.print(
            Panel(
                f"[bold]Operator:[/bold] {state.operator}\n"
                f"[bold]Organization:[/bold] {state.organization}\n"
                f"[bold]Mission:[/bold] {state.mission}\n"
                f"[bold]Ventures:[/bold] {len(state.ventures)}\n"
                f"[bold]Active Tasks:[/bold] {len(state.tasks)} ({status_str})\n"
                f"[bold]Backlog:[/bold] {len(state.backlog)}\n"
                f"[bold]Lessons:[/bold] {len(state.lessons)}\n"
                f"[bold]Connectors:[/bold] {len(state.active_connectors)}",
                title="Continuity Status",
                border_style="cyan",
            )
        )
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.pass_context
def tasks(ctx):
    """Show active tasks with status."""
    from continuity.state import StateManager

    try:
        sm = StateManager()
        state = sm.read()

        STATUS_STYLE = {
            "TODO": "white", "IN_PROGRESS": "bright_yellow",
            "BLOCKED": "red", "DONE": "green", "SKIPPED": "dim",
        }

        table = Table(title="Active Tasks")
        table.add_column("#", style="bold", width=3)
        table.add_column("Task", style="white", ratio=4)
        table.add_column("Venture", style="cyan", ratio=2)
        table.add_column("Owner", style="yellow", width=8)
        table.add_column("Status", ratio=1)
        table.add_column("Deadline", style="dim", ratio=1)

        for i, t in enumerate(state.tasks, 1):
            st_style = STATUS_STYLE.get(t.status, "white")
            table.add_row(
                str(i),
                t.task[:80],
                t.venture,
                t.owner,
                f"[{st_style}]{t.status}[/{st_style}]",
                t.deadline,
            )

        console.print(table)

        if state.backlog:
            console.print(f"\n[dim]{len(state.backlog)} item(s) in backlog[/dim]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


# Alias for backward compat
@cli.command()
@click.option("-n", "--count", default=5, help="Number of tasks to show")
@click.pass_context
def priorities(ctx, count):
    """Show top priorities (alias for active tasks)."""
    from continuity.state import StateManager

    try:
        sm = StateManager()
        state = sm.read()
        active = [t for t in state.tasks if t.status in ("TODO", "IN_PROGRESS")][:count]

        table = Table(title=f"Top {count} Priorities")
        table.add_column("#", style="bold")
        table.add_column("Task", style="white")
        table.add_column("Venture", style="cyan")
        table.add_column("Deadline", style="yellow")

        for i, t in enumerate(active, 1):
            table.add_row(str(i), t.task[:80], t.venture, t.deadline)

        console.print(table)
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.pass_context
def lessons(ctx):
    """Show accumulated lessons."""
    from continuity.state import StateManager

    try:
        sm = StateManager()
        state = sm.read()

        if not state.lessons:
            console.print("[yellow]No lessons yet — will accumulate as cycles run.[/yellow]")
            return

        table = Table(title=f"Lessons ({len(state.lessons)} total)")
        table.add_column("#", style="bold", width=3)
        table.add_column("Lesson", style="white", ratio=3)
        table.add_column("Date", style="dim", width=12)
        table.add_column("Action", style="bright_yellow", ratio=2)

        for i, l in enumerate(state.lessons, 1):
            table.add_row(str(i), l.lesson, l.date, l.action)

        console.print(table)
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.pass_context
def history(ctx):
    """Show run history from CONTINUITY.md."""
    from continuity.state import StateManager

    try:
        sm = StateManager()
        state = sm.read()

        if "## History" in state.raw:
            history_section = state.raw.split("## History")[1].strip()
            if history_section and history_section != "*Empty — first run pending.*":
                console.print(Panel(history_section, title="Run History", border_style="cyan"))
            else:
                console.print("[yellow]No runs yet.[/yellow]")
        else:
            console.print("[yellow]No history section found.[/yellow]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.argument("path", default=".", required=False)
@click.option(
    "--with-claude-md",
    is_flag=True,
    help="Also write a minimal CLAUDE.md telling Claude Code to read CONTINUITY.md first.",
)
@click.option(
    "--force",
    is_flag=True,
    help="Overwrite existing CONTINUITY.md / CLAUDE.md if present.",
)
def init(path, with_claude_md, force):
    """Bootstrap a project with CONTINUITY.md (and optionally CLAUDE.md)."""
    from importlib.resources import files
    from pathlib import Path as _P

    target = _P(path).expanduser().resolve()
    target.mkdir(parents=True, exist_ok=True)

    pkg = files("continuity").joinpath("templates")
    template_state = pkg.joinpath("CONTINUITY.md").read_text(encoding="utf-8")
    template_claude = pkg.joinpath("CLAUDE.md").read_text(encoding="utf-8")

    state_path = target / "CONTINUITY.md"
    if state_path.exists() and not force:
        console.print(f"[yellow]Skipped:[/yellow] {state_path} already exists. Use --force to overwrite.")
    else:
        state_path.write_text(template_state, encoding="utf-8")
        console.print(f"[green]✓[/green] Wrote {state_path}")

    if with_claude_md:
        claude_path = target / "CLAUDE.md"
        if claude_path.exists() and not force:
            console.print(f"[yellow]Skipped:[/yellow] {claude_path} already exists. Use --force to overwrite.")
        else:
            claude_path.write_text(template_claude, encoding="utf-8")
            console.print(f"[green]✓[/green] Wrote {claude_path}")

    console.print(
        Panel(
            f"[bold]Continuity initialized at[/bold] {target}\n\n"
            "Next steps:\n"
            "  1. Edit CONTINUITY.md — replace bootstrap with real Identity\n"
            "  2. export ANTHROPIC_API_KEY=...\n"
            "  3. continuity run",
            border_style="green",
        )
    )


@cli.command()
@click.option(
    "--to",
    "to_version",
    default="0.3",
    show_default=True,
    help="Target framework version. Currently supports 0.3.",
)
@click.option(
    "--file",
    "state_file",
    default="./CONTINUITY.md",
    show_default=True,
    help="Path to CONTINUITY.md to migrate.",
)
def migrate(to_version, state_file):
    """Add v0.3 sections (This Week, Blockers, Decisions Log, Retro Log) to a v0.2 file. Idempotent."""
    from continuity.state import StateManager

    if to_version != "0.3":
        console.print(f"[red]Unsupported target version: {to_version}[/red]")
        sys.exit(1)

    sm = StateManager(state_path=state_file)
    if not sm.state_path.exists():
        console.print(f"[red]File not found:[/red] {sm.state_path}")
        sys.exit(1)

    sm.backup()
    added = sm.migrate_to_v03()
    new_count = sum(1 for v in added.values() if v)

    if new_count == 0:
        console.print("[green]Already at v0.3 — nothing to migrate.[/green]")
    else:
        details = "\n".join(f"  [green]+[/green] {k}" for k, v in added.items() if v)
        console.print(
            Panel(
                f"[bold]Migrated[/bold] {sm.state_path}\n\n{details}\n\n"
                f"[dim]Backup saved in {sm.backup_dir}/[/dim]",
                border_style="green",
            )
        )


def main():
    cli()


if __name__ == "__main__":
    main()
