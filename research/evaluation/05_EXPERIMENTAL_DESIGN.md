# 05. Thiết kế thực nghiệm

## 1. Giả thuyết đã điều chỉnh theo khả năng đo

Giả thuyết gốc H1–H4 được tách thành các giả thuyết **đo được**. Mỗi giả thuyết gắn với dữ liệu và kiểm định cụ thể. Giả thuyết nào chưa có dữ liệu thì ghi trạng thái, không khẳng định.

| Mã | Giả thuyết kiểm định được | Tầng | Dữ liệu | Kiểm định chính | Trạng thái |
|---|---|---|---|---|---|
| **H1a** | Mô hình Elo dự đoán đúng/sai câu kế tiếp tốt hơn mô hình không cá nhân hoá (M0, M1) và mô hình cá nhân hoá không xét độ khó (M2, M3) | 1 | lịch sử `answers` | ΔAUC, CI cluster bootstrap | **Làm được ngay** |
| **H1b** | Gợi ý của hệ khác nhau giữa các learner (personalization > 0) **và** chuyên gia đánh giá tiêu chí Personalization ≥ 4/5 | 2 | snapshot + chuyên gia | thống kê mô tả + Wilcoxon so với B1 | Làm được, cần chuyên gia |
| **H1c** | Điểm yếu do hệ xác định đồng thuận với điểm yếu do chuyên gia xác định cao hơn mức ngẫu nhiên | 2 | như trên | Cohen/Fleiss κ > 0, CI | Làm được |
| **H2a** | Danh sách cá nhân hoá (Engine A) đạt NDCG@3 cao hơn lộ trình mặc định (B1) và luật không cá nhân hoá (B2) | 2 | nhãn chuyên gia | Wilcoxon signed-rank, Holm | Làm được |
| **H2b** | Learner nhận gợi ý cá nhân hoá có tỉ lệ đúng ở dạng câu mục tiêu trong bài kế tiếp cao hơn learner nhận gợi ý ngẫu nhiên hợp lệ | 4a | micro-randomized | GLMM logistic, OR | Cần log + thời gian |
| **H3** | Engine A không kém hơn các baseline có cơ sở (B3 ML, Engine B) về NDCG@3 và AUC | 1, 2 | như trên | non-inferiority, biên Δ = −0,05 NDCG | Làm được |
| **H4** | Sau 4 tuần, nhóm lộ trình cá nhân hoá có band post-test (điều chỉnh pre-test) cao hơn nhóm lộ trình mặc định | 4b | RCT | ANCOVA | **Pilot**; khả năng cao thiếu power |
| H4′ | Learner có band hợp lệ tăng giữa đầu và cuối kỳ (pre/post, không đối chứng) | 4b | pre/post 1 nhóm | paired t / Wilcoxon | Chỉ là **mô tả**; không chứng minh nhân quả (tiến bộ tự nhiên, regression to the mean) |

H4′ được ghi ra để tránh lỗi phổ biến: pre/post một nhóm **không** chứng minh lộ trình hiệu quả.

## 2. Phương pháp so sánh

Không có baseline nào bị cố tình làm yếu. Mỗi baseline là một chiến lược thật mà một hệ đơn giản có thể dùng.

| Mã | Phương pháp | Mô tả | Cá nhân hoá |
|---|---|---|---|
| **B1** | Lộ trình mặc định | Một trình tự cố định cho mọi người: L → R → W → S. Trong mỗi kỹ năng chọn đề practice chưa làm theo thứ tự publish, **vẫn áp dụng lọc 14 ngày** | Không |
| **B2** | Luật hiện tại không cá nhân hoá | Chọn kỹ năng ưu tiên theo gap (giữ luật). Trong kỹ năng, chọn đề **phổ biến nhất** hoặc ngẫu nhiên hợp lệ; không dùng điểm yếu, không dùng P̂ | Một phần (chỉ kỹ năng) |
| **B3** | ML baseline | Kỹ năng ưu tiên như luật; xếp phần đề theo |P̂_ML − 0,7| với P̂ từ mô hình tốt nhất trong M5–M7 | Có |
| B4 | Engine B | Code production hiện tại (`roadmap_matcher`) | Có |
| **PA** | Engine A (đề xuất) | Code production (`build_next_step`) | Có |

## 3. Ablation study

Chạy offline trên Tầng 1 (AUC) và Tầng 2 (NDCG@3 trên pool nhãn). Mỗi lần chỉ đổi **một** thành phần.

