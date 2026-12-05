from __future__ import annotations

from pathlib import Path


def read_file(path: str | Path, max_bytes: int = 200_000) -> str:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(str(p))
    data = p.read_bytes()[:max_bytes]
    return data.decode("utf-8", errors="replace")


def write_file(path: str | Path, content: str, *, append: bool = False) -> int:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    mode = "a" if append else "w"
    with p.open(mode, encoding="utf-8") as fh:
        fh.write(content)
    return len(content)


def list_files(root: str | Path, pattern: str = "*") -> list[str]:
    p = Path(root)
    return sorted(str(x.relative_to(p)) for x in p.rglob(pattern) if x.is_file())
