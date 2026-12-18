# Báo cáo build bộ 25 kịch bản đánh giá mù (Vignette Rater Packet)

## 1. Kiểm tra danh mục đề thật (DB `status='published'`)

- Số lượng theo `(skill:allowed_mode)`: `{'listening:mock': 5, 'listening:practice': 5, 'reading:mock': 5, 'reading:practice': 4, 'speaking:mock': 5, 'speaking:practice': 21, 'writing:mock': 5, 'writing:practice': 22}`
- Sai lệch so với kỳ vọng: `Không có (khớp 100%)`

## 2. Bảng kiểm tra 20 kịch bản chính (V01–V20)

| V-id | Ý đồ | Ưu tiên A | Ưu tiên B | Ưu tiên B1 | Điểm yếu A | Điểm yếu B | Số mục (A/B/B1) | Jaccard(A,B) | Khớp ý đồ? |
|---|---|---|---|---|---|---|---|---|---|
| V01 | Người mới hoàn toàn | listening | listening | listening/reading/writing | — | listening | 3/3/3 | 0.50 | Có |
| V02 | Thiếu kỹ năng, nên chẩn đoán | reading | reading | listening/reading/writing | — | reading | 3/3/3 | 0.50 | Có |
| V03 | Đúng kỹ năng và đúng dạng yếu | reading | reading | listening/writing | true_false_not_given | True False Not Given | 3/3/3 | 0.00 | Có |
| V04 | Gần thi thì phải có Mock | reading | reading | listening/writing | true_false_not_given | True False Not Given | 3/3/3 | 0.20 | Có |
| V05 | Listening yếu completion | listening | listening | writing/listening/reading | completion | Completion | 3/3/3 | 0.00 | Có |
| V06 | Writing yếu CC / Task 2 | writing | writing | listening/reading/writing | CC | CC | 3/3/3 | 0.00 | Có |
| V07 | Speaking yếu phát âm | speaking | speaking | listening/reading/writing | P | P | 3/3/3 | 0.00 | Có |
| V08 | Hoà khoảng cách thì chọn band thấp hơn | writing | writing | listening/writing | TR | TR | 3/3/3 | 0.00 | Có |
| V09 | Đã đạt mục tiêu | reading | reading | listening/reading/writing | multiple_choice | Completion | 3/3/3 | 0.00 | Có |
| V10 | Trình độ cao | reading | reading | listening/writing | matching | Matching | 3/3/3 | 0.00 | Có |
| V11 | Trình độ thấp | listening | listening | writing/listening/reading | multiple_choice | Multiple Choice | 3/3/3 | 0.00 | Có |
| V12 | Dưới ngưỡng 6 câu | reading | reading | listening/writing | matching | True False Not Given | 3/3/3 | 0.00 | Có |
| V13 | Phong độ đang giảm | reading | reading | listening/writing | true_false_not_given | True False Not Given | 3/3/3 | 0.00 | Có |
| V14 | Đã tiến bộ, đừng gợi ý dạng cũ | reading | reading | listening/writing | matching | Matching | 3/3/3 | 0.00 | Có |
| V15 | Hết đề mới | reading | reading | listening/writing | true_false_not_given | True False Not Given | 3/3/3 | 0.00 | Có |
| V16 | Dữ liệu giàu, xa ngày thi | listening | listening | reading/writing | matching | Matching | 3/3/3 | 0.00 | Có |
| V17 | Writing Task 1 | writing | writing | listening/reading/writing | TA | TA | 3/3/3 | 0.00 | Có |
| V18 | Speaking sát ngày thi | speaking | speaking | listening/reading/writing | FC | FC | 3/3/3 | 0.20 | Có |
| V19 | Độ khó câu có ý nghĩa | reading | reading | listening/writing | true_false_not_given | Matching | 3/3/3 | 0.00 | Có |
| V20 | Hoà hoàn toàn, xa ngày thi | listening | listening | writing/listening/reading | multiple_choice | Completion | 3/3/3 | 0.00 | Có |

**Số danh sách khác nhau trên 20 kịch bản chính:** Engine A: **18/20** | Engine B: **12/20** | B1: **4/20**

## 3. Quan sát định dạng có thể lộ phương pháp

- Một phương pháp thường gợi ý theo **từng phần đề** (`Phần 1/2/3`, 10–14 câu hoặc từng task Writing) khi kỹ năng ưu tiên đã có band và có điểm yếu, đồng thời đặt `Thi thử ngẫu nhiên` ở **vị trí #1** khi còn ≤ 14 ngày tới kỳ thi.
- Một phương pháp luôn gợi ý **cả đề** cho các bài luyện tập và thường đặt `Thi thử ngẫu nhiên` ở **vị trí #3** (lấp đầy cả 3 vị trí kể cả khi kho đề L/R có chế độ mock riêng).
- Một phương pháp (giáo trình tuyến tính không cá nhân hoá) ghép **nhiều kỹ năng xen kẽ** (`L → R → W → S`) theo vòng và chỉ gợi ý **cả đề** theo thứ tự cố định còn lại.
- Các khác biệt hình thức này là đặc trưng cấu trúc thật của từng phương pháp và được ghi nhận như giới hạn của thiết kế đánh giá mù; báo cáo không kết luận phương pháp nào tốt hơn.

_Ghi chú: cột 'Khớp ý đồ?' chỉ là kiểm tra thô theo kỹ năng ưu tiên/điều kiện kịch bản; chất lượng đề xuất do người đánh giá độc lập chấm._
