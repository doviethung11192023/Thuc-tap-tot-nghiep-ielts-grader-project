# Antigravity Task 13 — Cập nhật slide, lời nói và tài liệu 08 sau khi deploy (bước cuối trước bảo vệ)

> Người lập: Claude (planner/reviewer). Người thực hiện: Antigravity. Ngày: 19/12/2026.
> Bước 4/4 của kế hoạch (10 ✅ → 11 ✅ → 12 ✅ → **13**). Đây là thay đổi cuối trước mốc chốt 22/12; từ 23/12 không sửa code nữa.
> Làm trong **repo chính** `E:/Thuc tap tot nghiep/ielts-grader-project`, nhánh `research/recommendation-evaluation`. Commit và push nhánh này. **KHÔNG** đụng `main`, worktree, DB hay production.
> Không commit các file không liên quan đã sửa từ trước: `CLAUDE.md`, `loadtest/…`, `tools/…`, `backend/scripts/seed_lan_demo.py`, `loadtest/har/moonlab.live.har`, `research/expert/`.

## 0. Sự thật đã được Claude xác minh (dùng đúng các ý này, không thêm)
- Production chạy `main` = `470ce0e` (merge PR #17, ngày 19/12/2026). **Thuật toán Engine A/B giống hệt** bản đã đánh giá ở Tầng 1–2 (tag `evaluated-2026-12-18` = `4a21ea5`; 5 file thuật toán không đổi).
- Đã deploy:
  - ghi log hiển thị gợi ý và lượt bắt đầu bài từ gợi ý (gồm bài làm tiếp);
  - lịch sử đổi mục tiêu;
  - form đồng ý tham gia (opt-in, rút lui được);
  - chia nhóm A/A, MRT, RCT (đối chứng = giáo trình chung B1);
  - trang Admin "Đánh giá gợi ý" (4 tab, chỉ Admin xem).
- **Đang bật ghi log từ 19/12 08:05** (giờ VN). **Thực nghiệm đang tắt** (`none`). Có một lần chạy thử A/A khoảng 2 giờ bằng tài khoản test, đã tắt.
- Đã quan sát trên production: một lượt bấm gợi ý được ghi đúng nguồn (đúng đề ở vị trí 1, đúng tài khoản, đúng thời điểm), bằng **tài khoản test**.
- Dữ liệu log hiện chỉ từ tài khoản nội bộ, nên **không có số liệu Tầng 3–4 nào được trình bày như kết quả**.
- Bản chạy thử phát hiện 2 giới hạn đo lường: bài làm tiếp không được gắn nguồn (**đã sửa và deploy**), và thoát bài practice thì bài bị xoá (**chưa sửa**, chỉ số được đổi tên thành "bắt đầu và giữ lại bài").

## 1. Slide (`evaluation/build_defense_evaluation_slides.py`, `evaluation/defense_slides_limitations_and_tier34.py`, `evaluation/defense_script_writer.py`)
1. **Slide 2**, cột "Trạng thái":
   - Tầng 3: `Đã deploy ghi log (từ 19/12) – chờ người học thật`
   - Tầng 4: `Đã deploy chia nhóm (đang tắt) + pipeline phân tích – chờ người học thật`
   - Tầng 1, 2 giữ nguyên.
2. **Slide 7**, tiêu đề giữ `Tầng 3–4: đã sẵn sàng, chờ người học thật`. Thay 2 bullet đầu bằng:
   - `• Đã deploy lên production (19/12): ghi log hiển thị → bắt đầu bài; form đồng ý tham gia; chia nhóm A/A, MRT, RCT (đối chứng = giáo trình chung); trang Admin "Đánh giá gợi ý".`
   - `• Thuật toán gợi ý giữ nguyên bản đã đánh giá (tag evaluated-2026-12-18). Đang ghi log; thực nghiệm chưa bật — chờ người học thật, phiếu đồng ý và duyệt đạo đức.`
   - Giữ nguyên bullet mô phỏng (số đọc từ `reports/tier34_pipeline_check.json`) và bullet lộ trình sau bảo vệ.
3. **Slide 8 mới**, `Trang Admin "Đánh giá gợi ý"`:
   - Nếu có ảnh `research/evaluation/defense/admin_preview/tab1.png` … `tab4.png` (chủ dự án chụp và lưu): đặt **2 ảnh** `tab1` (Tổng quan) và `tab2` (Hành vi) cạnh nhau, giữ tỉ lệ, không méo. Dưới ảnh là 1 bullet: `Số liệu Tầng 1–2 lấy tự động từ file kết quả; log Tầng 3–4 hiện chỉ từ tài khoản nội bộ — chỉ dùng để kiểm tra hệ thống.`
   - Nếu thiếu ảnh: slide có dòng `[chưa có ảnh trang Admin]` (để test được nhánh này).
4. **Script** (`evaluation-chapter-script.md`):
   - Slide 2 và slide 7 cập nhật theo §0.
   - Slide 8 mới khoảng 30 giây, có **2 câu bắt buộc**:
     - *"Trang này giúp nhóm theo dõi gợi ý được hiển thị, được bấm và được làm, theo thời gian thực."*
     - *"Hiện số liệu chỉ đến từ tài khoản của nhóm nên chưa phải kết quả đánh giá với người học."*
   - Cập nhật tổng thời lượng ở đầu script (khoảng 5 phút).
5. Render lại `slides_preview/Slide1..8.PNG`. Tự kiểm slide 2, 7, 8 không tràn chữ.
6. Giữ mọi file < 200 dòng (tách module mới nếu cần, ví dụ `defense_slide_admin_preview.py`).

## 2. Test (`evaluation/tests/test_defense_slides.py`)
- Số slide = 8.
- Slide 2 có `Đã deploy ghi log` (Tầng 3) và `đang tắt` (Tầng 4).
- Slide 7 có `evaluated-2026-12-18` và `thực nghiệm chưa bật`; số mô phỏng vẫn khớp JSON.
- Slide 8:
  - có ảnh → có 2 picture shape;
  - không có ảnh (thư mục tạm rỗng) → có `[chưa có ảnh trang Admin]`.
- Thêm cụm cấm: `"đang thực nghiệm trên người học"`, `"đã có kết quả tầng 3"`, `"người dùng thật đã tham gia"`.
- Mọi test ghi vào `tmp_path`; fixture mtime tiếp tục pass.

## 3. Tài liệu 08 (`research/evaluation/08_THESIS_DEFENSE_PREPARATION.md`, sửa tay)
- §1 thông điệp chính, ý Tầng 3–4: *"đã deploy hạ tầng đo lên hệ thống thật (log đang bật, thực nghiệm chưa bật), thuật toán giữ nguyên bản đã đánh giá"*.
- §4 mục 4: thay bằng nội dung §0 (≤ 6 dòng), dẫn tới doc 12 §12–12.1.
- **Q15** đổi tiêu đề thành `"Tầng 3–4 đã làm được gì, sao chưa bật thực nghiệm?"`. Trả lời theo §0, gồm 3 lý do chưa bật thực nghiệm:
  1. chưa có người học thật ngoài nhóm;
  2. thực nghiệm chia nhóm cần đồng ý và có thể cần duyệt đạo đức;
  3. chạy thực nghiệm ngay trước bảo vệ sẽ làm rối phiên bản đang trình bày.
- Thêm **Q17** `"Trang Admin cho thấy gì?"`: 4 tab và mỗi tab trả lời câu hỏi nào; nhấn mạnh hiện là dữ liệu nội bộ; có banner cảnh báo trên trang.
- Thêm **Q18** `"Deploy trước bảo vệ có làm thay đổi phiên bản đã được đánh giá không?"`:
  - không: 5 file thuật toán không đổi, có tag `evaluated-2026-12-18` để đối chiếu;
  - phần thêm chỉ là ghi log và chức năng tắt mặc định;
  - có phương án rollback.
- **Q19** `"Bản chạy thử phát hiện được gì?"`: 2 giới hạn đo lường ở §0. Giới hạn 1 đã sửa và deploy; giới hạn 2 đã đổi tên chỉ số. Cả hai được ghi lại **trước khi** có dữ liệu thật.
- Giới hạn #4: *"Chưa có dữ liệu Tầng 3–4 từ người học thật: hạ tầng đã deploy và đang ghi log, dữ liệu hiện chỉ từ tài khoản nội bộ."*
- Không đổi số liệu Tầng 1–2.

## 4. Quy tắc câu chữ (như các task trước)
- **KHÔNG:** "đã chứng minh hệ thống giúp người học tiến bộ", "chuyên gia" (trừ "không phải chuyên gia"), "Engine B tốt hơn", "ICC = 1", "đã triển khai cho người học", "kết quả thực nghiệm cho thấy", "đang thực nghiệm trên người học", số log nội bộ đi kèm chữ "hiệu quả".
- **ĐƯỢC:** "đã deploy hạ tầng đo", "đang ghi log", "thực nghiệm chưa bật", "tài khoản nội bộ", "chờ người học thật".
- Dấu trừ U+2212, thập phân dấu phẩy.

## 5. Lệnh chạy
```bash
cd evaluation
PYTHONIOENCODING=utf-8 python build_defense_evaluation_slides.py
PYTHONIOENCODING=utf-8 python -m pytest tests -q
(cd data/vignettes_frozen_2026-12-18 && sha256sum -c SHA256SUMS.txt)
```
(KHÔNG chạy `run_tier34_pipeline_check.py` ra `reports/`, KHÔNG chạy `build_vignette_packet.py`.)

## 6. Nghiệm thu (Claude sẽ tự kiểm)
1. pytest toàn bộ pass (mốc 43 + mới); frozen 7/7; `reports/tier2_*`, `reports/tier34_pipeline_check.*` không đổi mtime.
2. pptx 8 slide; ảnh Slide2/7/8 không tràn; slide 8 có ảnh nếu thư mục `admin_preview` có ảnh.
3. Script có slide 8 với 2 câu bắt buộc; tài liệu 08 có Q15 (tiêu đề mới), Q17–Q19, giới hạn #4 mới; không còn cụm cấm.
4. Commit và push nhánh `research/recommendation-evaluation`; không commit file ngoài phạm vi.

## 7. Báo cáo trả về
- File và số dòng; commit hash; output pytest, sha256sum.
- Nguyên văn cột trạng thái slide 2, bullet slide 7 và 8, câu script slide 8.
- Câu hỏi chưa giải quyết.
