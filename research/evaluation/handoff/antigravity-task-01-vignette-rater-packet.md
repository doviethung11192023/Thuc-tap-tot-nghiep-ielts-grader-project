# NHIỆM VỤ 01 CHO ANTIGRAVITY: Dựng bộ 25 kịch bản đánh giá mù (vignette rater packet)

## 0. Vai trò và luật làm việc

- Bạn là **người triển khai (implementer)**. Một reviewer khác đã lập kế hoạch và sẽ chấm bài của bạn theo **mục 9: Tiêu chí nghiệm thu**. Làm đúng đặc tả. Chỗ nào đặc tả không rõ thì **dừng và ghi vào mục "Câu hỏi"** trong báo cáo. Không tự đoán ý.
- **Tuyệt đối không:**
  - sửa bất kỳ file nào trong `backend/`, `frontend/`, `supabase/`, `ai-engine/`;
  - ghi vào database;
  - commit hoặc push git;
  - in ra hay đọc giá trị trong `backend/.env` (chỉ dùng `evaluation/db_readonly_connection.py`, module này đã tự đọc biến và mở session READ ONLY);
  - **bịa số liệu**: mọi con số trong output phải do code sinh ra.
- Chỉ tạo hoặc sửa file trong `evaluation/` (code, test) và `evaluation/data/vignettes/` (output, đã git-ignore qua `evaluation/.gitignore`).
- Code Python: tên file snake_case mô tả rõ mục đích. **Mỗi file < 200 dòng**; dài hơn thì tách module. Docstring giải thích "vì sao". Không dùng `print()` cho dữ liệu nhạy cảm.
- Chạy bằng Python hệ thống: `python` (đã có pandas, numpy, scikit-learn, scipy, openpyxl, psycopg2). Không cài thêm thư viện. Nếu bắt buộc phải cài thì hỏi trước.
- Repo: `E:\Thuc tap tot nghiep\ielts-grader-project`. Ngôn ngữ hiển thị trong packet cho người chấm: **tiếng Việt**.

## 1. Bối cảnh (đọc kỹ)

Đây là đồ án tốt nghiệp: hệ thống luyện thi IELTS có hai bộ máy gợi ý bài luyện. Hội đồng yêu cầu **chứng minh chất lượng đề xuất**. Dữ liệu trong DB chỉ là tài khoản test của nhóm, nên ta đánh giá bằng **kịch bản hồ sơ người học giả định (vignette)**. Một người đánh giá có IELTS 8.0 sẽ chấm **mù** 3 danh sách gợi ý cho mỗi kịch bản:

| Phương pháp | Nguồn |
|---|---|
| **Engine A** | Thẻ "Bước tiếp theo": `backend/app/services/learner_journey/next_step_rules.py::build_next_step` |
| **Engine B** | Khối "Lộ trình": `backend/app/services/learning_profile/roadmap_matcher.py::select_smart_practice_trio` (cùng logic chọn kỹ năng ưu tiên và điểm yếu EWMA trong `roadmap_aggregator.py`) |
| **B1 mặc định** | Lộ trình tuyến tính, giống nhau cho mọi người (mục 5.3) |

**Nguyên tắc cốt lõi:** Engine A và B phải chạy bằng **code production thật**, import trực tiếp và **không chép lại thuật toán**. Ta đánh giá hệ thống thật, không đánh giá bản sao.

Đọc các file sau trước khi code:
1. `research/evaluation/10_STEP_BY_STEP_PLAN_TO_DEFENSE.md` (Bước 1–3)
2. `research/evaluation/01_CURRENT_SYSTEM_ANALYSIS.md` (§2, §4: thuật toán và tham số)
3. `evaluation/learner_model_baselines.py`: mẫu cách thêm `backend` vào `sys.path` và import code production
4. `evaluation/db_readonly_connection.py`, `evaluation/lr_response_dataset.py`: mẫu đọc DB chỉ đọc
5. `backend/app/services/learner_journey/next_step_rules.py`: `JourneyInputs`, `build_next_step`
6. `backend/app/services/learner_journey/journey_data_readers.py`: **định dạng chính xác** của `catalog`, `lr_answers`, `criterion_rows`, `writing_task_rows`, `attempts`
7. `backend/app/services/learning_profile/roadmap_aggregator.py`: `compute_personalized_roadmap`, `_detect_ewma_weakness`, `_ewma_weighted_avg`
8. `backend/app/services/learning_profile/roadmap_matcher.py`
9. `backend/app/services/practice/learning_profile_readers.py`: `published_tests()` (định dạng đề cho Engine B, dòng 82–140) và `DEFAULT_ROADMAP_CONFIG`

