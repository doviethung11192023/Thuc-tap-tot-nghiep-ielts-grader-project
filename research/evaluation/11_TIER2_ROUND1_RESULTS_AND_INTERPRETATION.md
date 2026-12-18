# 11. Kết quả Tầng 2, vòng 1: Đánh giá mù bởi người chấm IELTS 8.0

> Số liệu lấy từ `evaluation/reports/tier2_report.md`, chạy ngày 2026-12-18 13:52 (+07), commit `4a21ea5`.
> File gốc người chấm nộp: `research/expert/evaluation/round1_filled.xlsx`, giữ nguyên. Bản đưa vào phân tích: `evaluation/data/expert/round1_filled.xlsx`, chỉ bỏ một dòng tiêu đề tiếng Việt người chấm tự thêm ở dòng 2, không đổi điểm nào. Vòng 2 (độ ổn định) đã có: xem §8.

## 1. Chất lượng dữ liệu

- Đủ 25 hồ sơ × 3 danh sách × 6 tiêu chí; mọi điểm nằm trong khoảng 1–5; mỗi hồ sơ có đúng 1 lựa chọn tốt nhất. Phân tích dùng 20 hồ sơ chính.
- **Lựa chọn tốt nhất luôn trùng danh sách có điểm trung bình cao nhất (20/20).** Điểm và lựa chọn nhất quán với nhau.
- Ghi chú của người chấm nhắc đúng nhãn đã chọn (ví dụ "Z ổn hơn", "hợp lý hơn Y"), nên không có dấu hiệu điền nhầm dòng.
- Kiểm tra thao tác (manipulation check): B1 là giáo trình chung nên phải bị chấm "Cá nhân hoá" thấp. Kết quả đúng như vậy: B1 trung bình 1,60, so với Engine B 3,35 (r = +0,94) và Engine A 2,60.

## 2. Kết quả chính (composite = trung bình 6 tiêu chí; N = 20)

| Phương pháp | Composite TB | Được chọn tốt nhất |
|---|---|---|
| Engine B (Lộ trình cá nhân) | **3,73** | **12/20 (60%)**, Wilson CI [39%, 78%], p = 0,016 so với mức ngẫu nhiên 1/3 |
| Engine A (Bước tiếp theo) | 3,18 | 5/20 (25%) |
| B1 (giáo trình chung) | 2,54 | 3/20 (15%) |

- **Friedman:** χ² = 17,2, p = 0,0002, Kendall's W = 0,43.

| Cặp | Hiệu TB [CI 95% bootstrap] | p sau Holm | rank-biserial r |
|---|---|---|---|
| B − B1 | +1,18 [+0,68; +1,63] | 0,0025 | +0,85 |
| A − B1 | +0,64 [+0,10; +1,12] | 0,035 | +0,54 |
| A − B | −0,54 [−0,83; −0,26] | 0,013 | −0,70 |

**Cách nói đúng:** theo một người đánh giá có IELTS 8.0, chấm mù trên 20 hồ sơ giả định, cả hai engine cá nhân hoá đều được chấm cao hơn giáo trình chung. Engine B được chấm cao hơn Engine A.

## 3. Hồ sơ theo tiêu chí: hai engine khác nhau ở đâu

| Tiêu chí | A | B | B1 |
|---|---|---|---|
| Phù hợp | 3,95 | 4,10 | 2,30 |
| Cá nhân hoá | 2,60 | 3,35 | 1,60 |
| Trình tự | 2,45 | **3,85** | 3,10 |
| Đầy đủ | 2,35 | **3,70** | 2,20 |
| Khả thi | **4,90** | 3,95 | 4,00 |
| Hướng mục tiêu | 2,85 | 3,40 | 2,05 |

**Nhận định:**
- A và B **chọn cùng kỹ năng ưu tiên ở 20/20 hồ sơ** (theo báo cáo build packet), và điểm "Phù hợp" gần bằng nhau (3,95 so với 4,10). Vậy khác biệt **không nằm ở việc chẩn đoán kỹ năng yếu**, mà nằm ở **cách đóng gói danh sách**.
- Các số liệu đối chiếu trực tiếp từ `vignettes_full.json`:

