# Antigravity Task 08 — Cập nhật slide/script/doc 08: Tầng 3–4 "đã sẵn sàng, chưa có kết quả"

> Người lập: Claude (planner/reviewer). Người thực hiện: Antigravity. Ngày: 19/12/2026.
> Làm trong **repo chính** `E:/Thuc tap tot nghiep/ielts-grader-project` (KHÔNG phải worktree). Phạm vi: `evaluation/` (code sinh slide + test) và `research/evaluation/08_THESIS_DEFENSE_PREPARATION.md`.
> KHÔNG sửa `backend/`, `frontend/`, `supabase/`, `data/` (frozen, expert), `reports/tier2_*`, `reports/tier34_pipeline_check.*`. KHÔNG commit/push. KHÔNG đụng worktree `../ielts-grader-eval-tracking`.

## 0. Sự thật đã được Claude xác minh (dùng đúng các ý này, không thêm)

**Tầng 3–4, phía phân tích (`evaluation/`, Task 05):**
- Pipeline phân tích đã code xong và có test: funnel Tầng 3 (bắt đầu 24 giờ, hoàn thành hợp lệ, làm theo 7 ngày, quay lại 7 ngày; CI bootstrap theo learner), MRT (GEE logistic, OR), pilot RCT (ANCOVA + Hedges' g, ITT), kiểm tra SRM/A/A, tính cỡ mẫu.
- Kiểm chứng kỹ thuật trên **dữ liệu mô phỏng có hiệu ứng biết trước**: số lấy từ `evaluation/reports/tier34_pipeline_check.json` (đọc file, KHÔNG gõ tay): sai số loại I MRT, độ phủ CI MRT, power RCT (33/nhóm, d = 0,5), sai số loại I RCT.
- Chạy với DB thật → "chưa có dữ liệu" (exit 2).
- Tiền đăng ký: `research/evaluation/12_TIER3_TIER4_PROTOCOL_AND_ANALYSIS_PLAN.md`; phiếu đồng ý: `research/evaluation/consent/phieu-dong-y-tham-gia-nghien-cuu.md`.

**Tầng 3–4, phía hệ thống (nhánh riêng `feat/recommendation-evaluation-tracking`, Task 06–07):**
- Đã code + test: ghi log hiển thị gợi ý và lượt bắt đầu bài từ gợi ý; form đồng ý tham gia (opt-in, rút lui bất kỳ lúc nào); gán nhánh A/A, MRT (theo learner × ngày), RCT (1 lần/learner; nhánh đối chứng là giáo trình chung B1 ở cả 2 thẻ).
- **Cờ tắt mặc định, chưa merge, chưa áp migration, chưa deploy** — để giữ nguyên phiên bản đã được đánh giá ở Tầng 1–2. Không đổi thuật toán Engine A/B.
- Kế hoạch sau bảo vệ: chạy SQL test trên staging → áp migration → bật log → A/A 3 ngày → MRT / pilot RCT 4 tuần (cỡ mẫu theo `tier4_power_analysis.py`: MRT ≈ 1.430 quyết định ≈ 180 learner; RCT ANCOVA 33/89/201 mỗi nhóm cho d = 0,5/0,3/0,2).

## 1. Slide (`evaluation/build_defense_evaluation_slides.py` + `defense_script_writer.py`)

Bộ slide tăng từ **6 lên 7**:

1. **Slide 2 (bảng 4 tầng)** — cột "Trạng thái":
   - Tầng 2: `Đã chạy – vòng 1 + chấm lại 5 hồ sơ` (sinh theo việc JSON có `stability`; không có thì giữ "Đã chạy – vòng 1").
   - Tầng 3: `Đã code log (nhánh riêng, cờ tắt) – chờ người học thật`.
   - Tầng 4: `Đã code chia nhóm + pipeline phân tích (kiểm chứng mô phỏng) – chờ người học thật`.
   - Kiểm tra không tràn ô (render preview).
2. **Slide 6** đổi tiêu đề thành `Giới hạn nghiên cứu` — giữ 2 bullet giới hạn hiện có, thêm 1 bullet "Chấm lại cùng ngày → độ nhất quán là cận trên", và giữ bullet "Nhóm không tuyên bố hệ thống đã chứng minh giúp người học tiến bộ; đó là mục tiêu của Tầng 4." Bỏ 2 bullet "Kế hoạch Tầng 3/4" (chuyển sang slide 7).
3. **Slide 7 mới** `Tầng 3–4: đã sẵn sàng, chờ người học thật` — 4–5 bullet ngắn:
   - `Hệ thống (nhánh riêng, cờ tắt): ghi log hiển thị → bắt đầu bài; form đồng ý tham gia; chia nhóm A/A, MRT, RCT (đối chứng = giáo trình chung).`
   - `Chưa bật trước 26/12 để giữ nguyên phiên bản đã đánh giá; không đổi thuật toán.`
   - `Pipeline phân tích đã kiểm chứng trên dữ liệu mô phỏng: sai số loại I {x} (MRT) / {y} (RCT), độ phủ CI {z}, power {w} với 33 người/nhóm — kiểm chứng kỹ thuật, không phải kết quả hiệu quả.` (x, y, z, w đọc từ `tier34_pipeline_check.json`, định dạng phần trăm 1 chữ số, dấu phẩy thập phân, ví dụ `4,5%`.)
   - `Lộ trình sau bảo vệ: A/A 3 ngày → MRT (≈ 180 người học) hoặc pilot RCT 4 tuần (33 người/nhóm cho d = 0,5) — tiền đăng ký trước khi mở dữ liệu.` (số lấy từ `tier4_power_analysis.py` bằng import, không gõ tay.)
   - Nếu `tier34_pipeline_check.json` không tồn tại → bullet mô phỏng hiện `[chưa chạy kiểm chứng pipeline]` (để test được nhánh này).
4. **Script** (`evaluation-chapter-script.md`): cập nhật lời nói slide 2 (Tầng 3–4 "đã code, chờ người học"), slide 6 (chỉ giới hạn), thêm slide 7 (~40 giây), giọng "tụi em / quý thầy cô" như cũ. Câu bắt buộc ở slide 7: *"Số liệu mô phỏng ở đây chỉ chứng minh code phân tích tính đúng, không phải bằng chứng hệ thống giúp người học tiến bộ."* Tổng thời lượng ghi ở đầu script cập nhật (~4,5 phút).
5. Render lại `research/evaluation/defense/slides_preview/Slide1..7.PNG` như các task trước; tự kiểm slide 2, 6, 7 không tràn chữ.
6. Giữ các file < 200 dòng (`build_defense_evaluation_slides.py` đang 191 dòng → tách phần slide 6–7 sang module mới `defense_slides_limitations_and_tier34.py` nếu cần).

## 2. Test (`evaluation/tests/test_defense_slides.py`)
- Số slide = 7.
- Slide 2 chứa "chờ người học thật" ở hàng Tầng 3 và 4; hàng Tầng 2 chứa "chấm lại" khi JSON có stability.
- Slide 7 chứa đúng số từ `tier34_pipeline_check.json` (đọc JSON trong test, định dạng như code) và chứa cụm "không phải kết quả hiệu quả".
- Nhánh thiếu JSON pipeline check (copy sang `tmp_path` không có file) → slide 7 có `[chưa chạy kiểm chứng pipeline]`.
- Thêm cụm từ cấm vào danh sách: `"đã triển khai cho người học"`, `"đã chứng minh hiệu quả"`, `"kết quả thực nghiệm cho thấy"`.
- Mọi test ghi vào `tmp_path`; fixture mtime trong `conftest.py` tiếp tục pass.

## 3. Doc 08 (`research/evaluation/08_THESIS_DEFENSE_PREPARATION.md`, sửa tay)
- §1 thông điệp chính, ý về Tầng 3–4: "đã code sẵn hạ tầng log, chia nhóm và pipeline phân tích (kiểm chứng trên mô phỏng), chưa bật vì chưa có người học thật và để giữ nguyên phiên bản đã đánh giá".
- §4 mục 4 (Tầng 3 và 4): thay "kế hoạch sau bảo vệ" bằng mô tả trạng thái ở §0 (ngắn gọn, ≤ 5 dòng), dẫn tới doc 12.
- Q1 bullet Tầng 3–4: thêm "đã sẵn sàng hạ tầng và phân tích, chưa có kết quả".
- Giới hạn #4: "Chưa có dữ liệu Tầng 3–4: hạ tầng đã code trên nhánh riêng nhưng chưa bật; chưa có người dùng thật ngoài nhóm."
- Thêm **Q15** `"Tầng 3–4 đã làm được gì, sao không bật luôn?"` — trả lời: đã code log + đồng ý + chia nhóm + pipeline; không bật trước bảo vệ vì (1) chưa có người học thật ngoài nhóm, (2) bật sẽ thay đổi hệ thống đang được đánh giá, (3) thực nghiệm trên người cần đồng ý và có thể cần duyệt đạo đức của trường; quy trình sau bảo vệ: staging → migration → A/A → MRT/RCT theo tiền đăng ký.
- Thêm **Q16** `"Kết quả mô phỏng Tầng 3–4 có ý nghĩa gì?"` — chỉ chứng minh code thống kê đúng (không phát hiện nhầm khi không có hiệu ứng, phát hiện được khi có); không nói gì về hiệu quả trên người học. Dùng số từ `tier34_pipeline_check.json` (gõ vào doc được, nhưng phải khớp JSON — Claude sẽ so).
- Q10 ("Nhóm đối chứng bị thiệt?"): bổ sung "nhánh đối chứng MRT là phần đề hợp lệ cùng kỹ năng chọn ngẫu nhiên; nhánh đối chứng RCT là giáo trình chung — vẫn là bài học hợp lệ".
- Không đổi số liệu Tầng 1–2.

## 4. Quy tắc câu chữ (bắt buộc, như các task trước)
- KHÔNG: "đã chứng minh hệ thống giúp người học tiến bộ", "chuyên gia" (trừ "không phải chuyên gia"), "Engine B tốt hơn", "ICC = 1", "độ tin cậy rất tốt", "đã triển khai cho người học", "kết quả thực nghiệm cho thấy" (với Tầng 3–4), số mô phỏng đi kèm từ "hiệu quả" theo nghĩa khẳng định.
- ĐƯỢC: "đã sẵn sàng", "chờ người học thật", "kiểm chứng kỹ thuật", "dữ liệu mô phỏng", "cờ tắt", "nhánh riêng".
- Dấu trừ U+2212, thập phân dấu phẩy.

## 5. Lệnh chạy
```bash
cd evaluation
PYTHONIOENCODING=utf-8 python build_defense_evaluation_slides.py
PYTHONIOENCODING=utf-8 python -m pytest tests -q
cd data/vignettes_frozen_2026-12-18 && sha256sum -c SHA256SUMS.txt
```
(KHÔNG chạy lại `run_tier34_pipeline_check.py` ra `reports/` — dùng JSON hiện có; KHÔNG chạy `build_vignette_packet.py`.)

## 6. Nghiệm thu (Claude sẽ tự kiểm)
1. pytest toàn bộ pass (≥ 36 + test mới); frozen 7/7; `reports/tier34_pipeline_check.json` và `reports/tier2_*` không đổi mtime.
2. pptx có 7 slide; ảnh Slide2/6/7 không tràn; số slide 7 khớp JSON.
3. Script có slide 7 và câu bắt buộc; doc 08 có Q15, Q16, giới hạn #4 mới; không còn cụm cấm.
4. `git status` repo chính chỉ khác ở `evaluation/`, `research/` như trước.
5. Mọi file Python < 200 dòng.

## 7. Báo cáo trả về
- File + số dòng; output pytest, sha256sum.
- Nguyên văn bullet slide 2 (cột trạng thái), slide 6, slide 7; câu script slide 7.
- Câu hỏi chưa giải quyết.
