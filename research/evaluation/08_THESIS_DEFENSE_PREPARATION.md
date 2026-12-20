# 08. Chuẩn bị bảo vệ trước hội đồng

> Mọi số liệu dưới đây được lấy trực tiếp từ `evaluation/reports/tier1_results.json`, `evaluation/reports/simulated_verification.json`, `evaluation/reports/tier2_results.json` và `evaluation/reports/tier34_pipeline_check.json`. Không điền số ước đoán.

## 1. Thông điệp chính (nói trong 60 giây)

"Nhận xét của hội đồng là đúng: hệ thống mới giải thích được **cách** đề xuất, chưa chứng minh được tác động lên điểm số. Nhóm tách câu hỏi 'có hiệu quả không' thành bốn mắt xích, mỗi mắt xích đo bằng phương pháp phù hợp:

1. **Đo đúng?** Mô hình năng lực Elo được kiểm chứng pipeline bằng mô phỏng và minh hoạ quy trình dự đoán câu trả lời tương lai trên dữ liệu hiện có (chia theo thời gian), so với các baseline gồm hồi quy logistic, Naive Bayes và Decision Tree theo gợi ý của hội đồng.
2. **Chọn đúng?** Một người đánh giá có IELTS 8.0 chấm mù gợi ý của hai engine và giáo trình chung trên 20 hồ sơ giả định (chấm lại 5 hồ sơ cùng ngày, nhãn xáo lại: ICC(A,1) = **0,996** [0,989; 1,000], giữ lựa chọn tốt nhất 5/5 — cận trên vì khoảng cách ngắn).
3. **Được dùng & Học tốt hơn?** Nhóm đã deploy hạ tầng đo lên hệ thống thật (log đang bật, thực nghiệm chưa bật), thuật toán giữ nguyên bản đã đánh giá, và pipeline phân tích thống kê đã được kiểm chứng trên dữ liệu mô phỏng."

## 2. Vì sao chọn phương pháp này

| Lập luận | Bằng chứng |
|---|---|
| Đề xuất học tập phải đánh giá theo mục tiêu học, không theo "người dùng có bấm không" | Manouselis et al. 2011; Erdt et al. 2015 |
| Không một kiểu đánh giá nào đủ: offline, đánh giá định tính bởi người chấm và online đo những thứ khác nhau | Shani & Gunawardana 2011; Beel et al. 2013 |
| Elo được đánh giá chuẩn bằng dự đoán câu kế tiếp | Pelánek 2016, 2017 |
| Baseline đơn giản thường mạnh, nên phải so công bằng | Ferrari Dacrema et al. 2019 |
| Ít người dùng thì dùng micro-randomization và ANCOVA để tăng power | Klasnja et al. 2015; Vickers & Altman 2001 |

## 3. Vì sao không chọn cách khác

| Phương án | Lý do không chọn làm chính |
|---|---|
| Thay thuật toán bằng Naive Bayes / Decision Tree | Không có nhãn "lộ trình đúng" để huấn luyện. Hai mô hình này được dùng **đúng chỗ**: làm baseline dự đoán (Tầng 1) |
| Deep learning (DKT), học tăng cường | Cần nhiều dữ liệu. Tài liệu cho thấy mô hình đơn giản mở rộng hợp lý đạt mức gần như vậy (Khajah et al. 2016); RL trong giáo dục khó vượt baseline tốt (Doroudi et al. 2019) |
| Dùng LLM chấm lộ trình | Chưa có bằng chứng LLM là người chấm đáng tin cho nhiệm vụ này; lại khó tái lập |
| Chỉ Precision/Recall trên "bài người học làm kế tiếp" | Chỉ đo bắt chước hành vi. Dữ liệu đã bị chính hệ thống ảnh hưởng (feedback loop) |
| Chỉ khảo sát hài lòng | Hài lòng khác học được (Knijnenburg et al. 2012) |
| Chỉ pre/post một nhóm | Không tách được hiệu quả của lộ trình khỏi tiến bộ tự nhiên và regression to the mean |

## 4. Kịch bản trình bày kết quả (tương ứng Slide 3–7)

