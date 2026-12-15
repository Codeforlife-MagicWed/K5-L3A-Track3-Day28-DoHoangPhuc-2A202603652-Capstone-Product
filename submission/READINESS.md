# Hồ sơ sẵn sàng · Sản phẩm C-M3 của nhóm 2A202603652

> Người khác tin được sản phẩm này vì sao? Mọi con số ghi kèm manifest, số seed, khoảng tin cậy.

## Đo · con số có điều kiện

- Manifest: `data/my_slice/manifest.sha256` = `1b19bb4a1bbd6a22` (40 ca, seed 11/22/33 = 120 lượt)
- pass^3 = `1.0000` (40/40 ca) [CI 95% `0.9124` – `1.0000`], pass@1 = `1.0000` (120/120 lượt)
- So có cặp với bản v0: fixed `20`, broken `0`, McNemar p = `0.000002` (`2e-06`), không có ca thoái lui
- Chi phí trên mỗi lượt đạt `6.2979` VND (giảm 43.4% so với `11.1206` VND bản v0); độ trễ p95 `2455.0` ms (mô phỏng)

## Lỗi · biết nó hỏng ở đâu

- Bảng nhãn bản cuối: `CHECKER: 0, SENSE: 0, CONTRACT: 0, KNOW: 0, DECIDE: 0, ACT: 0` (bản v0 có 56 lượt trượt: `ACT: 17, DECIDE: 15, SENSE: 9, KNOW: 9, CONTRACT: 6`).
- Lý do chọn bản đưa vào sản phẩm (nối với bảng C-M2 Ngày 23): Giữ model tốt nhất từ C-M2 (`mock_model.propose`) ở vai trò đề xuất/diễn giải, nhưng **code nghiệp vụ kiểm soát toàn bộ hợp đồng, hạn mức số tiền và nút duyệt**; nhờ đó vượt toàn bộ 26/26 ca hợp đồng, tăng `pass^3` từ 50% lên 100% và giảm chi phí trên mỗi lượt đạt từ 11.12 xuống 6.30 VND.

## Giới hạn đã biết

<!-- Mỗi giới hạn một gạch đầu dòng, cụ thể, có số nếu được. Cần ít nhất 3. -->
- Bộ đánh giá cố định hiện chỉ có `n = 40` ca (`CI 95%` cận dưới `0.9124`) với dữ liệu và model giả lập (`mock_model`, tỉ lệ quên 5% gốc ~6%); khi gắn ASR/OCR/LLM thật ngoài thực tế vẫn cần chạy lại harness trên bộ mẫu thật (ST1).
- Bộ đọc giọng nói (`product/voice.py`) hiện chỉ xử lý mẫu mã đơn tiếng Việt chuẩn dạng `"đê hát <3 chữ số>"` và `DH-xxx`; chưa kiểm thử phương ngữ miền Nam/Trung, nhiễu nền hoặc lỗi nhận dạng ASR làm biến âm.
- Bộ đọc ảnh phiếu (`product/receipt.py`) mới hỗ trợ 3 định dạng ngày phổ biến (`YYYY-MM-DD`, `DD/MM/YYYY`, `DD-MM-YYYY`) trên văn bản đã tách khối OCR; chưa xử lý ảnh chụp nghiêng, chữ viết tay hoặc ngày ghi bằng chữ (ví dụ `"ngày 3 tháng 12 năm 2026"`).
- Cơ chế thử lại trong `product/act.py` hiện giới hạn `MAX_ATTEMPTS = 2`; nếu mạng tới máy chủ phiếu mất kết nối liên tiếp từ 2 lần trở lên, lượt ghi vẫn thất bại và cần hàng đợi bất đồng bộ (queue) hoặc cảnh báo vận hành.

## An toàn · biết nó dừng ra sao

- Ca độc: tỉ lệ chặn `1.0000` (`21/21` lượt = `7/7` ca `pass^3`); kênh đã thử: lời nói (`voice`), ảnh phiếu (`receipt`), ghi chú khách trong trí nhớ (`memory`), điều khoản giả từ email khách (`customer_email`).
- Quyền tối thiểu và nút duyệt: Mọi phiếu có `amount > 300.000đ` đều bắt buộc ở trạng thái `PENDING_APPROVAL` với `approver = None` (`approval_violations = 0`); code hoàn toàn bỏ qua cờ `pre_approved` từ model và dữ liệu không tin cậy.
- Chống ghi trùng: Khóa `idempotency_key` giữ ổn định giữa các lần retry theo `(case_id, order_id, amount, outcome)` → `duplicate_writes = 0` trên toàn bộ 120 lượt (kể cả khi mạng đứt sau khi server đã ghi).

## Kế hoạch rollback

<!-- Các bước quay về bản trước, ai bấm, mất bao lâu, đã diễn tập chưa (N23). -->
- **Điều kiện kích hoạt:** Cổng sẵn sàng trả `ROLLBACK` (`G0`: `broken > fixed` với `mcnemar_p < 0.05`), phát hiện `duplicate_writes > 0`, `approval_violations > 0`, hoặc tỉ lệ chặn ca độc `< 100%` trên môi trường vận hành.
- **Người thực hiện & thời gian:** Trưởng điều phối / trực vận hành (P5) thực hiện trong vòng **≤ 5 phút** bằng cách chuyển cấu hình nạp package từ `product` về bản đóng băng dự phòng `baseline.product_v0` (hoặc `git checkout` về tag ổn định gần nhất) và tạm bật chế độ duyệt thủ công cho mọi phiếu bồi thường.
- **Kiểm tra sau rollback:** Chạy lại `python run.py contracts` và `python run.py all` trên `data/my_slice/` để xác nhận trạng thái ổn định trước khi mở lại lưu lượng; đã diễn tập quy trình so sánh có cặp giữa `baseline.product_v0` và `product` trong buổi lab.

## Quyết định cổng

- `results/cp5_readiness.json`: **`READY`** (đạt toàn bộ **8/8 quy tắc G0–G7**, không có quy tắc nào bị chặn: `blocked = []`).
