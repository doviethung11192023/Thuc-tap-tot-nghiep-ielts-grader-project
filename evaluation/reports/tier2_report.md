# Báo cáo Phân tích Đánh giá Mù Tầng 2 (Vignette Rater Study)

## 1. Thông tin chạy
- **Thời gian chạy:** `2026-12-18T22:10:47+07:00`
- **Git commit:** `4a21ea5`
- **SHA-256 Round 1:** `9e8b34e567c88c992e0635c876e4d15c2eb4e276e6b66ada7b5b3e99820809d2`
- **SHA-256 Round 2:** `957c25ed545556c34ae9c4c8dc63720c5aefdbc8a3c0fec224ce1d10b91ee498`

## 2. Mô tả

| Phương pháp | Tiêu chí | Mean | Median | SD | Min | Max |
|---|---|---|---|---|---|---|
| Engine A | relevance | 3.95 | 4.00 | 0.94 | 2.00 | 5.00 |
| Engine A | personalization | 2.60 | 2.50 | 1.05 | 1.00 | 4.00 |
| Engine A | progression | 2.45 | 2.00 | 0.94 | 2.00 | 5.00 |
| Engine A | completeness | 2.35 | 2.00 | 0.81 | 1.00 | 4.00 |
| Engine A | feasibility | 4.90 | 5.00 | 0.31 | 4.00 | 5.00 |
| Engine A | goal_alignment | 2.85 | 3.00 | 0.88 | 1.00 | 4.00 |
| Engine A | composite | 3.18 | 3.17 | 0.61 | 2.00 | 4.17 |
| Engine B | relevance | 4.10 | 4.00 | 0.91 | 2.00 | 5.00 |
| Engine B | personalization | 3.35 | 4.00 | 0.88 | 1.00 | 4.00 |
| Engine B | progression | 3.85 | 4.00 | 0.81 | 3.00 | 5.00 |
| Engine B | completeness | 3.70 | 4.00 | 0.66 | 2.00 | 4.00 |
| Engine B | feasibility | 3.95 | 4.00 | 0.83 | 2.00 | 5.00 |
| Engine B | goal_alignment | 3.40 | 4.00 | 0.82 | 2.00 | 4.00 |
| Engine B | composite | 3.73 | 3.83 | 0.54 | 2.50 | 4.50 |
| B1 mặc định | relevance | 2.30 | 2.00 | 1.03 | 1.00 | 5.00 |
| B1 mặc định | personalization | 1.60 | 1.00 | 0.82 | 1.00 | 4.00 |
| B1 mặc định | progression | 3.10 | 3.00 | 0.55 | 2.00 | 4.00 |
| B1 mặc định | completeness | 2.20 | 2.00 | 1.06 | 1.00 | 4.00 |
| B1 mặc định | feasibility | 4.00 | 4.00 | 0.46 | 3.00 | 5.00 |
| B1 mặc định | goal_alignment | 2.05 | 2.00 | 1.15 | 1.00 | 4.00 |
| B1 mặc định | composite | 2.54 | 2.33 | 0.76 | 1.50 | 4.33 |

## 3. So sánh chính (trên composite, N = 20 kịch bản chính)
- **Friedman test:** χ² = `17.200`, p = `0.0002`, Kendall's W = `0.430`.

| Cặp | W stat | p gốc | p (Holm) | rank-biserial r | Hiệu TB | Bootstrap 95% CI |
|---|---|---|---|---|---|---|
| Engine A vs B1 | 48.50 | 0.0347 | 0.0347 | +0.538 | +0.642 | [+0.100, +1.117] |
| Engine B vs B1 | 15.50 | 0.0008 | 0.0025 | +0.852 | +1.183 | [+0.683, +1.625] |
| Engine A vs Engine B | 32.00 | 0.0063 | 0.0127 | -0.695 | -0.542 | [-0.825, -0.258] |

## 4. Phụ (phân tích phụ từng tiêu chí — hiệu chỉnh Holm trên cả 18 kiểm định)

