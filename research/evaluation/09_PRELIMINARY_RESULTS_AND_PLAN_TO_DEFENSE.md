# 09. Kết quả sơ bộ (2026-12-17) và kế hoạch đến buổi phản biện 26/12

> **Cập nhật 18/12:** Tầng 2 vòng 1 đã có kết quả – xem 11_TIER2_ROUND1_RESULTS_AND_INTERPRETATION.md và defense/evaluation-chapter.pptx.

> Số liệu dưới đây được **chép từ file do script sinh ra**: `evaluation/reports/tier1_report.md` và `evaluation/reports/simulated_verification.md`. Chạy lại bằng:
> `cd evaluation && python run_tier1_learner_model_evaluation.py && python run_simulated_verification.py`.
> DB được đọc qua session `readonly=True`. Learner id được ẩn danh bằng HMAC.

## 1. Kiểm kê dữ liệu thật (G0)

| Hạng mục | Số lượng |
|---|---|
| Tài khoản learner | 29 (10 có email dạng test/demo/seed) |
| Learner đã đặt mục tiêu | 21 |
| Bài L/R hợp lệ BR-38 (≥ 5 câu có trả lời) | **49 bài, 10 learner**, 1.813 câu trả lời. Một learner chiếm 18 bài |
| Tỉ lệ câu bỏ trống trong bài hợp lệ | 29% |
| Learner có ≥ 2 bài Mock có band cùng kỹ năng | 2 (Listening), 2 (Writing) |
| Placement đã hoàn thành | 2 |
| Khoảng thời gian dữ liệu | 15/10 – 17/12/2026 |
| Đề đã publish | L 10, R 9, W 27, S 26 |

**Kết luận:** chủ dự án đã xác nhận ngày 2026-12-17 rằng gần như toàn bộ tài khoản là của nhóm phát triển, dùng để test. Dữ liệu này **không phải** dữ liệu người học thật, nên kết quả Tầng 1a bên dưới chỉ chứng minh pipeline chạy được trên dữ liệu thật của hệ thống. Nó **không** phải bằng chứng về năng lực dự đoán đối với người học. Hệ quả:
- Tầng 1b (band) và 1c (placement): **không đủ dữ liệu để kiểm định** (cần ≥ 30 cặp, hiện chỉ có 2).
- Tầng 1a: chạy được, nhưng tập test chỉ có **2–6 learner**. Kết quả là **sơ bộ**, CI rộng và không ổn định.
- Tầng 3–4: không thể có số liệu trước 26/12.

## 2. Tầng 1a: dự đoán đúng/sai câu kế tiếp trên dữ liệu thật

Kịch bản chính: câu trống tính là sai (giống production), chia theo thời gian 70/30, test có 573 câu, 15 bài, 4 learner.

| Mô hình | AUC | ΔAUC so với Elo [CI95 bootstrap theo learner] |
|---|---|---|
| M0 tỉ lệ đúng toàn cục | 0,500 | −0,124 [−0,345; +0,140] |
| M1 chỉ độ khó câu (không cá nhân hoá) | 0,649 | +0,033 [−0,066; +0,234] |
| M2 tỉ lệ đúng của learner | 0,646 | +0,018 [−0,158; +0,250] |
| M3 EWMA theo dạng (Engine B) | 0,647 | +0,009 [−0,172; +0,259] |
| **M4 Elo production** | **0,634** | — |
| M5 hồi quy logistic kiểu PFA | 0,723 | **+0,109 [+0,001; +0,303]** |
| M6 Decision Tree | 0,716 | +0,110 [−0,032; +0,377] |
| M7 Naive Bayes | 0,694 | +0,066 [−0,025; +0,234] |

Qua **9 lần chạy** (3 kịch bản × 3 mốc cắt):

- **Elo production không vượt được baseline không cá nhân hoá một cách nhất quán.** Ở mốc 0,6, Elo hơn M0 (ΔAUC +0,185, CI không chứa 0). Nhưng ở mốc 0,8, AUC của Elo là 0,452, dưới mức ngẫu nhiên.
- **Hồi quy logistic (M5) tốt hơn Elo ở cả 9/9 lần chạy.** CI của ΔAUC nằm hoàn toàn trên 0 ở 7/9 lần.
- Ablation: bỏ độ khó câu (A-noDiff) làm AUC giảm từ 0,634 xuống 0,572. Đây là dấu hiệu độ khó có đóng góp, nhưng CI vẫn chứa 0. Bỏ nới K theo thời gian nghỉ không đổi kết quả, vì dữ liệu không có quãng nghỉ > 14 ngày.

**Diễn giải trung thực:**
1. Với dữ liệu hiện có, **chưa có bằng chứng** Elo dự đoán tốt hơn mô hình đơn giản.
2. Tập test 2–6 learner quá nhỏ, nên kết luận theo hướng nào cũng không vững.
3. Phát hiện có giá trị: một mô hình **được ước lượng từ dữ liệu** (logistic, cùng thông tin đầu vào) liên tục tốt hơn Elo có **tham số chọn tay**. Điều này ủng hộ việc hiệu chỉnh tham số khi có dữ liệu, thay vì thay bằng mô hình phức tạp. Điều này cũng khớp với "giá trị khởi đầu, hiệu chỉnh khi có dữ liệu thật" ghi trong `journey_constants.py`.