| Mã | Thành phần bỏ hoặc đổi | Cách làm | Đo |
|---|---|---|---|
| AB1 | Bỏ đánh giá năng lực (Elo) | Dạng yếu = dạng có tỉ lệ đúng thô thấp nhất | AUC, NDCG@3 |
| AB2 | Bỏ độ khó câu | b_q = b0 | AUC, NDCG@3 |
| AB3 | Bỏ mục tiêu người học | Kỹ năng ưu tiên = kỹ năng band thấp nhất (không dùng target) | NDCG@3, Goal alignment |
| AB4 | Bỏ ngày thi | Tắt luật Mock khi còn ≤ 14 ngày | NDCG@3 trên snapshot gần ngày thi |
| AB5 | Đổi vùng mục tiêu | TARGET_CORRECT ∈ {0,5; 0,6; 0,7; 0,8; 0,85} (B1 lý thuyết: 0,85) | NDCG@3, Difficulty appropriateness |
| AB6 | Ngưỡng điểm yếu | MIN_TYPE_ANSWERS ∈ {1, 3, 6, 10} | κ với chuyên gia |
| AB7 | Trọng số Engine B | (a) bỏ từng thành phần, chuẩn hoá lại; (b) trọng số đều; (c) nhiễu Dirichlet ±20%, 1000 lần | NDCG@3, Kendall τ ổn định thứ hạng |
| AB8 | Lọc 14 ngày | {0, 7, 14, 30} ngày | NDCG@3, coverage |

Kết quả ablation trả lời câu hỏi: **thành phần nào thật sự mang giá trị**. Thành phần nào bỏ đi mà không giảm chỉ số là ứng viên đơn giản hoá (YAGNI). Đây cũng là đóng góp khoa học.

## 4. Biến nghiên cứu

| Loại | Biến |
|---|---|
| Độc lập | Phương pháp đề xuất (B1, B2, B3, B4, PA); biến thể ablation; nhánh thực nghiệm (T/C) |
| Phụ thuộc, Tầng 1 | AUC, log-loss, Brier, ECE; MAE band |
| Phụ thuộc, Tầng 2 | NDCG@3, P@3, điểm 7 tiêu chí, lựa chọn tốt nhất |
| Phụ thuộc, Tầng 3 | CTR, start rate, valid completion, follow rate |
| Phụ thuộc, Tầng 4 | tỉ lệ đúng ở dạng mục tiêu (gần); band post-test (xa) |
| Kiểm soát / hiệp biến | band đầu vào, kỹ năng, số bài trước đó, số ngày tới thi, mục tiêu, loại thiết bị (nếu có) |
| Ngẫu nhiên (random effect) | learner, chuyên gia, đề |

## 5. Cỡ mẫu (đã tính bằng công thức xấp xỉ chuẩn, α = 0,05 hai phía, power = 0,8)

| Thực nghiệm | Giả định | Cỡ mẫu cần |
|---|---|---|
| Tầng 2, so ghép cặp PA với baseline (Wilcoxon) | effect dz = 0,5 | n ≈ 31,4 / 0,955 (ARE) ≈ **33 snapshot**, chọn **40** để dự phòng |
| Tầng 2, dz = 0,4 | | ≈ 52 snapshot |
| Tầng 2, độ tin cậy ICC | Koo & Li (G1) | ≥ 30 mẫu, ≥ 3 chuyên gia |
| Forced choice (thắng 50% so với 33%, một phía) | | ≈ 52 snapshot; với 40 snapshot thì chỉ dùng như **phân tích phụ** |
| Tầng 4b RCT, t-test độc lập | d = 0,5 | 63 / nhóm |
| | d = 0,3 | 175 / nhóm |
| | d = 0,2 (mức "lớn" theo mốc giáo dục, F3) | 393 / nhóm |
| Tầng 4b ANCOVA, tương quan pre–post ρ = 0,7 | nhân với (1 − ρ²) = 0,51 | d = 0,5 → **33/nhóm**; d = 0,3 → 89/nhóm; d = 0,2 → 200/nhóm |
| Tầng 4a micro-randomized | tỉ lệ đúng nền 0,60, OR = 1,5 (→ 0,69); design effect 1,7 (m = 8 lần/learner, ICC = 0,1) | ≈ 1.430 điểm quyết định, **khoảng 180 learner** × 8 lần |

