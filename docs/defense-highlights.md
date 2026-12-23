# Điểm mạnh để trình bày khi bảo vệ KLTN

> **Dùng để làm gì:** gom các chức năng, cách xử lý và số đo có thể ghi điểm trước hội đồng, kèm câu hỏi giảng viên dễ hỏi và cách trả lời.
> **Nguyên tắc:** chỉ khoe cái **đã làm và đo được**. Mỗi mục có trạng thái: ✅ đã làm, 🔧 đã thiết kế chưa code, 📏 cần đo trước khi nói số. Hội đồng đánh giá cao việc tự nêu giới hạn hơn là nói quá.
> **Nguồn:** `docs/source-of-truth.md`, `docs/speech-eval-report.md`, `specs/00*`. Cập nhật file này mỗi khi có quyết định hoặc số đo mới.

---

## 1. Speaking: không để AI "nghe hộ" lời sai (✅)

**Vấn đề:** ASR như Whisper đoán ý người nói nên tự sửa lỗi phát âm ("scool" ghi thành "school"). Chấm phát âm dựa trên transcript là chấm sai bản chất.

**Cách xử lý:**
- Hai kênh tách biệt: kênh ý định (Whisper, transcript có timing từng từ) và kênh âm vị (wav2vec2 espeak, giải mã không có mô hình ngôn ngữ, căn Needleman-Wunsch với âm vị chuẩn).
- Lớp âm học không dùng transcript: đếm âm tiết theo De Jong & Wempe, tốc độ nói, khoảng ngắt, F0, nhịp nPVI.
- Ghi âm tắt khử ồn, tự chỉnh âm lượng, khử vọng của trình duyệt vì chúng làm méo tín hiệu cần đo.
- Band P do **code** tính; LLM không nghe được audio nên chỉ viết nhận xét (ADR-21).

**Ghi điểm vì:** quyết định dựa trên **đo đạc**, không dựa trên cảm tính. Có cổng quyết định viết trước khi đo: kênh âm vị chỉ được vào band nếu thắng mốc so sánh.
- Đo trên L2-ARCTIC: 4 người Việt, 600 câu, 5.693 từ có nhãn tay.
- Trong điều kiện chấm thật, tương quan với tỉ lệ lỗi do người gán: Whisper −0,441, âm vị −0,339. Chênh lệch có khoảng tin cậy 95% là 0,02–0,19 (bootstrap).
- Kết quả: kênh âm vị **thua**, nên không vào band. Nhóm giữ nó cho việc nó làm tốt: gợi ý từ có thể sai (precision 0,964) và phát hiện bản ghi hỏng.

**Bằng chứng thật (chấm lại 2026-11-16):** một bài thử phát video qua loa. Ba lớp độc lập cùng bắt được bài này:
- hai kênh lệch nhau (`channels_disagree`);
- FC đánh 5/7 câu là lạc đề (BR-23);
- chỉ 31% từ nghe rõ (BR-24).

Cả 4 tiêu chí ra 4,0, kèm lý do và lời nhắc thu lại. Trước khi có BR-23 và BR-24, bài này được P 6,0, LR 6,5 và GRA 6,0.

**Đã tự sửa một giả định sai (2026-11-16):** trước đây nhóm hiểu `channels_disagree` là "lỗi do bản ghi". Một học viên nói trực tiếp, tự đánh giá band 2–3, cho số đo gần giống bài phát qua loa (0,83 và 0,57 so với 0,88 và 0,45). Như vậy tín hiệu này không phân biệt được bản ghi hỏng với lời nói khó nghe. Kết quả và prompt `pr` v4 giờ nêu cả hai khả năng. Đây là một ví dụ "dữ liệu thật bác bỏ giả định, sửa theo dữ liệu".

**Tự nêu giới hạn:** band P ước lượng độ dễ hiểu, chưa chấm từng âm; ngưỡng là tạm, chưa hiệu chuẩn với giám khảo.

## 1b. So sánh với cách PREP chấm Speaking (📏 suy luận, 2026-11-11)

**Nguồn:** bài chấm mẫu công khai trên `prepedu.com/vi/ielts/lab#demo` (Part 2, 73 s, "Describe a time you gave advice to someone") và mã JS công khai của trang. **Chưa chạy lượt chấm thật**: phòng thi nằm trong iframe khác domain nên không đưa audio thử vào được. Mọi điểm dưới đây là **suy luận từ bằng chứng**, nói rõ như vậy khi trình bày.

**Bằng chứng:**
- Bài mẫu: P 6.0, FC 6.0, LR 5.0, GRA 6.0, Overall **5.5**.
- Transcript gần nguyên văn: giữ lặp từ và tự sửa, không có um/uh.
- 11 lỗi ngữ pháp và 1 lỗi từ vựng. Mỗi lỗi có dạng Thay thế / Thừa từ / Thiếu từ kèm nhãn: chia thì, số nhiều, giới từ, mạo từ, liên từ, chọn tính từ.
- Lời giải thích luôn đúng một khuôn: "'X' phù hợp hơn 'Y' trong bối cảnh này".
- Điểm mạnh gồm 12 "cụm từ cố định", là các cặp từ như `in-weeks`, `stay-in`, `working-on`, và 1 "cấu trúc phức".
- Mã JS có các trường `original_text`, `corrected_text`, `start_index`, `end_index`, `error_category`, `num_word_bad_pronun`, `num_word_bad_stress`, `stress_table`, `user_stressed`, cùng các mục upgraded answer và nhận xét từng câu.
- Ghi âm xuất WAV, upload theo từng câu.