| Tiêu chí | Cặp | W stat | p gốc | p (Holm-18) | rank-biserial r |
|---|---|---|---|---|---|
| relevance | Engine A vs B1 | 31.50 | 0.0047 | 0.0474 | +0.700 |
| relevance | Engine B vs B1 | 18.00 | 0.0010 | 0.0135 | +0.829 |
| relevance | Engine A vs Engine B | 78.00 | 0.5173 | 1.0000 | -0.200 |
| personalization | Engine A vs B1 | 39.00 | 0.0146 | 0.0876 | +0.637 |
| personalization | Engine B vs B1 | 9.00 | 0.0004 | 0.0054 | +0.942 |
| personalization | Engine A vs Engine B | 23.00 | 0.0059 | 0.0528 | -0.790 |
| progression | Engine A vs B1 | 45.50 | 0.0203 | 0.1013 | -0.563 |
| progression | Engine B vs B1 | 23.00 | 0.0086 | 0.0692 | +0.802 |
| progression | Engine A vs Engine B | 20.00 | 0.0013 | 0.0165 | -0.810 |
| completeness | Engine A vs B1 | 66.50 | 0.4257 | 1.0000 | +0.115 |
| completeness | Engine B vs B1 | 23.00 | 0.0019 | 0.0225 | +0.789 |
| completeness | Engine A vs Engine B | 0.00 | 0.0001 | 0.0010 | -1.000 |
| feasibility | Engine A vs B1 | 0.00 | 0.0000 | 0.0009 | +1.000 |
| feasibility | Engine B vs B1 | 52.00 | 0.5498 | 1.0000 | -0.111 |
| feasibility | Engine A vs Engine B | 0.00 | 0.0003 | 0.0045 | +1.000 |
| goal_alignment | Engine A vs B1 | 47.00 | 0.0376 | 0.1503 | +0.503 |
| goal_alignment | Engine B vs B1 | 26.50 | 0.0036 | 0.0391 | +0.760 |
| goal_alignment | Engine A vs Engine B | 26.00 | 0.0111 | 0.0776 | -0.736 |

## 5. Lựa chọn tốt nhất (kiểm định nhị thức so với p = 1/3)

| Phương pháp | Số lần chọn | Tỉ lệ | Wilson 95% CI | p (vs 1/3) |
|---|---|---|---|---|
| Engine A | 5/20 | 25.0% | [11.2%, 46.9%] | 0.4878 |
| Engine B | 12/20 | 60.0% | [38.7%, 78.1%] | 0.0163 |
| B1 mặc định | 3/20 | 15.0% | [5.2%, 36.0%] | 0.0981 |

## 6. Theo nhóm (chỉ mô tả, không kiểm định)

| Nhóm tình huống | Số kịch bản | Mean Engine A | Mean Engine B | Mean B1 mặc định |
|---|---|---|---|---|
| Sắp thi | 2 | 3.25 | 3.67 | 1.58 |
| Ít dữ liệu hoặc chưa có band | 3 | 2.56 | 3.06 | 3.22 |
| Writing/Speaking | 5 | 2.97 | 4.23 | 2.10 |
| Listening/Reading | 15 | 3.26 | 3.56 | 2.69 |
| Dạng yếu thay đổi theo thời gian | 2 | 3.00 | 3.67 | 2.42 |
| Độ khó câu | 1 | 3.50 | 4.17 | 2.33 |

## 7. Bảng từng kịch bản

