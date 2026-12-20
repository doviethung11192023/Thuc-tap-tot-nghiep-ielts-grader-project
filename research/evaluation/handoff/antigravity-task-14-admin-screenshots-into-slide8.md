# Antigravity Task 14 — Cắt ảnh trang Admin, chèn vào Slide 8, chốt bộ tài liệu bảo vệ

> Người lập: Claude (planner/reviewer). Người thực hiện: Antigravity. Ngày: 20/12/2026.
> Đây là **thay đổi cuối cùng** trước mốc chốt tối 22/12. Sau task này không sửa slide hay code nữa.
> Làm trong **repo chính** `E:/Thuc tap tot nghiep/ielts-grader-project`, nhánh `research/recommendation-evaluation` (HEAD hiện tại `e0cb4d4`). Commit và push nhánh này.
> **KHÔNG** đụng `main`, worktree `ielts-grader-eval-tracking`, DB, production, `backend/`, `frontend/`.
> Không commit các file không liên quan đã có từ trước: `CLAUDE.md`, `loadtest/…`, `tools/…`, `backend/scripts/seed_lan_demo.py`, `loadtest/har/moonlab.live.har`, `research/expert/`.

## 0. Bối cảnh (Claude đã xác minh)
- Chủ dự án đã chụp 4 ảnh trang Admin production, lưu ở `research/evaluation/defense/admin_preview/tab1.png … tab4.png`, mỗi ảnh rộng khoảng 1918 px:
  - `tab1`: Tổng quan 4 tầng, 1918×915;
  - `tab2`: Hành vi, 1918×889;
  - `tab3`: Thực nghiệm, 1918×904;
  - `tab4`: Cá nhân hoá, 1918×924.
- Số trên ảnh đã được đối chiếu với DB và **khớp**: 4 lượt hiển thị, 2 người học, 1 bài bắt đầu từ gợi ý đã chấm, 1 phiếu đồng ý, `aa_v1` control 1, 2 lượt đổi mục tiêu.
- Có 3 vấn đề cần xử lý bằng cách **cắt ảnh**, không sửa code production:
  1. **Bảng "Khung đánh giá 4 tầng" ở cuối `tab1`** vẫn ghi trạng thái cũ (Tầng 3 "Chờ dữ liệu thật sau khi bật ghi log", Tầng 4 "Đã code chia nhóm…"). Bảng này đọc từ snapshot đóng băng ngày 19/12, nên **lệch với Slide 2**. Phải cắt bỏ bảng này.
  2. **Mép trên ảnh** lộ thanh bookmark trình duyệt của chủ dự án và header có email tài khoản admin. Phải cắt bỏ (repo GitHub là PUBLIC).
  3. **Sidebar đỏ bên trái** chiếm khoảng 300 px. Bỏ đi để chữ trong ảnh to hơn khi đặt 2 ảnh cạnh nhau trên slide.

## 1. Giữ ảnh gốc, không commit
1. Tạo thư mục `research/evaluation/defense/admin_preview/original/`. **Copy** (không move) 4 ảnh gốc vào đó. Không được sửa ảnh gốc.
2. Thêm vào `.gitignore` ở gốc repo:
   ```
   research/evaluation/defense/admin_preview/original/
   ```
   Lý do: ảnh gốc có bookmark và email admin.

## 2. Script cắt ảnh: `evaluation/crop_admin_preview_screenshots.py` (mới, dưới 200 dòng)
- **Đầu vào:** `admin_preview/original/tab{1..4}.png`. **Đầu ra:** ghi đè `admin_preview/tab{1..4}.png` bằng ảnh đã cắt.
- Dùng PIL, cắt bằng **hộp toạ độ cố định cho từng ảnh**, khai báo thành hằng số đầu file. Toạ độ khởi điểm `(left, top, right, bottom)` theo pixel:

  | Ảnh | Hộp cắt khởi điểm | Phải giữ | Phải bỏ |
  |---|---|---|---|
  | tab1 | `(300, 118, 1918, 625)` | tiêu đề "Đánh giá gợi ý & cá nhân hoá", **dải cảnh báo vàng**, hàng 4 tab, 4 thẻ (Ghi log Tầng 3 / Thực nghiệm Tầng 4 / AUC / ICC) | sidebar, header có email, **toàn bộ bảng "Khung đánh giá 4 tầng"** |
  | tab2 | `(300, 116, 1918, 692)` | tiêu đề, **dải cảnh báo vàng**, hàng tab, dòng lọc engine, 6 thẻ số liệu | sidebar, header, biểu đồ bị cắt dở ở đáy |
  | tab3 | `(300, 106, 1918, 862)` | tiêu đề, **dải cảnh báo**, 2 nhãn trạng thái, 3 thẻ, bảng SRM | sidebar, header |
  | tab4 | `(300, 128, 1918, 632)` | tiêu đề, **dải cảnh báo**, hàng tab, 4 thẻ | sidebar, header, thanh bookmark, biểu đồ bị cắt dở |