## 3. Kiểm chứng kỹ thuật bằng mô phỏng (SIMULATED, không phải bằng chứng hiệu quả)

**3.1 Pipeline đúng.** Trên 60 learner ảo sinh theo Rasch, kết quả đúng như lý thuyết dự đoán:
- ORACLE 0,814 > Elo 0,770 ≈ logistic 0,767 > EWMA 0,699 > chỉ độ khó 0,660 > M0 0,500;
- Elo hơn mọi mô hình không cá nhân hoá, CI không chứa 0.

Vậy kết quả yếu trên dữ liệu thật **không do lỗi pipeline**, mà do dữ liệu ít hoặc không khớp giả định mô hình.

**3.2 Tìm đúng dạng câu yếu nhất** (4 dạng, ngẫu nhiên đúng 25%):

| Số câu mỗi dạng | Elo production | Tỉ lệ đúng thô |
|---|---|---|
| 3 | 42% | 40% |
| **6 (ngưỡng hiện tại)** | **57%** | 52% |
| 10 | 63% | 59% |
| 20 | 68% | 66% |
| 40 | 78% | 76% |

Ngay trong điều kiện lý tưởng, với ngưỡng 6 câu hệ thống chỉ đúng khoảng 57%. Elo chỉ nhỉnh hơn tỉ lệ thô khoảng 2–5 điểm. Vì vậy khi bảo vệ **không nên** nói "6 câu là đủ để kết luận". Nên nói: "6 câu là ngưỡng tối thiểu. Độ chắc chắn tăng theo số câu, và hệ thống hiển thị số câu để người học biết mức tin cậy."

## 4. Kế hoạch đến 26/12 (9 ngày)

| Ngày | Việc | Người làm |
|---|---|---|
| 17–18/12 | ✅ Kiểm kê, Tầng 1a, mô phỏng. Tiếp theo: dựng bộ **20 kịch bản mù** cho người đánh giá | Claude |
| 19–21/12 | Người đánh giá (IELTS 8.0) chấm 20 kịch bản × 3 danh sách mù, khoảng 2 giờ | người đánh giá |
| 23/12 | Chấm lại 5 kịch bản (đo độ ổn định của chính người chấm, intra-rater) | người đánh giá |
| 23–24/12 | Phân tích Tầng 2 rút gọn; cập nhật 08 và slide | Claude + bạn |
| 25/12 | Tập trả lời phản biện | bạn |

**Tầng 2 rút gọn, vì chỉ có 1 người đánh giá:**
- Không đo được độ tin cậy giữa nhiều người (ICC, κ). Thay bằng độ ổn định khi chính người đó chấm lại (intra-rater), và ghi rõ đây là giới hạn.
- Gọi đúng tên: "người đánh giá có trình độ IELTS 8.0", không gọi là "chuyên gia".
- 20 kịch bản không đủ power cho Wilcoxon với dz = 0,5 (cần khoảng 33). Kết quả sẽ báo cáo bằng thống kê mô tả và effect size, không tuyên bố có ý nghĩa thống kê.

**Bảng log đề xuất:** **không triển khai trước 26/12.** Lý do:
1. Không kịp tích luỹ dữ liệu có ý nghĩa.
2. Deploy production sát ngày bảo vệ là rủi ro.

Trình bày bảng log trong slide như **bước tiếp theo đã thiết kế xong** (07 §3). Triển khai sau buổi phản biện.

## 5. Thông điệp bảo vệ đã điều chỉnh

"Nhóm đã xây dựng framework đánh giá và **chạy thật** trên dữ liệu hiện có. Có ba kết quả.

1. Pipeline đánh giá đã được kiểm chứng đúng bằng mô phỏng.
2. Trên dữ liệu thật hiện tại (10 learner, chủ yếu là người thử nghiệm), **chưa có bằng chứng** mô hình Elo tốt hơn baseline. Ngược lại, hồi quy logistic ước lượng từ dữ liệu cho kết quả tốt hơn Elo có tham số chọn tay.
3. Dữ liệu chưa đủ để chứng minh hiệu quả với người học thật. Nhóm đã tính cỡ mẫu cần thiết và thiết kế sẵn cơ chế thu dữ liệu.

Nhóm báo cáo đúng kết quả này thay vì chỉ trình bày phần có lợi."

Đây là lập trường **mạnh hơn** so với không có số liệu: nó cho thấy phương pháp đánh giá hoạt động thật, phát hiện được vấn đề thật (tham số chưa hiệu chỉnh), và nhóm tôn trọng bằng chứng.

## 6. Câu hỏi còn mở

1. 19 tài khoản "không giống test" có phải người dùng thật ngoài nhóm không? Nếu bạn biết, cho tôi danh sách nhóm (không cần email) để phân tích lại.
2. Người đánh giá IELTS 8.0 có rảnh khoảng 2 giờ trong 19–21/12 và khoảng 30 phút ngày 23/12 không?
3. Có muốn thử thay Elo bằng hồi quy logistic trong production không? **Khuyến nghị: không, trước 26/12.** Dữ liệu quá ít để chắc chắn. Chỉ nêu là hướng cải tiến có bằng chứng sơ bộ.