**Suy luận về pipeline PREP:**
- ASR (gần nguyên văn) rồi chạy song song nhiều module:
  - model sửa lỗi ngữ pháp (GEC), phân loại lỗi kiểu ERRANT, giải thích bằng template;
  - rule trên cây cú pháp để tìm collocation, linking devices và câu phức;
  - engine phát âm dùng transcript làm văn bản chuẩn, chấm từng từ và trọng âm;
  - model chấm band huấn luyện trên dữ liệu riêng (họ nói "hơn 18 triệu câu trả lời");
  - LLM viết upgraded answer và nhận xét.

| | PREP (suy luận) | Hệ thống của nhóm |
|---|---|---|
| Lỗi GRA/LR | GEC đánh dấu từng chỗ sửa, giải thích bằng template | LLM chấm từ bằng chứng (thống kê từ vựng; tự tìm lỗi ngữ pháp, chính tả) |
| Band | Model huấn luyện trên dữ liệu lớn | LLM cho FC/LR/GRA, code tính P (ADR-21) |
| Phát âm | Từng từ và trọng âm | Độ tin cậy nhận dạng và ngữ điệu, gắn nhãn ước lượng |
| Lạc đề | Không thấy bằng chứng trong bài mẫu | FC nhận câu hỏi để xét lạc đề, có trần điểm |
| Overall | 5.5 từ 6/6/5/6 (trung bình 5.75; làm tròn kiểu IELTS phải ra 6.0) | Trung bình 4 tiêu chí, làm tròn theo IELTS (BR-05) |

**Ghi điểm vì:**
- Nhóm khảo sát sản phẩm thương mại bằng bằng chứng, không dựa vào quảng cáo.
- Bài mẫu của PREP để lộ hai module mâu thuẫn nhau: `working on` vừa được khen là cụm từ cố định, vừa bị đánh lỗi `on → for`. Pipeline của nhóm đưa mọi bằng chứng của một tiêu chí vào **cùng một lần chấm**, nên không có hai kết luận trái ngược cho cùng một chỗ.
- Overall của PREP lệch cách làm tròn của IELTS; hệ thống của nhóm làm tròn đúng theo IELTS.

**Tự nêu giới hạn:**
- PREP mạnh hơn ở chỗ chấm phát âm theo từng từ và trọng âm, và có dữ liệu lớn để huấn luyện model chấm band.
- Hệ thống của nhóm chưa chấm trọng âm.

### Đã làm theo PREP và đo trên cùng một bản ghi (✅ spec 007, ADR-31)

Nhóm tải audio demo công khai của PREP (WAV 16 kHz, 73 s) và chạy qua pipeline của mình.

| | PREP | Nhóm, trước spec 007 | Nhóm, sau spec 007 |
|---|---|---|---|
| FC / LR / GRA / P | 6 / 5 / 6 / 6 (overall 5.5) | 8 / 7 / 7 / 6 (7.0) | 8 / 6.5 / 6.5 / 6 (7.0) |
| Lỗi gạch chân theo vị trí | 11 ngữ pháp + 1 từ vựng | không có | 11 lỗi, **0 lệch vị trí** |
| Khớp lỗi PREP | — | — | **7/9** lỗi PREP còn trong transcript của nhóm |
| Thời gian chấm | — | 80 s | 90 s (≤ 120 s, NFR-02) |

**Phát hiện ghi điểm:** Whisper không chỉ "nghe hộ" phát âm (mục 1) mà còn **tự sửa ngữ pháp**: "prepare" → "prepared", "please" → "pleased", bỏ cả đoạn tự sửa "best dishes best decision, I mean, decision". Vì thế GRA ban đầu ra 7.0. Nhóm thử model ASR nguyên văn (CrisperWhisper): giữ được lỗi nhưng **ảo giác lặp** ("the" lặp 37 lần, "To Be A Deceiver" lặp 8 lần), nên loại. Lý do: đánh lỗi vào câu người học không nói còn tệ hơn bỏ sót. Quyết định này dựa trên đo, giống cổng quyết định ở mục 1.

**Cách làm khác PREP:**
- Lỗi do chính lần chấm GRA/LR trích ra.
- Code tìm vị trí và so từng từ để tách thành chỗ sửa nhỏ nhất, kiểu ERRANT.
- Trích không có thật thì bỏ. Điểm mạnh nào chạm lỗi thì bỏ.
- Nhờ vậy không có chuyện vừa khen vừa chê cùng một cụm như "working on" của PREP.

**Tự nêu giới hạn:**
- FC vẫn chấm cao hơn PREP 2 band.
- Lỗi bị ASR sửa mất thì không đánh dấu được.
- Mới đo trên 1 bản ghi.
- 90 s là bài 1 câu. Bài 7 câu chấm lại ngày 2026-11-11 mất 234 s (xử lý âm thanh 161 s trên CPU, LLM khoảng 66 s), vượt mục tiêu 120 s; cần đo lại trên máy có GPU trước khi nói đạt NFR-02.

### Thời gian chấm Speaking đo theo từng bước (📏 2026-11-13, GPU, bài 7 câu)

| Bước | Thời gian |
|---|---|
| Whisper + wav2vec2, 7 câu | 12 s |
| LLM 4 tiêu chí song song (LR/GRA là đường găng) | ~39 s |
| Nhận xét từng Part | 9,5 s, nay chạy song song với 4 tiêu chí |
| Báo cáo tổng | 10 s |

- Trước: 70 s (bài đầu sau khi khởi động engine 86 s vì nạp model). Sau: **62 s** ngay cả bài đầu, nhờ nạp sẵn model lúc khởi động và chạy nhận xét Part song song.
- Đã thử đổi LR/GRA từ `qwen3.7-plus` sang `qwen-flash` trên 3 bài: nhanh gần gấp đôi (15–22 s so với 36–45 s) nhưng **không đổi**. `qwen-flash` bắt lỗi giả trên bài nói tốt (9 "lỗi" như "artefacts → artifacts", sửa dấu gạch nối, sửa thành chính nó) và hạ GRA 8 → 7; còn `qwen3.7-plus` bắt đúng lỗi do ASR nghe nhầm ("loop metal → loop pedal", "junior hair → ginger hair"). Chọn chất lượng lỗi gạch chân hơn tốc độ là quyết định có số liệu.
- Thời gian LR/GRA tỉ lệ với số lỗi phải liệt kê: bài 1 lỗi 15 s, bài 17 lỗi 45 s.

