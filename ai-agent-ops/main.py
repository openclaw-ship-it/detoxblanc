from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from orchestrator import Coordinator, Registry  # noqa: E402

console = Console()


def _build_registry(require_api_key: bool = False) -> Registry:
    """Build registry. Backend tự chọn: nếu có ANTHROPIC_API_KEY -> dùng SDK,
    không thì fallback sang `claude --print` CLI (dùng session auth)."""
    load_dotenv(ROOT / ".env")
    return Registry(
        config_dir=ROOT / "config",
        log_dir=Path(os.getenv("LOG_DIR", ROOT / "logs")),
    )


def cmd_list(args: argparse.Namespace) -> None:
    registry = _build_registry()

    table = Table(title="Agents")
    table.add_column("Name", style="cyan")
    table.add_column("Model")
    table.add_column("Description")
    for a in registry.list_agents():
        table.add_row(a["name"], a.get("model", "-"), a.get("description", ""))
    console.print(table)

    table = Table(title="Workflows")
    table.add_column("Name", style="cyan")
    table.add_column("Steps")
    table.add_column("Description")
    for w in registry.list_workflows():
        table.add_row(w["name"], str(len(w.get("steps", []))), w.get("description", ""))
    console.print(table)


def cmd_run_agent(args: argparse.Namespace) -> None:
    registry = _build_registry()
    coordinator = Coordinator(registry)
    result = coordinator.run_agent(args.name, args.task)
    console.print(Panel(result.output, title=f"[cyan]{result.agent_name}[/cyan]"))
    console.print(
        f"[dim]tokens in={result.input_tokens} out={result.output_tokens} "
        f"time={result.duration_ms}ms[/dim]"
    )


def cmd_run_workflow(args: argparse.Namespace) -> None:
    registry = _build_registry()
    coordinator = Coordinator(registry)
    results = coordinator.run_workflow(args.name, inputs={"user_request": args.task})

    total_in = total_out = 0
    for r in results:
        console.print(Panel(r.output, title=f"[cyan]{r.agent_name}[/cyan]"))
        total_in += r.input_tokens
        total_out += r.output_tokens

    console.print(
        f"[dim]Total tokens: in={total_in} out={total_out} ({len(results)} steps)[/dim]"
    )


def main() -> None:
    parser = argparse.ArgumentParser(prog="ai-agent-ops")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="Liệt kê agent và workflow").set_defaults(func=cmd_list)

    p = sub.add_parser("agent", help="Chạy một agent đơn")
    p.add_argument("name")
    p.add_argument("task")
    p.set_defaults(func=cmd_run_agent)

    p = sub.add_parser("workflow", help="Chạy một workflow")
    p.add_argument("name")
    p.add_argument("task")
    p.set_defaults(func=cmd_run_workflow)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
