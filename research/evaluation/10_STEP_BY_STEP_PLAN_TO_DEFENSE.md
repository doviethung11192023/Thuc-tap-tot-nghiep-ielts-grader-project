# 10. Kế hoạch từng bước đến buổi phản biện 26/12/2026

## 0. Bối cảnh

- **Dữ liệu thật:** gần như toàn bộ là tài khoản test của nhóm. Không thể chứng minh hiệu quả với người học thật trước 26/12. Không được nói như vậy.
- **Nguồn lực:** 1 người đánh giá IELTS 8.0 (đang rảnh), quyền đọc DB, 9 ngày.
- **Mục tiêu thực tế cho 26/12.** Hội đồng hỏi "có phương pháp đánh giá không, và có bằng chứng gì". Nhóm cần trả lời được bốn việc:
  1. Đã có **phương pháp đánh giá khoa học** (framework 4 tầng, tài liệu 01–08).
  2. Đã **cài đặt và chạy thật** pipeline. Pipeline đã được kiểm chứng đúng bằng mô phỏng.
  3. Có **một bằng chứng độc lập về chất lượng đề xuất**: người đánh giá chấm mù, so với lộ trình mặc định.
  4. Biết rõ **giới hạn**, và có **kế hoạch thu dữ liệu thật** với cỡ mẫu đã tính.

Ký hiệu: 🤖 = Claude làm; 👤 = bạn làm; 🎓 = người đánh giá IELTS 8.0 làm.

---

## BƯỚC 1 (17–18/12) 🤖: Dựng bộ 20 kịch bản đánh giá mù

**Vì sao dùng kịch bản (vignette) thay vì hồ sơ thật?** Hồ sơ trong DB là tài khoản test, nên dùng làm "người học thật" là sai. Kịch bản hồ sơ giả định là phương pháp hợp lệ để đánh giá **mức độ phù hợp của quyết định**. Câu hỏi là: "với người học như thế này, gợi ý có hợp lý không". Phương pháp này **không** dùng để đánh giá hiệu quả học tập. Ghi rõ như vậy khi trình bày.

Claude sẽ làm:
1. Viết `evaluation/build_vignette_packet.py`:
   - Tạo **20 hồ sơ người học giả định** đa dạng, phủ các tình huống:
     - 4 kỹ năng ưu tiên;
     - band thấp, trung bình, cao;
     - xa ngày thi và gần ngày thi (≤ 14 ngày);
     - ít dữ liệu và nhiều dữ liệu;
     - yếu ở các dạng câu khác nhau;
     - đã đạt mục tiêu một kỹ năng.

     Lịch sử câu trả lời được sinh có chủ đích (ví dụ yếu TFNG). Mỗi hồ sơ có 1 dòng mô tả "ý đồ" để **Claude kiểm tra** (người đánh giá không thấy).
   - Dùng **danh mục đề đã publish thật** trong DB.
   - Cho mỗi hồ sơ, sinh 3 danh sách gợi ý bằng **code production thật**:
     - **Engine A** (`build_next_step`);
     - **Engine B** (`score_candidate_tests`);
     - **B1 lộ trình mặc định**: L → R → W → S, đề chưa làm theo thứ tự publish.
   - Xáo trộn và gán nhãn X/Y/Z ngẫu nhiên cho mỗi hồ sơ. Bảng giải mã lưu riêng trong `evaluation/data/` (git-ignored), người đánh giá không thấy.
   - Thêm **5 kịch bản luyện tập**. Chúng dùng để người đánh giá quen cách chấm và **không** đưa vào phân tích.
2. Xuất ra:
   - `rater_packet.html` hoặc `.docx`: mỗi trang là 1 hồ sơ, gồm bảng tóm tắt người học và 3 danh sách X/Y/Z. Mỗi gợi ý ghi tên đề hoặc phần đề, kỹ năng, số câu theo dạng câu, độ khó thực nghiệm. **Không** ghi điểm hay câu lý do do hệ thống sinh, vì như vậy lộ phương pháp.
   - `rater_scoresheet.xlsx`: mỗi dòng là 1 hồ sơ × 1 danh sách, gồm 7 cột Likert 1–5, cột "danh sách tốt nhất" và cột ghi chú.
