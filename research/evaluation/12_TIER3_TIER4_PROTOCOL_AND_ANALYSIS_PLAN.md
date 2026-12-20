# 12. Giao thức Tiền đăng ký và Kế hoạch Phân tích Thực nghiệm Tầng 3–4

> Tài liệu này được khoá trước khi bật thu thập log và thực nghiệm trên người học thật (xem tham chiếu thiết kế tại `04_PROPOSED_EVALUATION_FRAMEWORK.md`, `05_EXPERIMENTAL_DESIGN.md` và `07_IMPLEMENTATION_ROADMAP.md`).

## 1. Mục tiêu và Giả thuyết

Dẫn chiếu nguyên nghĩa từ `05_EXPERIMENTAL_DESIGN.md §1`:
- **Tầng 3 (Hành vi sử dụng — mô tả):** đo tỉ lệ người học mở gợi ý, bắt đầu làm trong 24 giờ, hoàn thành hợp lệ (`BR-38`), làm theo trong 7 ngày và quay lại hệ thống. Các chỉ số Tầng 3 chỉ mang tính mô tả khi chưa có phân bổ ngẫu nhiên.
- **Tầng 4a — Giả thuyết H2b (Micro-randomized Trial, MRT):** Learner nhận gợi ý cá nhân hoá (Engine A, kỹ năng Nghe/Đọc) có tỉ lệ trả lời đúng ở **dạng câu mục tiêu** trong bài L/R hợp lệ kế tiếp (trong 7 ngày) cao hơn learner nhận gợi ý ngẫu nhiên hợp lệ cùng điều kiện.
- **Tầng 4b — Giả thuyết H4 (Pilot RCT 4 tuần):** Sau 4 tuần, nhóm nhận lộ trình cá nhân hoá có band Mock L/R hậu kiểm (điều chỉnh theo band đầu vào) cao hơn nhóm nhận lộ trình tuyến tính chung (`B1`).
- **Giả thuyết H4′ (chỉ mô tả, không đối chứng):** Sự thay đổi band trước–sau trong một nhóm chỉ được báo cáo như thống kê mô tả, không dùng để khẳng định tác động nhân quả (do tiến bộ tự nhiên và hồi quy về trung bình).

## 2. Thiết kế thực nghiệm

1. **Thực nghiệm 4a (MRT — Engine A, Nghe/Đọc):**
   - **Đơn vị quyết định:** mỗi lần thẻ "Bước tiếp theo" sinh gợi ý mới cho kỹ năng Listening hoặc Reading có điểm yếu xác định.
   - **Xác suất phân bổ:** `p = 0,5` cho hai nhánh (tối đa mỗi ngày 1 impression trùng hash theo `list_hash`).
   - **Nhánh T (Treatment):** danh sách phần đề do Engine A (`build_next_step`) đề xuất.
   - **Nhánh C (Control):** 3 phần đề hợp lệ **cùng kỹ năng ưu tiên**, áp dụng đúng bộ lọc 14 ngày (`recent_exclude_days = 14`), chọn ngẫu nhiên đều.
2. **Thực nghiệm 4b (Pilot RCT 1:1 — 4 tuần):**
   - **Đơn vị phân bổ:** từng học viên đủ điều kiện sau khi đồng ý tham gia, phân bổ cố định 1:1 theo tỷ lệ `0,5`.
   - **Nhánh T:** Lộ trình cá nhân hoá (production).
   - **Nhánh C:** Giáo trình tuyến tính chung `B1` (`L → R → W → S` tuần tự theo đề chưa làm).
   - **Thời gian theo dõi:** 4 tuần (28 ngày kể từ `assigned_at`).

## 3. Đối tượng, Tiêu chí chọn/loại và Đồng thuận

- **Tiêu chí chọn:** Người học tự nguyện đồng ý (opt-in qua phiếu đồng ý trong ứng dụng), hoàn thành bài đầu vào hoặc bài Mock nền (đối với 4b).
- **Tiêu chí loại trừ:**
  - Mọi tài khoản test, demo, seed và tài khoản nội bộ nhóm phát triển (loại bằng danh sách HMAC pseudonym trong `evaluation/data/config/excluded_learners.txt`, khớp `05 §6`).
  - Các bài làm không đạt chuẩn chất lượng `BR-38` (`< 5` câu trả lời không rỗng đối với L/R) không tính làm bài hợp lệ.
