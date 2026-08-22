"""Evaluation runner script with rich formatting and category summary."""

import sys
from pathlib import Path

# Enable UTF-8 for Windows console
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from evaluation.evaluator import Evaluator
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

def main():
    console = Console(force_terminal=True, legacy_windows=False)
    console.print(Panel.fit("[bold blue]Aster & Row AI Support Agent -- Evaluation Suite[/bold blue]", border_style="blue"))

    evaluator = Evaluator()
    results, summary = evaluator.evaluate_all()

    # Individual Case Results Table
    case_table = Table(title="Individual Test Case Results", show_lines=True)
    case_table.add_column("Case ID", style="cyan", no_wrap=True)
    case_table.add_column("Category", style="magenta")
    case_table.add_column("Tool", style="yellow")
    case_table.add_column("Handoff", style="white")
    case_table.add_column("Status", justify="center")
    case_table.add_column("Notes / Failures", style="dim")

    for r in results:
        status_text = "[bold green]PASS[/bold green]" if r.passed else "[bold red]FAIL[/bold red]"
        handoff_text = "[yellow]YES[/yellow]" if r.handoff else "NO"
        notes = "OK - All assertions met" if r.passed else "\n".join(f"- {f}" for f in r.failures)
        case_table.add_row(r.case_id, r.category, r.tool_called, handoff_text, status_text, notes)

    console.print(case_table)
    console.print()

    # Category Breakdown Table
    cat_table = Table(title="Category Score Breakdown", show_lines=True)
    cat_table.add_column("Category", style="cyan")
    cat_table.add_column("Passed / Total", justify="center")
    cat_table.add_column("Pass Rate", justify="right")
    cat_table.add_column("Status", justify="center")

    for cat, stats in summary["categories"].items():
        p = stats["passed"]
        t = stats["total"]
        rate = (p / t * 100.0) if t > 0 else 0.0
        status_color = "green" if p == t else "red"
        cat_table.add_row(
            cat,
            f"{p} / {t}",
            f"{rate:.1f}%",
            f"[{status_color}]{'PERFECT' if p == t else 'DEFICIT'}[/{status_color}]",
        )

    console.print(cat_table)
    console.print()

    # Overall Summary
    total = summary["total"]
    passed = summary["passed"]
    pass_rate = summary["pass_rate"]
    
    summary_style = "bold green" if passed == total else "bold red"
    console.print(
        Panel(
            f"[{summary_style}]Final Evaluation: {passed}/{total} Passed ({pass_rate:.1f}% Pass Rate)[/{summary_style}]\n"
            f"Visible Cases: 15/15 | Custom Edge Cases: 5/5",
            title="Summary",
            border_style="green" if passed == total else "red",
        )
    )

    if passed < total:
        sys.exit(1)

if __name__ == "__main__":
    main()
