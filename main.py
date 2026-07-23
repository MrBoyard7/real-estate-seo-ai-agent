"""
main.py
-------
CLI entrypoint for the Real Estate SEO AI Agent.

Usage:
    python main.py --area "dubai-marina"
    python main.py --url "https://yoursite.com/dubai-marina" --competitor "https://bayut.com/..."
    python main.py --batch
    python main.py --area "downtown-dubai" --format json
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import typer
import yaml
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

from agents.graph import seo_agent
from agents.state import AgentState
from config.settings import get_settings
from utils.logger import configure_logging

app = typer.Typer(
    name="seo-agent",
    help="🏙️ Real Estate SEO AI Agent — Competitive content analysis powered by Claude",
    add_completion=False,
)
console = Console()
settings = get_settings()


@app.command()
def analyze(
    area: str | None = typer.Option(
        None,
        "--area",
        "-a",
        help="Area name (must match a key in config/targets.yaml)",
    ),
    our_url: str | None = typer.Option(
        None,
        "--url",
        "-u",
        help="Our area guide URL (use with --competitor)",
    ),
    competitor_url: str | None = typer.Option(
        None,
        "--competitor",
        "-c",
        help="Competitor URL to compare against",
    ),
    output_format: str = typer.Option(
        "markdown",
        "--format",
        "-f",
        help="Output format: markdown | json | both",
    ),
    batch: bool = typer.Option(
        False,
        "--batch",
        "-b",
        help="Run analysis for all areas in config/targets.yaml",
    ),
) -> None:
    """Run the SEO analysis agent."""
    configure_logging(settings)

    if batch:
        asyncio.run(_run_batch(output_format))
    elif area:
        asyncio.run(_run_from_config(area, output_format))
    elif our_url and competitor_url:
        asyncio.run(_run_single(our_url, competitor_url, area or "Custom Area", output_format))
    else:
        console.print(
            Panel(
                "[red]Please provide either --area, --batch, or both --url and --competitor.[/red]",
                title="❌ Invalid arguments",
            )
        )
        raise typer.Exit(1)


async def _run_from_config(area_slug: str, output_format: str) -> None:
    """Load URL pair from targets.yaml and run analysis."""
    targets_path = Path("config/targets.yaml")
    if not targets_path.exists():
        console.print("[red]config/targets.yaml not found.[/red]")
        raise typer.Exit(1)

    with open(targets_path) as f:
        targets = yaml.safe_load(f)

    # Find matching area (by name or slug)
    area_data = next(
        (a for a in targets["areas"] if a["name"].lower().replace(" ", "-") == area_slug.lower()),
        None,
    )
    if not area_data:
        console.print(f"[red]Area '{area_slug}' not found in targets.yaml.[/red]")
        raise typer.Exit(1)

    await _run_single(
        our_url=area_data["our_url"],
        competitor_url=area_data["competitor_url"],
        area_name=area_data["name"],
        output_format=output_format,
    )


async def _run_batch(output_format: str) -> None:
    """Run analysis for all areas in targets.yaml sequentially."""
    targets_path = Path("config/targets.yaml")
    with open(targets_path) as f:
        targets = yaml.safe_load(f)

    areas = targets.get("areas", [])
    console.print(f"\n🚀 Running batch analysis for [bold]{len(areas)}[/bold] areas...\n")

    for i, area_data in enumerate(areas, 1):
        console.rule(f"[{i}/{len(areas)}] {area_data['name']}")
        await _run_single(
            our_url=area_data["our_url"],
            competitor_url=area_data["competitor_url"],
            area_name=area_data["name"],
            output_format=output_format,
        )


async def _run_single(
    our_url: str,
    competitor_url: str,
    area_name: str,
    output_format: str,
) -> None:
    """Run the full agent graph for a single URL pair."""
    initial_state: AgentState = {
        "area_name": area_name,
        "our_url": our_url,
        "competitor_url": competitor_url,
        "output_format": output_format,
        "crawl_errors": [],
        "retry_count": 0,
    }

    console.print(f"\n[bold blue]📍 Area:[/bold blue] {area_name}")
    console.print(f"[dim]Our URL:[/dim] {our_url}")
    console.print(f"[dim]Competitor:[/dim] {competitor_url}\n")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Running SEO agent...", total=None)

        result: AgentState = await seo_agent.ainvoke(initial_state)

        progress.update(task, description="✅ Complete!")

    if result.get("error"):
        console.print(f"\n[red]❌ Agent error:[/red] {result['error']}")
        return

    report = result.get("report")
    if report:
        _print_summary(report, result.get("report_path", ""))


def _print_summary(report, report_path: str) -> None:
    """Print a rich summary table to the terminal."""
    table = Table(title=f"📊 SEO Score Summary — {report.area_name}", show_header=True)
    table.add_column("Factor", style="cyan")
    table.add_column("Our Score", justify="right")
    table.add_column("Competitor", justify="right")
    table.add_column("Gap", justify="right")

    for f in report.seo_score.factor_scores:
        delta = f.our_score - f.competitor_score
        gap_str = f"[green]+{delta:.0f}[/green]" if delta >= 0 else f"[red]{delta:.0f}[/red]"
        table.add_row(f.factor, f"{f.our_score:.0f}/10", f"{f.competitor_score:.0f}/10", gap_str)

    table.add_section()
    total_delta = report.seo_score.score_delta
    if total_delta >= 0:
        total_str = f"[green]+{total_delta:.0f}[/green]"
    else:
        total_str = f"[red]{total_delta:.0f}[/red]"
    table.add_row(
        "[bold]TOTAL[/bold]",
        f"[bold]{report.seo_score.our_total:.0f}/100[/bold]",
        f"[bold]{report.seo_score.competitor_total:.0f}/100[/bold]",
        total_str,
    )

    console.print()
    console.print(table)
    high_count = len(report.high_priority_recommendations)
    console.print(f"\n✅ [bold]{high_count}[/bold] high-priority actions identified")
    console.print(f"📄 Report saved to: [bold]{report_path}[/bold]\n")


if __name__ == "__main__":
    app()
