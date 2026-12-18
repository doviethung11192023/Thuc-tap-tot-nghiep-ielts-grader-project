# 06. Dataset và Ground Truth

## 1. Bốn loại dữ liệu, tuyệt đối không trộn lẫn

| Loại | Định nghĩa | Dùng cho | **Không** được dùng để |
|---|---|---|---|
| **Real-world** | Dữ liệu người học thật trong DB (đã ẩn danh) | Tầng 1, 3, 4 | |
| **Expert-labeled** | Nhãn chuyên gia trên snapshot người học thật | Tầng 2, ablation | Kết luận về tiến bộ học tập |
| **Synthetic** | Hồ sơ dựng tay để bao phủ ca hiếm (ví dụ chưa có Writing) | Kiểm thử, bổ sung pool chuyên gia (**gắn cờ**, tách khỏi phân tích chính) | Kết luận hiệu quả với người thật |
| **Simulated** | Người học ảo sinh theo mô hình Rasch có θ đã biết | Kiểm thử pipeline, độ hội tụ Elo, độ nhạy tham số | **Mọi khẳng định hiệu quả**: kết quả phụ thuộc vào giả định mô phỏng |

Mỗi dòng dữ liệu đều có trường `data_origin ∈ {real, expert_labeled, synthetic, simulated}`. Báo cáo cuối chỉ được trích từ `real` và `expert_labeled`.

## 2. Hiện có gì (theo code, chưa đếm được trên DB)

| Bảng | Đủ cho | Thiếu |
|---|---|---|
| `answers` (+ `questions`, `question_groups`) | Tầng 1a | timestamp từng câu (chỉ có `updated_at` của lần lưu cuối) |
| `attempts`, `attempt_results` | 1b, 1c, outcome 4b | nguồn gốc attempt (có xuất phát từ gợi ý không) |
| `evaluations`, `criterion_scores` | W/S | nhãn `is_official` có thể đổi khi Expert chấm lại; phải lấy bản chính thức **tại thời điểm t** |
| `learner_profiles` | mục tiêu **hiện tại** | **lịch sử mục tiêu** |
| `placement_sessions` | 1c | |
| `tests`, `sections` | catalog hiện tại | thời điểm publish và archive cụ thể (chỉ có `created_at`, `reviewed_at`) |
| — | | **log đề xuất, click, nhánh thực nghiệm** |

Số lượng thật: chạy SQL kiểm kê ở 01 §7 trên bản sao chỉ đọc. **Không giả định dataset đã tồn tại** đủ lớn.

## 3. Schema dataset đánh giá (file parquet, không nằm trong DB production)

Pipeline xuất snapshot chỉ đọc, ẩn danh hoá `learner_id` bằng HMAC-SHA256 với salt bí mật (salt không commit), và lưu kèm checksum.

```text
evaluation/data/<snapshot_date>/
  manifest.json             # ngày chụp, commit hash code, số dòng, sha256 từng file, lọc đã áp dụng
  responses.parquet         # 1 dòng / câu trả lời L/R
  attempts.parquet          # 1 dòng / attempt
  criterion_scores.parquet  # 1 dòng / tiêu chí / task
  goals.parquet             # mục tiêu hiện tại (+ goal_history khi có log)
  placement.parquet
  catalog.parquet           # đề, phần, câu, dạng câu, allowed_mode, difficulty
  impressions.parquet       # (sau khi có log) đề xuất đã hiển thị
  expert/                   # nhãn chuyên gia (mục 5)
```

`responses.parquet`

| Cột | Kiểu | Ghi chú |
|---|---|---|
| learner_key | string | HMAC của learner_id |
| attempt_id_key | string | HMAC |
| question_id | uuid | không phải dữ liệu cá nhân |
| skill | listening/reading | |
| question_type | enum 5 dạng | |
| question_number | int | thứ tự trong đề |
| is_correct | bool | câu trống = false (giống production) |
| is_blank | bool | để chạy phân tích độ nhạy |
| submitted_at | timestamptz | thời điểm nộp **bài** |
| attempt_mode | practice/mock | |
| attempt_valid_br38 | bool | |
| data_origin | enum | |

