"""FastAPI live dashboard.

Usage:
    pip install fastapi uvicorn
    python scripts/live_dashboard.py       # http://localhost:8765

Serves the generated dashboard.html and a /api/runs endpoint that returns
JSON of current logs. The page polls the endpoint every 5s.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

try:
    from fastapi import FastAPI
    from fastapi.responses import HTMLResponse, JSONResponse
    import uvicorn
except ImportError:
    print("Install deps first: pip install fastapi uvicorn", file=sys.stderr)
    sys.exit(1)

from scripts.make_dashboard import build_html  # noqa: E402

app = FastAPI(title="ai-agent-ops live dashboard")


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    html = build_html()
    poll = """
<script>
setTimeout(() => location.reload(), 10000);
</script>
"""
    return html + poll


@app.get("/api/runs")
def runs() -> JSONResponse:
    log_dir = ROOT / "logs"
    out = []
    for log in sorted(log_dir.glob("*.jsonl")):
        for line in log.read_text(encoding="utf-8").splitlines():
            if line.strip():
                out.append(json.loads(line))
    return JSONResponse(out)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8765, log_level="info")
