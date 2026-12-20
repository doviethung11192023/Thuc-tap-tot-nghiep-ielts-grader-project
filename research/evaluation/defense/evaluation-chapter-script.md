# Kịch bản thuyết trình 8 slide — Chương Đánh giá Hệ gợi ý (Bảo vệ 26/12/2026)

> Tổng thời lượng dự kiến ~5 phút (~30–45 giây/slide). Mọi số liệu được sinh trực tiếp từ JSON kết quả.

## Slide 1: Câu hỏi đánh giá hệ gợi ý (~35 giây)
- **Lời nói nguyên văn:**
  > *"Kính thưa quý thầy cô trong Hội đồng, ở phiên phản biện trước, Hội đồng nhận xét hệ thống mới giải thích được cách đề xuất chứ chưa có đánh giá chất lượng gợi ý. Để trả lời trọn vẹn câu hỏi gợi ý có đúng và có giúp người học hay không, tụi em tách thành 4 câu hỏi tương ứng 4 tầng đo lường: (1) Mô hình năng lực có dự đoán đúng câu kế tiếp không? (2) Gợi ý có hợp lý trong mắt người đánh giá không? (3) Người học có thật sự bấm và làm theo gợi ý không? Và (4) Người học có tiến bộ hơn không?"*

## Slide 2: Khung đánh giá 4 tầng và trạng thái hiện tại (~35 giây)
- **Lời nói nguyên văn:**
  > *"Thưa quý thầy cô, đây là bức tranh trung thực về trạng thái hiện tại của cả 4 tầng. Tầng 1 đánh giá offline đã chạy xong để kiểm chứng pipeline trên dữ liệu mô phỏng và minh hoạ quy trình trên dữ liệu thật hiện có. Tầng 2 đã hoàn thành vòng 1 chấm mù bởi người đánh giá có IELTS 8.0 trên 20 hồ sơ giả định, và đã chấm lại 5 hồ sơ để kiểm tra độ nhất quán của chính người chấm. Còn Tầng 3 và Tầng 4 tụi em đã deploy hạ tầng đo lên hệ thống thật từ ngày 19/12 và đang bật ghi log hiển thị gợi ý; thực nghiệm chia nhóm đang tắt, thuật toán gợi ý giữ nguyên bản đã đánh giá để chờ người học thật sau bảo vệ."*

## Slide 3: Kết quả Tầng 1 — Mô hình năng lực người học (~40 giây)
- **Lời nói nguyên văn:**
  > *"Ở Tầng 1, trước hết tụi em kiểm chứng pipeline bằng 60 learner mô phỏng theo mô hình Rasch: kết quả đúng lý thuyết khi Elo đạt AUC 0,770, tiệm cận mức Oracle lý tưởng 0,814 và vượt hẳn M0 0,500. Trên dữ liệu thật của hệ thống (tại mốc chia 0,7 chỉ có 4 người học, chủ yếu là tài khoản test của nhóm, 573 câu), khoảng tin cậy rất rộng nên em không kết luận Elo hơn hay kém baseline. Trên dữ liệu test, logistic nhỉnh hơn Elo (Δ +0,109, CI [+0,001; +0,303]) nhưng trên mô phỏng hai mô hình gần như ngang nhau (0,767 so với 0,770). Đây là giả thuyết cần kiểm tra lại trên người học thật."*

## Slide 4: Kết quả Tầng 2 — Chấm mù trên 20 hồ sơ giả định (~45 giây)
- **Lời nói nguyên văn:**
  > *"Sang Tầng 2, một người đánh giá có IELTS 8.0 đã chấm mù 20 hồ sơ chính (kèm 5 hồ sơ luyện tập đầu) trên 3 danh sách gắn nhãn ẩn X, Y, Z xáo ngẫu nhiên, theo 6 tiêu chí từ 1 đến 5. Kết quả kiểm định Friedman cho χ² = 17,2, p < 0,001, Kendall’s W = 0,43. Điểm trung bình tổng hợp đạt 3,73 cho Engine B – Lộ trình cá nhân, 3,18 cho Engine A – Bước tiếp theo và 2,54 cho B1 – Giáo trình chung. Qua hiệu chỉnh Holm, B vượt B1 +1,18 (p = 0,0025), A vượt B1 +0,64 (p = 0,035), và B cao hơn A +0,54 (p = 0,013). Theo một người đánh giá có IELTS 8.0 chấm mù trên 20 hồ sơ giả định, cả hai engine cá nhân hoá được chấm hợp lý hơn giáo trình chung; Engine B được chọn tốt nhất ở 12/20 hồ sơ (so với 5/20 của A và 3/20 của B1). Khi chấm lại 5 hồ sơ với nhãn đã xáo lại, điểm gần như trùng khớp: ICC(A,1) composite = 0,996 [0,989; 1,000], trùng khớp tiêu chí 96,7%, giữ lựa chọn tốt nhất 5/5 (chấm lại 5 hồ sơ trong cùng ngày, cách vòng 1 khoảng 8 giờ; khoảng cách ngắn nên có thể chịu ảnh hưởng trí nhớ, đọc là cận trên). Tuy nhiên đây chỉ là độ nhất quán của một người chấm trong thời gian ngắn, chưa phải đồng thuận giữa nhiều người chấm."*