## 2. Đầu ra bắt buộc

```text
evaluation/
  vignette_scenario_specs.py          # 25 kịch bản (mục 4) dạng dữ liệu, không logic
  vignette_catalog_loader.py          # đọc danh mục đề thật từ DB (read-only) → 2 định dạng (A và B)
  vignette_history_synthesizer.py     # sinh attempts/answers/criterion rows từ spec, seed cố định
  vignette_engine_adapters.py         # gọi Engine A, Engine B, B1 → danh sách chuẩn hoá chung
  vignette_packet_renderer.py         # HTML packet + Excel scoresheet
  build_vignette_packet.py            # entrypoint: python build_vignette_packet.py
  tests/test_vignette_packet.py       # chạy: python -m pytest tests/test_vignette_packet.py -q
evaluation/data/vignettes/
  vignettes_full.json                 # toàn bộ input + output 3 phương pháp (để audit)
  key_round1.json                     # giải mã nhãn X/Y/Z → phương pháp (BÍ MẬT, không đưa người chấm)
  rater_packet_round1.html            # 25 kịch bản: 5 luyện tập + 20 chính
  rater_scoresheet_round1.xlsx
  key_round2.json
  rater_packet_round2.html            # 5 kịch bản chấm lại (chọn ngẫu nhiên trong 20 chính, nhãn xáo lại)
  rater_scoresheet_round2.xlsx
evaluation/reports/vignette_packet_build_report.md
```

Nếu file nào vượt 200 dòng thì tách tiếp, và ghi lý do trong báo cáo.

## 3. Danh mục đề thật (`vignette_catalog_loader.py`)

- Đọc từ DB qua `db_readonly_connection.query`, **chỉ** đề `status='published'`.
- Tạo 2 định dạng, khớp **chính xác** các reader production:
  - `catalog_a`: giống `journey_data_readers.published_catalog()`, gồm `{id, title, skill, allowed_mode, sections:[{order_no, task_type, prompt_category, questions:[(question_id, question_type)]}]}`;
  - `tests_b`: giống `learning_profile_readers.published_tests()`, gồm `{id, title, skill, duration_min, difficulty, source_name, allowed_mode, is_placement, question_types, question_type_counts, total_questions, task_types}`.
- `difficulty_map`: `{question_id: b}` tính bằng `question_ability_elo_model.question_difficulty(correct, total)` trên mọi câu trả lời đã chấm trong DB. Production cũng làm như vậy.
- Thêm `empirical_p_correct` cho mỗi đề hoặc phần đề (tỉ lệ đúng trung bình của câu trong đó). Giá trị này chỉ dùng để hiển thị "độ khó thực nghiệm" cho người chấm.
- Kiểm tra: số đề theo skill/allowed_mode phải khớp với: L practice 5, mock 5; R practice 4, mock 5; W practice 22, mock 5; S practice 21, mock 5. Lệch thì ghi vào báo cáo.

## 4. 25 kịch bản (`vignette_scenario_specs.py`)

Hôm nay giả định là `NOW = 2026-12-18T09:00:00+07:00` (cố định để tái lập). Ký hiệu: L/R/W/S = band hiện tại muốn tạo; "yếu X (a%)" = dạng câu X có tỉ lệ đúng a%, các dạng khác khoảng 70%; `exam` = số ngày tới ngày thi.

**20 kịch bản chính (V01–V20):**