**Kết luận về power, nói thẳng:**
- Với khoảng 100–300 tài khoản, chưa biết bao nhiêu người hoạt động, **RCT 4b chỉ phát hiện được hiệu ứng lớn** (d ≥ 0,5 khi có ANCOVA). Hiệu ứng thực tế của can thiệp giáo dục thường nhỏ hơn (F3).
- Vì vậy 4b được tiền đăng ký là **pilot**. Mục tiêu là ước lượng effect size kèm CI và tính cỡ mẫu cho nghiên cứu chính thức. Mục tiêu không phải là p < 0,05.
- Tầng 1 và 2 là nơi luận văn có thể đưa ra **kết luận thống kê vững** trong thời gian hiện có.
- Cần chạy lại phép tính bằng G\*Power (F8) sau khi có ρ và ICC thật từ dữ liệu.

## 6. Đối tượng và tiêu chí chọn

| | Tầng 1 | Tầng 2 | Tầng 4 |
|---|---|---|---|
| Đối tượng | Mọi learner thật có ≥ 2 bài L/R hợp lệ | Snapshot learner thật; 3 chuyên gia IELTS (vai trò Expert trong hệ, hoặc giáo viên có IELTS ≥ 7.5 / chứng chỉ giảng dạy) | Learner mới hoặc đang hoạt động, đồng ý tham gia |
| Loại trừ | Tài khoản test/seed/demo/admin; bài không hợp lệ BR-38 | Snapshot không có mục tiêu | Không đồng ý; học dưới 2 buổi/tuần (phân tích theo ITT, vẫn giữ trong dữ liệu) |
| Đồng ý | Theo điều khoản sử dụng; dữ liệu ẩn danh hoá | Chuyên gia ký thoả thuận bảo mật | **Consent rõ ràng** trong app; được rút lui bất kỳ lúc nào |

## 7. Quy trình

```mermaid
gantt
  dateFormat  YYYY-MM-DD
  title Lịch thực nghiệm (giả định bắt đầu 2026-12-21; chỉnh theo lịch bảo vệ)
  section Tầng 1
  Kiểm kê + snapshot dữ liệu        :t1a, 2026-12-21, 3d
  Pipeline offline + baseline       :t1b, after t1a, 5d
  Chạy test set + báo cáo           :t1c, after t1b, 2d
  section Tầng 2
  Rubric + pilot 5 snapshot          :t2a, 2026-12-23, 4d
  Chấm chính thức 40 snapshot        :t2b, after t2a, 7d
  Phân tích + ablation offline       :t2c, after t2b, 3d
  section Tầng 3-4
  Migration log + cờ thí nghiệm      :t3a, 2026-12-21, 5d
  A/A test 3 ngày                    :t3b, after t3a, 3d
  Micro-random + pilot RCT 4 tuần    :t4, after t3b, 28d
  Phân tích                          :t4b, after t4, 4d
```

1. Commit kế hoạch phân tích (file này cùng `evaluation/config/*.yaml`) **trước khi** mở tập test hoặc dữ liệu thực nghiệm.
2. **A/A test:** chạy hai nhánh giống hệt nhau trong 3 ngày để kiểm tra random và log không có lỗi (F5).
3. Trong thực nghiệm **không thay đổi** thuật toán. Nếu bắt buộc phải sửa lỗi, ghi lại `algorithm_version`.
4. Hết thời gian: khoá dữ liệu, chạy phân tích đúng như đã đăng ký. Mọi phân tích ngoài kế hoạch phải gắn nhãn "exploratory".

## 8. Phân tích thống kê

### 8.1 Chọn kiểm định có điều kiện, không máy móc

