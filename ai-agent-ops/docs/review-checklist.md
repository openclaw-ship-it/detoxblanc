# Checklist review trước khi thêm/sửa agent

Người review: **Trưởng phòng IT** hoặc người được ủy quyền.
Thời gian: ≤ 30 phút/agent.

## A. Prompt

- [ ] System prompt rõ vai trò (Bạn là ...)
- [ ] Rõ đầu vào, đầu ra, format
- [ ] Không chứa thông tin mật (API key, tên khách hàng, hợp đồng cụ thể)
- [ ] Đã chạy qua `tools/safety.py::check_prompt_safety` → safe=True

## B. Bảo mật

- [ ] Agent có xử lý PII không? Nếu có → `scrub_pii` ở đầu ra
- [ ] Agent có gửi email / ghi sheet không? Nếu có → qua Stub đã review, không trực tiếp
- [ ] `temperature` phù hợp (tác vụ xác định dùng ≤ 0.3)
- [ ] `max_tokens` không vượt nhu cầu thực tế (chống tốn tiền)

## C. Chi phí

- [ ] Model phù hợp: dùng `claude-haiku-5-5` cho tác vụ nhẹ, `opus` chỉ khi thật cần
- [ ] Ước tính chi phí 1 lần chạy: ≤ ngưỡng `Budget.per_run_usd` trong `orchestrator/cost.py`
- [ ] Workflow dùng agent này đã vào bảng pricing chưa

## D. Nghiệp vụ

- [ ] Có owner (người ký nghiệm thu) rõ ràng
- [ ] Có 1 test case tối thiểu (input mẫu + output kỳ vọng)
- [ ] Log đã kiểm tra: có ghi đủ input/output tokens không

## E. Tuân thủ

- [ ] Workflow khai báo `purpose:` nếu xử lý dữ liệu cá nhân
- [ ] Tên role mới (nếu có) đã thêm vào `config/roles.yaml`
- [ ] Audit log ghi: ai duyệt, lúc nào

## Ký nghiệm thu

| Vai | Họ tên | Chữ ký | Ngày |
|---|---|---|---|
| Người đề xuất | | | |
| Trưởng phòng IT | | | |
| DPO (nếu PII) | | | |
