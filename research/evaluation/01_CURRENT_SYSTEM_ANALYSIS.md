# 01. Phân tích hệ thống hiện tại (reverse engineering)

> Đọc trực tiếp code ngày 2026-12-17, nhánh `fix/learning-rules-badge-grace`. Mọi khẳng định có dẫn `file:dòng` hoặc tên hàm.
> Không đọc DB production trong phiên này. Quy mô dữ liệu thật **chưa biết**, xem mục 7.

## 1. Kết luận ngắn

| Câu hỏi | Trả lời |
|---|---|
| Có thuật toán đề xuất không? | Có, **hai** bộ độc lập: thẻ "Bước tiếp theo" (`learner_journey/`) và khối "Lộ trình cá nhân hoá" (`learning_profile/roadmap_*`). |
| Có mô hình năng lực người học? | Có: Elo dạng Rasch 1PL cho L/R, trung bình động cho W/S, band hiện tại theo cửa sổ 3 Mock / 5 Practice. |
| Có dữ liệu để đánh giá **mô hình năng lực**? | Có, tiềm năng: `answers` (đúng/sai từng câu), `attempts`, `criterion_scores`. |
| Có dữ liệu để đánh giá **chất lượng đề xuất**? | **Không.** Đề xuất không được lưu. Không biết đã hiện gì, người học có bấm không, bài làm có xuất phát từ gợi ý không. |
| Có dữ liệu để đánh giá **hiệu quả học tập**? | **Không** theo nghĩa nhân quả: không có nhóm đối chứng, không có random, không có post-test. |
| Tham số đã hiệu chỉnh bằng dữ liệu? | Chưa. `journey_constants.py:1-3` ghi rõ "Giá trị khởi đầu, hiệu chỉnh khi có dữ liệu Learner thật". |

## 2. Kiến trúc thuật toán

```mermaid
flowchart TB
  subgraph FE[Frontend Next.js]
    NSC[NextStepCard.tsx]
    PRS[PersonalizedRoadmapSection.tsx]
  end
  subgraph API[Core API /api/v1/test-practice]
    E1[GET /learning-profile/next-step]
    E2[GET /learning-profile]
  end
  subgraph J[learner_journey — Engine A]
    NB[next_step_builder.compute_next_step]
    NR[next_step_rules.build_next_step]
    CB[current_band_calculator]
    PS[priority_skill_selector]
    ELO[question_ability_elo_model]
    CT[criterion_trend_calculator]
    SP[suggestion_picker]
  end
  subgraph R[learning_profile — Engine B]
    OA[overview_aggregator]
    RA[roadmap_aggregator.compute_personalized_roadmap]
    RM[roadmap_matcher.score_candidate_tests]
    RS[roadmap_strategies]
  end
  DB[(Supabase Postgres)]
  NSC --> E1 --> NB --> NR
  NR --> CB & PS & ELO & CT & SP
  PRS --> E2 --> OA --> RA --> RM & RS
  RA -. dùng current_bands của Engine A .-> CB
  NB --> DB
  RA --> DB
```

**Engine A, thẻ "Bước tiếp theo"** (`learner_journey/next_step_rules.py:build_next_step`)
1. `current_bands`: band từng kỹ năng = trung bình 3 Mock gần nhất, nếu không có thì 5 Practice. Làm tròn kiểu IELTS (`current_band_calculator.py:49-60`).
2. `priority_order`: chưa có band trước (L→R→W→S), sau đó khoảng cách lớn nhất, rồi band thấp hơn, rồi thứ tự cố định (`priority_skill_selector.py:13-19`).
3. Điểm yếu:
   - L/R: `replay_abilities` (Elo), chọn dạng câu θ thấp nhất với ≥ 6 câu (`question_ability_elo_model.py:58-89`).
   - W/S: trung bình động hệ số 0,5 trên tiêu chí, kèm dạng đề Writing yếu nhất với ≥ 2 bài (`criterion_trend_calculator.py`).
4. Ứng viên: phần đề chứa dạng yếu. Xếp theo |P̂ − 0,70|, loại đề làm trong 14 ngày. Còn ≤ 14 ngày tới thi và chưa có Mock gần đây thì chèn Mock lên đầu (`suggestion_picker.py:pick, mock_first_due`).
5. Câu lý do lấy theo mẫu (`reason_sentence_templates.py`). Không gọi LLM.