3. Tự kiểm tra:
   - Engine A/B trong packet phải cho kết quả giống hệt khi gọi trực tiếp.
   - Không danh sách nào lộ nhãn.

**Đầu ra:** 2 file packet + scoresheet, và file hướng dẫn người đánh giá (Bước 3).
**Xong khi:** bạn xem thử 2–3 trang và thấy đọc hiểu được.

---

## BƯỚC 2 (18/12) 👤: Kiểm tra packet và hẹn người đánh giá (khoảng 30 phút)

1. Mở `rater_packet`, đọc 3 hồ sơ bất kỳ. Tự hỏi: một người học IELTS có hiểu bảng này không? Có chỗ nào lộ "đây là hệ thống của nhóm" không?
2. Báo lại cho Claude nếu cần sửa: thuật ngữ, thiếu thông tin, quá dài.
3. Hẹn người đánh giá **2 buổi**:
   - **Buổi 1 (19 hoặc 20/12), khoảng 2 giờ:** 5 kịch bản luyện tập và 20 kịch bản chính. Có thể chia 2 lần × 1 giờ.
   - **Buổi 2 (23/12), khoảng 30 phút:** chấm lại 5 kịch bản (người đánh giá không biết là kịch bản cũ).
4. **Quan trọng: không nói** với người đánh giá danh sách nào là của hệ thống. Chỉ nói: "Đánh giá 3 cách gợi ý bài luyện khác nhau."

---

## BƯỚC 3 (19–20/12) 🎓: Người đánh giá chấm (khoảng 2 giờ)

> **Cập nhật 17/12 sau review nhiệm vụ 01:** bỏ tiêu chí "Độ khó", còn 6 tiêu chí, vì hệ thống chưa có độ khó đề đã hiệu chỉnh. Hướng dẫn chính thức nằm trong `handoff/antigravity-task-01b-vignette-packet-fixes.md` mục C. Bản dưới đây là bản gốc.

Gửi người đánh giá nguyên văn hướng dẫn sau (Claude sẽ đính kèm trong packet):

> Bạn sẽ xem 25 hồ sơ người học IELTS giả định. Mỗi hồ sơ có 3 danh sách gợi ý "3 bài nên làm tiếp theo", gọi là X, Y, Z.
> Với **mỗi danh sách**, chấm 1–5 cho 7 tiêu chí (1 = rất kém, 5 = rất tốt):
> 1. **Phù hợp:** nhắm đúng nhu cầu hiện tại của người học?
> 2. **Cá nhân hoá:** dựa trên dữ liệu riêng của người này, chứ không phải ai cũng nhận như vậy?
> 3. **Trình tự:** thứ tự 3 bài hợp lý?
> 4. **Độ khó:** vừa sức, không quá dễ hay quá khó?
> 5. **Đầy đủ:** không bỏ sót nhu cầu quan trọng (ví dụ sắp thi mà chưa thi thử)?
> 6. **Khả thi:** làm được trong thời gian còn lại?
> 7. **Hướng mục tiêu:** đưa người học tới band mục tiêu?
>
> Sau đó chọn **1 danh sách tốt nhất** và ghi 1 câu lý do.
> 5 hồ sơ đầu là luyện tập để quen cách chấm. Không cần tra cứu thêm và không bàn với ai. Nếu phân vân, chọn theo cảm nhận chuyên môn.

👤 Việc của bạn:
- Ngồi cùng **chỉ để giải thích cách dùng file**. Không gợi ý đáp án.
- Ghi lại thời gian bắt đầu và kết thúc.
- Nhận file scoresheet đã điền và chép vào `evaluation/data/expert/round1.xlsx`.
- Nếu người đánh giá đồng ý, chụp 1 tấm ảnh buổi chấm làm minh chứng (không bắt buộc).

---

## BƯỚC 4 (21/12) 🤖: Phân tích vòng 1