| Đặc điểm danh sách | Engine A | Engine B | B1 |
|---|---|---|---|
| Có bài thi thử (Mock) | 2/20 hồ sơ (chỉ khi còn ≤ 14 ngày) | 20/20 (luôn ở vị trí 3) | 0/20 |
| Mục là một phần đề | 47/60 | 0/60 | 0/60 |
| Mục là đề người học đã từng làm | 49/60 (46 mục làm từ ≥ 14 ngày trước) | 16/60 | 0/60 |

- **A thắng ở tiêu chí Khả thi** (r = +1,0 khi so với cả B lẫn B1). Người chấm khen việc "chia nhỏ từng phần giúp không quá tải".
- **A thua ở Đầy đủ** (A < B ở mọi hồ sơ có khác biệt, r = −1,0) **và Trình tự** (r = −0,81). Ghi chú lặp đi lặp lại: "thiếu thi thử", "lặp đề cũ", "ngược thứ tự phần".
- **Theo code production:** A cố ý cho phép làm lại đề đã làm hơn 14 ngày trước (`suggestion_picker.pick`, FR-015). Kho đề practice nhỏ (Listening 5 đề, Reading 4 đề), nên phần lớn gợi ý của A rơi vào đề cũ. Người chấm coi đây là điểm trừ.

## 4. Theo nhóm tình huống (chỉ mô tả)

| Nhóm | A | B | B1 | Đọc |
|---|---|---|---|---|
| Writing/Speaking (5) | 2,97 | **4,23** | 2,10 | Khoảng cách A–B lớn nhất. A gợi ý 3 phần cùng một task (V06) hoặc 3 đề Speaking không có thi thử (V07); người chấm muốn có đủ Task 1, Task 2 và thi thử |
| Ít dữ liệu / chưa có band (V01, V02, V12) | 2,56 | 3,06 | **3,22** | Ở V01 và V02, **B1 được chọn**: người chấm khen "đa dạng kỹ năng giúp thu thập dữ liệu" |
| Hoà hoàn toàn (V20) | 2,00 | 3,83 | **4,33** | B1 được chọn vì 4 kỹ năng cùng chưa đạt mục tiêu |
| Sắp thi (V04, V18) | 3,25 | 3,67 | 1,58 | Cả hai engine đều hơn B1 rõ |
| Dưới ngưỡng 6 câu (V12) | 3,33 | **4,17** | 2,17 | Thiết kế "chưa kết luận yếu khi < 6 câu" của A **không** được thưởng. Người chấm không thấy logic ngưỡng, chỉ chấm theo độ phủ của danh sách |

**Phát hiện quan trọng:** khi người học **chưa có dữ liệu, hoặc mọi kỹ năng lệch đều nhau**, việc dồn hết 3 gợi ý vào một kỹ năng bị chấm thấp hơn một lộ trình chẩn đoán trải đều nhiều kỹ năng.

## 5. Các điểm trừ chung người chấm nêu cho cả hai engine

- Chỉ tập trung một kỹ năng, bỏ qua kỹ năng yếu thứ hai đang giảm (xuất hiện ở khoảng 12/20 ghi chú).
- Writing chưa nhắm riêng tiêu chí đang yếu (CC, GRA); Speaking chưa luyện riêng phát âm.
- Thời gian quá gấp (5 ngày) thì gợi ý nào cũng khó đạt mục tiêu. Đây là nhận xét về bối cảnh, không phải lỗi của engine.

## 6. Giới hạn bắt buộc nêu khi trình bày

1. Chỉ có **1 người chấm**, không phải chuyên gia giảng dạy. Độ nhất quán của chính người chấm đã đo ở vòng 2 nhưng chấm lại trong cùng ngày nên chỉ là cận trên (§8).
2. **Hồ sơ giả định:** kết quả đo mức hợp lý của gợi ý, **không** đo hiệu quả học tập.
3. **Tính mù không tuyệt đối:** định dạng (theo phần đề, Mock ở vị trí 3, trộn kỹ năng) có thể giúp đoán ra phương pháp. Lý do người chấm nêu trùng với các đặc điểm định dạng này. Vì vậy kết quả phản ánh **chất lượng đóng gói danh sách** nhiều hơn chất lượng mô hình người học.
4. N = 20 là nhỏ. Hiệu A−B1 có CI rộng ([+0,10; +1,12]) và p sau Holm là 0,035, nên kết quả này chỉ ở mức vừa đủ.
5. Kho đề practice nhỏ làm tăng tỉ lệ gợi ý lặp đề. Đây là đặc điểm dữ liệu, không phải đặc điểm thuật toán.

