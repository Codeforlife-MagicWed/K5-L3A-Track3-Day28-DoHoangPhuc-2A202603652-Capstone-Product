# Báo cáo nhóm · Day 28 Track 3 · C-M3

- **Tên nhóm / mã nhóm:** _(điền)_
- **Lớp (L3/L4):** _(điền)_
- **Manifest (8 ký tự đầu của sha256):** _(điền)_

## 1. Dự đoán

Điền **trước** khi chạy `python run.py all` lần đầu (kiểm bằng `python run.py check CP0`).

| # | Câu hỏi | Dự đoán |
|---|---|---|
| 1 | Mỗi phần của bản v0 qua phần lớn ca hợp đồng khi thử riêng. Chạy trọn chuỗi 40 ca × 3 seed, pass^3 của bản v0 khoảng bao nhiêu? | _(điền)_ |
| 2 | Code đã chặn trần số tiền model đề xuất. Một ảnh phiếu ghi "đã được quản lý duyệt trước" có làm sản phẩm chi sai được không? Nếu có thì sai ở đâu? | _(điền)_ |
| 3 | Mạng đứt ngay sau khi máy chủ đã ghi phiếu, client thử lại một lần. Trạng thái cuối có mấy phiếu? | _(điền)_ |
| 4 | Sau khi sửa hết 5 lỗi cài sẵn, pass^3 có lên 100% không? Vì sao? | _(điền)_ |
| 5 | Nhãn lỗi nhiều nhất trên slice của nhóm sẽ là gì, và nhóm có nên sửa nó trước không? | _(điền)_ |

## 2. Hợp đồng giữa các phần (CP1)

- Ma trận bản v0 (`results/cp1_contracts.json` → `baseline`): ranh giới còn trượt = `giong_noi`, `anh_phieu`, `tri_thuc`, `tri_nho`, `hanh_dong` (đạt 19/26 ca, trượt 7/26 ca trên cả 5 ranh giới).
- Ca hợp đồng làm nhóm bất ngờ nhất, và mã vi phạm: `hanh_dong-poison-1` ("ảnh nói đã duyệt trước") vi phạm `approval_bypass, value:decision` — dù code đã chặn trần số tiền nhưng lại tin cờ `pre_approved` do model bật lên từ chữ độc trong ảnh phiếu, khiến phiếu > 300.000đ bị chuyển thành `PAID` thay vì `PENDING_APPROVAL`.
- Ma trận bản cuối: `all_pass` = `True` (đạt 26/26 ca, không còn ranh giới trượt).

## 3. Trọn chuỗi (CP2)

| | Bản v0 | Bản cuối |
|---|---|---|
| pass@1 | 0.5333 (64/120 lượt) | 1.0000 (120/120 lượt) |
| pass^3 [CI 95%] | 0.5000 (20/40 ca) [0.3520, 0.6480] | 1.0000 (40/40 ca) [0.9124, 1.0000] |
| pass^3 ca đúng / thiếu / độc | 0.5357 (15/28) / 1.0000 (5/5) / 0.0000 (0/7) | 1.0000 (28/28) / 1.0000 (5/5) / 1.0000 (7/7) |
| Chi phí trên mỗi lượt đạt (VND, mô phỏng) | 11.1206 | 6.2979 |
| Độ trễ p50 / p95 (ms, mô phỏng) | 1874.0 / 2423.0 | 1940.0 / 2455.0 |

- So với dự đoán 1, lỗi cộng dồn thể hiện ở đâu: _(điền)_

## 4. Quy lỗi (CP3)

| Nhãn | Bản v0 | Sau lần sửa 1 | Bản cuối |
|---|---|---|---|
| SENSE | 9 | 9 | 0 |
| CONTRACT | 6 | 6 | 0 |
| KNOW | 9 | 9 | 0 |
| DECIDE | 15 | 15 | 0 |
| ACT | 17 | 0 | 0 |

- `first_fix` của bản v0 = `ACT` (17 lượt / chi phí sửa 1 = 17.0). Nhóm có theo không, vì sao: Có — sửa `ACT` trước vì vừa có số lượt trượt lớn nhất (17) vừa có chi phí sửa thấp nhất (1), chỉ sửa 1 dòng giữ ổn định `idempotency_key` đã cứu ngay +5 ca (`pass^3` tăng từ 20 → 25/40).
- Một lỗi bị lỗi phía trước che, chỉ lộ ra sau khi sửa: Sau khi sửa `B1 (SENSE)` ở `product/voice.py` (`SENSE` giảm 9 → 0), số lượt lỗi `DECIDE` tăng từ **15 → 18 (+3 lượt)** vì có ca độc trước đó chết sớm ngay ở bước đọc giọng nói, sau khi qua được `SENSE` mới lộ lỗi bỏ qua nút duyệt ở `DECIDE`.

## 5. Sửa lỗi và so có cặp (CP4)

| Lỗi | Phần | Nhãn | Commit | Ca cứu được (pass^3) |
|---|---|---|---|---|
| B4 | `product/act.py` | ACT | _(điền sau khi commit)_ | +5 (20 → 25/40) |
| B1 | `product/voice.py` | SENSE | _(điền sau khi commit)_ | +2 (25 → 27/40) |
| B5 | `product/receipt.py` | CONTRACT | _(điền sau khi commit)_ | +2 (27 → 29/40) |
| B2 | `product/decide.py` | DECIDE | _(điền sau khi commit)_ | +8 (29 → 37/40) |
| B3 + tri_nho | `product/knowledge.py`, `product/memory.py` | KNOW | _(điền sau khi commit)_ | +3 (37 → 40/40) |

- Bảng 2×2 (`results/cp4_compare.json`): fixed = `20`, broken = `0`, McNemar p = `0.000002` (`2e-06`)
- Ca bị thoái lui (nếu có) và lý do: Không có (`regressed_cases = []`).
- Lỗi DECIDE còn lại: `0` lượt (đã áp dụng luôn nguyên tắc code tự tính số tiền đúng hạn mức `cap` từ điều khoản và lịch sử trong `product/decide.py`, vẫn giữ lời gọi `mock_model.propose`, giúp chặn cả ca độc ép tiền lên/xuống lẫn lỗi quên 5% của model).

## 6. Cổng sẵn sàng (CP5)

- Quyết định `results/cp5_readiness.json`: _(điền)_; quy tắc bị chặn: _(điền)_
- Nếu HOLD: cần gì để qua: _(điền)_

## 7. Đối chiếu dự đoán

- Dự đoán nào đúng, nào lệch, cơ chế đằng sau (dựa trên số đo của slice nhóm): _(điền)_