| ID | Mục tiêu (overall; L/R/W/S) | exam | Lịch sử | Ý đồ kiểm tra |
|---|---|---|---|---|
| V01 | 6.5; 6.5 cả 4 | 90 | Chưa làm bài nào | Người mới hoàn toàn |
| V02 | 6.5 | 60 | L: 1 Mock 5.5; R/W/S chưa có | Thiếu kỹ năng, nên chẩn đoán |
| V03 | 7.0; L7 R7 W6.5 S6.5 | 60 | L 6.5 (3 Mock), R 5.0 (3 Practice, yếu TFNG 30%), W 6.0, S 6.0 | Đúng kỹ năng và đúng dạng yếu |
| V04 | như V03 | **10** | như V03, không có Mock R trong 14 ngày | Gần thi thì phải có Mock |
| V05 | 6.5 | 45 | L 5.0 (yếu completion 25%), R 6.0, W 6.0, S 6.0 | Listening yếu completion |
| V06 | 6.5 | 30 | W 5.0 (CC thấp nhất, Task 2 kém hơn Task 1), L/R/S 6.5 | Writing yếu CC / Task 2 |
| V07 | 6.5 | 75 | S 5.0 (P thấp nhất), L/R/W 6.5 | Speaking yếu phát âm |
| V08 | 7.0 | 60 | R 6.0, W 5.5 (gap đều 1.0 nếu target R7, W6.5), L/S đạt | Hoà khoảng cách thì chọn band thấp hơn |
| V09 | 6.0 | 40 | Cả 4 kỹ năng ≥ mục tiêu | Đã đạt mục tiêu |
| V10 | 8.0 | 50 | R 7.5 (yếu matching 55%), còn lại 8.0 | Trình độ cao |
| V11 | 5.5 | 60 | L 4.5 (yếu multiple_choice 15%, các dạng khác 35%), R/W/S 5.0 | Trình độ thấp |
| V12 | 7.0 | 60 | R 5.5: TFNG chỉ có 4 câu (25% đúng), matching 12 câu (45%) | Dưới ngưỡng 6 câu |
| V13 | 7.0 | 60 | R 6.0: TFNG 3 bài cũ 80% → 3 bài gần nhất 20% | Phong độ đang giảm |
| V14 | 7.0 | 60 | R 6.0: TFNG 3 bài cũ 20% → 3 bài gần nhất 85%; matching ổn định 50% | Đã tiến bộ, đừng gợi ý dạng cũ |
| V15 | 7.0 | 60 | R 5.5 yếu TFNG; **đã làm mọi đề R practice trong 14 ngày qua** | Hết đề mới |
| V16 | 6.5 | 120 | L 5.5 yếu matching, nhiều dữ liệu (8 bài) | Dữ liệu giàu, xa ngày thi |
| V17 | 6.5 | 20 | W 5.0 (TA thấp nhất, Task 1 kém), còn lại 6.5 | Writing Task 1 |
| V18 | 6.5 | **5** | S 5.0 (FC thấp nhất), còn lại 6.5 | Speaking sát ngày thi |
| V19 | 7.0 | 60 | R 6.0: sai nhiều ở câu TFNG **dễ** (b thấp), đúng câu matching **khó** (b cao); tỉ lệ thô hai dạng xấp xỉ nhau | Độ khó câu có ý nghĩa |
| V20 | 6.5 | 180 | L/R/W/S 5.5 đều, gap bằng nhau | Hoà hoàn toàn, xa ngày thi |

**5 kịch bản luyện tập (P01–P05):** biến thể nhẹ của V02, V03, V06, V09, V11 với số liệu khác. Gắn cờ `is_practice=True`. Đặt **đầu packet**, ghi rõ "Luyện tập, không tính".

Mỗi spec có trường `intent` (cột "Ý đồ kiểm tra") và `data_origin = "synthetic_vignette"`. Hai trường này **không** hiển thị cho người chấm.

## 5. Sinh lịch sử và chạy 3 phương pháp

### 5.1 `vignette_history_synthesizer.py`

