"""Sinh dashboard HTML tự chứa từ config + logs.

Usage:
    python scripts/make_dashboard.py [output_path]
"""
from __future__ import annotations

import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def _read_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}


def _read_runs() -> list[dict]:
    runs: list[dict] = []
    log_dir = ROOT / "logs"
    if not log_dir.exists():
        return runs
    for log in sorted(log_dir.glob("*.jsonl")):
        mtime = log.stat().st_mtime
        for i, line in enumerate(log.read_text(encoding="utf-8").splitlines()):
            line = line.strip()
            if not line:
                continue
            entry = json.loads(line)
            entry["_source_file"] = log.name
            entry["_file_mtime"] = mtime
            entry["_line_no"] = i
            runs.append(entry)
    return runs


def _fmt_ms(ms: int) -> str:
    if ms < 1000:
        return f"{ms} ms"
    return f"{ms/1000:.1f} s"


def _fmt_tokens(n: int) -> str:
    if n < 1000:
        return str(n)
    return f"{n/1000:.1f}k"


def _escape(s: str) -> str:
    return html.escape(s, quote=True)


def _agent_card(a: dict) -> str:
    name = _escape(a["name"])
    desc = _escape(a.get("description", ""))
    model = _escape(a.get("model", "-"))
    temp = a.get("temperature", 1.0)
    mt = a.get("max_tokens", 4096)
    return f"""
    <article class="agent">
      <header>
        <span class="agent-dot" aria-hidden="true"></span>
        <h3>{name}</h3>
      </header>
      <p class="agent-desc">{desc}</p>
      <dl class="agent-meta">
        <div><dt>model</dt><dd>{model}</dd></div>
        <div><dt>temp</dt><dd>{temp}</dd></div>
        <div><dt>max_tokens</dt><dd>{mt}</dd></div>
      </dl>
    </article>
    """


def _workflow_card(w: dict) -> str:
    name = _escape(w["name"])
    desc = _escape(w.get("description", ""))
    steps = w.get("steps", [])
    step_items = []
    for i, step in enumerate(steps, 1):
        agent = _escape(step["agent"])
        as_key = step.get("as")
        label = f" → <code>{_escape(as_key)}</code>" if as_key else ""
        step_items.append(
            f'<li><span class="step-num">{i}</span><span class="step-agent">{agent}</span>{label}</li>'
        )
    return f"""
    <article class="workflow">
      <header>
        <h3>{name}</h3>
        <span class="badge">{len(steps)} bước</span>
      </header>
      <p class="workflow-desc">{desc}</p>
      <ol class="steps">{''.join(step_items)}</ol>
    </article>
    """


def _run_row(r: dict, idx: int) -> str:
    agent = _escape(r["agent_name"])
    task = _escape(r["task"][:120] + ("…" if len(r["task"]) > 120 else ""))
    ts = datetime.fromtimestamp(r["_file_mtime"], tz=timezone.utc).strftime("%Y-%m-%d %H:%M")
    in_tok = _fmt_tokens(r.get("input_tokens", 0))
    out_tok = _fmt_tokens(r.get("output_tokens", 0))
    dur = _fmt_ms(r.get("duration_ms", 0))
    backend = _escape(r.get("backend", "-"))
    return f"""
    <tr>
      <td><button class="row-toggle" aria-controls="out-{idx}" aria-expanded="false">▸</button></td>
      <td><span class="chip chip-{agent}">{agent}</span></td>
      <td class="task-cell">{task}</td>
      <td class="num">{in_tok}</td>
      <td class="num">{out_tok}</td>
      <td class="num">{dur}</td>
      <td><code>{backend}</code></td>
      <td class="ts">{ts}</td>
    </tr>
    <tr class="row-detail" id="out-{idx}" hidden>
      <td colspan="8"><pre>{_escape(r['output'])}</pre></td>
    </tr>
    """


def _kpi(label: str, value: str, sub: str = "") -> str:
    return f"""
    <div class="kpi">
      <div class="kpi-value">{value}</div>
      <div class="kpi-label">{label}</div>
      {f'<div class="kpi-sub">{sub}</div>' if sub else ''}
    </div>
    """


