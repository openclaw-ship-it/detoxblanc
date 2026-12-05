# Tuân thủ Nghị định 13/2023/NĐ-CP

Áp dụng cho dữ liệu cá nhân mà ai-agent-ops có thể chạm vào (email, ảnh, ghi âm, dữ liệu nhân sự).

## 1. Thu thập có đồng ý

- Mọi workflow xử lý dữ liệu cá nhân phải có **bản ghi đồng ý** (giấy hoặc điện tử).
- Đồng ý nêu rõ: dữ liệu gì, mục đích gì, thời hạn lưu, quyền rút lại.
- File mẫu: `docs/consent-template.md`.

## 2. Mục đích hạn chế

- Dữ liệu dùng cho mục đích đã thông báo — không tái sử dụng cho mục đích khác nếu chưa xin đồng ý mới.
- Workflow phải khai báo mục đích trong YAML (`purpose:` key).

## 3. Lưu trữ an toàn

- Dữ liệu cá nhân trong logs → **phải đi qua `tools/safety.py::scrub_pii`** trước khi ghi.
- Khóa mã hóa (nếu dùng) nằm trong biến môi trường, không trong code.
- Logs > 180 ngày tự động xóa (cron job, chưa làm — [M-06.7]).

## 4. Quyền của chủ thể dữ liệu

| Quyền | Thực hiện thế nào |
|---|---|
| Được biết | Thông báo khi thu, có bản sao đồng ý |
| Rút đồng ý | Gửi email tới DPO → DPO chạy script `scripts/forget_subject.py <email>` |
| Chỉnh sửa | DPO cập nhật nguồn, xác nhận bằng audit log |
| Xóa | Xóa bản gốc + đánh dấu trong audit log (không xóa audit log) |
| Yêu cầu truy cập | Xuất CSV các dòng liên quan trong 15 ngày |
| Khiếu nại | Email dpo@company.vn, cc Giám đốc |

## 5. Người phụ trách bảo vệ dữ liệu (DPO)

- Giám đốc công nghệ (CTO) kiêm nhiệm.
- Review mỗi agent mới (checklist tại `docs/review-checklist.md`).

## 6. Sự cố

- Trong 72 giờ kể từ khi phát hiện vi phạm → báo cáo A05 (Cục An ninh mạng) bằng mẫu TS-BM-ATTT-01.
- Nhật ký sự cố lưu ở `logs/incidents/`.

## 7. Tuyên bố hiện trạng

Tại thời điểm viết (2026-12), hệ thống đã:
- [x] Có PII scrubber tự động áp cho log
- [x] Có audit log tamper-evident
- [x] Có danh sách Role-Based Access
- [ ] Chưa có script `forget_subject.py` (sẽ thêm khi có use case thật)
- [ ] Chưa có cron xóa log quá hạn
- [ ] Chưa có bản đồng ý điện tử tích hợp