Claude viết `evaluation/run_tier2_vignette_analysis.py`:
1. Giải mã X/Y/Z thành Engine A, Engine B và B1.
2. Tính:
   - điểm trung bình và trung vị từng tiêu chí, theo phương pháp;
   - **Friedman test** cho 3 phương pháp, sau đó **Wilcoxon ghép cặp** Engine A với B1 và Engine B với B1 (hiệu chỉnh Holm); effect size rank-biserial r; CI bootstrap;
   - tỉ lệ được chọn "tốt nhất" so với mức ngẫu nhiên 1/3 (kiểm định nhị thức);
   - phân tích theo tình huống (gần ngày thi, ít dữ liệu…) để tìm **chỗ thuật toán gợi ý chưa tốt**. Đây là phát hiện có giá trị, không giấu.
3. Đọc ghi chú của người đánh giá và tổng hợp 3–5 nhận xét định tính.
4. Sinh `reports/tier2_report.md`. Số liệu tự sinh, không sửa tay.

**Lưu ý khi diễn giải:** 20 kịch bản với 1 người chấm nên **không đủ power** để khẳng định có ý nghĩa thống kê (cần khoảng 33 kịch bản cho effect trung bình). Báo cáo effect size và CI là chính, p-value chỉ để tham khảo.

---

## BƯỚC 5 (23/12) 🎓 + 🤖: Chấm lại 5 kịch bản (độ ổn định)

1. 🎓 Chấm lại 5 kịch bản đã chọn ngẫu nhiên. Thứ tự X/Y/Z được xáo lại để người đánh giá không nhớ.
2. 🤖 Tính **ICC intra-rater** (độ ổn định khi chính người đó chấm lại) và tỉ lệ giữ nguyên lựa chọn "tốt nhất".
3. Diễn giải theo Koo & Li (2016): ICC ≥ 0,75 là tốt. Nếu thấp hơn thì nêu là giới hạn.

---

## BƯỚC 6 (tuỳ chọn, 18–23/12) 👤: Mini khảo sát với 5–8 người học thật ngoài nhóm

**Chỉ làm nếu** bạn tìm được bạn bè hoặc người quen đang học IELTS, **không thuộc nhóm phát triển**.

1. Mỗi người tạo tài khoản, làm bài đầu vào, và 1–2 bài L/R hợp lệ (khoảng 40 phút).
2. Đặt mục tiêu và ngày thi thật của họ, rồi xem trang "Lộ trình".
3. Trả lời 6 câu khảo sát 1–5 theo mẫu ResQue (Pu et al., 2011):
   - gợi ý phù hợp với tôi;
   - tôi hiểu vì sao được gợi ý;
   - gợi ý đúng điểm yếu tôi tự nhận thấy;
   - độ khó vừa sức;
   - tôi muốn làm theo;
   - tôi tin lộ trình này.

   Thêm 1 câu mở.

**Được nói:** "Phản hồi cảm nhận ban đầu của N người học thật."
**Không được nói:** "Hệ thống hiệu quả." Cảm nhận khác học được, và N quá nhỏ.

Nếu không tìm được người thì **bỏ qua**. Bước này không bắt buộc.

---

## BƯỚC 7 (23–24/12) 🤖 + 👤: Cập nhật tài liệu và slide

🤖 Claude:
1. Cập nhật `09_PRELIMINARY_RESULTS…` và `08_THESIS_DEFENSE_PREPARATION.md` bằng số liệu thật từ `tier2_report.md`. Điền các ô `[số liệu]` **chỉ** bằng số do script sinh.
2. Soạn nội dung **6 slide** cho phần Evaluation:

| Slide | Nội dung |
|---|---|
| 1 | Nhận xét của hội đồng, và cách nhóm tách câu hỏi "có hiệu quả không" thành 4 tầng (sơ đồ 4 tầng) |
| 2 | Phương pháp từng tầng, metric và baseline. Naive Bayes / Decision Tree được dùng đúng chỗ: làm baseline dự đoán |
| 3 | Kiểm chứng pipeline bằng mô phỏng: oracle > Elo > baseline; tỉ lệ tìm đúng dạng yếu theo số câu |
| 4 | Kết quả người đánh giá mù: Engine A, Engine B, mặc định (biểu đồ cột 7 tiêu chí kèm effect size) |
| 5 | Kết quả trung thực trên dữ liệu hiện có: dữ liệu là test nội bộ; hồi quy logistic thắng Elo sơ bộ, gợi ý hướng hiệu chỉnh tham số |
| 6 | Giới hạn, kế hoạch thu dữ liệu thật (bảng log, micro-randomized, cỡ mẫu 33–200/nhóm) |

