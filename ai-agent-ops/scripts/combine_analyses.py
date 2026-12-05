"""Đọc toàn bộ output của agent `analyst` trong logs, gộp lại và chạy qua `planner`.

Usage:
    python scripts/combine_analyses.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel

from orchestrator import Coordinator, Registry

console = Console()
load_dotenv(ROOT / ".env")


def load_analyst_outputs() -> list[dict]:
    log = ROOT / "logs" / "analyst.jsonl"
    entries: list[dict] = []
    with log.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                entries.append(json.loads(line))
    return entries


def main() -> None:
    entries = load_analyst_outputs()
    if len(entries) < 2:
        console.print(f"[red]Cần ít nhất 2 bản phân tích trong log; hiện có {len(entries)}.[/red]")
        sys.exit(1)

    recent = entries[-2:]
    combined_input = "\n\n".join(
        f"## Phân tích #{i+1}\nYêu cầu gốc: {e['task']}\n\n{e['output']}"
        for i, e in enumerate(recent)
    )

    console.print(
        f"[dim]Gộp {len(recent)} bản phân tích gần nhất. "
        f"Tổng {sum(len(e['output']) for e in recent)} ký tự.[/dim]"
    )

    registry = Registry(config_dir=ROOT / "config", log_dir=ROOT / "logs")
    coordinator = Coordinator(registry)
    result = coordinator.run_agent(
        "planner",
        task="Tổng hợp các phân tích dưới đây thành MỘT kế hoạch triển khai duy nhất.",
        context=combined_input,
    )

    console.print(Panel(result.output, title=f"[cyan]{result.agent_name}[/cyan]"))
    console.print(
        f"[dim]tokens in={result.input_tokens} out={result.output_tokens} "
        f"time={result.duration_ms}ms backend={result.backend}[/dim]"
    )


if __name__ == "__main__":
    main()
