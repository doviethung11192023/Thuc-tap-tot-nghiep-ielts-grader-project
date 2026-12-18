# Antigravity Task 04 — Đưa kết quả vòng 2 (độ ổn định) vào slide/script/doc 08 với câu chữ trung thực

> Người lập: Claude (planner/reviewer). Người thực hiện: Antigravity. Ngày: 18/12/2026.
> Phạm vi: CHỈ `evaluation/` (code sinh slide/report + test) và `research/evaluation/08_THESIS_DEFENSE_PREPARATION.md`.
> KHÔNG sửa production (`backend/`, `frontend/`, `ai-engine/`), KHÔNG sửa `data/` (packet đóng băng, file chấm), KHÔNG commit/push.

## 0. Bối cảnh (đã được Claude xác minh)

- Người chấm đã nộp vòng 2. Claude đã chép NGUYÊN file (không sửa) vào `evaluation/data/expert/round2_filled.xlsx` (sha256 `957c25ed…`). Đúng template, không có dòng tiêu đề thừa.
- Claude đã chạy `run_tier2_vignette_analysis.py` → `reports/tier2_results.json` có khối `stability`:
  - ICC(A,1) composite (15 điểm) = **0,996** [0,989; 1,000]
  - ICC(A,1) tiêu chí (90 điểm) = **0,989** [0,974; 1,000]
  - Trùng tuyệt đối 96,7% (87/90), lệch ≤ 1: 100%, giữ lựa chọn tốt nhất 5/5.
  - Số liệu vòng 1 (composite, Friedman, Holm, best choice) KHÔNG đổi.
- **Vấn đề phương pháp cần nói trung thực:** file vòng 1 lưu 18/12 13:44, file vòng 2 lưu 18/12 21:57 → **chấm lại trong cùng ngày, cách khoảng 8 giờ** (kế hoạch ban đầu là cách ~5 ngày). Nhãn X/Y/Z đã được xáo lại ở vòng 2, nhưng người chấm vẫn có thể nhớ hồ sơ → ICC này phải đọc là **cận trên của độ nhất quán chấm lại (intra-rater, ngắn hạn)**, KHÔNG phải "độ tin cậy" nói chung và KHÔNG thay thế được đồng thuận giữa nhiều người chấm.
- Hiện trạng lỗi:
  1. `defense_script_writer.stability_summary` làm tròn 2 chữ số → slide/script hiện "ICC = **1,00** [0,99; 1,00]" — gây hiểu nhầm và dễ bị hội đồng vặn.
  2. Script slide 2 (`defense_script_writer.py` ~dòng 62) vẫn cứng câu "vòng 2 kiểm tra độ ổn định dự kiến có vào 23/12".
  3. Câu "Độ ổn định chấm lại hiện ở trạng thái: …" lủng củng.
  4. `tests/test_defense_slides.py::test_stability_placeholder_and_auto_fill` FAIL: nhánh "chưa có vòng 2" đang dựng từ JSON thật (giờ đã có `stability`). Đây là lỗi của test (giả định dữ liệu), không phải của code.
  5. Doc 08 còn 3 chỗ `[chờ vòng 2 – 23/12]` (dòng ~10, ~38, ~55) và giới hạn #1 (dòng ~96) còn "sẽ kiểm tra ở vòng 2".

## 1. Việc cần làm

### 1.1 `evaluation/defense_script_writer.py`
- Thêm hằng số mô tả khoảng cách chấm lại (đặt gần đầu file, có comment giải thích nguồn: thời điểm lưu 2 file chấm):
  `RETEST_INTERVAL_NOTE = "chấm lại 5 hồ sơ trong cùng ngày, cách vòng 1 khoảng 8 giờ"`
- `stability_summary(tier2)`:
  - Khi chưa có `stability` → giữ nguyên `"[chờ vòng 2 – 23/12]"`.
  - Khi có → ICC và CI **3 chữ số thập phân** (dùng `fmt_vn(x, 3)`), ví dụ đúng định dạng:
    `ICC(A,1) composite = 0,996 [0,989; 1,000], trùng khớp tiêu chí 96,7%, giữ lựa chọn tốt nhất 5/5 ({RETEST_INTERVAL_NOTE}; khoảng cách ngắn nên có thể chịu ảnh hưởng trí nhớ, đọc là cận trên)`
  - KHÔNG in chữ "(rất tốt)" ngay sau ICC trên slide/script. (Report markdown thì vẫn giữ nhãn Koo & Li, xem 1.3.)
