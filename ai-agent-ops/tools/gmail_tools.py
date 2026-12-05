"""Thin wrapper around the Gmail MCP server.

Inside Claude Code the MCP tools (mcp__Gmail__*) are called directly by the
model, not from Python. This module provides a Python-facing stub so that
local scripts can simulate the same operations or queue messages for the
model to send. In production the stub can be swapped for the real
google-api-python-client call.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import json
import time


@dataclass
class EmailDraft:
    to: list[str]
    subject: str
    body: str
    cc: list[str] = field(default_factory=list)
    attachments: list[str] = field(default_factory=list)


class GmailStub:
    """File-backed queue. Agents write drafts here; a human reviews and sends."""

    def __init__(self, queue_dir: str | Path = "./outbox"):
        self.queue_dir = Path(queue_dir)
        self.queue_dir.mkdir(parents=True, exist_ok=True)

    def queue_draft(self, draft: EmailDraft) -> str:
        ts = time.strftime("%Y%m%d_%H%M%S")
        fname = f"{ts}_{draft.subject[:40].replace(' ', '_')}.json"
        out = self.queue_dir / fname
        out.write_text(
            json.dumps(
                {
                    "to": draft.to,
                    "cc": draft.cc,
                    "subject": draft.subject,
                    "body": draft.body,
                    "attachments": draft.attachments,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        return str(out)

    def list_drafts(self) -> list[str]:
        return sorted(str(p) for p in self.queue_dir.glob("*.json"))