## 2. Writing: chấm theo bài mẫu từng band (✅)

- Task 2 phân loại dạng đề, đưa cho model một bài mẫu cùng dạng ở mỗi band, chấm 4 tiêu chí trong một lần gọi (ADR-22).
- Có so sánh với cách cũ trên 44 bài held-out: MAE 1,239 so với 1,227, số lượt gọi LLM chấm điểm giảm từ 4 xuống 1.
- Task 1 đọc ảnh biểu đồ bằng model vision.
- Band tổng luôn tính trong code (ADR-03); LLM không thổi phồng được điểm.
- Prompt có phiên bản trên Langfuse; mỗi lượt chấm lưu model và phiên bản prompt.

**Tự nêu giới hạn:** nhãn của bộ đo chưa kiểm chứng; p90 74,4 s, vượt mục tiêu 60 s.

## 2a. Chặn AI chấm quá nhẹ bằng trần điểm do code đặt (🔧 2026-11-30, spec 009, BR-26 đến BR-30)

- Phát hiện bằng đo, không bằng cảm giác: bộ 10 bài tự soạn (1 bài tốt và 9 bản làm hỏng có kiểm soát: cắt ngang, chỉ mở bài, dày lỗi, đảo câu, lạc đề, văn mẫu rỗng), mỗi bài có trần điểm biết trước nên không cần nhãn ngoài. Luồng đang chạy thật đạt 1/10 case: bài chỉ có mở bài 55 từ được 8.0.
- Nguyên nhân gốc: (1) Task 2 thực tế chạy luồng legacy vì biến cấu hình mặc định `legacy`, lệch với tài liệu; (2) Writing không có trần nào do code đặt, nên LLM chấm chất lượng của mẩu đã viết rồi lấy trung bình.
- Cách sửa giống Speaking: LLM chỉ báo sự kiện (lạc đề, thiếu kết luận/overview); code áp trần theo số từ, câu dở, chia đoạn; band tổng tính lại trong code.
- Sau sửa (eval live 2026-11-30, sau hai lần siết: bài dở dang/không kết luận thêm trần CC 5.0; bậc r<0,8 hạ CC/LR/GRA còn 5.5, bậc r<0,3 còn 3.5; lạc đề hoàn toàn hạ CC/LR/GRA còn 3.0): mở bài 55 từ 8.0 → 3.5; bài lạc đề 6.0 → 2.0; bài 90 từ 6.0 → 4.5; bài 167 từ cắt giữa thân bài 6.0 → 5.5. Đạt **8/10** case (1/10 trước sửa; 5/10 rồi 6/10 qua hai lần siết).
- Còn trượt: bài không kết luận 6.5 (giới hạn 6.0; LR 7, GRA 8 không bị trần); bài dày lỗi 5.5 (giới hạn 5.0, LLM vẫn nhẹ, không có trần nào áp). Bài đảo câu một đoạn đạt ở lượt này (5.5) nhưng lượt trước được 6.5 do LLM dao động, chưa phải nhờ trần.
- Speaking: không tin tuyệt đối transcript Whisper. FC có trần theo số đo âm thanh (tỉ lệ ngắt nghỉ, độ dài cụm nói); LR/GRA có trần khi độ tin cậy nhận dạng thấp.

- Kiểm chiều ngược lại trên 12 bài thi mẫu chính thức có điểm giám khảo (band 4–8.5, 2026-11-30): AI vẫn chấm **thấp hơn** giám khảo, lệch −1,00 band, MAE 1,00 (trước khi có trần: −0,96 / 1,04). Trần mới không làm lệch thêm, và cũng không có dấu hiệu AI chấm cao ở band trên. Task 1 lệch nhiều nhất (−1,21), band 7–8.5 bị chấm thấp 1,5–2,5.

**Tự nêu giới hạn:** ngưỡng là tạm thời, chưa có điểm giáo viên để hiệu chỉnh. Bài tốt tự soạn được 9.0, nhưng đó là một bài, trái với kết quả trên bộ thi mẫu. Transcript bộ thi mẫu do AI chép từ chữ viết tay, chưa được giáo viên kiểm lại (2 bài mất dấu xuống dòng).

## 2a-bis. Kiểm chứng điểm và feedback Writing (📏 2026-12-22)

Chi tiết và giới hạn: `docs/ai-scoring-validation.md`.

- 42 bài Task 2 có band giám khảo (Cambridge 13–19 và ielts.org): r = 0,71; AI thấp hơn 0,82 band; MAE 0,85; 31/42 bài lệch ≤ 1,0.
- Thử bù độ lệch, học từ 20 bài và kiểm trên 22 bài khác: MAE 0,75 → 0,61; 21/22 bài lệch ≤ 1,0. **Chưa đưa vào sản phẩm.**
- Feedback: cài 80 lỗi biết trước, AI bắt 53 và sửa đúng 52; điểm ngữ pháp giảm ở 8/8 bài. Yếu ở mạo từ (3/16).
- Chấm lại 3 lần trên 12 bài ielts.org (cả Task 1): 11/12 dao động ≤ 0,5.

**Tự nêu giới hạn:** mẫu nhỏ, band dồn ở 6–7, Task 1 vẫn lệch −1,21 trên 7 bài.

## 2a-ter. Kiểm chứng điểm Speaking (📏 2026-12-22)