- Câu slide 2 (script): sinh động theo dữ liệu.
  - Không có `stability`: giữ câu cũ "vòng 2 kiểm tra độ ổn định dự kiến có vào 23/12".
  - Có `stability`: "…trên 20 hồ sơ giả định, và đã chấm lại 5 hồ sơ để kiểm tra độ nhất quán của chính người chấm."
- Câu slide 4 (script): đổi "Độ ổn định chấm lại hiện ở trạng thái: {stab_txt}." →
  - Có `stability`: "Khi chấm lại 5 hồ sơ với nhãn đã xáo lại, điểm gần như trùng khớp: {stab_txt}. Tuy nhiên đây chỉ là độ nhất quán của một người chấm trong thời gian ngắn, chưa phải đồng thuận giữa nhiều người chấm."
  - Không có: "Độ ổn định chấm lại: [chờ vòng 2 – 23/12]."
- Giữ file < 200 dòng.

### 1.2 `evaluation/build_defense_evaluation_slides.py`
- Bullet slide 4 dùng `stability_summary` (đã có) — chỉ cần đảm bảo bullet ngắn, không tràn khung. Nếu tràn, rút ngắn bullet trên slide thành:
  `• Chấm lại 5 hồ sơ (cùng ngày, nhãn xáo lại): ICC(A,1) = 0,996 [0,989; 1,000], trùng 96,7%, giữ lựa chọn 5/5 — cận trên, có thể ảnh hưởng trí nhớ.`
  (Có thể thêm hàm `stability_bullet(tier2)` riêng trong `defense_script_writer.py` cho slide; số phải lấy từ JSON, không gõ tay.)
- Render lại ảnh xem trước `slides_preview/` như task 03 và tự kiểm tra slide 4 không tràn chữ.

### 1.3 `evaluation/tier2_report_renderer.py`
- Mục "## 8. Độ ổn định": thêm 1 dòng cảnh báo sau các dòng ICC:
  `- **Lưu ý:** vòng 2 chấm lại trong cùng ngày với vòng 1 (cách khoảng 8 giờ), nhãn X/Y/Z đã xáo lại; khoảng cách ngắn nên ICC có thể bị thổi phồng do trí nhớ — đọc là cận trên của độ nhất quán intra-rater.`
  (Chỉ hiện khi có `stability`. Text cố định là chấp nhận được.)
- Mục "## 10. Giới hạn": bullet 1 thêm "đã đo độ nhất quán của chính người chấm (intra-rater) nhưng chấm lại trong cùng ngày".

### 1.4 `evaluation/tests/test_defense_slides.py`
- Sửa `test_stability_placeholder_and_auto_fill`: nhánh "no_r2" phải dựng từ **bản sao JSON đã xoá khoá `stability`** ghi vào `tmp_path` (truyền `tier2_path=`), không dùng JSON thật.
- Nhánh "with_r2" giữ fake ICC 0,86 nhưng assert theo định dạng 3 chữ số: `"0,860"` có trong slide 4 và script.
- Thêm assert: khi có stability, script KHÔNG còn chuỗi "dự kiến có vào 23/12"; và slide 4 KHÔNG chứa "1,00 [" (chống làm tròn sai).
- Thêm 1 test với JSON thật hiện tại: slide 4 chứa `"0,996"` và chứa cụm "cùng ngày".
- Fixture bảo vệ mtime trong `conftest.py` phải tiếp tục pass (không test nào được ghi vào `data/`, `reports/`, `research/`).

