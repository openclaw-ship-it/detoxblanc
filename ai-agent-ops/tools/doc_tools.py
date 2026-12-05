"""Local Markdown doc writer. Swap for Claude_Docs MCP in production."""
from __future__ import annotations

from pathlib import Path


class DocStub:
    def __init__(self, out_dir: str | Path = "./docs/out"):
        self.out_dir = Path(out_dir)
        self.out_dir.mkdir(parents=True, exist_ok=True)

    def create(self, title: str, content: str) -> str:
        safe = "".join(c for c in title if c.isalnum() or c in "-_ ").strip().replace(" ", "_")
        path = self.out_dir / f"{safe or 'untitled'}.md"
        path.write_text(f"# {title}\n\n{content}\n", encoding="utf-8")
        return str(path)

    def append(self, path: str | Path, content: str) -> int:
        p = Path(path)
        with p.open("a", encoding="utf-8") as fh:
            fh.write("\n" + content + "\n")
        return p.stat().st_size
