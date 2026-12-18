# 03. So sánh phương pháp Evaluation và lựa chọn

## 1. Đặt lại câu hỏi đúng

Câu hỏi của hội đồng ("lộ trình có hiệu quả không") gộp bốn mắt xích. Mỗi mắt xích có thể đứt độc lập:

```
L1 Đo đúng          L2 Chọn đúng            L3 Được làm theo        L4 Học tốt hơn
(mô hình người học) ─▶ (đề xuất phù hợp) ─▶ (người học dùng gợi ý) ─▶ (band/năng lực tăng)
Offline, dữ liệu có  Chuyên gia + offline    Cần log mới             Cần thực nghiệm random
```

- Nếu L1 sai thì mọi gợi ý phía sau đều dựa trên chẩn đoán sai.
- Nếu L1 đúng mà L2 sai thì hệ "biết" nhưng chọn bài dở.
- Nếu L3 bằng 0 thì gợi ý tốt cũng vô dụng.
- L4 là câu hỏi hội đồng quan tâm nhất, nhưng tốn kém nhất.

Nguyên tắc 6 trong đề bài ("không nhầm chất lượng đề xuất với hiệu quả học tập") chính là tách L2 khỏi L4.

## 2. Chọn metric theo output, không liệt kê tràn lan

| Metric | Đo điều gì | Hợp với output nào của hệ | Dùng? | Lý do |
|---|---|---|---|---|
| **AUC** | Khả năng xếp câu sẽ đúng cao hơn câu sẽ sai | P̂ của Elo (L1) | ✅ chính | Không phụ thuộc ngưỡng; chuẩn trong knowledge tracing (A5) |
| **Log-loss / Brier** | Chất lượng xác suất | P̂ (L1) | ✅ chính | Engine A **dùng giá trị P̂** (gần 0,70), nên P̂ phải đúng về độ lớn, không chỉ đúng thứ tự |
| **Calibration (ECE, biểu đồ reliability)** | P̂ = 0,7 có thật sự đúng 70%? | P̂ của phần đề được gợi ý | ✅ chính | Kiểm tra trực tiếp giả định "vùng 70%" |
| **MAE / RMSE** | Sai số band | Band hiện tại so với Mock kế tiếp; placement so với bài 40 câu | ✅ | Output là số liên tục |
| Accuracy / F1 | Phân loại đúng/sai ở ngưỡng 0,5 | P̂ | ⚠️ phụ | Phụ thuộc ngưỡng và tỉ lệ lớp; chỉ báo cáo kèm |
| **NDCG@3** | Thứ tự danh sách so với relevance nhiều mức | Danh sách 3 gợi ý (L2) | ✅ chính | Nhãn chuyên gia 1–5 là nhiều mức; vị trí có ý nghĩa (Bước 1 quan trọng hơn) |
| **Precision@3** | Tỉ lệ gợi ý "phù hợp" (nhãn ≥ 4) | L2 | ✅ phụ | Dễ giải thích cho hội đồng |
| Recall@K, MAP, MRR, Hit Rate | Tìm đủ hoặc tìm sớm item "đúng" | L2 | ❌ | Cần tập "toàn bộ item đúng". Không có, vì người học không có "đáp án đúng duy nhất". MRR/Hit Rate với "bài làm kế tiếp" chỉ đo **bắt chước hành vi**, không đo chất lượng sư phạm (E1) |
| **Coverage** | Tỉ lệ đề trong kho từng được gợi ý | L2 | ✅ phụ | Phát hiện thiên lệch luôn gợi ý vài đề |
| **Personalization (1 − Jaccard trung bình giữa các learner)** | Danh sách có khác nhau giữa người khác nhau không | L2, H1 | ✅ | Bằng chứng "có cá nhân hoá", phải đi kèm với chất lượng |
| Diversity trong danh sách | Ba gợi ý có khác dạng nhau | L2 | ⚠️ phụ | Engine A cố ý tập trung vào 1 điểm yếu, nên diversity thấp là đúng thiết kế |
| Novelty | Mức "lạ" của item | | ❌ | Không phải mục tiêu sư phạm ở đây |
| **CTR, start rate, completion rate** | Gợi ý có được dùng | L3 | ✅ (cần log) | |
| **Learning gain (ANCOVA post | pre)** | Tiến bộ năng lực | L4 | ✅ (cần RCT) | |
| **Δθ / tỉ lệ đúng trên câu kiểm tra dạng mục tiêu** | Tiến bộ ngắn hạn ở dạng câu yếu | L4 micro | ✅ (cần random) | Tăng power với ít người dùng |

### Công thức chính