`attempts.parquet`: learner_key, attempt_id_key, test_id, skill, mode, status, started_at, submitted_at, raw_score, question_count, band_official, is_valid_study, word_count, data_origin.

## 4. Lấy mẫu snapshot cho chuyên gia (Tầng 2)

**Snapshot** = trạng thái của một learner tại thời điểm t: mục tiêu, band, lịch sử đến t, danh mục đề tại t.

- Phân tầng: 4 kỹ năng ưu tiên × 2 mức band (≤ 6,0 / > 6,0) × độ giàu dữ liệu (≤ 3 bài / > 3 bài). Lấy khoảng 40 snapshot, cân bằng hết mức có thể.
- Một learner tối đa **2 snapshot**, cách nhau ≥ 14 ngày. Phân tích dùng random effect learner.
- Ô trống trong phân tầng: có thể bổ sung snapshot **synthetic**, gắn cờ, báo cáo riêng.
- Mục tiêu tại thời điểm t chưa có lịch sử, nên hiện tại dùng mục tiêu hiện hành và ghi đây là giới hạn. Sau khi có bảng `learner_goal_history` thì dùng giá trị đúng.

## 5. Quy trình gán nhãn chuyên gia

### 5.1 Chuyên gia

- 3 người (tối thiểu cho ICC, G1): IELTS ≥ 7.5 hoặc có kinh nghiệm dạy IELTS ≥ 1 năm. Ưu tiên tài khoản Expert sẵn có trong hệ.
- **Không** thuộc nhóm phát triển; không biết phương pháp nào là của nhóm.

### 5.2 Gói thông tin cho mỗi snapshot (cùng format cho mọi phương pháp)

- Mục tiêu (overall, từng kỹ năng), số ngày tới thi.
- Band hiện tại từng kỹ năng, kèm số bài làm nên band đó.
- Bảng tỉ lệ đúng theo dạng câu (L/R) **kèm số câu**, và điểm tiêu chí W/S theo thời gian.
- 5 bài gần nhất: ngày, kỹ năng, kết quả.
- Danh sách ứng viên: tên đề hoặc phần đề, kỹ năng, số câu theo dạng câu, độ khó thực nghiệm (tỉ lệ đúng trung bình của người khác).

**Không hiện:** match_score, P̂, nhãn phương pháp, câu lý do do hệ sinh ra. Những thứ này làm lộ phương pháp và gây thiên lệch theo câu chữ.

### 5.3 Rubric relevance từng ứng viên (1–5)

| Điểm | Mô tả |
|---|---|
| 5 | Đúng điểm yếu quan trọng nhất **và** độ khó vừa sức **và** hợp thời điểm (ví dụ sắp thi) |
| 4 | Đúng điểm yếu quan trọng, một yếu tố chưa tối ưu |
| 3 | Hữu ích nhưng không ưu tiên (đúng kỹ năng, không đúng điểm yếu) |
| 2 | Ít giá trị lúc này (quá dễ, quá khó, hoặc vừa làm) |
| 1 | Không phù hợp hoặc phản tác dụng |

Mỗi mức có 2 ví dụ neo (anchor) trong tài liệu hướng dẫn chuyên gia.

### 5.4 Giảm chủ quan

1. **Hiệu chỉnh trước:** 5 snapshot pilot. Chấm độc lập, thảo luận lệch, chỉnh rubric. Pilot **không** đưa vào phân tích.
2. **Chấm độc lập**, mù, thứ tự snapshot và ứng viên random theo từng chuyên gia.
3. **Đo độ tin cậy:** ICC(2,k) absolute agreement; Krippendorff α ordinal; Fleiss κ cho nhãn "điểm yếu chính".
4. **Ground truth** = trung vị 3 chuyên gia. Lệch ≥ 3 điểm thì đưa vào vòng hoà giải có ghi biên bản, và **giữ cả điểm gốc** để phân tích độ nhạy.
5. **Kiểm tra nhất quán:** 10% cặp được chấm lại sau ≥ 3 ngày, đo test–retest (ICC).
6. Nhãn lưu ở `expert/ratings.csv`: rater_key, snapshot_id, candidate_id, criterion, score, timestamp, round. Không xoá; sửa thì thêm dòng mới.