**Engine B, "Lộ trình cá nhân hoá"** (`learning_profile/roadmap_aggregator.py:compute_personalized_roadmap`)
1. Chẩn đoán từng kỹ năng. Dùng `current_bands` của Engine A nếu có, nếu không có thì dùng baseline đã xác thực hoặc 4.0.
2. Kỹ năng ưu tiên: cùng thứ tự luật với Engine A (`roadmap_aggregator.py:166-171`).
3. Điểm yếu: EWMA α = 0,7 trên tỉ lệ đúng từng bài, 8 bài gần nhất (`_detect_ewma_weakness`). **Không có ngưỡng số câu tối thiểu** và không xét độ khó câu.
4. Chấm điểm đề: `0,45·weakness_cov + 0,25·zpd_fit + 0,20·spaced_rep + 0,10·format_fit`, kẹp trong [35, 99] (`roadmap_matcher.py:118`).
5. Ba "slot" Bước 1/2/3, slot 3 ưu tiên Mock ngẫu nhiên. Ngoài ra còn chặng band, nhịp tuần và chiến thuật tĩnh (`roadmap_strategies.py`).

## 3. Data flow

```mermaid
flowchart LR
  L[Learner làm bài] --> AT[(attempts)]
  L --> AN[(answers: is_correct từng câu)]
  AI[AI/Expert chấm W/S] --> EV[(evaluations + criterion_scores)]
  G[GoalSetterModal] --> LP[(learner_profiles: target_*, test_date, baseline_*)]
  P[Placement] --> PSn[(placement_sessions)] --> LP
  AN -->|RPC get_question_difficulty_stats, mọi learner| DIF[b_q, cache 10'] 
  AT & AN & EV & LP & DIF --> A[Engine A] --> UI1[Thẻ Bước tiếp theo]
  AT & AN & EV & LP --> B[Engine B] --> UI2[Lộ trình]
  UI1 -. click: Link thường, không ghi log .-> L
  UI2 -. click: Link thường, không ghi log .-> L
```

Vòng phản hồi bị đứt ở chỗ nét đứt. Kết quả đề xuất **không được lưu** (ADR-23: "không thêm bảng"), và link không mang mã gợi ý (`NextStepCard.tsx:153`, `PersonalizedRoadmapSection.tsx:218`). Grep `impression|recommendation_log|track_event` trên `backend/app` và `frontend/src` cho 0 kết quả.

## 4. Bảng input, feature, tham số, công thức

### 4.1 Input thô

| Nguồn | Trường dùng | Dùng ở |
|---|---|---|
| `attempts` | skill, mode, status, submitted_at, started_at, test_id, raw_score, question_count, lr_band | band hiện tại, lọc đề đã làm, streak |
| `attempt_results` (view) | band chính thức | band hiện tại |
| `answers` | question_id, answer, is_correct | Elo, EWMA, độ khó câu, bài hợp lệ |
| `question_groups.question_type` | 5 dạng: MCQ, TFNG, matching, completion, short_answer | Elo theo dạng |
| `criterion_scores` (evaluation `is_official`) | code, band, task_no, comment | W/S |
| `writing_tasks.prompt_category` | dạng đề | Writing yếu |
| `learner_profiles` | target_*, test_date, baseline_*, baseline_source | khoảng cách, giai đoạn, chặng |
| `tests` | allowed_mode, difficulty (gán tay easy/medium/hard), source_name | Engine B ZPD và format |
| `system_settings.roadmap_config` | mock_window 3, practice_window 5, min_attempts_confidence 2, recent_exclude_days 14, recommended_count 3, tests_per_half_band 6 | Engine B |

### 4.2 Tham số và công thức (Engine A, `journey_constants.py`)