- **Rút lui:** Người học có thể bấm rút lui bất kỳ lúc nào trong giao diện. Từ thời điểm rút lui, hệ thống ngừng ghi nhận vào nhánh thực nghiệm mới; dữ liệu trước thời điểm rút lui được giữ nguyên ở phân tích ITT nếu người học không yêu cầu xoá tài khoản, hoặc ẩn danh/loại nếu có yêu cầu xoá dữ liệu theo quyền riêng tư.

## 4. Outcome và Cửa sổ thời gian (đồng bộ 1:1 với code)

- **Tầng 3 (`tier3_funnel_metrics.py`):**
  - `start_rate_24h`: impression có ít nhất 1 attempt gắn `rec_impression_id` bắt đầu trong `≤ 24 giờ` kể từ `created_at`.
  - `valid_completion`: tỉ lệ attempt xuất phát từ gợi ý đạt `status = 'scored'` và đạt chuẩn `BR-38` (`≥ 5` câu không rỗng cho L/R).
  - `follow_rate_7d`: impression có attempt bất kỳ trong `(created_at, created_at + 7 ngày]` trùng `test_id` đã hiển thị.
  - `retention_7d`: learner có attempt bất kỳ trong `(created_at, created_at + 7 ngày]`.
- **Tầng 4a MRT (`tier4_mrt_analysis.py`):**
  - **Outcome chính:** `is_correct` (cấp câu trả lời) thuộc `question_type = weak_spot.key` của bài L/R hợp lệ (`scored`, `≥ 5` câu không rỗng) **kế tiếp đầu tiên** trong `(created_at, created_at + 7 ngày]`.
  - **Outcome phụ:** `followed` trong 7 ngày.
- **Tầng 4b RCT (`tier4_rct_analysis.py`):**
  - **Baseline (`pre`):** band Mock/Placement L/R hợp lệ gần nhất trong `(assigned_at − 14 ngày, assigned_at]`.
  - **Outcome chính (`post`):** band Mock L/R tuần 4 trong cửa sổ `[assigned_at + 24 ngày, assigned_at + 35 ngày]`.

## 5. Cỡ mẫu và MDE (từ `tier4_power_analysis.py`, α = 0,05 hai phía, power = 0,80)

| Thiết kế | Giả định | Cỡ mẫu tính từ code | Tham chiếu `05 §5` |
|---|---|---|---|
| 4a MRT (50/50) | `p0 = 0,60`, `OR = 1,5`, `m = 8`, `ICC = 0,1` (`DE = 1,7`) | **1.429** quyết định (**179** learner) | ~1.430 quyết định, ~180 learner |
| 4b RCT — t-test độc lập | `d = 0,5` / `0,3` / `0,2` | **63** / **175** / **393** mỗi nhóm | 63 / 175 / 393 mỗi nhóm |
| 4b RCT — ANCOVA | `ρ = 0,7`, `d = 0,5` / `0,3` / `0,2` | **33** / **89** / **201** mỗi nhóm | 33 / 89 / 200 mỗi nhóm |

- **Ghi chú minh bạch:** Công thức chuẩn `ceil(2·((z_α + z_β)/0,2)² · (1 − 0,7²))` cho ANCOVA `d = 0,2` ra **201** người/nhóm (tài liệu `05 §5` ghi `200` do nhân sau làm tròn).
- **Tuyên bố trạng thái Pilot:** 4b được tiền đăng ký là **pilot** khi `n < 33`/nhóm. Báo cáo sẽ luôn kèm **MDE** (Minimum Detectable Effect) tương ứng cỡ mẫu thực tế (ví dụ `n = 10`/nhóm → MDE ANCOVA `d = 0,895`; `n = 20`/nhóm → `d = 0,633`; `n = 33`/nhóm → `d = 0,493`).

## 6. Quy trình triển khai và Kiểm soát sai lệch

1. Kích hoạt chế độ **A/A test trong 3 ngày** (hai nhánh giống hệt nhau) để kiểm tra pipeline log, tỉ lệ start và độ sạch dữ liệu bằng `aa_test`.
2. Kiểm tra **SRM** (`chi-square` trên phân bổ T/C) trước khi mở phân tích chính.
3. Trong suốt thời gian thu thập thực nghiệm, **không thay đổi logic hay trọng số thuật toán**; mọi lượt hiển thị bắt buộc ghi `algorithm_version`.

## 7. Kế hoạch phân tích thống kê

