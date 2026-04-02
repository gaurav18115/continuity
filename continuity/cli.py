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


# Keep 'priorities' as alias for backward compat
@cli.command()
@click.option("-n", "--count", default=5, help="Number of tasks to show")
@click.pass_context
def priorities(ctx, count):
    """Show top priorities (alias for tasks)."""
    from continuity.state import StateManager

    try:
        sm = StateManager()
        top = sm.get_top_priorities(n=count)

        table = Table(title=f"Top {count} Priorities")
        table.add_column("#", style="bold")
        table.add_column("Task", style="white")
        table.add_column("Venture", style="cyan")
        table.add_column("Deadline", style="yellow")

        for p in top:
            table.add_row(str(p.rank), p.description, p.venture, p.deadline)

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


def main():
    cli(obj={})


if __name__ == "__main__":
    main()