| V-id | Ý đồ | Composite A | Composite B | Composite B1 | Được chọn | Ghi chú người chấm |
|---|---|---|---|---|---|---|
| V01 | Người mới hoàn toàn | 2.17 | 2.50 | 3.67 | B1 mặc định | Đa dạng loại bài và kĩ năng trong bối cảnh chưa có dữ liệu của người dùng, giúp thu thập đủ dữ liệu cần thiết. Khả thi về lâu dài. Điểm trừ là quá nặng ở thời gian đầu. |
| V02 | Thiếu kỹ năng, nên chẩn đoán | 2.17 | 2.50 | 3.83 | B1 mặc định | Đa dạng loại bài và kĩ năng trong bối cảnh chưa có nhiều dữ liệu của người dùng, giúp thu thập đủ dữ liệu cần thiết. Khả thi về lâu dài. Điểm trừ là quá nặng ở thời gian đầu và lại bắt học viên làm full test nghe 1 lần nữa |
| V03 | Đúng kỹ năng và đúng dạng yếu | 3.83 | 3.67 | 2.17 | Engine A | Người học đã có trình độ nên đều khả thi. X có đánh đúng điểm yếu reading, nhưng cần thêm listening vì người học có điểm yếu ở dạng này. Hạn chế đc việc bắt ng học phải thi thử sớm, nhưng nên giảm số lượng câu. |
| V04 | Gần thi thì phải có Mock | 3.33 | 3.17 | 1.67 | Engine A | Chạm đúng điểm yếu của người học là Reading. Không quá nhiều câu hỏi giúp người học không bị quá tải. Còn thiếu điểm yếu listening. Writing k cần thiết vì người học đã có kĩ năng gần đủ mức yêu cầu. Tuy nhiên thời gian còn lại quá ít nên có thể hiệu quả sẽ không đạt kì vọng. |
| V05 | Listening yếu completion | 3.67 | 4.00 | 2.50 | Engine B | Chạm đúng điểm yếu nhất là listening, k lặp đề vừa làm, đủ cả 2 dạng bài cần luyện và có thi thử cuối. Khả thi về thời gian nhưng làm full bài liên tục sẽ hơi nặng, còn thiếu speaking đang giảm. X nhẹ hơn nhưng bị lặp đề cũ và thiếu thi thử. |
| V06 | Writing yếu CC / Task 2 | 2.83 | 4.17 | 2.33 | Engine B | Chạm đúng điểm yếu duy nhất là writing, các kĩ năng khác đã đạt mục tiêu. Y k lặp đề cũ, đủ cả Task 1, Task 2 và có thi thử cuối. Điểm trừ là chưa tập trung riêng vào coherence đang thấp và thời gian còn khá gấp (30 ngày). |
| V07 | Speaking yếu phát âm | 3.17 | 4.50 | 2.00 | Engine B | Chạm đúng điểm yếu nhất là speaking, k lặp đề vừa làm và có thi thử cuối. Thời gian còn nhiều nên rất khả thi. Điểm trừ là chưa luyện riêng phát âm đang thấp và chưa đề cập tới listening gần đây hơi tụt. |
| V08 | Hoà khoảng cách thì chọn band thấp hơn | 2.83 | 4.17 | 2.50 | Engine B | Chạm đúng điểm yếu lớn và đang giảm là writing, k lặp đề vừa làm, đủ cả Task 1, Task 2 và có thi thử cuối. Khả thi về thời gian. Điểm trừ là bỏ sót reading cũng chưa đạt mục tiêu và chưa có thi thử. |
| V09 | Đã đạt mục tiêu | 4.17 | 3.83 | 3.50 | Engine A | Người học đã đạt mục tiêu nên đều khả thi, nhưng bài reading gần nhất hơi tụt. X chia nhỏ đúng thứ tự phần giúp hạn chế việc làm full bài và có chạm dạng điền từ hơi yếu. Điểm trừ là thiếu thi thử và chưa nhắc tới speaking đang giảm. |
| V10 | Trình độ cao | 4.17 | 3.67 | 1.67 | Engine A | Chạm đúng điểm yếu duy nhất là reading, đánh đúng dạng matching và k lặp đề vừa làm. Chia nhỏ câu với thứ tự hợp lý giúp ng học k bị quá tải, hạn chế việc làm full bài. Điểm trừ là thiếu bài thi thử để kiểm chứng mục tiêu band cao. |
| V11 | Trình độ thấp | 3.67 | 3.33 | 3.00 | Engine A | Chạm đúng điểm yếu nhất là listening và đúng dạng multiple choice cần luyện. Chia nhỏ từng phần giúp giảm tải cho ng học band thấp, hạn chế đc việc bắt thi thử sớm. Điểm trừ là vẫn lặp đề cũ, ngược thứ tự và thiếu các kĩ năng yếu khác. |
| V12 | Dưới ngưỡng 6 câu | 3.33 | 4.17 | 2.17 | Engine B | Chạm đúng điểm yếu nhất là reading, k lặp đề vừa làm, phủ đủ cả dạng matching, T/F/NG lẫn thi thử cuối. Khả thi về thời gian nhưng làm full bài liên tiếp hơi nặng lúc đầu. Điểm trừ là chưa đề cập tới listening gần đây hơi tụt. |
| V13 | Phong độ đang giảm | 3.00 | 3.67 | 2.50 | Engine B | Chạm đúng điểm yếu nhất là reading, đúng dạng T/F/NG và có bổ sung thi thử cuối sau khi đã luyện nhiều bài. Khả thi về thời gian. Điểm trừ là vẫn lặp đề reading cũ và chưa nhắc tới writing đang giảm hay listening hơi tụt. |
| V14 | Đã tiến bộ, đừng gợi ý dạng cũ | 3.00 | 3.67 | 2.33 | Engine B | Chạm đúng điểm yếu nhất là reading, đánh đúng cả dạng matching lẫn T/F/NG và có thi thử cuối sau nhiều bài luyện. Khả thi về thời gian. Điểm trừ là vẫn lặp lại đề cũ và chưa thêm listening gần đây hơi tụt. |
| V15 | Hết đề mới | 3.17 | 3.33 | 2.50 | Engine B | Các lựa chọn đều bị trùng bài do ng học làm gần hết đề reading. Z ổn hơn vì đánh đúng dạng T/F/NG đang yếu, cho làm lại đề vừa tụt và có bài thi thử đầu tiên. Điểm trừ là làm full bài liên tiếp hơi nặng và bỏ qua writing, speaking đang giảm. |
| V16 | Dữ liệu giàu, xa ngày thi | 3.67 | 3.83 | 2.17 | Engine B | Chạm đúng điểm yếu nhất là listening, đúng dạng matching và có thêm thi thử cuối vì ng học chưa thi thử lần nào. Thời gian còn rất dài nên rất khả thi. Điểm trừ là vẫn lặp lại đề cũ và chưa nhắc tới writing đang giảm. |
| V17 | Writing Task 1 | 2.83 | 4.17 | 2.17 | Engine B | Chạm đúng điểm yếu lớn và đang giảm là writing, k lặp đề vừa làm, đủ cả Task 1, Task 2 và có thi thử cuối. Điểm trừ là còn thiếu speaking đang giảm. Tuy nhiên thời gian còn lại quá ít nên có thể hiệu quả sẽ không đạt kì vọng. |
| V18 | Speaking sát ngày thi | 3.17 | 4.17 | 1.50 | Engine B | Chạm đúng điểm yếu duy nhất là speaking, k lặp đề cũ và xếp luyện tập trước rồi mới thi thử cuối, hợp lý hơn Y. Tuy nhiên thời gian còn lại quá ít (5 ngày) nên có thể hiệu quả sẽ không đạt kì vọng, khó kéo kịp fluency đang quá thấp. |
| V19 | Độ khó câu có ý nghĩa | 3.50 | 4.17 | 2.33 | Engine B | Chạm đúng điểm yếu nhất là reading, k lặp đề vừa làm, đánh đúng cả 2 dạng matching và T/F/NG kèm thi thử cuối. Thời gian còn đủ dài nên khả thi, nhưng làm full bài liên tiếp sẽ hơi nặng lúc đầu. Z nhẹ hơn nhưng ngược thứ tự và thiếu thi thử. |
| V20 | Hoà hoàn toàn, xa ngày thi | 2.00 | 3.83 | 4.33 | B1 mặc định | Đa dạng loại bài và kĩ năng trong bối cảnh cả 4 kĩ năng đều chưa đạt mục tiêu, thời gian còn dài nên khả thi về lâu dài. Y k lặp đề cũ, chạm đc writing đang giảm cùng các dạng yếu ở listening, reading. Điểm trừ là hơi nặng lúc đầu, thiếu speaking và chưa có thi thử. |