| Ký hiệu | Giá trị | Công thức / nghĩa | Nguồn gốc |
|---|---|---|---|
| p0, m | 0,6; 5 | p_q = (c + m·p0)/(n + m), b_q = −ln(p_q/(1−p_q)) | chọn tay |
| b0 | −0,405 | độ khó mặc định | suy từ p0 |
| K | max(0,1; 0,4/(1 + n/20)) | θ ← θ + K(y − σ(θ − b)) | chọn tay |
| Recency boost | gap > 14 ngày: K·(1 + 0,25·min(2, gap/30)), trần 0,4 | | chọn tay |
| MIN_TYPE_ANSWERS | 6 | ngưỡng kết luận yếu | chọn tay |
| TARGET_CORRECT | 0,70 | xếp phần đề theo |P̂ − 0,7| | chọn tay (ZPD) |
| TREND_WEIGHT | 0,5 | m ← 0,5·band + 0,5·m | chọn tay |
| RECENT_DAYS, EXAM_SOON_DAYS | 14; 14 | lọc đề, Mock trước | chọn tay |

### 4.3 Tham số Engine B (`roadmap_matcher.py`, `roadmap_aggregator.py`)

| Thành phần | Công thức |
|---|---|
| weakness_cov (L/R) | 0,45 + 0,55·min(1, tỉ lệ câu dạng yếu / 0,75); không có dạng yếu: 0,35; chẩn đoán: 0,7 |
| weakness_cov (W) | TA→task1, TR→task2: 1,0 nếu có, 0,45 nếu không; tiêu chí khác 0,85 |
| zpd_fit | exp(−(band_độ_khó − (band hiện tại + 0,5))² / 2,2), với easy 4.5, medium 6.0, hard 7.5 |
| spaced_rep | chưa làm 1,0; < 14 ngày 0,05; đã làm, band < mục tiêu 0,88; còn lại 0,6 |
| format_fit | theo giai đoạn (>45 / 15–45 / <15 ngày) và đề micro hay không |
| score | clamp(round(100·(0,45·w + 0,25·z + 0,20·s + 0,10·f)), 35, 99) |
| Nhịp tuần | clamp(round(max(2, round(gap/0,5·6)) / số tuần), 2, 14) |
| EWMA điểm yếu | Σ 0,7^i·acc_i / Σ 0,7^i trên 8 bài gần nhất, không ngưỡng số câu |

### 4.4 Output có thể dùng để Evaluation

| Output | Kiểu | Dùng để đánh giá |
|---|---|---|
| θ theo (learner, skill, type), P̂ từng câu | xác suất | **Dự đoán đúng/sai câu kế tiếp**: AUC, log-loss, Brier, calibration |
| band hiện tại | số 4.0–9.0 | **Dự đoán band bài Mock kế tiếp**: MAE, RMSE |
| band placement | số | độ phù hợp với band 40 câu kế tiếp: MAE, ICC, Bland-Altman |
| weak_spot | nhãn | đồng thuận giữa 2 engine và với chuyên gia: κ |
| danh sách 3 gợi ý | danh sách xếp hạng | Precision@3 / NDCG@3 trên nhãn chuyên gia; coverage; mức cá nhân hoá |
| predicted_correct của phần đề | xác suất | **Calibration của vùng 70%** khi người học làm đúng phần đó |

## 5. Phân loại: đã triển khai, chỉ mô tả, chưa kiểm chứng

| Hạng mục | Đã triển khai trong code | Chỉ có trong tài liệu | Chưa có dữ liệu kiểm chứng |
|---|---|---|---|
| Elo/Rasch Engine A | ✅ khớp source-of-truth §8 (ADR-23) | | ✅ chưa đo khả năng dự đoán |
| EWMA + 45/25/20/10 Engine B | ✅ | ❌ không có trong source-of-truth (đã ghi nhận ở tài liệu bảo vệ, câu hỏi mở 2) | ✅ |
| "Hiệu chỉnh khi có dữ liệu thật (§13)" | ❌ chưa có pipeline hiệu chỉnh | ✅ | |
| Unit test cho luật | ✅ (dữ liệu giả, chứng minh logic đúng) | | |
| Log đề xuất / click | ❌ | ❌ | |
| A/B, nhóm đối chứng | ❌ | ❌ | |
| Placement Rasch delta | ✅ `rasch_calibration.py` | ✅ | ✅ chưa đo độ chính xác |

## 6. Hạn chế khiến hệ thống chưa chứng minh được hiệu quả