👤 Bạn:
1. Đưa 6 slide vào bộ slide chính, theo template của nhóm.
2. Đọc lại 08 §5 (12 câu hỏi phản biện) và **tự trả lời thành tiếng**.

---

## BƯỚC 8 (24/12) 🤖 + 👤: Commit và lưu minh chứng

1. 🤖 Chạy lại toàn bộ:
   ```
   cd evaluation
   python run_tier1_learner_model_evaluation.py
   python run_simulated_verification.py
   python run_tier2_vignette_analysis.py
   ```
   Xác nhận số trong slide khớp với file report.
2. 🤖 Kiểm tra trước khi commit:
   - `evaluation/data/`, `.salt` và file giải mã X/Y/Z **không** nằm trong git;
   - không có email hay ID thật trong report.
3. 👤 Đồng ý thì 🤖 commit trên nhánh mới, gồm `research/evaluation/` và `evaluation/` (code + report). Commit message theo conventional commit, không nhắc AI.
4. 👤 In hoặc lưu PDF: `tier1_report.md`, `simulated_verification.md`, `tier2_report.md` để mang theo làm minh chứng.

---

## BƯỚC 9 (25/12) 👤: Tập phản biện

1. Tập nói thông điệp chính trong 60 giây (08 §1, bản điều chỉnh ở 09 §5).
2. Nhờ đồng đội đóng vai hội đồng, hỏi 12 câu ở 08 §5. Ba câu khó nhất cần thuộc:
   - **"Vậy hệ thống có hiệu quả không?"** Trả lời theo tầng: phương pháp đã có, pipeline đã chạy và đã được kiểm chứng, người đánh giá mù cho kết quả [số liệu]. Hiệu quả học tập với người học thật thì **chưa chứng minh được** vì chưa có người dùng thật. Nhóm đã tính cỡ mẫu cần và thiết kế sẵn cách thu dữ liệu.
   - **"Elo thua logistic thì sao?"** Đó là kết quả sơ bộ trên dữ liệu test nội bộ. Nó cho thấy tham số chọn tay cần hiệu chỉnh từ dữ liệu, và framework này **phát hiện** được điều đó. Đây chính là giá trị của việc đánh giá.
   - **"Một người chấm thì tin được không?"** Chấm mù, có kịch bản luyện tập, đo độ ổn định khi chấm lại (ICC = [ ]). Nhóm thừa nhận chưa đo được đồng thuận giữa nhiều người, và đó là giới hạn sẽ khắc phục.
3. **Không bao giờ nói:**
   - "đã chứng minh hệ thống giúp người học tiến bộ";
   - "chuyên gia đánh giá" (hãy nói "người đánh giá có IELTS 8.0");
   - "6 câu là đủ".

---

## BƯỚC 10 (sau 26/12): Việc tiếp theo

1. Triển khai bảng log đề xuất (07 §3), cần cập nhật ADR trong source-of-truth.
2. Mời người học thật, chạy micro-randomized trial (05).
3. Hiệu chỉnh tham số Elo hoặc cân nhắc mô hình logistic khi đủ dữ liệu, rồi chạy lại Tầng 1.

---

## Tóm tắt lịch

| Ngày | 🤖 Claude | 👤 Bạn | 🎓 Người đánh giá |
|---|---|---|---|
| 17–18/12 | Dựng packet 25 kịch bản | Xem thử packet, hẹn lịch | |
| 19–20/12 | | Hỗ trợ buổi chấm | **Chấm (khoảng 2 giờ)** |
| 21/12 | Phân tích vòng 1 | (tuỳ chọn) mini khảo sát | |
| 23/12 | ICC intra-rater | | **Chấm lại 5 (khoảng 30 phút)** |
| 23–24/12 | Cập nhật 08/09, nội dung slide, chạy lại, commit | Ghép slide, đọc Q&A | |
| 25/12 | | Tập phản biện | |
| 26/12 | | **Phản biện** | |
