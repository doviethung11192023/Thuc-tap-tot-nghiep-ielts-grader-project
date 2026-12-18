# 04. Framework Evaluation đề xuất: đánh giá theo chuỗi giá trị (Validity-Chain Evaluation)

## 1. Tổng quan

```mermaid
flowchart LR
  subgraph T1[Tầng 1 — Đo đúng?  OFFLINE, dữ liệu sẵn có]
    L1a[1a Dự đoán câu kế tiếp L/R]
    L1b[1b Dự đoán band Mock kế tiếp]
    L1c[1c Độ hợp lệ bài đầu vào]
    L1d[1d Đồng thuận điểm yếu 2 engine]
  end
  subgraph T2[Tầng 2 — Chọn đúng?  CHUYÊN GIA + offline trên nhãn]
    L2a[2a Relevance từng ứng viên → NDCG@3]
    L2b[2b Chấm danh sách 7 tiêu chí + so cặp]
    L2c[2c Thuộc tính: coverage, personalization, ZPD calibration]
  end
  subgraph T3[Tầng 3 — Được dùng?  LOG hành vi]
    L3[Funnel hiển thị → bấm → làm → nộp hợp lệ]
  end
  subgraph T4[Tầng 4 — Học tốt hơn?  THỰC NGHIỆM RANDOM]
    L4a[4a Micro-randomized: hiệu ứng gần]
    L4b[4b Pilot RCT 4 tuần: pre/post ANCOVA]
  end
  T1 --> T2 --> T3 --> T4
```

| Tầng | Câu hỏi | Loại dữ liệu | Ground truth | Có ngay? |
|---|---|---|---|---|
| 1 | Mô hình có ước lượng đúng năng lực? | Real-world lịch sử | Kết quả thật xảy ra **sau** dự đoán | ✅ |
| 2 | Gợi ý có phù hợp về sư phạm? | Expert-labeled trên hồ sơ thật | Nhãn chuyên gia (đo độ tin cậy) | ✅ cần 3 chuyên gia |
| 3 | Người học có dùng gợi ý? | Real-world, log mới | Hành vi | ❌ cần migration log |
| 4 | Dùng gợi ý có làm tiến bộ? | Real-world thực nghiệm | So sánh có random | ❌ cần log + thời gian |

**Nguyên tắc chung**
- Mọi phương pháp so sánh chạy trên **cùng đầu vào**. Baseline được tinh chỉnh bằng cùng quy trình (C6).
- Kế hoạch phân tích được commit vào git **trước** khi chạy trên tập test. Đây là pre-registration nội bộ, có timestamp.
- CI 95% bằng **cluster bootstrap theo learner** (2000 lần lấy mẫu), vì các quan sát của cùng một người không độc lập.
- Nhiều phép kiểm định thì hiệu chỉnh Holm hoặc Benjamini–Hochberg (F9).

---

## 2. Tầng 1: đánh giá mô hình người học (offline)

### 1a. Dự đoán đúng/sai câu kế tiếp (L/R)

**Nhiệm vụ.** Với mỗi câu trả lời y ∈ {0,1} của learner u ở câu q, mô hình đưa ra P̂ chỉ dựa trên dữ liệu **trước** thời điểm nộp bài đó.

**Chia dữ liệu (chống rò rỉ).**
1. Chọn mốc thời gian T: khoảng 70% lượt trả lời đầu là train, 30% sau là test.
2. Độ khó b_q **chỉ** tính từ lượt trả lời trước T. Production hiện tính trên toàn bộ, và đó chính là nguồn rò rỉ (01 §6.3).
3. Trên tập test, đánh giá **prequential**: dự đoán từng câu bằng trạng thái hiện có, rồi mới cập nhật θ. Đây cũng là cách Engine A chạy thật.
4. Câu trong cùng một bài nộp được xử lý theo thứ tự số câu, giống `lr_answers`. Ghi rõ giả định này: hệ thống không có timestamp từng câu.
5. Phân tích phụ: chia theo learner (GroupKFold) để đo khả năng tổng quát cho người mới.

**Mô hình so sánh** (cùng input, chỉ dùng quá khứ)