- AUC = P(P̂ của một câu đúng > P̂ của một câu sai), tính bằng thống kê Mann–Whitney trên các cặp.
- Log-loss = −(1/N) Σ [y·ln P̂ + (1−y)·ln(1−P̂)].
- Brier = (1/N) Σ (P̂ − y)².
- ECE = Σ_b (n_b/N)·|mean(y)_b − mean(P̂)_b| trên 10 bin.
- DCG@k = Σ_{i=1..k} (2^{rel_i} − 1)/log2(i+1). NDCG@k = DCG@k / IDCG@k, với IDCG tính trên toàn bộ ứng viên đã được chuyên gia chấm cho learner đó.
- Precision@3 = |{gợi ý có rel ≥ 4}| / 3.
- Personalization = 1 − mean_{u≠v} |L_u ∩ L_v| / |L_u ∪ L_v|.
- MAE = mean|ŷ − y|. RMSE = sqrt(mean(ŷ − y)²).

## 3. Các phương án

### Phương án 1: Offline-only (lịch sử và baseline học máy)

- **Ý tưởng:** replay dữ liệu `answers` và `attempts` theo thời gian. Đánh giá L1 (dự đoán câu kế tiếp, band kế tiếp), so với baseline: Naive Bayes, Decision Tree, hồi quy logistic/PFA, EWMA của Engine B.
- **Cơ sở:** A1, A5, C1, C11.
- **Ground truth:** đúng/sai thật của câu kế tiếp; band Mock kế tiếp.
- **Chi phí:** thấp, không đổi production.
- **Ưu điểm:** làm ngay; tái lập 100%; trả lời trực tiếp gợi ý của hội đồng về NB/DT.
- **Hạn chế:** chỉ chứng minh L1. Không chứng minh đề xuất tốt hay người học tiến bộ. Nếu dùng "bài làm kế tiếp" làm ground truth cho đề xuất thì sẽ dính thiên lệch hành vi và thiên lệch do chính hệ thống ảnh hưởng.
- **Bảo vệ:** trung bình. Hội đồng sẽ hỏi tiếp "thế còn người học có tiến bộ không?".

### Phương án 2: Hội đồng chuyên gia đánh giá mù

- **Ý tưởng:** chọn 30–40 hồ sơ learner thật (ẩn danh). Mỗi phương pháp sinh danh sách gợi ý. Expert (vai trò có sẵn trong hệ thống) chấm mù theo 7 tiêu chí Likert, chấm relevance từng ứng viên, và chọn danh sách tốt hơn khi so cặp.
- **Cơ sở:** C2 (user study), D1, G1–G3, C4.
- **Ground truth:** nhãn chuyên gia, với độ tin cậy đo bằng ICC và Krippendorff's α.
- **Chi phí:** trung bình. 3 chuyên gia × khoảng 4 giờ.
- **Ưu điểm:** trả lời H1–H3 về **chất lượng đề xuất**. Ground truth độc lập với hành vi. Tái sử dụng được cho ablation.
- **Hạn chế:** chủ quan; không đo tiến bộ học tập; chuyên gia có thể có quan điểm sư phạm khác nhau.
- **Bảo vệ:** tốt cho H1–H3.

### Phương án 3: Thực nghiệm online có đối chứng (RCT / A-B, pre/post)

- **Ý tưởng:** random người học vào nhóm lộ trình cá nhân hoá hoặc lộ trình mặc định trong 4–6 tuần. Pre-test và post-test dạng song song. Phân tích bằng ANCOVA.
- **Cơ sở:** F4, F5, F3, F8.
- **Chi phí:** cao. Cần log, cần người tham gia, cần thời gian.
- **Ưu điểm:** chuẩn vàng cho H4 (nhân quả).
- **Hạn chế:** với 100–300 tài khoản và effect size giáo dục thường nhỏ (F3), **khó đủ power** (xem 05 §5). Còn có rủi ro bỏ cuộc, nhiễm chéo giữa nhóm, và vấn đề đạo đức khi giữ lộ trình "kém" cho nhóm đối chứng.
- **Bảo vệ:** rất tốt nếu đủ mẫu; nếu thiếu mẫu thì chỉ là pilot.

### Phương án 4: Micro-randomized trial trong hệ thống

