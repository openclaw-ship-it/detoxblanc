"""Immutable audit log — append-only JSONL with per-line checksum chain.

Each line: { "ts", "actor", "action", "subject", "data", "prev_hash", "hash" }.
"hash" = sha256(prev_hash + line_content). Tamper-evident: breaking any line
invalidates every subsequent hash.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path


class AuditLog:
    def __init__(self, path: str | Path = "./logs/audit.jsonl"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _last_hash(self) -> str:
        if not self.path.exists():
            return "0" * 64
        last_line = ""
        with self.path.open("rb") as fh:
            for line in fh:
                if line.strip():
                    last_line = line.decode("utf-8")
        if not last_line:
            return "0" * 64
        try:
            return json.loads(last_line).get("hash", "0" * 64)
        except json.JSONDecodeError:
            return "0" * 64

    def record(self, actor: str, action: str, subject: str, data: dict | None = None) -> str:
        prev = self._last_hash()
        entry = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "actor": actor,
            "action": action,
            "subject": subject,
            "data": data or {},
            "prev_hash": prev,
        }
        payload = json.dumps(entry, ensure_ascii=False, sort_keys=True)
        entry["hash"] = hashlib.sha256((prev + payload).encode("utf-8")).hexdigest()
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry["hash"]

    def verify(self) -> tuple[bool, int]:
        """Returns (ok, lines_checked)."""
        if not self.path.exists():
            return True, 0
        prev = "0" * 64
        count = 0
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            entry = json.loads(line)
            if entry.get("prev_hash") != prev:
                return False, count
            recomputed = dict(entry)
            stored = recomputed.pop("hash")
            payload = json.dumps(recomputed, ensure_ascii=False, sort_keys=True)
            expected = hashlib.sha256((entry["prev_hash"] + payload).encode("utf-8")).hexdigest()
            if expected != stored:
                return False, count
            prev = stored
            count += 1
        return True, count