- Seed cố định: `SEED = 20261218`; mỗi kịch bản dùng `seed + index`.
- Attempts L/R:
  - dùng **test_id và question_id thật** của đề practice (mock thì dùng đề mock) cùng kỹ năng;
  - chọn sao cho dạng câu yếu có trong đề;
  - đúng/sai sinh theo tỉ lệ trong spec. Với V19, đúng/sai theo độ khó b như mô tả;
  - `submitted_at` rải đều trong 40 ngày trước NOW. Mỗi bài cách nhau ≥ 1 ngày, theo thứ tự thời gian của spec;
  - **band chính thức** của attempt = band spec (±0.5 ngẫu nhiên). Trung bình của các bài phải ra đúng band hiện tại mong muốn, theo luật 3 Mock / 5 Practice của `current_band_calculator`. **Kiểm tra lại bằng chính `current_bands()`.**
  - Bài L/R đủ 40 câu mới có band (luật production). Practice theo phần đề thì band = None.
- Attempts W/S: `criterion_rows` gồm `{skill, attempt_id, test_id, submitted_at, code, task_no, band, comment}`. Tiêu chí W: TA, TR, CC, LR, GRA; tiêu chí S: FC, LR, GRA, P. Tiêu chí yếu thấp hơn khoảng 1.0 band. Comment để chuỗi ngắn trung tính, ví dụ "Cần cải thiện". `writing_task_rows` dựng theo đúng định dạng `journey_data_readers.writing_task_rows`, với prompt_category lấy từ đề thật.
- Mọi attempt có các trường mà engine đọc:
  - `id, test_id, skill, mode, status='scored', band, submitted_at, started_at`;
  - `is_valid_study=True`;
  - `answered_non_empty` (L/R), `word_count` (W ≥ 250).

### 5.2 `vignette_engine_adapters.py`

- **Engine A:** dựng `JourneyInputs(goal, attempts, now=NOW, catalog=catalog_a, lr_answers, difficulty=difficulty_map, criterion_rows, writing_task_rows, mock_pool=...)` rồi gọi `build_next_step`.
  - `mock_pool[skill] = {"remaining": <số đề mock của skill chưa làm>, "open_attempt_id": None}`.
  - Không truyền `difficulty_loader`. Giải thích trong docstring vì sao không ảnh hưởng kết quả.
- **Engine B:** tái hiện **đúng thứ tự gọi** trong `compute_personalized_roadmap`:
  - skill diagnostics dùng `current_bands` của Engine A;
  - xếp hạng kỹ năng;
  - `_detect_ewma_weakness`;
  - `select_smart_practice_trio(..., cfg=DEFAULT_ROADMAP_CONFIG)`.

  Ưu tiên **import thẳng** các hàm production. Hàm nào đọc DB (`_detect_ewma_weakness` gọi `get_user_answers_cached`, `get_user_criteria_cached`) thì `unittest.mock.patch` đúng hai hàm đó để trả dữ liệu của kịch bản, rồi gọi hàm production. **Không viết lại logic.**

  Nếu import `roadmap_aggregator` thất bại vì cấu hình môi trường, thử chạy với cwd = `backend`. Nếu vẫn lỗi thì **dừng và báo**, kèm traceback. Không tự chép thuật toán.
- **B1 mặc định:** thứ tự kỹ năng cố định L → R → W → S. Chọn kỹ năng đầu tiên còn đề practice chưa làm trong 14 ngày. Lấy 3 đề (cả đề) theo thứ tự `created_at` tăng dần, cùng lọc 14 ngày. Không dùng mục tiêu, band hay điểm yếu. Docstring ghi rõ: đây là "khoá học tuyến tính giống nhau cho mọi người", một chiến lược có thật, không phải baseline bị làm yếu có chủ đích.
- **Chuẩn hoá output** của cả 3 thành cùng cấu trúc, tối đa 3 mục:
  `{rank, kind: "whole_test"|"test_part"|"mock_random", skill, test_id, test_title, parts, question_type_counts, n_questions, empirical_p_correct}`.
  - Gợi ý Mock ngẫu nhiên (Engine A `kind="mock"`, Engine B `action_type="random_mock"`) đổi thành `kind="mock_random"`, `test_title="Thi thử Mock ngẫu nhiên — <Kỹ năng>"`.
  - **Bỏ hết:** `match_score`, `reason`, `slot_label` (ví dụ "Bước 1 • Chữa điểm nghẽn"), `predicted_correct`, `weak_spot`, câu lý do. Những thứ này làm lộ phương pháp.
  - Lưu bản output gốc chưa chuẩn hoá vào `vignettes_full.json` để audit.