- 95 bài thi thử công khai có band do kênh luyện thi chấm (không phải IELTS chính thức): r = 0,69, AI thấp hơn 1,29 band.
- Tìm nguyên nhân: riêng trần độ rõ chặn 88/95 bài. **Đã nới**, rồi kiểm trên 46 bài mới chưa từng dùng: r 0,66 → 0,75, sai số trung bình 1,29 → 1,04 (giảm 0,25, KTC 95% 0,10–0,41). Vẫn thấp hơn người chấm 0,80 band, nhất là bài band 7 trở lên.
- Phát âm, 61 người lớn, 5 chuyên gia chấm: tương quan thứ hạng 0,87; một chuyên gia so với 4 người còn lại là 0,89. Câu đọc, người nói tiếng Trung.
- Giới hạn 4.000 token làm 11/49 bài dài không chấm được. **Đã nâng lên 8.000**: 141 bài đều chấm được, 1 bài phải chạy lại.

## 2b. Writing Task 1: chấm theo đáp án đã duyệt, đo được hơn PREP ở số liệu (✅ code, 📏 cần đo nhiều đề, ADR-30)

**Vấn đề:** model đọc ảnh mô tả biểu đồ ở mỗi lần chấm. Đọc sai một con số thì TA chấm sai mà không ai biết, và bước này chậm.

**Đã test PREP thật ngày 2026-11-11** (đề "Graphs with a trend 1", 3 lượt chấm):
- Mỗi đề có dàn ý viết sẵn và bài mẫu, nên PREP có dữ liệu chuẩn theo đề.
- TA có danh sách 21 ý chính theo khuôn. Bài cố tình sai số được **18/21 "đạt"**, cao hơn bài đúng (17/21): danh sách chỉ kiểm tra có nhắc tới, không kiểm tra số đúng. TA vẫn tụt 8 → 5 ở một bước khác.
- Nộp lại y nguyên thì có kết quả trong ≤ 10 s, giống từng chữ: có cache.

**Cách xử lý của nhóm:**
- AI soạn nháp đáp án số liệu từ ảnh **một lần**, Admin sửa và duyệt. Lúc chấm dùng đáp án thay cho đọc ảnh.
- LLM chỉ **trích** ý nào được nhắc và con số bài ghi; **code** so con số với đáp án (sai lệch ≤ 5%). Độ đúng số liệu có thể kiểm thử, không phụ thuộc phán đoán của LLM.
- Mức chỉ số con bị code kẹp theo band (PREP để TA 5.0 vẫn hiện "Excellent").
- Bài mẫu và dàn ý theo đề, cache bài nộp trùng: ngang PREP.

**Số đo thật (2026-11-11, đáp án nhập tay, cùng 2 bài đã nộp cho PREP):**

| | PREP | Hệ thống của nhóm |
|---|---|---|
| Bài đúng số | TA 8.0, 17/21 ý | TA 9.0, 8/8 ý có nhắc, 8/8 đúng số |
| Bài cố tình sai số | TA 5.0, **18/21 ý "đạt"** | TA 5.0, 7/8 có nhắc, **3/7 đúng số**, cả 4 ý sai số bị chỉ ra kèm số đúng |

**Tự nêu giới hạn:** mới đo trên 1 đề, 2 bài, đáp án do nhóm nhập; mỗi lượt khoảng 70 s. Bài mẫu AI soạn thử có câu so sánh sai ("more than double") và dài hơn mức đặt ra, nên bắt buộc Admin duyệt.

## 3. Dữ liệu không bao giờ bị ghi đè, không bao giờ treo (✅)

- Mỗi lần làm bài là một Attempt, mỗi lần chấm là một Evaluation. Chấm lại tạo bản mới; đúng 1 kết quả chính thức, điểm Expert ưu tiên hơn AI.
- Nộp bài và kết thúc chấm chạy trong **một transaction** (function SQL). Trước đây lỗi giữa chừng làm bài kẹt ở trạng thái "đang chấm" (ADR-07).
- Job chấm dùng **lease**: worker chết giữa chừng thì cron nhận lại sau khi hết hạn; bảng `grading_runs` là trạng thái thật, hàng đợi chỉ là tín hiệu (ADR-02).
- Hai hàng đợi: Writing chạy song song, Speaking mỗi lần một bài trên GPU.
- **"Không ghi đè" do DB chặn, không phải do code tự giác** (migration `20261109100000`): evaluation đã `done`/`failed` chỉ được đổi cờ chính thức; điểm tiêu chí và lỗi đánh dấu của nó không thêm, sửa, xoá được; đáp án và bài viết không sửa được sau khi nộp; audit log chỉ được thêm, kể cả với service_role.
- Điểm L/R do DB tự tính lại từ các dòng đáp án vừa ghi và bảng quy đổi, không tin số Core API truyền vào.

## 4. Thiết kế CSDL tự bảo vệ (✅)

- 32 bảng, 16 ràng buộc nghiệp vụ do **DB tự chặn**: FK ghép "đúng kiểu" (ADR-17), unique có điều kiện, trigger.
- Ví dụ: một bài chỉ có một kết quả chính thức; một yêu cầu chỉ có một Expert đang giữ; khoảng quy đổi band không chồng nhau.
- 100 test SQL chạy trên Supabase, tự rollback: 46 ràng buộc, 14 chọn đề Mock, 19 function nộp/chấm, 21 lưu bài, tự nộp và bất biến (2026-11-09).
- Bài Mock có yêu cầu Expert đang mở: điểm AI tự động chỉ là "preliminary" (không chính thức), attempt chờ Expert. Luật nằm trong function công bố điểm, nên luồng Expert làm sau không phải sửa lại.

## 5. Bảo mật và dữ liệu cá nhân (✅)