- **Ý tưởng:** ở mỗi lần hiển thị thẻ "Bước tiếp theo", random với xác suất 0,5 giữa gợi ý của thuật toán và một gợi ý hợp lệ cùng kỹ năng chọn ngẫu nhiên (hoặc gợi ý không cá nhân hoá). Outcome ngắn hạn: tỉ lệ đúng ở dạng câu mục tiêu trong lần làm L/R kế tiếp, và việc làm theo.
- **Cơ sở:** F6, C10 (log có random cho phép replay không thiên lệch sau này), F10.
- **Chi phí:** trung bình (log, cờ thí nghiệm).
- **Ưu điểm:** mỗi learner đóng góp nhiều quan sát nên power cao hơn RCT với cùng số người. Tạo dataset để đánh giá offline sau này.
- **Hạn chế:** chỉ đo hiệu ứng **ngắn hạn**; có hiệu ứng mang sang giữa các lần; cần nhiều lần sử dụng mỗi người.
- **Bảo vệ:** tốt, với điều kiện giải thích rõ đây là hiệu ứng gần.

### Phương án 5: Mô phỏng người học tổng hợp

- **Ý tưởng:** sinh người học ảo theo mô hình Rasch có θ thật đã biết, cho từng thuật toán chọn bài, đo tốc độ "tìm ra điểm yếu thật".
- **Dùng được cho:** kiểm thử pipeline, phân tích độ nhạy tham số, kiểm tra Elo hội tụ.
- **Không dùng được cho:** bất kỳ khẳng định nào về hiệu quả với người thật. Kết quả phụ thuộc vào chính giả định mô phỏng (vòng lặp tự xác nhận).

## 4. Ma trận so sánh (1 thấp, 5 cao)

| Tiêu chí | P1 Offline | P2 Chuyên gia | P3 RCT | P4 Micro-random | P5 Mô phỏng | **P6 Kết hợp (chọn)** |
|---|---|---|---|---|---|---|
| Scientific validity | 3 (chỉ L1) | 3 (L2) | 5 (L4) | 4 (L3, L4 ngắn hạn) | 1 | **5** (bao phủ L1–L4, mỗi tầng đúng phương pháp) |
| Implementation feasibility | 5 | 4 | 2 | 3 | 5 | **4** (chia giai đoạn; P1, P2 chắc chắn làm được) |
| Data requirements (5 = cần ít) | 4 | 4 | 1 | 2 | 5 | 3 |
| Evaluation reliability | 4 | 3 (đo bằng ICC) | 4 nếu đủ mẫu | 3 | 2 | **4** (tam giác hoá nhiều nguồn) |
| Computational cost (5 = rẻ) | 5 | 5 | 5 | 5 | 4 | 5 |
| Academic contribution | 2 | 3 | 4 | 4 | 1 | **4** |
| Reproducibility | 5 | 4 (nhãn lưu lại) | 2 | 3 | 5 | **4** |

## 5. Lựa chọn: P6, khung đánh giá theo chuỗi giá trị (validity chain)

**P6 = P1 (L1) + P2 (L2, có tái sử dụng làm ground truth offline) + log hành vi (L3) + P4 micro-random kèm pilot P3 (L4). P5 chỉ để kiểm thử pipeline.**

Lý do:

1. **Không một phương pháp đơn lẻ nào trả lời đủ câu hỏi của hội đồng.** Tài liệu (C2, C7, E1, E3) thống nhất rằng offline, user study và online đo những thứ khác nhau.
2. **Thứ tự triển khai theo rủi ro:** P1 và P2 không phụ thuộc số người dùng mới, nên đảm bảo có kết quả trước ngày bảo vệ. L3 và L4 cần thời gian; bật log càng sớm càng tốt.
3. **Gợi ý của hội đồng (NB, DT) được dùng đúng chỗ:** làm baseline dự đoán ở L1 và làm baseline đề xuất ở L2 (ứng viên được xếp theo P̂ của mô hình ML). Chúng không được thêm vào production nếu không thắng có ý nghĩa thống kê (C6).
4. **Trung thực về giới hạn:** nếu L4 không đủ power, báo cáo effect size kèm khoảng tin cậy dưới dạng pilot, không tuyên bố "đã chứng minh".

### Vì sao không chọn

- **Chỉ offline:** chỉ chứng minh L1; hội đồng đã chỉ ra đúng chỗ thiếu này.
- **Chỉ RCT:** rủi ro cao không đủ mẫu trước ngày bảo vệ; một kết quả "không có ý nghĩa" vì thiếu power không chứng minh được gì cả.
- **Thay thuật toán bằng ML (NB, DT, DKT, RL):** không có nhãn "lộ trình đúng" để huấn luyện. Dữ liệu nhỏ. Tài liệu C6, A7 và E5 cho thấy mô hình phức tạp hơn không đảm bảo tốt hơn. Đây là bài toán **đánh giá**, không phải bài toán **thay mô hình**.