- **Tầng 3:** Tỉ lệ kèm khoảng tin cậy **95% cluster bootstrap theo learner** (`5.000` lần lặp, `seed = 20261218`).
- **Tầng 4a (MRT):** Mô hình **GEE Logistic** (`Binomial`, cấu trúc tương quan `Exchangeable`, nhóm cụm `learner_key`) ước lượng **OR (treatment vs control)**, 95% CI và `p`; phân tích nhạy cấp impression bằng GEE Gaussian. Trước khi báo OR, kiểm tra **SRM** (`p < 0,001` dừng diễn giải) và cân bằng hiệp biến (`SMD` cho `priority_skill`, `days_left`, `n_attempts`).
- **Tầng 4b (RCT):** **Intention-to-Treat (ITT)** là phân tích chính trên toàn bộ learner đã random có dữ liệu. Mô hình **ANCOVA** `post ~ arm + pre` bằng OLS với sai số chuẩn **HC3**; báo cáo hệ số arm, 95% CI, `p`, và **Hedges' g** hiệu chỉnh mẫu nhỏ kèm 95% CI. Báo cáo bảng **CONSORT** (đã random → có `pre` → có `post`) và tỉ lệ rơi rụng (`attrition`) từng nhánh.
- **Xử lý thiếu dữ liệu (Missing):** Không tự điền (no imputation) trong phân tích chính; báo cáo rõ số impression không có bài kế tiếp (4a) và số learner mất dấu hậu kiểm (4b).
- **Đa kiểm định & Exploratory:** Mỗi thực nghiệm chỉ đăng ký **01 outcome chính** nên không cần hiệu chỉnh đa kiểm định cho outcome chính; mọi phân tích phụ (ví dụ phân tích *per-protocol* `≥ 2 buổi/tuần`) đều gắn nhãn `exploratory`.

## 8. Tiêu chí dừng sớm vì an toàn và chất lượng kỹ thuật

Dừng thực nghiệm ngay lập tức nếu xảy ra một trong các dấu hiệu:
1. Phát hiện **SRM nghiêm trọng** (`p < 0,001`).
2. Tỉ lệ lỗi ghi log `recommendation_impressions` vượt **5%** tổng số lượt tính gợi ý.
3. Độ trễ `p95` của trang tổng quan/lộ trình tăng rõ rệt ảnh hưởng trải nghiệm người học.

## 9. Bảo mật và Quyền riêng tư

- Mã hoá `learner_id` một chiều bằng **HMAC-SHA256** (`lr_response_dataset._pseudo`) kèm salt nội bộ git-ignored (`evaluation/.salt`).
- Toàn bộ script phân tích kết nối Postgres qua tài khoản và session **`READ ONLY`** (`db_readonly_connection.py`).
- Không xuất email, tên hay dữ liệu định danh cá nhân ra DataFrame hoặc báo cáo Markdown/JSON.

## 10. Mẫu bảng kết quả (để trống trước khi có dữ liệu thật)

### 10.1 Funnel Tầng 3
| Nhóm / Engine | Impressions | Learners | Start rate 24h [CI 95%] | Valid completion [CI 95%] | Follow rate 7d [CI 95%] | Retention 7d [CI 95%] |
|---|---|---|---|---|---|---|
| Overall | — | — | — | — | — | — |
| Engine A (`next_step`) | — | — | — | — | — | — |
| Engine B (`roadmap`) | — | — | — | — | — | — |

### 10.2 Tầng 4a (MRT) & 4b (Pilot RCT)
| Thực nghiệm | N (phân tích) | Kiểm tra SRM (`p`) | Ước lượng chính (OR / β HC3) [CI 95%] | Effect size (`Hedges' g`) | p-value | Attrition (T / C) |
|---|---|---|---|---|---|---|
| 4a MRT (GEE Logistic) | — | — | — | — | — | — |
| 4b RCT (ITT ANCOVA HC3) | — | — | — | — | — | — |

## 11. Quy tắc diễn giải kết quả được phép và câu cấm

Tuân thủ nguyên tắc ở `04_PROPOSED_EVALUATION_FRAMEWORK.md §6`:
- **Được phép nêu:**
  - Khi T3 có số liệu: *"Y% gợi ý được bắt đầu/làm theo trong 7 ngày"* (mô tả).
  - Khi T4a đạt ngưỡng: *"Gợi ý cá nhân hoá liên quan đến thay đổi xác suất làm đúng ở dạng câu mục tiêu (OR = …, CI 95% …)"*.
  - Khi T4b thiếu power (`n < 33/nhóm`): *"Pilot ghi nhận Hedges' g = … [CI 95% …] với MDE = …; cần N ≈ …/nhóm để kiểm định khẳng định"*.