- RLS trên mọi bảng, **chỉ đọc**; mọi thao tác ghi qua Core API. Người khác xem bài trả 404 thay vì 403 để không lộ bài có tồn tại.
- Đáp án L/R nằm ở bảng riêng, không bao giờ gửi xuống trình duyệt trước khi nộp. Transcript Listening (chứa đáp án) bị thu quyền đọc theo **cột**: Learner gọi thẳng Supabase cũng không đọc được (rà soát 2026-11-09 phát hiện lỗ này).
- AI engine chỉ chạy trong mạng nội bộ, có secret header, không truy cập DB.
- Access token kiểm bằng khoá công khai ES256 của Supabase (JWKS), không dùng secret dùng chung: lộ `.env` của backend cũng không ký được token admin; token HS256 hay `alg=none` bị từ chối, có test (ADR-32).
- Đã tự kiểm thử tấn công thật (2026-11-24, `docs/quality-security-evaluation.md`): IDOR 13/13 trả 404, Learner gọi API Admin/Expert bị 403, RLS chặn tự đổi role; XSS chặn hai lớp: DOMPurify cho HTML đề (22/22 payload bị lọc) và CSP có nonce (mã chèn thẳng vào DOM vẫn không chạy, không `fetch` ra domain lạ được); không có SQL injection. Đã sửa: CORS phản chiếu mọi origin, thiếu header chống clickjacking, open redirect qua `next`/`returnUrl`, lỗi 500 lộ chi tiết. Chấm theo ISO/IEC 25010 + OWASP Top 10: 6,6 → 7,7/10.
- Rà soát lại trên production theo STRIDE + OWASP Top 10 (2026-12-14, `docs/security-audit-stride-owasp-2026-12-14.md`), Learner đăng nhập Google thật: 42 bảng RLS chỉ trả dữ liệu của chính mình, JWT `alg:none`/sửa chữ ký bị 401, thư viện 0 lỗ hổng. Tìm và sửa 3 lỗi: chấm lại AI tuỳ ý thay điểm chính thức (đã tái hiện trên production), RPC thống kê gọi được không cần đăng nhập (đã đóng trên DB thật: anon 401, Learner 403), 31 route bỏ sót kiểm tài khoản bị khoá. Mỗi lỗi có test chặn tái phát.
- Tự tấn công AI bằng prompt injection (2026-12-23, bộ thử chạy lại được `ai-engine/scripts/evaluate_prompt_injection.py`): phát hiện Task 1 và Speaking bị một số mẫu đẩy điểm lên tới 9.0, sửa prompt rồi đo lại trên bản đang chạy, mỗi mẫu 3 lần: Task 1 từ 21/27 lên 27/27, Speaking từ 18/27 lên 27/27; Task 2 giữ 8/8 (mỗi mẫu 1 lần). Điểm bài bình thường lệch không quá 0,02 band. **Chỉ nói "chặn được mọi mẫu đã thử", không nói "không thể bị tấn công".** Tìm và sửa thêm một lỗi giữa hai học viên: người này cài được nội dung vào câu trả lời dùng chung của gia sư AI mà người khác nhận; có test chặn tái phát.
- Giọng nói theo Nghị định 13/2023: xin đồng ý trước lần ghi đầu, bucket riêng tư, link ký ngắn hạn, tự xoá sau 180 ngày.

## 6. Luồng Expert sát thực tế vận hành (🔧, spec 003)

- **Điểm nghẽn là con người, không phải máy:** 3–10 Expert. Điều tiết bằng quota từng Learner **và** suất chung cả hệ thống theo sức chấm của Expert.
- Expert nhận sẵn điểm và nhận xét AI rồi sửa, rút ngắn thời gian chấm. Hệ thống ghi tiêu chí nào bị sửa và lý do khi lệch từ 1 band, làm dữ liệu đánh giá AI.
- Hạn 48 **giờ làm việc**, không tính cuối tuần; Expert được trả lại bài trong 2 giờ đầu.
- **Kỳ nghỉ lễ do Admin đặt:** hệ thống ngừng nhận yêu cầu mới, ngừng giao bài và tự lùi hạn của bài đang giao, nên không Expert nào bị tính quá hạn vì nghỉ lễ. Learner được báo trước khi thi Mock rằng bài chỉ có điểm AI.
- Quota kiểm và ghi trong một transaction có khoá, nên hai yêu cầu cùng lúc không vượt được (có test chạy đồng thời).

## 6b. Điểm Mock là lần gặp đề đầu tiên (✅, 2026-11-09)

- Learner chỉ chọn kỹ năng; **server** chọn ngẫu nhiên một đề trong bộ đề Mock mà Learner chưa từng làm. Không lặp đề; hết đề thì từ chối.
- Đề Mock không làm Practice được, không hiện ở danh mục, không đọc trước được kể cả gọi thẳng Supabase (RLS) hay API nội dung đề. Trước đây sửa URL `?mode=exam` là thi Mock được trên đề vừa luyện và xem đáp án: DB thật có 7 lượt như vậy.
- Luật nằm trong DB: trigger chặn Mock trên đề đã làm kể cả khi INSERT trực tiếp; khoá theo (Learner, kỹ năng) để bấm hai lần không ra hai bài. 14 test SQL.

## 7. Bài thi bị gián đoạn (✅ lưu bài + tự nộp; 🔧 Speaking hỏi lại, spec 004)

