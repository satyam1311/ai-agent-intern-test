"""Interactive and Batch Command-Line Interface for Aster & Row Support Agent."""

import sys
import argparse
from pathlib import Path

# UTF-8 encoding configuration
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.agent.orchestrator import AgentOrchestrator
from src.agent.session import SessionManager
from src.config import DEBUG_MODE
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.table import Table

console = Console(force_terminal=True, legacy_windows=False)

def print_response(resp, debug: bool = False):
    console.print()
    # Main Answer Panel
    console.print(Panel(Markdown(resp.answer), title="[bold green]Aster & Row Support Agent[/bold green]", border_style="green"))

    # Source Citations
    if resp.sources:
        src_table = Table(title="Sources & Authority", show_header=True, header_style="bold cyan")
        src_table.add_column("Document", style="cyan")
        src_table.add_column("Section / Heading", style="magenta")
        for s in resp.sources:
            src_table.add_row(s.filename, s.heading)
        console.print(src_table)

    # Human Handoff Alert
    if resp.handoff:
        reason_text = f" Reason: {resp.handoff_reason}" if resp.handoff_reason else ""
        console.print(Panel(f"[bold yellow]HUMAN HANDOFF RECOMMENDED[/bold yellow]{reason_text}", border_style="yellow"))

    # Debug Trace
    if debug and resp.trace:
        console.print(Panel(str(resp.trace), title="[bold blue]Trace & Observability Log[/bold blue]", border_style="blue"))
    console.print()

def interactive_session(debug: bool = False):
    orchestrator = AgentOrchestrator()
    session_id = f"cli_{int(Path(__file__).stat().st_mtime)}"
    
    console.print(
        Panel.fit(
            "[bold cyan]Aster & Row AI Support Agent — Interactive CLI[/bold cyan]\n"
            "Ask about products, return windows, shipping, warranty, or track your orders (e.g. ORD-1007).\n"
            "Type [bold red]'exit'[/bold red] or [bold red]'quit'[/bold red] to end the session.",
            border_style="cyan"
        )
    )

    while True:
        try:
            user_input = console.input("[bold yellow]You > [/bold yellow]").strip()
            if not user_input:
                continue
            if user_input.lower() in ("exit", "quit", "q"):
                console.print("[dim]Ending support session. Have a great day![/dim]")
                break

            resp = orchestrator.process_message(user_input, session_id=session_id, debug=debug)
            print_response(resp, debug=debug)

        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Session terminated.[/dim]")
            break

def main():
    parser = argparse.ArgumentParser(description="Aster & Row AI Support Agent CLI")
    parser.add_argument("--query", "-q", type=str, help="Single query to process in batch mode")
    parser.add_argument("--session-id", "-s", type=str, default="cli_default", help="Session ID for conversation state")
    parser.add_argument("--debug", "-d", action="store_true", default=DEBUG_MODE, help="Enable structured trace and debug logging")
    args = parser.parse_args()

    if args.query:
        orchestrator = AgentOrchestrator()
        resp = orchestrator.process_message(args.query, session_id=args.session_id, debug=args.debug)
        print_response(resp, debug=args.debug)
    else:
        interactive_session(debug=args.debug)

if __name__ == "__main__":
    main()