- **CẤM TUYỆT ĐỐI:** Không được tuyên bố *"đã chứng minh hệ thống giúp người học tiến bộ"* khi chưa có thực nghiệm 4b đủ power, và không bao giờ dùng số mô phỏng (`data_origin = "simulated"`) để báo cáo hiệu quả giáo dục.

## 12. Rủi ro đo lường phát hiện khi chạy thử (19/12/2026, tài khoản test, chế độ A/A)

Chạy thử nhánh `feat/recommendation-evaluation-tracking` ở local trên DB production (migration đã áp ngày 18/12 23:58, cờ bật tạm thời). Kết quả: lượt hiển thị, đồng ý, rút lui, đồng ý lại và nhãn A/A đều được ghi đúng. Link gợi ý mang đúng `rec` = id lượt hiển thị và `rank` khớp vị trí đề.

Phát hiện hai giới hạn **trước khi** có dữ liệu thật. Đây là các thay đổi định nghĩa đo lường đã đăng ký trước, không phải điều chỉnh sau khi xem kết quả:

1. **Bài làm tiếp không được gắn nguồn gợi ý.** Nếu learner đã có bài practice dở trên đúng đề được gợi ý, việc bấm gợi ý sẽ mở lại bài cũ, và `rec_impression_id` không được ghi. Trong 3 lần thử, cả 3 đều rơi vào trường hợp này (tài khoản có 11 bài dở). Hệ quả: `start_rate_24h` bị **đếm thiếu**.
   - Phân tích: báo cáo `follow_rate_7d` (không phụ thuộc link) cùng với `start_rate_24h`, và ghi tỉ lệ lượt bấm rơi vào bài dở nếu đo được.
   - Sửa đề xuất (trước khi bật thực nghiệm): khi mở lại bài dở có `rec_impression_id` đang NULL thì gắn nguồn của lần bấm hiện tại.
   - Đã sửa trên nhánh ngày 19/12 (gắn nguồn khi mở lại bài dở, lưu `rec_attributed_at`); có hiệu lực sau khi deploy.
2. **Thoát bài practice dở thì bài bị xoá hẳn.** Các lượt "bắt đầu rồi bỏ" sẽ mất, nên `start_rate_24h` thực chất là "bắt đầu và không huỷ".
   - Sửa đề xuất: ghi một sự kiện bắt đầu riêng, hoặc xoá mềm.
   - Cho tới khi sửa, đổi tên chỉ số trong báo cáo thành "tỉ lệ bắt đầu và giữ lại bài (24 giờ)".

Đường ghi `rec_impression_id` khi tạo bài **mới** hiện chỉ được kiểm chứng bằng test tự động (`test_attempt_attribution_valid_invalid_and_resume`) và SQL test, chưa quan sát trên DB thật. Phải kiểm chứng lại trong giai đoạn A/A trước khi chạy MRT/RCT.

### 12.1 Kiểm chứng trên production sau deploy (19/12/2026)

- Production chạy `main` = `470ce0e` (merge PR #17). Thuật toán Engine A/B giống hệt bản đã đánh giá (tag `evaluated-2026-12-18` = `4a21ea5`).
- Đã áp 2 migration: `20261219120000` (18/12 23:58) và `20261219150000` `rec_attributed_at` (19/12 01:46).
- Bật `logging_enabled` lúc 19/12 08:05 (giờ VN), có ghi audit. Thực nghiệm giữ `none`.
- Có một lần chạy thử A/A bằng tài khoản test, từ 08:12 đến 10:32 ngày 19/12, rồi tắt.
- **Đường gắn nguồn cho bài mới đã được quan sát trên production:** attempt tạo từ lượt hiển thị Engine A, `rec_rank = 1` khớp đúng đề ở vị trí 1, đúng chủ tài khoản, `rec_attributed_at` ≥ thời điểm hiển thị, bài được nộp và chấm. Câu cuối §12 ("chưa quan sát trên DB thật") **không còn đúng cho bài mới**.
- **Đường gắn nguồn cho bài làm tiếp** đã code và có test, nhưng chưa quan sát trên production.
- Dữ liệu log hiện chỉ đến từ tài khoản nội bộ. Chỉ dùng để kiểm tra hệ thống; **không** báo cáo như kết quả Tầng 3.