## 8. Độ ổn định (chấm lại vòng 2)

- **ICC(A,1) trên 15 composite:** `0.996` (95% CI: `[0.989, 1.000]` — mức **rất tốt** theo Koo & Li 2016).
- **ICC(A,1) trên 90 điểm tiêu chí:** `0.989` (95% CI: `[0.974, 1.000]` — mức **rất tốt** theo Koo & Li 2016).
- **Trùng khớp tuyệt đối (điểm tiêu chí):** `96.7%` | **Lệch ≤ 1 điểm:** `100.0%`.
- **Giữ nguyên lựa chọn tốt nhất:** `5/5` kịch bản.
- **Lưu ý:** vòng 2 chấm lại trong cùng ngày với vòng 1 (cách khoảng 8 giờ), nhãn X/Y/Z đã xáo lại; khoảng cách ngắn nên ICC có thể bị thổi phồng do trí nhớ — đọc là cận trên của độ nhất quán intra-rater.

## 9. Định tính (nguyên văn ghi chú theo phương pháp được chọn tốt nhất)

### Engine A
- **V03:** Người học đã có trình độ nên đều khả thi. X có đánh đúng điểm yếu reading, nhưng cần thêm listening vì người học có điểm yếu ở dạng này. Hạn chế đc việc bắt ng học phải thi thử sớm, nhưng nên giảm số lượng câu.
- **V04:** Chạm đúng điểm yếu của người học là Reading. Không quá nhiều câu hỏi giúp người học không bị quá tải. Còn thiếu điểm yếu listening. Writing k cần thiết vì người học đã có kĩ năng gần đủ mức yêu cầu. Tuy nhiên thời gian còn lại quá ít nên có thể hiệu quả sẽ không đạt kì vọng.
- **V09:** Người học đã đạt mục tiêu nên đều khả thi, nhưng bài reading gần nhất hơi tụt. X chia nhỏ đúng thứ tự phần giúp hạn chế việc làm full bài và có chạm dạng điền từ hơi yếu. Điểm trừ là thiếu thi thử và chưa nhắc tới speaking đang giảm.
- **V10:** Chạm đúng điểm yếu duy nhất là reading, đánh đúng dạng matching và k lặp đề vừa làm. Chia nhỏ câu với thứ tự hợp lý giúp ng học k bị quá tải, hạn chế việc làm full bài. Điểm trừ là thiếu bài thi thử để kiểm chứng mục tiêu band cao.
- **V11:** Chạm đúng điểm yếu nhất là listening và đúng dạng multiple choice cần luyện. Chia nhỏ từng phần giúp giảm tải cho ng học band thấp, hạn chế đc việc bắt thi thử sớm. Điểm trừ là vẫn lặp đề cũ, ngược thứ tự và thiếu các kĩ năng yếu khác.
### Engine B
- **V05:** Chạm đúng điểm yếu nhất là listening, k lặp đề vừa làm, đủ cả 2 dạng bài cần luyện và có thi thử cuối. Khả thi về thời gian nhưng làm full bài liên tục sẽ hơi nặng, còn thiếu speaking đang giảm. X nhẹ hơn nhưng bị lặp đề cũ và thiếu thi thử.
- **V06:** Chạm đúng điểm yếu duy nhất là writing, các kĩ năng khác đã đạt mục tiêu. Y k lặp đề cũ, đủ cả Task 1, Task 2 và có thi thử cuối. Điểm trừ là chưa tập trung riêng vào coherence đang thấp và thời gian còn khá gấp (30 ngày).
- **V07:** Chạm đúng điểm yếu nhất là speaking, k lặp đề vừa làm và có thi thử cuối. Thời gian còn nhiều nên rất khả thi. Điểm trừ là chưa luyện riêng phát âm đang thấp và chưa đề cập tới listening gần đây hơi tụt.
- **V08:** Chạm đúng điểm yếu lớn và đang giảm là writing, k lặp đề vừa làm, đủ cả Task 1, Task 2 và có thi thử cuối. Khả thi về thời gian. Điểm trừ là bỏ sót reading cũng chưa đạt mục tiêu và chưa có thi thử.
- **V12:** Chạm đúng điểm yếu nhất là reading, k lặp đề vừa làm, phủ đủ cả dạng matching, T/F/NG lẫn thi thử cuối. Khả thi về thời gian nhưng làm full bài liên tiếp hơi nặng lúc đầu. Điểm trừ là chưa đề cập tới listening gần đây hơi tụt.
- **V13:** Chạm đúng điểm yếu nhất là reading, đúng dạng T/F/NG và có bổ sung thi thử cuối sau khi đã luyện nhiều bài. Khả thi về thời gian. Điểm trừ là vẫn lặp đề reading cũ và chưa nhắc tới writing đang giảm hay listening hơi tụt.
- **V14:** Chạm đúng điểm yếu nhất là reading, đánh đúng cả dạng matching lẫn T/F/NG và có thi thử cuối sau nhiều bài luyện. Khả thi về thời gian. Điểm trừ là vẫn lặp lại đề cũ và chưa thêm listening gần đây hơi tụt.
- **V15:** Các lựa chọn đều bị trùng bài do ng học làm gần hết đề reading. Z ổn hơn vì đánh đúng dạng T/F/NG đang yếu, cho làm lại đề vừa tụt và có bài thi thử đầu tiên. Điểm trừ là làm full bài liên tiếp hơi nặng và bỏ qua writing, speaking đang giảm.
- **V16:** Chạm đúng điểm yếu nhất là listening, đúng dạng matching và có thêm thi thử cuối vì ng học chưa thi thử lần nào. Thời gian còn rất dài nên rất khả thi. Điểm trừ là vẫn lặp lại đề cũ và chưa nhắc tới writing đang giảm.
- **V17:** Chạm đúng điểm yếu lớn và đang giảm là writing, k lặp đề vừa làm, đủ cả Task 1, Task 2 và có thi thử cuối. Điểm trừ là còn thiếu speaking đang giảm. Tuy nhiên thời gian còn lại quá ít nên có thể hiệu quả sẽ không đạt kì vọng.
- **V18:** Chạm đúng điểm yếu duy nhất là speaking, k lặp đề cũ và xếp luyện tập trước rồi mới thi thử cuối, hợp lý hơn Y. Tuy nhiên thời gian còn lại quá ít (5 ngày) nên có thể hiệu quả sẽ không đạt kì vọng, khó kéo kịp fluency đang quá thấp.
- **V19:** Chạm đúng điểm yếu nhất là reading, k lặp đề vừa làm, đánh đúng cả 2 dạng matching và T/F/NG kèm thi thử cuối. Thời gian còn đủ dài nên khả thi, nhưng làm full bài liên tiếp sẽ hơi nặng lúc đầu. Z nhẹ hơn nhưng ngược thứ tự và thiếu thi thử.
### B1 mặc định
- **V01:** Đa dạng loại bài và kĩ năng trong bối cảnh chưa có dữ liệu của người dùng, giúp thu thập đủ dữ liệu cần thiết. Khả thi về lâu dài. Điểm trừ là quá nặng ở thời gian đầu.
- **V02:** Đa dạng loại bài và kĩ năng trong bối cảnh chưa có nhiều dữ liệu của người dùng, giúp thu thập đủ dữ liệu cần thiết. Khả thi về lâu dài. Điểm trừ là quá nặng ở thời gian đầu và lại bắt học viên làm full test nghe 1 lần nữa
- **V20:** Đa dạng loại bài và kĩ năng trong bối cảnh cả 4 kĩ năng đều chưa đạt mục tiêu, thời gian còn dài nên khả thi về lâu dài. Y k lặp đề cũ, chạm đc writing đang giảm cùng các dạng yếu ở listening, reading. Điểm trừ là hơi nặng lúc đầu, thiếu speaking và chưa có thi thử.

## 10. Giới hạn

- Chỉ có 1 người đánh giá (IELTS 8.0, không phải chuyên gia giảng dạy); không đo được độ đồng thuận giữa nhiều người chấm; đã đo độ nhất quán của chính người chấm (intra-rater) nhưng chấm lại trong cùng ngày.
- 20 kịch bản là hồ sơ **giả định** (vignette), không phải người học thật; kết quả đánh giá mức hợp lý của gợi ý, **không** đánh giá hiệu quả học tập.
- Cỡ mẫu 20 không đủ power để khẳng định khác biệt cỡ trung bình (cần khoảng 33 kịch bản cho dz = 0,5); ưu tiên đọc effect size và khoảng tin cậy.
- Định dạng gợi ý (theo phần đề hay cả đề, vị trí bài thi thử, trộn kỹ năng) có thể giúp người chấm đoán được phương pháp; tính mù không tuyệt đối.
- Packet không có thông tin độ khó đề (hệ thống chưa có độ khó hiệu chỉnh), nên không đánh giá tiêu chí độ khó.