### 5.5 Chi phí ước lượng

40 snapshot × khoảng 10 ứng viên = 400 nhãn mỗi chuyên gia, cộng 40 × 3 danh sách × 7 tiêu chí. Với 30–45 giây mỗi nhãn, tổng khoảng **5–6 giờ mỗi chuyên gia**, chia làm 3 buổi.

## 6. Rủi ro dữ liệu

### 6.1 Data leakage (C11)

| Nguồn rò rỉ | Ở đâu | Cách chặn |
|---|---|---|
| Độ khó b_q tính từ tương lai | `journey_data_readers.difficulties` dùng mọi lượt trả lời | Tính b_q **chỉ từ train** (trước T), hoặc rolling theo thời điểm |
| Câu của chính bài đang dự đoán | Các câu cùng bài | Prequential; các câu cùng bài theo thứ tự số câu; phân tích độ nhạy: dự đoán cả bài bằng trạng thái trước bài |
| Band chính thức thay đổi sau chấm lại | `evaluations.is_official` | Lấy evaluation chính thức **có created_at ≤ t** |
| Learner xuất hiện ở cả train và test (khi chia theo learner) | | GroupKFold theo learner_key |
| Tinh chỉnh siêu tham số trên test | | Chỉ dùng TimeSeriesSplit trong train; test chỉ chạy một lần |
| Chuyên gia thấy câu lý do của hệ | | Không hiện (5.2) |

### 6.2 Selection bias

- **Ai có dữ liệu:** learner chăm chỉ có nhiều dữ liệu hơn, nên Tầng 1 phản ánh nhóm này nhiều hơn. Cần báo cáo theo tầng độ giàu dữ liệu.
- **Thuật toán ảnh hưởng dữ liệu (feedback loop):** learner làm bài hệ gợi ý, nên dữ liệu lịch sử đã bị chính Engine A "chọn". Đánh giá offline các chính sách khác trên dữ liệu này **bị thiên lệch**. Cách khắc phục là log có random (C10). Đây là lý do Tầng 4a cũng phục vụ đánh giá offline trong tương lai.
- **Người làm theo gợi ý khác người không làm theo** (tự chọn), nên không so sánh hai nhóm này như so sánh nhân quả.
- **Missing not at random:** người bỏ học không có post-test. Báo cáo tỉ lệ bỏ và phân tích độ nhạy.

## 7. Số lượng tối thiểu có cơ sở

| Phân tích | Tối thiểu | Căn cứ |
|---|---|---|
| Tầng 1a | ≥ 30 learner trong test set; ≥ 50 câu mỗi dạng câu trong test | cluster bootstrap cần đủ số cụm; dạng ít hơn thì chỉ báo cáo gộp |
| Tầng 1b | ≥ 30 cặp (Mock trước → Mock sau) mỗi kỹ năng | CI của MAE đủ hẹp |
| Tầng 1c | ≥ 30 cặp placement → bài 40 câu | Bland–Altman, ICC (G1) |
| Tầng 2 | 40 snapshot × 3 chuyên gia | 05 §5 |
| Tầng 4 | xem 05 §5 | |

Không đạt tối thiểu thì báo cáo mô tả, ghi "không đủ dữ liệu để kiểm định". **Không** bù bằng dữ liệu mô phỏng.

## 8. Dữ liệu mô phỏng (chỉ cho kiểm thử kỹ thuật)

- Sinh: θ_true(u, type) ~ N(0, 1); b_q lấy từ phân phối b thực nghiệm; y ~ Bernoulli(σ(θ_true − b_q)); θ_true tăng 0,02 mỗi câu đã làm ở dạng đó (giả định học).
- Mục đích:
  - kiểm tra pipeline tính metric đúng, ví dụ AUC của mô hình oracle phải cao nhất;
  - kiểm tra Elo hội tụ về θ_true;
  - đo số câu cần để Elo xác định đúng dạng yếu nhất (biện minh hoặc bác bỏ ngưỡng 6 câu **trong mô hình giả định**).
- Mọi bảng kết quả từ dữ liệu này gắn nhãn "SIMULATED: kiểm thử kỹ thuật, không phải bằng chứng hiệu quả".