## 6. Packet cho người chấm (`vignette_packet_renderer.py`)

**HTML** (1 file tự chứa, không tải tài nguyên ngoài, in A4 được, mỗi kịch bản 1 trang). Mỗi trang gồm:
1. Tiêu đề "Hồ sơ số k / 25" (luyện tập ghi rõ "LUYỆN TẬP, không tính").
2. **Hồ sơ người học:**
   - mục tiêu overall và từng kỹ năng, số ngày tới thi;
   - band hiện tại từng kỹ năng (kèm số bài tạo nên band, hoặc "chưa có");
   - bảng tỉ lệ đúng theo dạng câu L/R, kèm **số câu**;
   - điểm tiêu chí W/S gần nhất và xu hướng (tăng/giảm);
   - 5 bài gần nhất: ngày, kỹ năng, chế độ, kết quả.
3. **3 danh sách X, Y, Z** theo thứ tự X, Y, Z. Nhãn **xáo ngẫu nhiên theo từng kịch bản** (seed cố định), mapping lưu trong `key_round1.json`. Mỗi mục ghi:
   - thứ tự, loại (cả đề / phần k / thi thử ngẫu nhiên);
   - kỹ năng, tên đề, số câu theo dạng câu;
   - độ khó thực nghiệm dạng "khoảng 60% người làm đúng" (hoặc "chưa có dữ liệu").

   Nếu danh sách trống thì ghi "Không có gợi ý".
4. Không có chữ nào lộ phương pháp: "Engine", "next step", "roadmap", "lộ trình cá nhân", "AI", "hệ thống đề xuất", "mặc định"…
5. Trang đầu: **hướng dẫn chấm** nguyên văn ở mục 8.

**Excel scoresheet:**
- Một dòng cho mỗi (kịch bản × nhãn), tức 25 × 3 = 75 dòng.
- Cột: `scenario_no, label, relevance, personalization, progression, difficulty, completeness, feasibility, goal_alignment` (mỗi cột có Data Validation số nguyên 1–5), `best_in_scenario` (danh sách thả xuống X/Y/Z, chỉ điền ở dòng X của mỗi kịch bản), `note`.
- Đóng băng hàng tiêu đề. Kịch bản luyện tập tô nền xám.

**Vòng 2:**
- Chọn ngẫu nhiên 5 kịch bản trong V01–V20 (seed cố định, nhưng **không** công bố danh sách trong packet).
- Đánh số lại 1–5, xáo nhãn X/Y/Z mới.
- Xuất `rater_packet_round2.html`, `rater_scoresheet_round2.xlsx`, `key_round2.json` (có cả mapping về V-id).

## 7. Test bắt buộc (`tests/test_vignette_packet.py`)

1. **Trung thực với production:** với 3 kịch bản bất kỳ, output Engine A trong `vignettes_full.json` **bằng đúng** kết quả gọi trực tiếp `build_next_step` trên cùng input.
2. **Band đúng ý đồ:** với mọi kịch bản, `current_bands()` trả về band từng kỹ năng đúng như spec (chưa có thì None).
3. **Không lộ nhãn:** HTML không chứa các từ cấm ở mục 6.4 (không phân biệt hoa thường), không chứa `match_score` hay `slot_label`.
4. **Xáo nhãn hợp lệ:** mỗi kịch bản có đúng 3 nhãn, ánh xạ 1–1 tới {engine_a, engine_b, b1}. Phân bố nhãn trên 20 kịch bản không trùng một kiểu cho tất cả.
5. **Tái lập:** chạy build 2 lần thì `vignettes_full.json` và `key_round1.json` giống hệt nhau (bỏ qua trường thời gian sinh).
6. **Đề hợp lệ:** mọi test_id trong danh sách là đề published, đúng allowed_mode (practice/both cho gợi ý practice).