| Mã | Mô hình | Cá nhân hoá? | Xét độ khó? | Ghi chú |
|---|---|---|---|---|
| M0 | Tỉ lệ đúng toàn cục | ❌ | ❌ | sàn |
| M1 | Độ khó câu p_q đã làm mượt | ❌ | ✅ | "không cá nhân hoá nhưng biết câu khó" |
| M2 | Tỉ lệ đúng tích luỹ của learner | ✅ | ❌ | |
| M3 | EWMA theo (learner, dạng), giống Engine B | ✅ | ❌ | đối thủ nội bộ |
| **M4** | **Elo Engine A (gọi đúng hàm `replay_abilities`)** | ✅ | ✅ | phương pháp đề xuất |
| M5 | Hồi quy logistic kiểu PFA: b_q, số lần đúng/sai trước đó theo dạng, dạng câu | ✅ | ✅ | baseline có cơ sở (A4) |
| M6 | Decision Tree, cùng feature M5 | ✅ | ✅ | theo gợi ý hội đồng |
| M7 | Naive Bayes, cùng feature (rời rạc hoá) | ✅ | ✅ | theo gợi ý hội đồng |
| M8 | BKT (`pyBKT`), tuỳ chọn | ✅ | ❌ | chuẩn EDM (A3) |

Siêu tham số của M5–M7 tinh chỉnh bằng TimeSeriesSplit **chỉ trên train**.

**Metric:** AUC (chính), log-loss, Brier, ECE kèm biểu đồ reliability, accuracy@0,5 (phụ). Báo cáo tổng thể và **theo dạng câu**.

**Ablation Elo** (giữ nguyên mọi thứ khác):

| Biến thể | Thay đổi |
|---|---|
| A-noDiff | b_q = b0 cho mọi câu |
| A-noSmooth | m = 0 |
| A-fixK-hi / A-fixK-lo | K = 0,4 / K = 0,1 cố định |
| A-noRecency | bỏ nới K sau 14 ngày |
| A-prior | p0 ∈ {0,5; 0,7}, m ∈ {2; 10} (độ nhạy) |

**Diễn giải.** H1a được ủng hộ nếu AUC(M4) − AUC(M0..M3) > 0 với CI 95% không chứa 0. Nếu M5–M7 tốt hơn M4 có ý nghĩa, đó là **phát hiện có giá trị**: báo cáo trung thực và đề xuất thay. Không được giấu kết quả này.

### 1b. Độ chính xác band hiện tại

**Nhiệm vụ.** Với mỗi bài Mock đã chấm thứ t (cùng kỹ năng, có band hợp lệ), dự đoán band của nó bằng các bài **trước** t.

| Ước lượng | Công thức |
|---|---|
| E-prod | Luật production: trung bình 3 Mock gần nhất, nếu không có thì 5 Practice |
| E-last | Bài gần nhất |
| E-all | Trung bình mọi bài trước đó |
| E-ewma | EWMA α = 0,7 |
| E-baseline | Band đầu vào đã xác thực |

**Metric:** MAE, RMSE, tỉ lệ |sai số| ≤ 0,5 band, bias (sai số trung bình có dấu). **So sánh:** Wilcoxon signed-rank trên |sai số| ghép cặp (E-prod với từng ước lượng khác), CI bằng cluster bootstrap.

### 1c. Độ hợp lệ bài đầu vào (placement)

**Cặp dữ liệu:** band placement theo kỹ năng, so với band bài 40 câu đầu tiên **cùng kỹ năng trong 30 ngày sau**. Đây là tiêu chuẩn đối chiếu (criterion validity).

**Metric:** MAE, bias, Bland–Altman (độ chênh trung bình ± 1,96 SD) (G4), ICC(A,1) (G1).

**Ablation:** có và không có hiệu chỉnh IRT 0,35·b̄. Kiểm tra xem hiệu chỉnh có làm MAE giảm thật không.

### 1d. Đồng thuận điểm yếu giữa hai engine

Với mỗi snapshot learner, lấy dạng câu yếu nhất theo Engine A và Engine B. Đo Cohen's κ và tỉ lệ trùng. κ thấp có nghĩa là hai phần của cùng một trang đang nói hai điều khác nhau. Khi đó Tầng 2 quyết định engine nào gần với chuyên gia hơn.

---

## 3. Tầng 2: chất lượng đề xuất (chuyên gia và offline trên nhãn)

### 2a. Ground truth relevance từng ứng viên (tái sử dụng được)