## 7. Hướng cải tiến rút ra (sau bảo vệ, KHÔNG sửa production trước 26/12)

Không sửa trước bảo vệ vì phiên bản đã được đánh giá phải giữ nguyên.

| # | Cải tiến | Engine | Căn cứ |
|---|---|---|---|
| 1 | Khởi động nguội: chưa có dữ liệu, hoặc các kỹ năng lệch đều nhau, thì gợi ý lộ trình chẩn đoán trải nhiều kỹ năng | A, B | V01, V02, V20 |
| 2 | Ưu tiên đề **chưa từng làm** trước, rồi mới đến đề đã làm hơn 14 ngày trước | A | 49/60 mục lặp; ghi chú "lặp đề cũ" |
| 3 | Sắp các phần đề theo thứ tự tăng dần | A | Trình tự 2,45; "ngược thứ tự" |
| 4 | Thêm thi thử theo chu kỳ (ví dụ chưa thi thử trong N ngày), không chỉ khi còn ≤ 14 ngày | A | Đầy đủ 2,35; "thiếu thi thử" |
| 5 | Writing: gợi ý đủ Task 1 + Task 2 thay vì 3 phần cùng một task | A | V06, V08, V17 |
| 6 | Dành 1 vị trí cho kỹ năng yếu thứ hai đang giảm | A, B | khoảng 12/20 ghi chú |
| 7 | Hợp nhất A và B về một mô hình người học | A, B | Cùng chọn kỹ năng; khác ở cách đóng gói |

Mỗi cải tiến phải được đánh giá lại bằng đúng quy trình này: packet mù mới, với cùng các kịch bản.

## 8. Vòng 2: chấm lại 5 hồ sơ (cập nhật 18/12/2026 22:00)

> File gốc: `research/expert/evaluation/round2_filled.xlsx` (giữ nguyên). Bản phân tích: `evaluation/data/expert/round2_filled.xlsx`, chép nguyên, không sửa (sha256 `957c25ed…`). Đúng template, không có dòng thừa. Packet đóng băng 7/7 khớp SHA-256.

| Chỉ số | Giá trị |
|---|---|
| ICC(A,1) trên 15 composite | **0,996** [0,989; 1,000] |
| ICC(A,1) trên 90 điểm tiêu chí | **0,989** [0,974; 1,000] |
| Trùng tuyệt đối điểm tiêu chí | 96,7% (87/90) |
| Lệch ≤ 1 điểm | 100% |
| Giữ lựa chọn tốt nhất | 5/5 (V10→A, V20→B1, V14→B, V05→B, V17→B) |

- 3 điểm lệch, mỗi điểm 1 đơn vị: V20 Engine B cá nhân hoá 4→3; V20 B1 khả thi 5→4; V05 Engine A bám mục tiêu 4→3. Không lệch nào đổi thứ hạng.
- Nhãn X/Y/Z đã xáo lại ở cả 5 hồ sơ, nhưng người chấm vẫn cho cùng điểm cho cùng phương pháp.
- Ghi chú vòng 2 được viết lại, không chép (độ giống 0,51–0,92), và có thêm chi tiết mới đọc từ packet ("60 ngày", "reading 7", "45 ngày", "20 ngày"). Điều này cho thấy người chấm có đọc lại hồ sơ.

**Cách đọc trung thực:**
- File vòng 1 lưu lúc 13:44, file vòng 2 lưu lúc 21:57 cùng ngày 18/12. Như vậy vòng 2 được chấm lại sau khoảng **8 giờ**, trong khi kế hoạch là cách khoảng 5 ngày. Người chấm có thể còn nhớ hồ sơ, nên ICC ở đây là **cận trên** của độ nhất quán ngắn hạn của chính người chấm (intra-rater).
- Con số này **không** chứng minh "độ tin cậy" của đánh giá và **không** thay thế được người chấm thứ hai (inter-rater).
- Trên slide **không** được làm tròn thành "1,00". Ghi 0,996 kèm cụm "cùng ngày, cận trên".
- Số liệu vòng 1 không đổi: composite B 3,73 / A 3,18 / B1 2,54; Friedman χ² 17,2; B được chọn 12/20.

**Sau bảo vệ:** thêm người chấm thứ hai độc lập chấm 20 hồ sơ để tính ICC inter-rater và Cohen's κ cho lựa chọn tốt nhất; chấm lại sau ít nhất 1 tuần.