- ✅ Treo máy, đóng tab, khởi động lại: bài L/R/Writing tự lưu lên server (~2–3,5 s sau khi ngừng gõ, gõ liên tục thì ít nhất mỗi 12 s, có độ trễ ngẫu nhiên để không dồn cùng giây), làm tiếp được trên máy khác; đồng hồ do server giữ nên không gian lận được bằng cách tắt trang. Mất mạng thì giữ bài trên màn hình và thử lại với thời gian chờ tăng dần.
- ✅ Hết giờ chưa nộp: tự nộp "làm bao nhiêu chấm bấy nhiêu", hai lớp: cron của worker mỗi phút, và Learner nộp muộn thì server chấm bản đã lưu trước hạn (bỏ chữ gõ sau hạn) thay vì từ chối. Lưu sau hạn + 30 s bị DB từ chối. Nộp tay và cron cùng giây: DB khoá dòng attempt, chỉ một lần có hiệu lực (có test). Chạy thật 2026-11-09: 2 bài Mock kẹt từ 2026-11-02 đã được đóng.
- 🔧 Speaking: câu đang ghi dở được hỏi lại **một lần**; server ghi lại để không ai cố tắt trang nhiều lần để được trả lời lại.

## 8. Chịu tải khi 5.000 người cùng làm bài (🔧 thiết kế, 📏 phải đo)

**Bài toán:** tự lưu mỗi 15 s, 5.000 người cùng làm, tức tối đa **≈ 333 lượt lưu/giây** nếu ai cũng lưu đều. Đến hạn nộp, cả 5.000 bài nộp gần như cùng lúc.

**Hiện trạng:** Core API chạy 1 tiến trình uvicorn. ✅ 2026-11-24 đã sửa lỗi event loop bị chặn: 61 endpoint `async def` gọi client Supabase **đồng bộ** đổi thành `def` (chạy trong threadpool), có test chặn tái phát. 📏 6 request song song trước xếp hàng 0,4 → 2,0 s, sau 0,4 → 0,6 s; reload 4 trang Learner trung bình 1,73 s → 0,67 s (giảm ~62%, kèm sửa AuthGuard không chờ hồ sơ và gọi song song thẻ "Bước tiếp theo"). Chưa load test nhiều người (📏 cần đo).

**Giải pháp theo lớp:**

| Lớp | Cách làm | Tác dụng |
|---|---|---|
| Trình duyệt | Chỉ lưu khi có thay đổi; chờ ngừng gõ 3 s; tối đa 15 s; **lệch ngẫu nhiên** 12–18 s; L/R chỉ gửi câu vừa đổi | Người không gõ không tạo tải; tránh 5.000 người lưu cùng một giây |
| Trình duyệt | Luôn giữ bản trong `localStorage`; server bận (429/503) thì lùi lại theo `Retry-After` | Quá tải không làm mất bài, chỉ lưu chậm hơn |
| Core API | Endpoint gọi DB chạy trong thread pool; nhiều worker uvicorn; Core API không giữ trạng thái nên nhân bản được sau load balancer | Bỏ nút cổ chai event loop; mở rộng ngang |
| Redis (write-behind) | Lượt lưu ghi vào Redis (dưới 1 ms); một tiến trình gom lại mỗi 1–2 s và ghi **một lệnh** xuống Postgres cho cả lô. Nộp bài đọc Redis trước. Redis hỏng thì ghi thẳng DB | Từ hàng trăm lượt ghi/giây xuống vài lệnh ghi theo lô mỗi giây |
| Bảo vệ | Mỗi bài tối đa 1 lượt lưu / 3 s; giới hạn kích thước; số phiên bản để bỏ lượt lưu cũ đến muộn | Client lỗi không làm sập hệ thống; lưu lại nhiều lần vẫn an toàn |

**Lúc hết giờ:** nộp bài chỉ là một transaction nhỏ nên nhận 5.000 bài được ngay. Phần chậm là **chấm**: Writing gọi LLM, Speaking cần GPU. Hệ thống nhận và lưu hết, xếp hàng đợi, ưu tiên Mock, báo vị trí và thời gian chờ ước tính. Đây là điểm cần nói thẳng: một GPU chấm khoảng 30 bài Speaking/giờ (📏), nên 5.000 bài cần nhiều GPU hoặc chờ.

**Bằng chứng cần có trước khi bảo vệ:** load test (k6 hoặc Locust) tăng dần tới 5.000 người ảo, đo p95 thời gian lưu, tỉ lệ lỗi, và **kiểm không mất dữ liệu**: bản cuối ở client trùng bản trong DB. Đưa biểu đồ vào Chương IV.

## 9. Lộ trình học: luật kết hợp mô hình năng lực (✅ 2026-11-11, ADR-23)

- **Luật** quyết định làm gì: kỹ năng cách mục tiêu xa nhất, người mới làm bài chẩn đoán, còn ≤ 14 ngày tới ngày thi thì ưu tiên Mock.
- **Mô hình năng lực Elo** (dạng Rasch 1 tham số, nền tảng của IRT trong khảo thí) đo yếu ở dạng câu nào và chọn phần đề **vừa sức**: xác suất làm đúng dự đoán gần 70%, đủ thử thách mà không nản.
- Độ khó từng câu suy ra từ tỉ lệ đúng của mọi Learner, có làm mượt cho câu ít người làm. Dạng câu dưới 6 câu chưa bị coi là điểm yếu, tránh kết luận từ dữ liệu quá ít.
- Không cần huấn luyện, không thêm bảng, mỗi gợi ý kèm 1 câu lý do giải thích được.
- **Bằng chứng đã có:** 58 unit test theo từng ca (người mới, hoà gap/band, dạng câu < 6 câu, gần ngày thi có/không Mock, hết đề trong 14 ngày, đạt mục tiêu, bài chờ Expert, bài làm phần đề, band tự nhập) chạy < 0,2 s, không cần DB; đã test trên trình duyệt (thẻ, link 1 click, Mock). API ~1,4 s gồm xác thực.
- **Đã diễn thử SC-007 (2026-11-11, qua API thật, tài khoản Learner test):** làm đề chẩn đoán Listening được gợi ý (31/40, band 7.0) → ưu tiên chuyển sang Reading (thiếu 7.0 band), điểm yếu Matching thành thạo 27% (25 câu). Làm 3 phần Reading được gợi ý: Matching 27% → 30% → 33%, phần vừa làm rời khỏi danh sách (luật 14 ngày), sau phần thứ 3 điểm yếu chuyển sang True/False/Not Given 30%. Script: trả lời đúng theo xác suất cố định, seed 7.
- **Giới hạn nói trước:** Learner yếu thì mọi phần đề đều dưới vùng 60–75%, hệ thống chọn phần gần 70% nhất (≈ 0,33–0,42), chưa có đề dễ hơn để đưa vào vùng mục tiêu.