1. Lấy mẫu **40 snapshot** learner thật đã ẩn danh. Phân tầng theo kỹ năng ưu tiên (L/R/W/S), mức band (< 5,5 / 5,5–6,5 / > 6,5) và độ giàu dữ liệu (xem 06 §4).
2. Sinh danh sách top-3 của mọi phương pháp và mọi biến thể ablation, **cộng thêm 2 ứng viên hợp lệ chọn ngẫu nhiên**. Lấy hợp lại thành pool 8–12 ứng viên. Đây là kỹ thuật pooling kiểu TREC, giảm thiên lệch chỉ chấm những gì thuật toán đã chọn.
3. Mỗi chuyên gia chấm **mù** (không biết phương pháp nào sinh ra, thứ tự ngẫu nhiên) câu hỏi: "Phần đề này phù hợp đến mức nào để learner này làm **tiếp theo ngay**?". Thang 1–5, rubric ở 06 §5.
4. rel(u, i) = trung vị điểm của các chuyên gia.

Nhờ pool này, **bất kỳ biến thể nào trong tương lai** (thay trọng số, thay 70%) cũng tính lại được NDCG@3 offline mà không cần chuyên gia chấm thêm, miễn là gợi ý của biến thể nằm trong pool. Báo cáo tỉ lệ "gợi ý chưa có nhãn" (hole rate). Nếu hole rate > 10% thì phải chấm bổ sung.

**Metric:** NDCG@3 (chính), Precision@3 với ngưỡng rel ≥ 4.

### 2b. Chấm danh sách theo 7 tiêu chí và so cặp

Mỗi snapshot có hồ sơ tóm tắt (band, mục tiêu, ngày thi, lịch sử theo dạng câu và tiêu chí) cùng 3 danh sách mù. Ba danh sách gồm Engine A, Engine B và một baseline xoay vòng, gán nhãn X/Y/Z, xáo thứ tự.

| Tiêu chí | Câu hỏi cho chuyên gia (Likert 1–5) |
|---|---|
| Relevance | Danh sách nhắm đúng nhu cầu hiện tại của learner? |
| Personalization | Danh sách có dựa trên dữ liệu riêng của learner này (không phải ai cũng nhận như vậy)? |
| Learning progression | Thứ tự 3 bài có hợp lý (chữa yếu → củng cố → kiểm chứng)? |
| Difficulty appropriateness | Độ khó vừa sức (không quá dễ, không quá khó)? |
| Completeness | Có bỏ sót nhu cầu quan trọng (ví dụ cần Mock khi sắp thi)? |
| Feasibility | Learner làm được trong quỹ thời gian còn lại? |
| Goal alignment | Hướng tới band mục tiêu và ngày thi? |

Cuối mỗi snapshot, chuyên gia chọn **danh sách tốt nhất** (forced choice) và ghi một dòng lý do.

**Phân tích**
- Friedman test trên điểm trung bình 7 tiêu chí theo phương pháp, với khối là snapshot.
- Post-hoc Wilcoxon signed-rank cho Engine A so với từng baseline, hiệu chỉnh Holm. Effect size là matched-pairs rank-biserial r.
- Tỉ lệ thắng trong forced choice: kiểm định nhị thức so với tỉ lệ ngẫu nhiên 1/3. Có thể dùng mô hình Bradley–Terry nếu muốn xếp hạng.
- Phân tích độ nhạy: mixed-effects ordinal (CLMM) với hiệu ứng ngẫu nhiên theo chuyên gia và snapshot (F10).

**Độ tin cậy giữa chuyên gia**
- ICC(2,k), two-way random, absolute agreement, cho điểm trung bình (G1).
- Krippendorff's α (ordinal) cho từng tiêu chí (G3).
- Cohen's κ (2 người) hoặc Fleiss' κ (≥ 3 người) cho nhãn "kỹ năng/dạng yếu nhất" mà chuyên gia tự xác định (G2).
- Chuẩn chấp nhận đặt trước: ICC ≥ 0,75 hoặc α ≥ 0,667 thì dùng được. Thấp hơn thì báo cáo là giới hạn, và phân tích theo từng chuyên gia.

### 2c. Thuộc tính tính được không cần nhãn