def build_html() -> str:
    agents = _read_yaml(ROOT / "config" / "agents.yaml").get("agents", [])
    workflows = _read_yaml(ROOT / "config" / "workflows.yaml").get("workflows", [])
    runs = _read_runs()

    total_in = sum(r.get("input_tokens", 0) for r in runs)
    total_out = sum(r.get("output_tokens", 0) for r in runs)
    total_ms = sum(r.get("duration_ms", 0) for r in runs)
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    agents_html = "\n".join(_agent_card(a) for a in agents) or "<p class='empty'>Chưa có agent.</p>"
    workflows_html = "\n".join(_workflow_card(w) for w in workflows) or "<p class='empty'>Chưa có workflow.</p>"
    rows_html = "\n".join(_run_row(r, i) for i, r in enumerate(runs)) if runs else '<tr><td colspan="8" class="empty">Chưa có lần chạy nào.</td></tr>'

    kpis = "\n".join([
        _kpi("Agents", str(len(agents)), f"{len(workflows)} workflows"),
        _kpi("Lần chạy", str(len(runs)), f"từ {len({r['agent_name'] for r in runs}) if runs else 0} agent"),
        _kpi("Tokens out", _fmt_tokens(total_out), f"in {_fmt_tokens(total_in)}"),
        _kpi("Thời gian", _fmt_ms(total_ms), f"≈ {total_ms/max(len(runs),1)/1000:.1f}s / run"),
    ])

    return f"""<title>Agent Ops Console</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>
/* Layout: band structure — header, KPIs, two grids (agents, workflows), run log table.
   Direction: mission-control lite — quiet neutrals with one emerald accent for state. */
:root {{
  --bg: #fafaf7;
  --surface: #ffffff;
  --surface-sunk: #f2f1ec;
  --fg: #1a1a18;
  --muted: #605e58;
  --faint: #a7a5a0;
  --border: #e6e4de;
  --accent: #0f766e;
  --accent-soft: #d1fae5;
  --warn: #92400e;
  --warn-soft: #fef3c7;
  --mono: 'JetBrains Mono', ui-monospace, 'SF Mono', Menlo, Consolas, monospace;
  --sans: 'Inter', system-ui, -apple-system, sans-serif;
  --display: 'Space Grotesk', var(--sans);
}}
@media (prefers-color-scheme: dark) {{
  :root:not([data-theme="light"]) {{
    --bg: #11110f;
    --surface: #1a1a18;
    --surface-sunk: #242421;
    --fg: #f0efea;
    --muted: #a7a5a0;
    --faint: #605e58;
    --border: #2d2d2a;
    --accent: #34d399;
    --accent-soft: #064e3b;
    --warn: #fbbf24;
    --warn-soft: #422c0b;
    color-scheme: dark;
  }}
}}
:root[data-theme="dark"] {{
  --bg: #11110f;
  --surface: #1a1a18;
  --surface-sunk: #242421;
  --fg: #f0efea;
  --muted: #a7a5a0;
  --faint: #605e58;
  --border: #2d2d2a;
  --accent: #34d399;
  --accent-soft: #064e3b;
  --warn: #fbbf24;
  --warn-soft: #422c0b;
  color-scheme: dark;
}}

body {{
  background: var(--bg);
  color: var(--fg);
  font-family: var(--sans);
  font-size: 15px;
  line-height: 1.5;
  padding-left: max(16px, env(safe-area-inset-left, 0px));
  padding-right: max(16px, env(safe-area-inset-right, 0px));
  padding-block: 32px;
}}
.wrap {{ max-width: 1120px; margin: 0 auto; }}

header.page {{
  display: flex; align-items: baseline; justify-content: space-between;
  gap: 24px; flex-wrap: wrap;
  padding-bottom: 20px; border-bottom: 1px solid var(--border); margin-bottom: 24px;
}}
header.page h1 {{
  font-family: var(--display); font-weight: 600; font-size: 28px;
  letter-spacing: -0.015em; margin: 0; text-wrap: balance;
}}
header.page .sub {{ color: var(--muted); font-size: 13px; font-family: var(--mono); }}
header.page .live {{
  display: inline-flex; align-items: center; gap: 6px;
  color: var(--accent); font-size: 12px; font-family: var(--mono);
  text-transform: uppercase; letter-spacing: 0.08em;
}}
header.page .live::before {{
  content: ""; width: 7px; height: 7px; border-radius: 50%;
  background: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft);
}}

/* KPI row */
.kpis {{
  display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px;
  margin-bottom: 36px;
}}
@media (max-width: 720px) {{
  .kpis {{ grid-template-columns: repeat(2, 1fr); }}
}}
.kpi {{
  background: var(--surface); border: 1px solid var(--border);
  padding: 16px 18px; border-radius: 4px;
}}
.kpi-value {{
  font-family: var(--display); font-weight: 600; font-size: 28px;
  font-variant-numeric: tabular-nums; letter-spacing: -0.02em; line-height: 1.1;
}}
.kpi-label {{
  color: var(--muted); font-size: 11px; font-family: var(--mono);
  text-transform: uppercase; letter-spacing: 0.08em; margin-top: 6px;
}}
.kpi-sub {{ color: var(--faint); font-size: 12px; margin-top: 4px; font-family: var(--mono); }}

section {{ margin-bottom: 40px; }}
section > h2 {{
  font-family: var(--display); font-weight: 600; font-size: 18px;
  margin: 0 0 16px; padding-bottom: 8px;
  border-bottom: 1px solid var(--border);
  display: flex; align-items: baseline; justify-content: space-between;
}}
section > h2 .count {{
  font-family: var(--mono); font-size: 12px; color: var(--muted); font-weight: 400;
}}

/* Agent cards */
.grid {{
  display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 12px;
}}
.agent {{
  background: var(--surface); border: 1px solid var(--border);
  padding: 16px; border-radius: 4px; min-width: 0;
}}
.agent header {{
  display: flex; align-items: center; gap: 8px; margin-bottom: 8px;
}}
.agent h3 {{
  font-family: var(--mono); font-size: 14px; font-weight: 600;
  margin: 0; color: var(--fg);
}}
.agent-dot {{
  width: 8px; height: 8px; border-radius: 50%; background: var(--accent);
}}
.agent-desc {{
  margin: 0 0 12px; color: var(--muted); font-size: 13px; line-height: 1.45;
}}
.agent-meta {{
  display: flex; gap: 14px; margin: 0;
  padding-top: 12px; border-top: 1px dashed var(--border);
}}
.agent-meta > div {{ min-width: 0; }}
.agent-meta dt {{
  font-size: 10px; font-family: var(--mono); color: var(--faint);
  text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 2px;
}}
.agent-meta dd {{
  margin: 0; font-family: var(--mono); font-size: 12px;
  font-variant-numeric: tabular-nums;
}}

/* Workflow cards */
.workflow {{
  background: var(--surface); border: 1px solid var(--border);
  padding: 16px; border-radius: 4px; min-width: 0;
}}
.workflow header {{
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
  margin-bottom: 6px;
}}
.workflow h3 {{
  font-family: var(--mono); font-size: 14px; font-weight: 600; margin: 0;
}}
.badge {{
  font-family: var(--mono); font-size: 11px; color: var(--accent);
  background: var(--accent-soft); padding: 2px 8px; border-radius: 2px;
}}
.workflow-desc {{ color: var(--muted); font-size: 13px; margin: 0 0 12px; }}
.steps {{ list-style: none; padding: 0; margin: 0;
  display: flex; flex-direction: column; gap: 6px;
}}
.steps li {{
  display: flex; align-items: center; gap: 10px;
  font-family: var(--mono); font-size: 12px;
  padding: 6px 10px; background: var(--surface-sunk); border-radius: 2px;
}}
.step-num {{
  font-size: 10px; color: var(--faint); min-width: 14px;
}}
.step-agent {{ color: var(--fg); font-weight: 500; }}
.steps code {{
  color: var(--accent); background: transparent; font-size: 11px;
}}

/* Run table */
.table-wrap {{ overflow-x: auto; border: 1px solid var(--border); border-radius: 4px; }}
table.runs {{
  width: 100%; border-collapse: collapse; font-size: 13px;
  background: var(--surface);
}}
table.runs thead th {{
  text-align: left; font-family: var(--mono); font-size: 11px;
  color: var(--muted); text-transform: uppercase; letter-spacing: 0.05em;
  padding: 10px 12px; border-bottom: 1px solid var(--border);
  font-weight: 500; white-space: nowrap;
}}
table.runs td {{
  padding: 10px 12px; border-top: 1px solid var(--border);
  vertical-align: top;
}}
table.runs tbody tr:first-child td {{ border-top: 0; }}
.task-cell {{ min-width: 220px; max-width: 340px; color: var(--fg); }}
.num {{
  font-family: var(--mono); font-variant-numeric: tabular-nums;
  text-align: right; white-space: nowrap;
}}
.ts {{ font-family: var(--mono); color: var(--faint); font-size: 12px; white-space: nowrap; }}
code {{
  font-family: var(--mono); font-size: 12px;
  background: var(--surface-sunk); padding: 1px 6px; border-radius: 2px;
}}
.chip {{
  display: inline-block; font-family: var(--mono); font-size: 11px;
  padding: 2px 8px; border-radius: 2px; font-weight: 500;
  background: var(--surface-sunk); color: var(--fg);
}}
.chip-analyst {{ background: #dbeafe; color: #1e40af; }}
.chip-writer  {{ background: #fef3c7; color: #92400e; }}
.chip-reviewer {{ background: #fce7f3; color: #9d174d; }}
.chip-planner {{ background: var(--accent-soft); color: var(--accent); }}
@media (prefers-color-scheme: dark) {{
  :root:not([data-theme="light"]) .chip-analyst {{ background: #1e3a8a; color: #bfdbfe; }}
  :root:not([data-theme="light"]) .chip-writer  {{ background: #78350f; color: #fde68a; }}
  :root:not([data-theme="light"]) .chip-reviewer {{ background: #831843; color: #fbcfe8; }}
}}
:root[data-theme="dark"] .chip-analyst {{ background: #1e3a8a; color: #bfdbfe; }}
:root[data-theme="dark"] .chip-writer  {{ background: #78350f; color: #fde68a; }}
:root[data-theme="dark"] .chip-reviewer {{ background: #831843; color: #fbcfe8; }}

.row-toggle {{
  background: none; border: 1px solid var(--border);
  color: var(--muted); font-family: var(--mono); font-size: 11px;
  width: 22px; height: 22px; border-radius: 2px; cursor: pointer;
  padding: 0; line-height: 1;
}}
.row-toggle:hover {{ color: var(--fg); border-color: var(--accent); }}
.row-toggle[aria-expanded="true"] {{ color: var(--accent); border-color: var(--accent); }}
.row-detail pre {{
  margin: 0; padding: 14px 18px; background: var(--surface-sunk);
  font-family: var(--mono); font-size: 12px; line-height: 1.55;
  white-space: pre-wrap; word-break: break-word;
  max-height: 440px; overflow-y: auto;
  border-left: 3px solid var(--accent);
}}
.empty {{ color: var(--faint); text-align: center; padding: 24px; font-family: var(--mono); font-size: 13px; }}

footer.page {{
  margin-top: 48px; padding-top: 16px;
  border-top: 1px solid var(--border);
  color: var(--faint); font-size: 12px; font-family: var(--mono);
  display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px;
}}

button.theme-toggle {{
  background: var(--surface); border: 1px solid var(--border);
  color: var(--muted); padding: 4px 10px; border-radius: 2px;
  font-family: var(--mono); font-size: 11px; cursor: pointer;
}}
button.theme-toggle:hover {{ color: var(--fg); border-color: var(--accent); }}
</style>

<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;600;700&family=JetBrains+Mono:wght@400;500&display=swap">

<div class="wrap">
  <header class="page">
    <div>
      <h1>Agent Ops Console</h1>
      <div class="sub">ai-agent-ops · hệ thống điều phối AI agent</div>
    </div>
    <div style="display:flex; align-items:center; gap:12px;">
      <span class="live">live · snapshot {now}</span>
      <button class="theme-toggle" id="theme-toggle" type="button">theme</button>
    </div>
  </header>

  <div class="kpis">
    {kpis}
  </div>

  <section>
    <h2>Agents <span class="count">{len(agents)} agent</span></h2>
    <div class="grid">
      {agents_html}
    </div>
  </section>

  <section>
    <h2>Workflows <span class="count">{len(workflows)} workflow</span></h2>
    <div class="grid">
      {workflows_html}
    </div>
  </section>

  <section>
    <h2>Lần chạy gần đây <span class="count">{len(runs)} run</span></h2>
    <div class="table-wrap">
      <table class="runs">
        <thead>
          <tr>
            <th aria-label="mở rộng"></th>
            <th>agent</th>
            <th>task</th>
            <th class="num">in</th>
            <th class="num">out</th>
            <th class="num">dur</th>
            <th>backend</th>
            <th>time</th>
          </tr>
        </thead>
        <tbody>
          {rows_html}
        </tbody>
      </table>
    </div>
  </section>

  <footer class="page">
    <span>Sinh bởi scripts/make_dashboard.py</span>
    <span>Dữ liệu từ config/*.yaml và logs/*.jsonl</span>
  </footer>
</div>

<script>
// Toggle output rows
document.querySelectorAll('.row-toggle').forEach(btn => {{
  btn.addEventListener('click', () => {{
    const id = btn.getAttribute('aria-controls');
    const row = document.getElementById(id);
    const expanded = btn.getAttribute('aria-expanded') === 'true';
    btn.setAttribute('aria-expanded', !expanded);
    btn.textContent = expanded ? '▸' : '▾';
    row.hidden = expanded;
  }});
}});

// Theme toggle (cycles light → dark → system)
const KEY = 'agent-ops-theme';
const root = document.documentElement;
try {{
  const saved = localStorage.getItem(KEY);
  if (saved === 'light' || saved === 'dark') root.setAttribute('data-theme', saved);
}} catch (_) {{}}
document.getElementById('theme-toggle').addEventListener('click', () => {{
  const current = root.getAttribute('data-theme');
  const next = current === 'light' ? 'dark' : current === 'dark' ? null : 'light';
  if (next) {{ root.setAttribute('data-theme', next); try {{ localStorage.setItem(KEY, next); }} catch(_){{}} }}
  else {{ root.removeAttribute('data-theme'); try {{ localStorage.removeItem(KEY); }} catch(_){{}} }}
}});
</script>
"""


def main() -> None:
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dashboard.html"
    out_path.write_text(build_html(), encoding="utf-8")
    print(f"Wrote {out_path} ({out_path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