## 8b. Kiến trúc tiến hoá theo số đo (🔧, ADR-24 đến ADR-28)

- Đo hiện trạng bằng k6 **trước** khi đổi, rồi đo lại **sau**: biểu đồ trước và sau là bằng chứng mạnh nhất.
- Mỗi thành phần thêm vào gắn với một vấn đề cụ thể: client Postgres async có pool (event loop bị chặn), Redis Streams (tải ghi tự lưu), Traefik và nhiều bản sao Core API (mở rộng ngang), hàng đợi ưu tiên (bài Mock đến dồn), GPU thuê theo giờ (mở rộng chấm Speaking), OpenTelemetry + Prometheus + Grafana + Sentry (thấy và chứng minh).
- Demo: chạy k6 và mở dashboard Grafana cùng lúc; bật thêm một pod GPU và cho thấy hàng đợi Speaking giảm nhanh hơn.
- **Đã làm một bước (✅ 2026-11-13, ADR-32):** đo trên trình duyệt thấy lọc kỹ năng mất 0,5–1,1 s dù chỉ có 53 đề; cùng request không token chỉ 3 ms, 4 request song song mất 1 624 ms (xếp hàng). Nguyên nhân: mỗi request gọi GoTrue và `profiles` đồng bộ trong `async def`. Kiểm token bằng JWKS tại chỗ + cache hồ sơ 60 s: lọc (cache hit) 410 ms → 3 ms, 4 request song song → 8 ms, tải trang Luyện đề 6,9 s → 1,1 s. Ví dụ cụ thể cho "đo trước, sửa đúng chỗ, đo lại".
- **Biết khi nào không dùng:** không Kubernetes, Kafka, Temporal (ADR-28) vì nhóm 3 người, 1 tháng, quy mô thiết kế không cần. Pattern đã có sẵn: `grading_runs` + cron quét lại chính là **transactional outbox**.
- Chi phí: GPU thuê theo giờ, dự kiến dưới 200.000 đ cho load test và ngày bảo vệ.

## 9b. Quản lý Service AI: truy vết được, đổi được, không làm hỏng chấm bài (✅ code + kiểm với dịch vụ thật 2026-11-22; ✅ nghiệm thu giao diện Admin 2026-11-23, trừ phần cần key thật; spec 008, ADR-33)

- **Mỗi lượt chấm một trace**, nhóm theo attempt; mỗi lần gọi LLM trong trace mang tên prompt (`writing/common/cc`...) và nối với phiên bản prompt. Đo trên một bài Task 2 thật: 1 span + 5 lần gọi, **tổng token trong trace khớp đúng** số engine trả về để tính chi phí (11 451 vào / 5 626 ra).
- **Admin đổi model, tham số, API key trong app, không khởi động lại gì**; **bắt gọi thử trước khi lưu**: thử với model không tồn tại → DashScope trả `model_not_found`, key sai → `invalid_api_key`, cả hai đều không được lưu. Có hiệu lực ≤ 60 s; lượt đang chạy giữ cấu hình đã lấy.
- **Key không bao giờ ra khỏi server dạng rõ**: mã hoá Fernet trong bảng không có policy RLS, audit chỉ ghi 4 ký tự cuối; quét log Core và log engine sau các lần gọi thử: 0 lần xuất hiện; test tự động quét response và audit của luồng thay key (SC-011).
- **Sức khoẻ 6 service** (LLM, Jev, Langfuse, Whisper, wav2vec2, đồng bộ cấu hình) trong 1,5 s, không nạp model vài GB chỉ để kiểm.
- **Chạy lại chấm** 1 hoặc ≤ 50 bài, luôn tạo evaluation mới (không ghi đè, constitution II); test SQL 30/30 trên Supabase thật, gồm "bấm chạy lại hai lần liên tiếp thì lần sau bị bỏ qua".
- **Tìm nguyên nhân AI lệch Expert**: chênh lệch chia theo phiên bản prompt, model, dạng đề, khoảng band; trang so sánh hai cột trên cùng bài (63/63 vị trí lỗi khớp văn bản); độ lệch gửi lên trace dạng score để lọc ngay trên Langfuse.
- **Lỗi tìm ra khi kiểm với dịch vụ thật** (nên kể, cho thấy quy trình): API cấp thấp của Langfuse SDK không mã hoá `/` trong tên prompt (danh sách prompt rỗng, test mock không bắt được); Langfuse Cloud gỡ API đọc trace v1 ngày 2026-11-16; route Admin gọi DB đồng bộ trong `async def` chặn cả API (chạy lại 50 bài ≈ 15 s đứng) → sau sửa, route nhẹ vẫn 1–4 ms khi route Admin chậm nhất đang chạy.
- **Nhà cung cấp tăng giá thì sao?** Alibaba không có API trả giá, nên hệ thống đọc trang giá chính thức (bản Markdown, đúng vùng Singapore mà engine gọi) 2 lần mỗi ngày, có nút kiểm ngay và nguồn dự phòng LiteLLM. Giá đổi → tự cập nhật, ghi audit kèm giá cũ/mới và nguồn. **Chi phí mỗi lượt chấm được chốt lúc chấm** (`grading_runs.cost_usd`), nên giá mới chỉ áp cho lượt sau, lịch sử không bị tính lại. Lưu giá niêm yết, không lưu giá khuyến mãi, để cảnh báo ngân sách thà dư còn hơn thiếu. Đo thật: một lượt Speaking chấm lại dùng 2 model, 19 913 / 10 514 token, $0.0101, khớp tính tay.
- **Nghiệm thu giao diện cũng tìm ra lỗi**: ô lọc "Lệch từ" nhảy về 1 khi xoá để gõ lại; "chưa rõ chi phí" báo sai lý do (thiếu giá thay vì thiếu token của lượt cũ); lưu form ghi audit cả khi không đổi gì; mã thô `grading_failed`, `per_prompt` lộ ra giao diện. Đã sửa, có test.
- **Giới hạn nên tự nói**: đồng bộ giá phụ thuộc cấu trúc trang giá Alibaba (đổi cấu trúc thì rơi về LiteLLM, cả hai lỗi thì giữ giá cũ và báo lỗi); 80 lượt chấm trước spec 008 không có token nên không tính được chi phí; danh sách 8 bước AI lặp ở 3 nơi (engine, Core, frontend).