## Slide 5: Phát hiện chi tiết và 4 hướng cải tiến ưu tiên (~40 giây)
- **Lời nói nguyên văn:**
  > *"Nhìn vào biểu đồ 6 tiêu chí, A và B chọn cùng kỹ năng ưu tiên ở 20/20 hồ sơ, nên sự chênh lệch nằm ở cách đóng gói danh sách. Engine A đạt Khả thi rất cao (4,90) nhờ chia nhỏ từng phần đề, nhưng bị trừ ở Đầy đủ (2,35) và Trình tự (2,45) vì thiếu thi thử định kỳ, lặp đề đã làm và ngược thứ tự phần. Ngoài ra, với người học mới chưa có dữ liệu hoặc lệch đều 4 kỹ năng, người chấm đánh giá cao lộ trình chẩn đoán trải đều nhiều kỹ năng hơn. Từ đó tụi em rút ra 4 cải tiến ưu tiên sau bảo vệ: lộ trình chẩn đoán đa kỹ năng cho khởi động nguội, ưu tiên đề chưa từng làm trước khi lặp đề cũ, sắp thứ tự phần đề tăng dần, và nhắc thi thử theo chu kỳ không chỉ khi còn ≤ 14 ngày."*

## Slide 6: Giới hạn nghiên cứu (~35 giây)
- **Lời nói nguyên văn:**
  > *"Thưa Hội đồng, tụi em xin nêu thẳng các giới hạn của đợt đánh giá hiện tại: mới có 1 người chấm có IELTS 8.0 (không phải chuyên gia giảng dạy); 20 hồ sơ là giả định; cỡ mẫu nhỏ; chấm lại cùng ngày nên độ nhất quán chỉ là cận trên vì có thể chịu ảnh hưởng trí nhớ; định dạng danh sách có thể giúp đoán phương pháp nên tính mù không tuyệt đối; kho đề nhỏ và chưa đo được tiêu chí độ khó. Nhóm không tuyên bố hệ thống đã chứng minh giúp người học tiến bộ; đó là mục tiêu của Tầng 4."*

## Slide 7: Tầng 3–4 — đã sẵn sàng, chờ người học thật (~40 giây)
- **Lời nói nguyên văn:**
  > *"Để chuẩn bị cho đánh giá Tầng 3 và 4 sau bảo vệ, tụi em đã hoàn thiện và deploy hạ tầng đo lên hệ thống thật từ ngày 19/12, giữ nguyên hoàn toàn thuật toán Engine A và B ở bản đã đánh giá tag evaluated-2026-12-18. Hệ thống đã có ghi log hiển thị và lượt bắt đầu bài (kể cả bài làm tiếp), form đồng ý tham gia tự nguyện và cơ chế chia nhóm A/A, MRT, RCT với đối chứng giáo trình chung B1. Hiện tụi em chỉ bật ghi log để kiểm tra luồng dữ liệu với tài khoản nội bộ; phần thực nghiệm chia nhóm vẫn đang tắt để chờ người học thật, phiếu đồng ý và xét duyệt đạo đức. Về phía phân tích, pipeline Tầng 3–4 kiểm chứng trên dữ liệu mô phỏng cho sai số loại I 4,5% với MRT và 4,0% với RCT, độ phủ CI MRT 92,5%, và power 78,8% ở cỡ mẫu 33 người mỗi nhóm. Số liệu mô phỏng ở đây chỉ chứng minh code phân tích tính đúng, không phải bằng chứng hệ thống giúp người học tiến bộ. Sau 26/12, tụi em sẽ chạy A/A 3 ngày rồi mới mở MRT khoảng 180 người học hoặc pilot RCT 4 tuần với 33 người mỗi nhóm theo đúng tài liệu tiền đăng ký."*

## Slide 8: Trang Admin "Đánh giá gợi ý" (~30 giây)
- **Lời nói nguyên văn:**
  > *"Cuối cùng, tụi em đã tích hợp trực tiếp bảng điều khiển Đánh giá gợi ý 4 tầng ngay trong cổng quản trị để minh bạch quy trình đánh giá. Trang này giúp nhóm theo dõi gợi ý được hiển thị, được bấm và được làm, theo thời gian thực. Phần tổng quan đọc tự động các kết quả Tầng 1, Tầng 2 và kiểm chứng pipeline từ snapshot tĩnh; các tab Hành vi, Thực nghiệm và Cá nhân hoá đọc trực tiếp từ cơ sở dữ liệu thật kèm cảnh báo và kiểm tra lệch nhánh SRM. Hiện số liệu chỉ đến từ tài khoản của nhóm nên chưa phải kết quả đánh giá với người học. Em xin cảm ơn quý thầy cô đã lắng nghe và rất mong nhận được góp ý từ Hội đồng."*
