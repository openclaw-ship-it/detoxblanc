"""Google Sheets stub.

Local CSV-backed buffer. Agents produce rows (sheet_updater agent returns
pipe-separated); this writes to a CSV with the given columns. Swap for
MCP Google_Sheets in production.
"""
from __future__ import annotations

import csv
from pathlib import Path


class SheetStub:
    def __init__(self, path: str | Path, columns: list[str]):
        self.path = Path(path)
        self.columns = columns
        if not self.path.exists():
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("w", newline="", encoding="utf-8") as fh:
                csv.writer(fh).writerow(columns)

    def append_rows(self, rows: list[list[str]]) -> int:
        with self.path.open("a", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            for r in rows:
                padded = (r + [""] * len(self.columns))[: len(self.columns)]
                w.writerow(padded)
        return len(rows)

    def parse_agent_output(self, text: str) -> list[list[str]]:
        rows: list[list[str]] = []
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            rows.append([c.strip() for c in line.split("|")])
        return rows