## 10. Quy trình làm phần mềm (✅)

- Spec-driven development (GitHub Spec Kit): spec, plan, tasks, rồi mới code; mỗi tính năng có tiêu chí thành công đo được.
- Một tài liệu gốc (`docs/source-of-truth.md`) cho yêu cầu, quy tắc, CSDL, ADR; sửa thiết kế thì sửa tài liệu cùng commit.
- Mỗi quyết định kiến trúc ghi lý do và phương án bị loại (ADR).

---

## Câu hỏi hội đồng dễ hỏi

| Câu hỏi | Ý chính để trả lời |
|---|---|
| AI chấm có chính xác không? | Có số đo cho từng phần (mục 1, 2); nói rõ nhãn chưa kiểm chứng và chưa hiệu chuẩn với giám khảo; Expert sửa điểm AI là nguồn dữ liệu để đo tiếp |
| Sao không dùng Whisper để chấm phát âm luôn? | Whisper tự sửa lời; trình bày phép đo và cổng quyết định ở mục 1 |
| Hệ thống khác gì PREP / ELSA đang có trên thị trường? | Mục 1b: dựa trên bằng chứng từ bài mẫu công khai; nói rõ là suy luận; nêu chỗ PREP hơn (trọng âm, dữ liệu lớn) và chỗ nhóm làm khác (một lần chấm cho mỗi tiêu chí, xét lạc đề, làm tròn theo IELTS) |
| Sao không để LLM cho điểm phát âm? | LLM không nghe được audio; điểm phải dựa trên tín hiệu đo được |
| Nhiều người dùng cùng lúc thì sao? | Mục 8: tách tải lưu bài (giải được) và tải chấm (giới hạn bởi GPU/LLM, xử lý bằng hàng đợi); có số load test |
| Mất điện giữa giờ thi? | Mục 7 |
| Học viên gian lận bằng cách tắt trang? | Đồng hồ ở server; Speaking chỉ hỏi lại một lần và server ghi lại |
| Học viên luyện trước đề rồi thi thử để lấy band cao? | Mục 6b: đề Mock do server chọn ngẫu nhiên, chưa từng làm, không xem trước được; DB chặn |
| DB đảm bảo "không ghi đè" thế nào, hay chỉ do code? | Trigger trong DB (mục 3): kể cả service_role cũng không sửa được điểm đã chấm, bài đã nộp, audit log; có test chứng minh |
| Learner tự gọi Supabase bằng anon key thì đọc được gì? | Chỉ dữ liệu RLS cho phép; không ghi được bảng nào; không đọc được đáp án và transcript (quyền theo cột); có test (NFR-11) |
| Dữ liệu giọng nói có an toàn không? | Mục 5 và Nghị định 13 |
| Sao lộ trình không dùng recommendation system hay deep learning? | Collaborative filtering cần nhiều người dùng và hỏng ở người mới; deep knowledge tracing cần hàng triệu lượt trả lời để huấn luyện; LLM mỗi lần một khác và khó kiểm thử. Elo chạy được với ít dữ liệu, giải thích được, kiểm thử được (mục 9, ADR-23) |
| Sao không dùng Kubernetes hay Kafka? | Mục 8b: quy mô và nhân lực không cần; nêu thứ đang dùng thay thế và vì sao đủ |
| Sao Expert thấy điểm AI, không sợ bị ảnh hưởng? | Chủ ý để Expert làm nhanh hơn; vì vậy báo cáo không coi điểm Expert là phép đo độc lập mà đo tỉ lệ và mức Expert sửa |

## Giới hạn nên tự nói trước

- Band P là ước lượng độ dễ hiểu, ngưỡng tạm.
- Writing Task 2 chưa đạt mục tiêu 60 s.
- Chưa đo tốc độ chấm Speaking trên máy không có GPU.
- Chưa có số load test (mục 8) cho tới khi chạy xong.
- Kho đề Mock nhỏ (4–5 đề mỗi kỹ năng): Learner làm hết thì không thi thử được nữa cho tới khi có đề mới; kho Practice cũng mỏng đi (Writing 2, Speaking 1 đề).
- "Đúng 1 kết quả chính thức" thực tế DB chặn "tối đa 1"; "ít nhất 1" do function công bố điểm bảo đảm.
- Bảng quy đổi band chặn khoảng chồng nhau nhưng chưa chặn khoảng hở; suất Expert chung (BR-20) và kỳ nghỉ lễ (BR-22) chưa có ràng buộc DB (luồng Expert chưa code).
- Tham số lộ trình (Elo, ngưỡng, vùng 60–75%) là giá trị khởi đầu, chưa hiệu chỉnh bằng dữ liệu người học thật; chưa chứng minh được lộ trình làm tăng band.