- Toạ độ trên là ước lượng. **Bắt buộc mở từng ảnh sau khi cắt và nhìn kiểm tra**, rồi chỉnh toạ độ nếu cần sao cho:
  - **không** còn thanh bookmark, chữ "admin@…" hay "Quản Trị Viên";
  - **không** còn hàng nào của bảng "Khung đánh giá 4 tầng" trong `tab1`;
  - **dải cảnh báo vàng "Dữ liệu hiện chủ yếu từ tài khoản nội bộ…" còn nguyên** trong cả 4 ảnh. Đây là điều kiện bắt buộc;
  - không cắt ngang chữ hoặc thẻ số liệu.
- Script phải idempotent: luôn đọc từ `original/`, không cắt chồng lên ảnh đã cắt. Báo lỗi rõ ràng nếu thiếu ảnh gốc.
- In ra kích thước từng ảnh sau khi cắt.

## 3. Dựng lại slide
1. Chạy:
   ```bash
   cd evaluation
   PYTHONIOENCODING=utf-8 python crop_admin_preview_screenshots.py
   PYTHONIOENCODING=utf-8 python build_defense_evaluation_slides.py
   ```
2. Slide 8 lúc này phải có **2 ảnh** (`tab1` trái, `tab2` phải), giữ tỉ lệ, và bullet dưới ảnh. Dòng `[chưa có ảnh trang Admin]` phải **biến mất**.
3. Ảnh sau cắt rất dẹt (khoảng 1618×500), nên có thể còn khoảng trống dọc. Được phép chỉnh **chỉ** trong `evaluation/defense_slide_admin_preview.py`:
   - vị trí và kích thước khung ảnh: tăng `max_h` hoặc đưa ảnh lên sát tiêu đề;
   - vị trí bullet.

   Mục tiêu là ảnh đọc được trên máy chiếu. **Không** đổi câu chữ `SLIDE8_BULLET`.
4. Render lại `research/evaluation/defense/slides_preview/Slide1..8.PNG` (PowerPoint COM như task 13). Nhìn kiểm tra `Slide8.PNG`:
   - 2 ảnh không méo, không đè lên tiêu đề hay bullet;
   - đọc được dải cảnh báo vàng;
   - không tràn mép slide.
5. Slide 1–7 **không được đổi nội dung**: so text của từng slide trước và sau khi build phải giống hệt.

## 4. Tài liệu 08 (`research/evaluation/08_THESIS_DEFENSE_PREPARATION.md`, sửa tay)
Chỉ bổ sung vào câu trả lời **Q17 "Trang Admin cho thấy gì?"** 2 ý sau, mỗi ý tối đa 2 câu:
- *Dòng "đã loại 0 tài khoản nội bộ":* danh sách loại trừ hiện cố ý để trống, để trang hiện được dữ liệu kiểm tra hệ thống. Khi có người học thật, nhóm sẽ thêm tài khoản của nhóm vào danh sách loại trừ trước khi phân tích.
- *Bảng trạng thái trên trang:* bảng "Khung đánh giá 4 tầng" trên trang đọc từ file kết quả đóng băng ngày 19/12, nên ghi trạng thái trước khi deploy. Trạng thái mới nhất là Slide 2.

Không sửa câu hỏi nào khác, không đổi số liệu.