| Metric | Công thức | Ý nghĩa mong đợi |
|---|---|---|
| Coverage | số đề từng được gợi ý / số đề practice đã publish | không quá thấp (thiên lệch vài đề) |
| Personalization | 1 − Jaccard trung bình giữa các cặp learner | > baseline B1 (B1 = 0) |
| **ZPD calibration** | Với phần đề learner đã làm và lúc đó có P̂: so P̂ với tỉ lệ đúng thật theo bin | Nếu P̂ ≈ 0,7 mà thực tế khoảng 0,4 thì "vùng 70%" chỉ là danh nghĩa |
| Stability | Kendall τ của danh sách trước và sau khi thêm 1 bài | tránh gợi ý nhảy lung tung |

---

## 4. Tầng 3: hành vi sử dụng (cần log mới, xem 07)

Funnel tính theo impression:

| Metric | Công thức |
|---|---|
| CTR | số impression có ≥ 1 click / số impression |
| Start rate | số gợi ý được bắt đầu làm (attempt gắn `rec_impression_id`) trong 24 giờ / số impression |
| Valid completion | số attempt hợp lệ (BR-38) xuất phát từ gợi ý / số attempt bắt đầu từ gợi ý |
| Follow rate | tỉ lệ attempt (trong 7 ngày) trùng một gợi ý đã hiển thị |
| Retention 7 ngày | learner quay lại trong 7 ngày sau impression |

Chỉ có giá trị so sánh khi đi kèm **random** (Tầng 4). Dữ liệu quan sát thuần (người làm theo so với người không làm theo) bị **thiên lệch chọn**: người chăm chỉ thì vừa làm theo vừa tiến bộ. Có thể chạy propensity score (F7) như phân tích phụ, ghi rõ là không thay được random.

---

## 5. Tầng 4: hiệu quả học tập (thực nghiệm)

Chi tiết thiết kế, cỡ mẫu và kiểm định ở **05_EXPERIMENTAL_DESIGN.md**. Tóm tắt:

- **4a Micro-randomized (chính, khả thi với ít người dùng).** Mỗi lần thẻ "Bước tiếp theo" được tính cho kỹ năng L/R, random 50/50:
  - nhánh **T**: danh sách của thuật toán;
  - nhánh **C**: 3 phần đề hợp lệ **cùng kỹ năng ưu tiên**, cùng bộ lọc 14 ngày, chọn ngẫu nhiên đều.

  Nhánh C không phải bài "xấu" mà là bài hợp lệ không cá nhân hoá. Outcome gần: tỉ lệ đúng ở **dạng câu mục tiêu** trong bài L/R hợp lệ kế tiếp trong 7 ngày, cùng việc learner có làm theo hay không. Mô hình: hồi quy logistic hỗn hợp (GLMM) với hiệu ứng ngẫu nhiên learner.
- **4b Pilot RCT 4 tuần.** Learner mới sau placement được random 1:1:
  - nhóm Lộ trình cá nhân hoá;
  - nhóm Lộ trình mặc định cố định (B1).

  Post-test là Mock L/R đầy đủ ở tuần 4. Phân tích ANCOVA: post ~ nhóm + pre (F4), ITT là phân tích chính. Báo cáo Cohen's d hoặc Hedges' g kèm CI 95%. Nếu n nhỏ, ghi rõ là **pilot ước lượng effect size**, không phải kiểm định khẳng định.

---

## 6. Cách đọc kết quả tổng hợp

| Kết quả | Kết luận được phép |
|---|---|
| T1 ✅ | "Mô hình năng lực dự đoán tốt hơn baseline không cá nhân hoá X% AUC (CI…)" |
| T1 ✅ T2 ✅ | "Gợi ý được chuyên gia đánh giá phù hợp hơn baseline (NDCG@3 …, r = …, độ tin cậy ICC …)" |
| T3 có số liệu | "Y% gợi ý được làm theo" (mô tả, không nhân quả) |
| T4a ✅ | "Gợi ý cá nhân hoá tăng tỉ lệ đúng ở dạng câu mục tiêu trong ngắn hạn (OR …)" |
| T4b đủ power và ✅ | "Lộ trình cải thiện band so với mặc định (d …)" |
| T4b thiếu power | "Pilot cho effect size d = … [CI …]; cần N ≈ … để khẳng định" |

**Không bao giờ được kết luận:** "hệ thống giúp người học tiến bộ" chỉ từ T1/T2, hoặc từ dữ liệu mô phỏng.
