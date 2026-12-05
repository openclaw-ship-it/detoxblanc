"""Export all runs from logs/*.jsonl into a single CSV for analysis."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from orchestrator.cost import estimate_cost  # noqa: E402

LOG_DIR = ROOT / "logs"
OUT = ROOT / "runs.csv"


def main() -> None:
    cols = [
        "agent_name", "backend", "model_guess",
        "input_tokens", "output_tokens", "duration_ms",
        "est_input_usd", "est_output_usd", "est_total_usd",
        "stopped_reason", "task", "source_file",
    ]
    rows = 0
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for log in sorted(LOG_DIR.glob("*.jsonl")):
            for line in log.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line:
                    continue
                e = json.loads(line)
                model = "claude-opus-4-7"
                c = estimate_cost(model, e.get("input_tokens", 0), e.get("output_tokens", 0))
                w.writerow([
                    e.get("agent_name", ""),
                    e.get("backend", ""),
                    model,
                    e.get("input_tokens", 0),
                    e.get("output_tokens", 0),
                    e.get("duration_ms", 0),
                    f"{c.input_usd:.6f}",
                    f"{c.output_usd:.6f}",
                    f"{c.total_usd:.6f}",
                    e.get("stopped_reason", ""),
                    (e.get("task", "") or "")[:200].replace("\n", " "),
                    log.name,
                ])
                rows += 1
    print(f"Wrote {OUT} ({rows} rows)")


if __name__ == "__main__":
    main()