## 5. Test (`evaluation/tests/`)
1. Thêm `tests/test_crop_admin_preview_screenshots.py`:
   - tạo 4 ảnh giả 1918×920 trong `tmp_path/original/`, chạy hàm cắt với thư mục `tmp_path`, rồi kiểm tra:
     - có 4 ảnh đầu ra;
     - kích thước đúng bằng hộp cắt;
     - ảnh gốc không đổi (so sha256 trước và sau);
   - thiếu ảnh gốc thì báo lỗi rõ ràng.
   - Hàm cắt phải nhận thư mục làm tham số để test được. **Không** đọc hay ghi thư mục thật trong test.
2. Test slide hiện có (`test_defense_slides.py`) vẫn pass, kể cả nhánh có ảnh và nhánh thiếu ảnh.
3. Chạy:
   ```bash
   cd evaluation
   PYTHONIOENCODING=utf-8 python -m pytest tests -q
   (cd data/vignettes_frozen_2026-12-18 && sha256sum -c SHA256SUMS.txt)
   ```
   Kỳ vọng: **≥ 45 passed**, frozen 7/7 OK.
4. **KHÔNG** chạy:
   - `run_tier34_analysis.py`: DB đã có log nội bộ, script sẽ sinh báo cáo Tầng 3–4 từ dữ liệu nội bộ;
   - `run_tier34_pipeline_check.py` ra `reports/`;
   - `build_vignette_packet.py`;
   - `export_evaluation_results_snapshot.py`.
   Các file `reports/tier2_*` (18/12 22:10:48) và `reports/tier34_pipeline_check.*` (18/12 22:50:15) phải giữ nguyên giờ sửa.

## 6. Commit và push
- Commit **chỉ** các file sau:
  - `.gitignore`;
  - `evaluation/crop_admin_preview_screenshots.py`;
  - `evaluation/defense_slide_admin_preview.py` (nếu có chỉnh);
  - `evaluation/tests/test_crop_admin_preview_screenshots.py`;
  - `research/evaluation/defense/admin_preview/tab1.png … tab4.png` (**bản đã cắt**);
  - `research/evaluation/defense/evaluation-chapter.pptx`;
  - `research/evaluation/defense/evaluation-chapter-script.md` (nếu đổi);
  - `research/evaluation/defense/slides_preview/*.PNG`;
  - `research/evaluation/08_THESIS_DEFENSE_PREPARATION.md`;
  - `research/evaluation/handoff/antigravity-task-14-admin-screenshots-into-slide8.md`.
- Trước khi commit, chạy `git diff --cached --name-only` và kiểm tra:
  - **không** có `admin_preview/original/`;
  - không có file nào ngoài danh sách trên.
- Commit message: `docs(evaluation): add cropped admin dashboard screenshots to defense slide 8`. Push `research/recommendation-evaluation`. Không force-push, không `--no-verify`.

## 7. Quy tắc câu chữ (như các task trước)
- **KHÔNG** dùng: "đã chứng minh hệ thống giúp người học tiến bộ", "chuyên gia" (trừ "không phải chuyên gia"), "Engine B tốt hơn", "ICC = 1", "đã triển khai cho người học", "kết quả thực nghiệm cho thấy", "đang thực nghiệm trên người học", "người dùng thật đã tham gia", "đã có kết quả tầng 3", và số log nội bộ đi kèm chữ "hiệu quả".
- Dấu trừ U+2212, thập phân dùng dấu phẩy trong slide và tài liệu.

## 8. Nghiệm thu (Claude sẽ tự kiểm)
1. 4 ảnh đã cắt: không còn bookmark, email hay bảng trạng thái cũ; còn dải cảnh báo vàng. Ảnh gốc nằm trong `original/` và không bị commit.
2. pptx 8 slide; slide 8 có 2 picture shape, không còn `[chưa có ảnh trang Admin]`; text slide 1–7 không đổi.
3. pytest ≥ 45 pass; frozen 7/7; mtime `reports/` không đổi.
4. Doc 08 Q17 có 2 ý mới; không có cụm cấm.
5. Commit đã push; không có file ngoài phạm vi.

## 9. Báo cáo trả về
- Commit hash; danh sách file và số dòng.
- Hộp cắt **cuối cùng** của từng ảnh và kích thước sau cắt.
- Output pytest và sha256sum.
- Đoạn Q17 mới, nguyên văn.
- Câu hỏi chưa giải quyết, nếu có.