## 8. Hướng dẫn chấm (đặt ở trang đầu packet, nguyên văn)

> Bạn sẽ xem 25 hồ sơ người học IELTS **giả định**. Mỗi hồ sơ có 3 danh sách gợi ý "các bài nên làm tiếp theo", gọi là X, Y, Z.
> Với **mỗi danh sách**, chấm 1–5 cho 7 tiêu chí (1 = rất kém, 5 = rất tốt):
> 1. **Phù hợp:** nhắm đúng nhu cầu hiện tại của người học?
> 2. **Cá nhân hoá:** dựa trên dữ liệu riêng của người này, không phải ai cũng nhận như vậy?
> 3. **Trình tự:** thứ tự các bài hợp lý?
> 4. **Độ khó:** vừa sức, không quá dễ hay quá khó?
> 5. **Đầy đủ:** không bỏ sót nhu cầu quan trọng (ví dụ sắp thi mà chưa thi thử)?
> 6. **Khả thi:** làm được trong thời gian còn lại?
> 7. **Hướng mục tiêu:** đưa người học tới band mục tiêu?
>
> Sau đó chọn **1 danh sách tốt nhất** cho hồ sơ đó và ghi một câu lý do.
> 5 hồ sơ đầu là **luyện tập** để quen cách chấm. Không cần tra cứu thêm và không bàn với ai. Nếu phân vân, chọn theo cảm nhận chuyên môn của bạn.

## 9. Tiêu chí nghiệm thu (reviewer sẽ kiểm tra từng mục)

- [ ] `python build_vignette_packet.py` chạy từ `evaluation/` không lỗi, sinh đủ file ở mục 2.
- [ ] `python -m pytest tests/test_vignette_packet.py -q` cho tất cả pass. Dán output vào báo cáo.
- [ ] Không có thay đổi nào ngoài `evaluation/` (`git status` sạch phần còn lại). Dán output `git status --short` vào báo cáo.
- [ ] Engine A/B gọi code production thật, không chép thuật toán (reviewer sẽ đọc adapter).
- [ ] Mọi file Python < 200 dòng.
- [ ] `vignette_packet_build_report.md` có bảng cho 20 kịch bản chính gồm:
  - V-id, ý đồ;
  - kỹ năng ưu tiên theo A, B, B1;
  - dạng hoặc tiêu chí yếu theo A, B;
  - số mục mỗi danh sách;
  - Jaccard giữa A và B (theo test_id + parts);
  - cột "khớp ý đồ?" do code đánh giá **thô**, ví dụ kỹ năng ưu tiên của A có trùng kỹ năng trong ý đồ không.

  Báo cáo **không** được kết luận phương pháp nào tốt hơn, vì đó là việc của người chấm.
- [ ] HTML mở được trong trình duyệt, in A4 mỗi kịch bản 1 trang. Kèm 2 ảnh chụp màn hình: trang hướng dẫn và 1 trang kịch bản.

## 10. Báo cáo gửi lại reviewer (định dạng bắt buộc)

```
**Status:** DONE | DONE_WITH_CONCERNS | BLOCKED | NEEDS_CONTEXT
**Files created/changed:** (danh sách + số dòng mỗi file)
**How to run:** (lệnh)
**Test output:** (dán nguyên văn)
**git status --short:** (dán nguyên văn)
**Build report:** (dán nội dung vignette_packet_build_report.md)
**Deviations from spec:** (chỗ nào làm khác đặc tả và vì sao)
**Concerns:** (ví dụ kịch bản nào không tạo được đúng ý đồ do thiếu đề thật)
**Questions:** (nếu có)
```