### 1.5 `research/evaluation/08_THESIS_DEFENSE_PREPARATION.md` (sửa tay, câu chữ đúng như dưới)
- Dòng ~10 (§1): thay `` (`[chờ vòng 2 – 23/12]`) `` bằng: "(chấm lại 5 hồ sơ cùng ngày, nhãn xáo lại: ICC(A,1) = **0,996** [0,989; 1,000], giữ lựa chọn tốt nhất 5/5 — cận trên vì khoảng cách ngắn)".
- Dòng ~38 (§4): thay "Độ ổn định vòng 2: `[chờ vòng 2 – 23/12]`." bằng: "Độ nhất quán chấm lại (5 hồ sơ, cùng ngày, nhãn xáo lại): ICC(A,1) composite = **0,996** [0,989; 1,000], ICC tiêu chí = **0,989**, trùng tuyệt đối **96,7%** điểm tiêu chí, giữ lựa chọn tốt nhất **5/5**; vì chấm lại cách ~8 giờ nên đây là cận trên."
- Dòng ~55 (Q2): thay dòng ICC bằng: "- chấm lại 5 hồ sơ với nhãn X/Y/Z xáo lại: ICC(A,1) = **0,996**, giữ nguyên lựa chọn tốt nhất 5/5. Nhóm nói rõ đây chỉ là độ nhất quán của **chính** người chấm trong thời gian ngắn (cùng ngày), có thể chịu ảnh hưởng trí nhớ; nó **không** thay thế được việc có thêm người chấm thứ hai."
- Thêm **Q14** sau Q13:
  **14. "ICC gần bằng 1 có đáng ngờ không?"**
  Có thể đặt câu hỏi đó. Vòng 2 được chấm lại trong cùng ngày (cách ~8 giờ) nên người chấm có thể còn nhớ hồ sơ; nhóm đã xáo lại nhãn X/Y/Z để giảm việc nhớ theo chữ cái, và sau khi giải mã thì người chấm vẫn cho cùng điểm cho cùng phương pháp. Vì vậy nhóm chỉ trình bày con số này là **cận trên của độ nhất quán ngắn hạn**, không dùng nó để khẳng định độ tin cậy của đánh giá. Bước tiếp theo đúng là thêm người chấm thứ hai độc lập và chấm lại sau ≥ 1 tuần.
- Giới hạn #1 (§6, dòng ~96): thay phần ngoặc "(độ ổn định của chính người chấm sẽ kiểm tra ở vòng 2)" bằng "(đã đo độ nhất quán của chính người chấm khi chấm lại 5 hồ sơ, nhưng trong cùng ngày nên chỉ là cận trên)".
- Không đổi bất kỳ số liệu vòng 1 nào.

## 2. Quy tắc câu chữ (bắt buộc)
- KHÔNG viết: "độ tin cậy rất tốt", "đã chứng minh độ tin cậy", "chuyên gia", "ICC = 1", "hoàn hảo", "đã chứng minh hệ thống giúp người học tiến bộ", "Engine B tốt hơn".
- ĐƯỢC viết: "độ nhất quán chấm lại rất cao", "cận trên", "của chính người chấm", "người đánh giá có IELTS 8.0", "được chấm cao hơn".
- Dấu trừ dùng "−" (U+2212) như task 03b. Số thập phân dấu phẩy.
- Kiểm tra `test_defense_slides.py` có danh sách cụm từ cấm → thêm "ICC = 1," và "độ tin cậy rất tốt" vào danh sách.

## 3. Lệnh chạy theo thứ tự
```bash
cd evaluation
# KHÔNG chạy build_vignette_packet.py; KHÔNG chạy lại run_tier2 trừ khi cần render report mới (được phép chạy lại, số phải y hệt)
PYTHONIOENCODING=utf-8 python run_tier2_vignette_analysis.py
PYTHONIOENCODING=utf-8 python build_defense_evaluation_slides.py
PYTHONIOENCODING=utf-8 python -m pytest tests -q
cd data/vignettes_frozen_2026-12-18 && sha256sum -c SHA256SUMS.txt
```

## 4. Tiêu chí nghiệm thu (Claude sẽ tự kiểm)
1. `pytest tests -q` → tất cả pass (≥ 29 test), không đổi mtime trong `data/`.
2. `sha256sum -c` 7/7 OK; `data/expert/round2_filled.xlsx` sha256 vẫn `957c25ed…`.
3. Slide 4 + script: hiện `0,996 [0,989; 1,000]`, có "cùng ngày"/"cận trên", KHÔNG có "1,00 [", KHÔNG có "(rất tốt)" cạnh ICC, KHÔNG có "dự kiến có vào 23/12".
4. `reports/tier2_report.md` §8 có dòng "Lưu ý" về cùng ngày; mọi số vòng 1 giữ nguyên (3,73 / 3,18 / 2,54; χ² 17,2; 12/20).
5. Doc 08: không còn chuỗi `[chờ vòng 2`; có Q14; giới hạn #1 đã cập nhật.
6. Ảnh `slides_preview/Slide4.PNG` không tràn chữ.
7. `git status` không có thay đổi ngoài `evaluation/` và `research/` (trừ các file đã modified sẵn trước đó: `CLAUDE.md`, `loadtest/…`, `tools/…`, `backend/scripts/seed_lan_demo.py`).

## 5. Báo cáo trả về
- Danh sách file đã sửa + số dòng mỗi file.
- Output cuối của pytest và sha256sum.
- Trích nguyên văn bullet slide 4 và câu script slide 2, slide 4 sau khi sửa.
- Câu hỏi chưa giải quyết (nếu có).