| Tình huống | Kiểm định | Điều kiện áp dụng | Nếu vi phạm thì dùng |
|---|---|---|---|
| So 2 mô hình trên cùng tập (ΔAUC, Δlog-loss) | Cluster bootstrap CI theo learner | Không cần phân phối chuẩn; quan sát lồng trong learner | DeLong **không** hợp lệ vì không độc lập |
| So 2 phương pháp trên cùng snapshot (NDCG, Likert TB) | Paired t-test | Hiệu ghép cặp xấp xỉ chuẩn (Shapiro–Wilk, QQ-plot), thang khoảng | **Wilcoxon signed-rank** (mặc định vì Likert và NDCG bị chặn [0,1]) |
| So ≥ 3 phương pháp trên cùng snapshot | Repeated-measures ANOVA | cầu tính (sphericity), chuẩn | **Friedman** cùng post-hoc Wilcoxon và Holm (H3) |
| So 2 nhóm độc lập (RCT, outcome liên tục) | **ANCOVA** post ~ nhóm + pre | tuyến tính, đồng nhất độ dốc (kiểm tra tương tác nhóm × pre), phần dư xấp xỉ chuẩn | Hồi quy robust hoặc bootstrap; Mann–Whitney trên điểm chênh chỉ để tham khảo |
| So 2 nhóm độc lập không có pre | Independent t (Welch) | chuẩn; Welch không cần phương sai bằng nhau | Mann–Whitney U |
| Pre/post một nhóm (H4′) | Paired t | hiệu xấp xỉ chuẩn | Wilcoxon signed-rank |
| Outcome nhị phân lặp trong learner (4a) | GLMM logistic, random intercept learner | đủ số cụm (≥ 30 learner) | GEE với sai số robust |
| Tỉ lệ thắng forced choice | Nhị thức so với 1/3 | lựa chọn độc lập. Lấy **đa số theo snapshot** để giữ độc lập | |
| Độ tin cậy chuyên gia | ICC(2,k); Krippendorff α ordinal; Fleiss κ | ≥ 3 người chấm cùng tập | |

### 8.2 Effect size và khoảng tin cậy (báo cáo bắt buộc)

- Hai nhóm độc lập: **Hedges' g** (hiệu chỉnh mẫu nhỏ của Cohen's d), d = (M_T − M_C)/SD_pooled. Với ANCOVA thì dùng hiệu trung bình đã điều chỉnh chia SD gộp của post.
- Ghép cặp phi tham số: **matched-pairs rank-biserial** r = (ΣR⁺ − ΣR⁻)/ΣR.
- Mann–Whitney: rank-biserial r = 1 − 2U/(n₁n₂).
- Nhị phân: OR kèm CI 95%; hiệu tỉ lệ tuyệt đối.
- AUC: ΔAUC kèm CI bootstrap.
- Diễn giải theo bối cảnh giáo dục (F3), không chỉ dùng mốc 0,2/0,5/0,8 của Cohen.

### 8.3 Độ ổn định

- Bootstrap 2000 lần cho mọi chỉ số chính.
- Seed cố định (`seed: 20261217` trong config).
- Chạy lại Tầng 1 với 3 mốc T khác nhau (60/40, 70/30, 80/20). Kết luận phải giữ nguyên dấu.
- Báo cáo kết quả theo từng kỹ năng và dạng câu, kèm cả kết quả không có lợi.

### 8.4 Mẫu bảng kết quả (để trống, **không điền số giả**)

| Mô hình | AUC [CI 95%] | Log-loss | Brier | ECE | ΔAUC vs M4 [CI] |
|---|---|---|---|---|---|
| M0 … M8 | — | — | — | — | — |

| Phương pháp | NDCG@3 TB [CI] | P@3 | Likert TB 7 tiêu chí | Thắng (%) | r vs PA | p (Holm) |
|---|---|---|---|---|---|---|
| B1, B2, B3, B4, PA | — | — | — | — | — | — |

## 9. Rủi ro đối với tính hợp lệ

| Loại | Rủi ro | Giảm thiểu |
|---|---|---|
| Nội tại | Nhiễm chéo: learner nhóm C tự làm bài dạng yếu | Phân tích ITT; ghi nhận; micro-random đo hiệu ứng của gợi ý chứ không đo hành vi tự chọn |
| Nội tại | Novelty / Hawthorne | Hai nhánh cùng giao diện; không nói nhánh nào là "thông minh" |
| Nội tại | Bỏ cuộc không ngẫu nhiên | Báo cáo tỉ lệ bỏ theo nhánh; phân tích độ nhạy (multiple imputation, kịch bản xấu nhất) |
| Đo lường | Band AI chấm W/S có sai số | Outcome chính của 4b là **L/R** (chấm khách quan); W/S chỉ là phụ |
| Đo lường | Post-test khác độ khó pre-test | Dùng đề Mock đầy đủ có bảng quy đổi band; cân bằng đề bằng random |
| Ngoại tại | Mẫu nhỏ, người dùng Việt Nam tự học | Ghi rõ phạm vi tổng quát hoá |
| Kết luận | Kiểm định nhiều lần | Một outcome chính cho mỗi giả thuyết; Holm/BH cho phần còn lại |
| Đạo đức | Nhóm đối chứng nhận lộ trình kém hơn | Nhóm C vẫn nhận bài hợp lệ và có toàn quyền tự chọn; thời gian ngắn; sau thực nghiệm mọi người nhận lộ trình tốt nhất |