1. **Tầng 1 (mô phỏng & dữ liệu thật hiện có):** Trên 60 learner mô phỏng theo Rasch, Elo đạt AUC **0,770** [0,744; 0,795], tiệm cận Oracle (**0,814**) và vượt hẳn M0 (**0,500**) cũng như M1 độ khó (**0,660**), xác nhận pipeline hoạt động đúng. Trên dữ liệu thật tại mốc chia 0,7 (573 câu / 15 bài / 4 người học, chủ yếu là tài khoản test của nhóm), Elo đạt AUC **0,634** [0,360; 0,845]; trên dữ liệu test, logistic nhỉnh hơn Elo (Δ **+0,109**, CI `[+0,001; +0,303]`) nhưng trên mô phỏng hai mô hình gần như ngang nhau (**0,767** so với **0,770**). Đây là giả thuyết cần kiểm tra lại trên người học thật; nhóm **không** kết luận Elo hơn hay kém baseline trên dữ liệu hiện có.
2. **Tầng 2 (chấm mù 20 hồ sơ giả định, vòng 1):** Một người đánh giá có IELTS 8.0 chấm mù 3 danh sách (nhãn ẩn X/Y/Z xáo ngẫu nhiên) theo 6 tiêu chí 1–5. Điểm composite trung bình: Engine B **3,73** (SD 0,54), Engine A **3,18** (SD 0,61), B1 giáo trình chung **2,54** (SD 0,76). Friedman χ² = **17,2**, **p < 0,001** (0,0002), Kendall’s W = **0,43**. Sau hiệu chỉnh Holm: B − B1 = **+1,18** `[+0,68; +1,63]` (p = **0,0025**), A − B1 = **+0,64** `[+0,10; +1,12]` (p = **0,035**), A − B = **−0,54** `[−0,83; −0,26]` (p = **0,013**). *Theo một người đánh giá có IELTS 8.0 chấm mù trên 20 hồ sơ giả định, cả hai engine cá nhân hoá được chấm hợp lý hơn giáo trình chung; Engine B được chọn tốt nhất ở 12/20 hồ sơ* (so với A 5/20, B1 3/20). Độ nhất quán chấm lại (5 hồ sơ, cùng ngày, nhãn xáo lại): ICC(A,1) composite = **0,996** [0,989; 1,000], ICC tiêu chí = **0,989**, trùng tuyệt đối **96,7%** điểm tiêu chí, giữ lựa chọn tốt nhất **5/5**; vì chấm lại cách ~8 giờ nên đây là cận trên.
3. **Phát hiện & 4 hướng cải tiến ưu tiên:** A và B chọn cùng kỹ năng ưu tiên ở 20/20 hồ sơ, khác ở cách đóng gói danh sách. A đạt Khả thi rất cao (**4,90**) nhờ chia nhỏ từng phần, nhưng bị trừ ở Đầy đủ (**2,35** vs **3,70**) và Trình tự (**2,45** vs **3,85**) vì lặp đề cũ (49/60 mục) và thiếu thi thử định kỳ. Ngoài ra, với người học mới hoặc lệch đều, lộ trình chẩn đoán đa kỹ năng được chấm cao hơn. Bốn cải tiến sau bảo vệ: (1) chẩn đoán đa kỹ năng khi khởi động nguội; (2) ưu tiên đề chưa làm trước đề cũ; (3) sắp phần đề tăng dần; (4) nhắc thi thử theo chu kỳ.
4. **Tầng 3 và Tầng 4 (đã deploy hạ tầng đo, chờ người học thật):** Production đang chạy `main = 470ce0e` (merge PR #17 ngày 19/12/2026); 5 file thuật toán Engine A/B giữ nguyên bản đã đánh giá (`evaluated-2026-12-18` = `4a21ea5`). Hai migration (`20261219120000` và `20261219150000`) đã áp; hệ thống đang bật ghi log từ 19/12 08:05, còn thực nghiệm chia nhóm (`A/A`, `MRT`, `RCT`) vẫn tắt. Một lần chạy thử A/A (~2 giờ) và 1 lượt bấm gợi ý bằng tài khoản test trên production đã được ghi đúng đề ở vị trí 1, đúng chủ tài khoản và thời điểm; dữ liệu hiện chỉ từ tài khoản nội bộ nên chưa trình bày như kết quả (chi tiết tại [12_TIER3_TIER4_PROTOCOL_AND_ANALYSIS_PLAN.md](12_TIER3_TIER4_PROTOCOL_AND_ANALYSIS_PLAN.md) §12–12.1 và [consent/phieu-dong-y-tham-gia-nghien-cuu.md](consent/phieu-dong-y-tham-gia-nghien-cuu.md)).

## 5. Câu hỏi phản biện có thể gặp

**1. "Vậy rốt cuộc hệ thống có hiệu quả không?"**
Trả lời tách theo từng tầng:
- Tầng 1: pipeline đã được kiểm chứng trên mô phỏng (Elo AUC **0,770** gần Oracle **0,814**), còn dữ liệu thật hiện tại phần lớn là tài khoản test (4 learner ở split 0,7) nên chỉ minh hoạ quy trình.
- Tầng 2: **Theo một người đánh giá có IELTS 8.0 chấm mù trên 20 hồ sơ giả định, cả hai engine cá nhân hoá được chấm hợp lý hơn giáo trình chung; Engine B được chọn tốt nhất ở 12/20 hồ sơ.**
- Tầng 3–4: đã sẵn sàng hạ tầng và phân tích, chưa có kết quả; chưa thu thập trên người học thật nên nhóm **không** tuyên bố hệ thống đã giúp người học tiến bộ; đây là mục tiêu thực nghiệm sau bảo vệ.

**2. "Đánh giá của 1 người chấm có chủ quan không?"**
Có rủi ro chủ quan vì chỉ có 1 người đánh giá (IELTS 8.0, không phải chuyên gia giảng dạy). Để giảm thiên lệch, nhóm đã:
- chấm mù với 3 nhãn ẩn X/Y/Z xáo ngẫu nhiên theo từng hồ sơ;
- dùng 5 hồ sơ luyện tập đầu để người chấm làm quen thang điểm;
- kiểm tra thao tác (manipulation check): B1 là giáo trình chung bị chấm "Cá nhân hoá" thấp nhất (**1,60** so với Engine B **3,35**, r = +0,94 và Engine A **2,60**);
- chấm lại 5 hồ sơ với nhãn X/Y/Z xáo lại: ICC(A,1) = **0,996**, giữ nguyên lựa chọn tốt nhất 5/5. Nhóm nói rõ đây chỉ là độ nhất quán của **chính** người chấm trong thời gian ngắn (cùng ngày), có thể chịu ảnh hưởng trí nhớ; nó **không** thay thế được việc có thêm người chấm thứ hai.

**3. "Sao không dùng Naive Bayes / Decision Tree như gợi ý?"**
Nhóm có đưa cả hai vào đánh giá dự đoán câu trả lời ở Tầng 1. Trên dữ liệu hiện có (split 0,7 gồm 573 câu của 4 người học, chủ yếu là tài khoản test): M6 Decision Tree đạt AUC **0,716** `[0,604; 1,000]`, M7 Naive Bayes đạt AUC **0,694** `[0,503; 1,000]`, M5 Logistic đạt **0,723** `[0,596; 1,000]`, so với Elo **0,634** `[0,360; 0,845]`. Trên mô phỏng 60 learner ảo: M6 đạt **0,701**, M7 đạt **0,762**, M5 đạt **0,767** so với Elo **0,770**. Chúng hữu ích để dự đoán câu trả lời kế tiếp nhưng không tự đóng vai bộ đề xuất trực tiếp vì thiếu nhãn "bài gợi ý đúng" để học có giám sát.

**4. "Vì sao có 2 engine và vì sao A được chấm thấp hơn B?"**
Engine A ("Bước tiếp theo") và Engine B ("Lộ trình cá nhân") xuất phát từ hai thẻ tính năng trên giao diện và thực tế chẩn đoán **cùng kỹ năng ưu tiên ở 20/20 hồ sơ** (tiêu chí Phù hợp gần tương đương: A **3,95** vs B **4,10**). Khác biệt nằm ở **cách đóng gói danh sách**: A chia nhỏ từng phần đề (47/60 mục) nên đạt Khả thi rất cao (**4,90** vs **3,95**), nhưng kho đề practice nhỏ khiến A lặp lại đề làm từ ≥ 14 ngày trước ở **49/60** mục và chỉ chèn thi thử khi còn ≤ 14 ngày (**2/20** hồ sơ), nên bị trừ ở Đầy đủ (**2,35** vs **3,70**) và Trình tự (**2,45** vs **3,85**). Hướng cải tiến sau bảo vệ là hợp nhất hai engine về một mô hình người học và kết hợp khả năng chia nhỏ của A với độ phủ thi thử của B.

**5. "Vì sao người học mới lại thấy giáo trình chung tốt hơn?"**
Ở V01 (chưa làm bài nào), V02 (chưa đủ band các kỹ năng) và V20 (4 kỹ năng lệch đều nhau), người chấm đánh giá B1 cao hơn vì B1 trải đều nhiều kỹ năng giúp thu thập dữ liệu đầu vào, trong khi cả Engine A và Engine B dồn toàn bộ 3 gợi ý vào duy nhất 1 kỹ năng ưu tiên. Đây là phát hiện có giá trị từ đánh giá mù và được đưa thành cải tiến ưu tiên số 1: bổ sung lộ trình chẩn đoán đa kỹ năng cho giai đoạn khởi động nguội.

**6. "Sao không so với hệ thống thương mại khác?"**
Không truy cập được thuật toán và dữ liệu của họ, nên so sánh sẽ không công bằng. Nhóm so với các chiến lược có thể tái lập: giáo trình chung B1, các mô hình baseline ở Tầng 1, và so sánh song song hai engine hiện có của chính hệ thống.

**7. "Dữ liệu ít vậy kết luận có tin được không?"**
- Mọi chỉ số có khoảng tin cậy 95% (bootstrap theo người học ở Tầng 1; bootstrap và Wilson ở Tầng 2).
- Cỡ mẫu Tầng 3–4 được tính trước (05 §5).
- Dữ liệu hiện tại được ghi nhận trung thực là dữ liệu test nội bộ (Tầng 1) hoặc hồ sơ giả định (Tầng 2); không dùng mô phỏng để thay thế kết luận trên người học thật.

**8. "Có rò rỉ dữ liệu không?"**
Có một nguồn đã được nhận diện: độ khó câu trong production dùng mọi lượt trả lời. Khi đánh giá Tầng 1, độ khó chỉ tính từ dữ liệu trước mốc thời gian cắt.

**9. "Con số 70% lấy từ đâu?"**
Đó là giá trị khởi đầu theo ý tưởng vùng phát triển gần (`journey_constants.py`). Có tài liệu lý thuyết đề xuất khoảng 85% (Wilson et al. 2019); việc hiệu chỉnh ngưỡng này cần dữ liệu người học thật khi có log ở Tầng 3–4.

**10. "Nhóm đối chứng bị thiệt?"**
Nhánh đối chứng MRT là phần đề hợp lệ cùng kỹ năng chọn ngẫu nhiên; nhánh đối chứng RCT là giáo trình chung — vẫn là bài học hợp lệ, và người học tự chọn bài khác được. Thời gian ngắn, có consent, rút lui được. Hết thực nghiệm thì mọi người nhận phương pháp được chấm tốt hơn.

**11. "Tái lập kết quả như thế nào?"**
Có snapshot dữ liệu, seed cố định (`20261218`), `SHA-256` của file chấm và commit hash. Packet và key gửi người chấm được đóng băng kèm SHA-256 (`data/vignettes_frozen_2026-12-18/`). Các script đánh giá gọi trực tiếp hàm production, không chép lại thuật toán; chạy lại cho ra kết quả giống hệt.

**12. "Người học tiến bộ có phải nhờ hệ thống hay vì họ tự học thêm?"**
Pre/post một nhóm không trả lời được câu này. Vì vậy cần random (micro-random và RCT ở Tầng 4). Phần quan sát không đối chứng chỉ được trình bày là mô tả.

**13. "Đóng góp khoa học là gì?"**
- Một framework đánh giá 4 tầng theo chuỗi giá trị áp dụng được cho hệ luyện IELTS khi còn ít người dùng thật.
- Bộ dữ liệu kịch bản hồ sơ giả định và quy trình chấm mù tái sử dụng được cho các vòng cải tiến thuật toán về sau.
- Phát hiện từ đánh giá mù cho thấy khác biệt giữa hai engine gắn với cách đóng gói danh sách và giai đoạn khởi động nguội (chưa phải kết luận nhân quả).

**14. "ICC gần bằng 1 có đáng ngờ không?"**
Có thể đặt câu hỏi đó. Vòng 2 được chấm lại trong cùng ngày (cách ~8 giờ) nên người chấm có thể còn nhớ hồ sơ; nhóm đã xáo lại nhãn X/Y/Z để giảm việc nhớ theo chữ cái, và sau khi giải mã thì người chấm vẫn cho cùng điểm cho cùng phương pháp. Vì vậy nhóm chỉ trình bày con số này là **cận trên của độ nhất quán ngắn hạn**, không dùng nó để khẳng định độ tin cậy của đánh giá. Bước tiếp theo đúng là thêm người chấm thứ hai độc lập và chấm lại sau ≥ 1 tuần.

**15. "Tầng 3–4 đã làm được gì, sao chưa bật thực nghiệm?"**
Nhóm đã deploy đầy đủ hạ tầng Tầng 3–4 lên production (`main = 470ce0e`, ngày 19/12/2026): ghi log hiển thị và lượt bắt đầu bài (kể cả bài practice làm tiếp), lịch sử đổi mục tiêu, form đồng ý tham gia (opt-in, rút lui được), chia nhóm `A/A`, `MRT`, `RCT` (đối chứng = giáo trình chung B1), trang Admin "Đánh giá gợi ý", và pipeline phân tích trong `evaluation/`. Hiện chỉ bật `logging_enabled` từ 19/12 08:05 và đã quan sát được 1 lượt gắn nguồn đúng trên production bằng tài khoản test; thực nghiệm chia nhóm vẫn đang tắt vì ba lý do: (1) chưa có người học thật ngoài nhóm; (2) thực nghiệm chia nhóm cần sự đồng ý rõ ràng của người học và có thể cần xét duyệt đạo đức; (3) chạy thực nghiệm ngay trước bảo vệ sẽ làm rối phiên bản đang trình bày. Dữ liệu log hiện chỉ từ tài khoản nội bộ nên không trình bày như kết quả Tầng 3–4.

**16. "Kết quả mô phỏng Tầng 3–4 có ý nghĩa gì?"**
Số liệu mô phỏng chỉ chứng minh code phân tích thống kê chạy đúng (không phát hiện nhầm khi không có tác động và phát hiện được khi có tác động biết trước); nó không nói gì về tác động trên người học thật. Cụ thể từ `evaluation/reports/tier34_pipeline_check.json` (seed `20261218`): sai số loại I MRT **4,5%** (ngưỡng 2%–9%, n = 200), độ phủ CI 95% của MRT đạt **92,5%** với sai lệch log-OR **−0,0061** (n = 200), power RCT ở 33 người/nhóm (`d = 0,5`, `ρ = 0,7`) đạt **78,8%** (ngưỡng 70%–90%, n = 500) và sai số loại I RCT đạt **4,0%** (n = 500), kèm kiểm tra SRM phát hiện lệch 60/40 (`p = 2,54e−10`) và không báo nhầm ở 50/50 (`p = 1,0`).

**17. "Trang Admin cho thấy gì?"**
Trang `/admin/recommendation-evaluation` (chỉ Admin truy cập, có banner cảnh báo vàng khi dữ liệu hiện chủ yếu từ tài khoản nội bộ) gồm 4 tab: (1) **Tổng quan 4 tầng**: khung 4 tầng, số liệu Tầng 1–2 và 6 kiểm chứng pipeline đọc từ snapshot kết quả tĩnh; (2) **Hành vi (Tầng 3)**: phễu `impressions → start_and_keep_24h → hoàn thành chấm → follow_7d / retention_7d` theo engine, rank 1–3 và diễn biến theo ngày; (3) **Thực nghiệm (Tầng 4)**: số người đồng ý/rút lui, phân bổ `treatment`/`control` kèm kiểm tra lệch tỷ lệ SRM và khu vực bật/tắt cờ có Audit Log; (4) **Cá nhân hoá & mục tiêu**: phân bố kỹ năng ưu tiên theo engine, top dạng yếu, độ đa dạng danh sách và lịch sử đổi band mục tiêu. Mọi dữ liệu hiện tại đều là dữ liệu kiểm tra từ tài khoản nội bộ, không trả `learner_id` hay email. Về dòng `"đã loại 0 tài khoản nội bộ"`: danh sách loại trừ hiện cố ý để trống để trang hiển thị được dữ liệu kiểm tra hệ thống; khi có người học thật, nhóm sẽ thêm tài khoản của nhóm vào danh sách loại trừ trước khi phân tích. Về bảng `"Khung đánh giá 4 tầng"` trên trang: bảng này đọc từ file kết quả đóng băng ngày 19/12 nên ghi trạng thái trước khi deploy; trạng thái mới nhất là Slide 2.

**18. "Deploy trước bảo vệ có làm thay đổi phiên bản đã được đánh giá không?"**
Không. Kiểm tra đối chiếu trực tiếp cho thấy 5 file thuật toán của Engine A và Engine B (`next_step_rules.py`, `suggestion_picker.py`, `journey_constants.py`, `roadmap_matcher.py`, `roadmap_strategies.py`) không hề thay đổi giữa bản `470ce0e` đang chạy trên production và bản `4a21ea5` đã đánh giá ở Tầng 1–2 (đã gắn tag `evaluated-2026-12-18`). Phần thêm vào chỉ là ghi log đọc ngầm không chặn luồng người học và các tính năng thực nghiệm đang tắt mặc định; ngoài ra nhóm có sẵn quy trình rollback nhanh bằng tắt cờ hoặc deploy lại image tag `4a21ea5` trên GitHub Actions / Vercel.

**19. "Bản chạy thử phát hiện được gì?"**
Đợt chạy thử A/A phát hiện 2 giới hạn đo lường **trước khi** có dữ liệu thật (`12_TIER3_TIER4_PROTOCOL_AND_ANALYSIS_PLAN.md` §12): (1) người học bấm gợi ý mở lại bài practice làm dở chưa gắn `rec_impression_id` khiến tỉ lệ bắt đầu bị đếm thiếu — đã sửa, thêm `rec_attributed_at` và deploy trong bản `470ce0e`; (2) thoát bài practice dở làm bài bị xoá hẳn nên nhóm đổi tên chỉ số thành `start_and_keep_24h` ("bắt đầu và giữ lại bài trong 24 giờ"). Cả hai phát hiện và điều chỉnh định nghĩa đều được ghi nhận công khai trước khi thu dữ liệu thật.

## 6. Giới hạn phải tự nêu trước

1. **Chỉ có 1 người đánh giá (IELTS 8.0, không phải chuyên gia giảng dạy)**; chưa đo được độ đồng thuận giữa nhiều người chấm (đã đo độ nhất quán của chính người chấm khi chấm lại 5 hồ sơ, nhưng trong cùng ngày nên chỉ là cận trên).
2. **20 kịch bản Tầng 2 là hồ sơ giả định**, chỉ đo mức độ hợp lý của gợi ý, không đo được hiệu quả học tập trên người học thật.
3. **Tính mù Tầng 2 không tuyệt đối**: định dạng gợi ý (theo phần đề hay cả đề, vị trí bài thi thử, trộn nhiều kỹ năng) có thể giúp người chấm đoán ra phương pháp.
4. Chưa có dữ liệu Tầng 3–4 từ người học thật: hạ tầng đã deploy và đang ghi log, dữ liệu hiện chỉ từ tài khoản nội bộ.
5. Mục tiêu học không có lịch sử trước khi thêm log; dữ liệu L/R hiện có phần lớn từ tài khoản test với 29% câu bỏ trống.
6. Band W/S do AI chấm có sai số, nên outcome chính cho Tầng 4 là L/R.
7. Tham số K, ngưỡng 6 câu và các trọng số chọn tay; kết quả Tầng 1 cho thấy cần hiệu chỉnh từ dữ liệu người học thật.