1. **Không lưu đề xuất.** Không tái dựng được người học đã thấy gì, nên không tính được CTR, tỉ lệ làm theo, hay so người làm theo với người không làm theo.
2. **Mục tiêu bị ghi đè.** `learner_profiles` chỉ giữ giá trị hiện tại, không có lịch sử. Muốn replay đề xuất tại thời điểm t thì phải đoán mục tiêu cũ.
3. **Danh mục đề và độ khó thay đổi theo thời gian.** b_q tính trên toàn bộ lượt trả lời của mọi learner, kể cả lượt **sau** thời điểm đang xét. Đánh giá offline mà không cắt theo thời gian thì sẽ **rò rỉ dữ liệu** (Kaufman et al., 2012).
4. **Hai engine có thể mâu thuẫn**: Elo khác EWMA, có ngưỡng khác không ngưỡng. Hội đồng có thể hỏi "engine nào đúng?" mà hiện chưa có số liệu để trả lời.
5. **Hai cách ước lượng độ khó không thống nhất**: Engine A dùng prior 0,6 với m = 5; placement dùng Laplace (c+1)/(n+2), tối thiểu 3 lượt, kẹp ±2,5 (`rasch_calibration.py:80-82`).
6. **`tests.difficulty` gán tay** (easy/medium/hard) được Engine B dùng như band 4.5/6.0/7.5. Không có căn cứ thực nghiệm.
7. **Mọi tham số chọn tay.** Không có phân tích độ nhạy.
8. **Không có ground truth** cho câu hỏi "đề nào phù hợp nhất với người này".
9. **Không có thiết kế nhân quả** (random, đối chứng, pre/post). Không tách được hiệu quả của lộ trình khỏi động lực tự nhiên của người học.
10. Band L/R chỉ có khi làm đủ 40 câu (`attempts` CHECK `lr_band IS NULL OR question_count = 40`). Bài làm theo phần đề không cho band, nên outcome học tập dạng band thưa.

## 7. Dữ liệu còn thiếu và cần kiểm kê

Chạy trên **bản sao chỉ đọc** (không chạy trên production khi chưa có đồng ý), để biết nghiên cứu nào khả thi:

```sql
-- Quy mô
SELECT count(*) learners FROM learner_profiles;
SELECT skill, mode, count(*) n, count(DISTINCT learner_id) users
FROM attempts WHERE status IN ('scored','waiting_expert') GROUP BY 1,2;
-- Dữ liệu cho đánh giá mô hình năng lực L/R
SELECT count(*) answers, count(DISTINCT a.learner_id) users
FROM answers x JOIN attempts a ON a.id = x.attempt_id
WHERE a.skill IN ('listening','reading') AND a.status='scored' AND x.is_correct IS NOT NULL;
-- Số learner có ≥ 2 bài L/R hợp lệ (cần cho dự đoán theo thời gian)
SELECT count(*) FROM (SELECT learner_id FROM attempts
  WHERE skill IN ('listening','reading') AND status='scored'
  GROUP BY 1 HAVING count(*) >= 2) t;
-- Số cặp Mock liên tiếp cùng kỹ năng (cho đánh giá band hiện tại)
SELECT skill, count(*) FROM (SELECT learner_id, skill FROM attempts
  WHERE mode='mock' AND status='scored' GROUP BY 1,2 HAVING count(*) >= 2) t GROUP BY 1;
-- Placement có bài 40 câu cùng kỹ năng sau đó
SELECT count(*) FROM placement_sessions p WHERE p.status='completed';
```

Phải tách tài khoản test, seed và demo (ví dụ `backend/scripts/seed_lan_demo.py`) khỏi dữ liệu thật trước khi phân tích.

## 8. Giả định và quyết định cần đưa ra sau Phase 1

- Giả định: dữ liệu thật ở mức 100–300 tài khoản (theo tài liệu bảo vệ). **Cần xác nhận bằng SQL mục 7.**
- Quyết định: đánh giá Engine A, Engine B hay cả hai? Đề xuất: **cả hai, như hai đối thủ**. Đây cũng là một ablation tự nhiên.
- Quyết định: có cho phép thêm bảng log (thay đổi ADR-23) không? Không có log thì không làm được đánh giá online.
