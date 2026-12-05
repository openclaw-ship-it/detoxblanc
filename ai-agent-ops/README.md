# ai-agent-ops

Hệ thống điều phối nhiều AI agent dùng Claude API. Agent khai báo bằng YAML,
workflow là chuỗi bước có thể tuần tự / song song / điều kiện, có log + dashboard
+ cost tracker.

## Nhanh

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env     # điền ANTHROPIC_API_KEY (hoặc dùng claude CLI đã auth)

python main.py list
python main.py agent analyst "Thiết kế biểu mẫu thu hồ sơ"
python main.py workflow write_and_review "Soạn thông báo đổi mật khẩu"
python scripts/make_dashboard.py          # xuất dashboard.html
python scripts/export_csv.py              # xuất runs.csv
```

Live dashboard (polling 10s):
```bash
python scripts/live_dashboard.py          # http://localhost:8765
```

Docker:
```bash
docker compose up dashboard
```

## Cấu trúc

```
ai-agent-ops/
├── agents/              # Agent class + backends (SDK / Claude CLI)
├── orchestrator/        # Registry · Coordinator · cost · auth · audit
├── tools/               # file · gmail · sheet · doc · thesun stubs + safety
├── config/
│   ├── agents.yaml          # 12 agent (4 chung + 5 THE SUN + 3 chuyên biệt)
│   ├── workflows.yaml       # 4 workflow (tuần tự, song song, thesun_feature)
│   └── roles.yaml           # RBAC: admin / hr / dev / reviewer
├── docs/                # compliance-nd13.md, review-checklist.md
├── scripts/             # make_dashboard · export_csv · live_dashboard · combine_analyses
├── tests/               # pytest smoke tests (chạy không cần API key)
├── logs/                # JSONL per agent + audit.jsonl
├── .github/workflows/   # CI (lint + syntax + smoke)
├── Dockerfile · docker-compose.yml
└── main.py              # CLI entry
```

## Khai báo agent — 10 dòng YAML

```yaml
- name: translator
  description: Dịch VN ↔ EN giữ nguyên Markdown
  model: claude-haiku-5-5
  max_tokens: 2000
  temperature: 0.3
  system_prompt: |
    Bạn là biên dịch viên. Dịch sát nghĩa, giữ heading, bảng, code.
```

## Workflow

Workflow là chuỗi step. Mỗi step có 3 kiểu:

1. **Tuần tự** — một agent chạy xong mới tới agent kế:
   ```yaml
   - agent: analyst
     task: "{user_request}"
     as: analysis
   - agent: writer
     task: "Soạn dựa trên phân tích."
     context: "{analysis}"
   ```

2. **Song song** (map) — nhiều agent cùng input, output gộp lại:
   ```yaml
   - parallel:
       - { agent: reviewer, task: "Soát chính tả." , context: "{draft}" }
       - { agent: reviewer, task: "Soát logic.",    context: "{draft}" }
     as: reviews
   ```

3. **Điều kiện**:
   ```yaml
   - if: "'ERROR' in analysis"
     then: { agent: fixer, task: "Sửa dựa trên lỗi: {analysis}" }
     else: { agent: writer, task: "Viết tiếp." }
   ```

## Kho agent

| Agent | Vai |
|---|---|
| `analyst / writer / reviewer / planner` | Agent chung, không gắn tổ chức |
| `ai_ba / ai_dev / ai_qa / ai_ks / ai_ops` | 5 vai theo TS-QT-IT-01 bản 03 (THE SUN) |
| `email_triage / sheet_updater / doc_drafter` | Chuyên biệt cho nghiệp vụ |

## Workflow có sẵn

| Tên | Bước |
|---|---|
| `write_and_review` | analyst → writer → reviewer |
| `analyze_only` | analyst |
| `multi_review` | writer → **3 reviewer song song** → planner tổng hợp |
| `thesun_feature` | ai_ba → ai_dev → ai_qa (chuẩn TS-QT-IT-01) |

## Chi phí

Bảng giá cứng trong `orchestrator/cost.py`. Mỗi log line tự có `input_tokens`/`output_tokens`;
chạy `scripts/export_csv.py` để có CSV kèm cột USD ước tính.

Ngưỡng cảnh báo (mặc định 10 USD/ngày, 2 USD/run) trong `Budget` — điều chỉnh khi cần.

## Bảo mật & tuân thủ

- `tools/safety.py` — phát hiện prompt injection + scrub PII (CMND/CCCD, email, SĐT VN, OTP, credit card)
- `orchestrator/audit.py` — audit log immutable với chuỗi SHA-256, có hàm `verify()`
- `orchestrator/auth.py` — RBAC: ai dùng workflow nào, cấu hình `config/roles.yaml`
- `docs/compliance-nd13.md` — hướng dẫn tuân thủ Nghị định 13/2023
- `docs/review-checklist.md` — quy trình review mỗi lần thêm agent

## Kiểm thử

```bash
pytest tests/ -v              # smoke tests, không cần API key
```

## Giao diện

- `dashboard.html` — bản chụp tĩnh, mở bằng trình duyệt
- `scripts/live_dashboard.py` — FastAPI polling 10s
- `xuong-ca.html` — sơ đồ xương cá 6 nhánh × 35 đầu việc

## Backend tự chọn

Agent chạy được qua 2 kênh:
- `ANTHROPIC_API_KEY` → dùng SDK Python (tối ưu)
- Không có key → fallback sang `claude --print` CLI (dùng auth sẵn của session)

Thứ tự ưu tiên trong `agents/base.py::_auto_backend()`.
