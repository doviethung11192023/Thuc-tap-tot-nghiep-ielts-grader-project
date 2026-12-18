# 02. Tổng quan tài liệu khoa học

## Cách kiểm chứng nguồn

- Mọi DOI dưới đây đã được tra trên **Crossref API** ngày 2026-12-17. Tiêu đề, tác giả, năm và nơi xuất bản khớp với bản ghi Crossref.
- Tài liệu không có DOI (JMLR, NeurIPS, EDM) đã được kiểm tra tồn tại qua trang chính thức hoặc arXiv API.
- **Giới hạn trung thực:** trong phiên này chưa đọc toàn văn từng bài. Phần "Phương pháp, Kết quả" tóm tắt theo abstract và thông tin công khai phổ biến. Con số kết quả chỉ ghi khi đó là kết luận chính trong abstract. Trước khi đưa vào luận văn, **mở bản gốc để đối chiếu từng trích dẫn**.
- arXiv là bản tiền ấn phẩm, đã đánh dấu riêng.
- Đã bỏ 1 nguồn (Gneiting & Raftery, JASA 2007) vì không xác minh được DOI qua Crossref trong phiên.

Mức áp dụng: ★★★ dùng trực tiếp trong framework; ★★ cơ sở lý luận; ★ bối cảnh.

---

## A. Mô hình năng lực người học, Elo/Rasch, knowledge tracing

| # | Tài liệu | Phương pháp / dữ liệu / metric | Kết quả chính | Áp dụng |
|---|---|---|---|---|
| A1 | Pelánek, R. (2016). *Applications of the Elo rating system in adaptive educational systems.* Computers & Education, 98, 169–179. https://doi.org/10.1016/j.compedu.2016.03.017 | Tổng quan và phân tích các biến thể Elo cho hệ học thích ứng; so với các mô hình học máy khác bằng độ chính xác dự đoán | Elo đơn giản, cập nhật online, đủ tốt so với mô hình phức tạp hơn trong nhiều bối cảnh | ★★★ Cơ sở trực tiếp cho Engine A, và cho việc **đánh giá Elo bằng dự đoán câu kế tiếp** |
| A2 | Klinkenberg, S., Straatemeier, M., & van der Maas, H. L. J. (2011). *Computer adaptive practice of Maths ability using a new item response model for on the fly ability and difficulty estimation.* Computers & Education, 57(2). https://doi.org/10.1016/j.compedu.2011.02.003 | Hệ Math Garden: ước lượng đồng thời năng lực và độ khó bằng Elo; chọn câu theo xác suất đúng mục tiêu | Mô hình chạy được trên quy mô lớn, cho phép chọn câu theo xác suất thành công mục tiêu | ★★★ Tương tự trực tiếp với cơ chế "gần 70%" |
| A3 | Corbett, A. T., & Anderson, J. R. (1995). *Knowledge tracing: Modeling the acquisition of procedural knowledge.* User Modeling and User-Adapted Interaction, 4, 253–278. https://doi.org/10.1007/BF01099821 | Bayesian Knowledge Tracing (BKT) | Mô hình kinh điển; baseline chuẩn trong EDM | ★★ Baseline tuỳ chọn |
| A4 | Pavlik, P. I., Cen, H., & Koedinger, K. R. (2009). *Performance Factors Analysis – A New Alternative to Knowledge Tracing.* Frontiers in AI and Applications (AIED 2009). https://doi.org/10.3233/978-1-60750-028-5-531 | Hồi quy logistic theo số lần đúng/sai trước đó (PFA) | Cạnh tranh được với BKT | ★★★ **Baseline học máy có cơ sở**, thay cho Naive Bayes "cho có" |
| A5 | Pelánek, R. (2017). *Bayesian knowledge tracing, logistic models, and beyond: an overview of learner modeling techniques.* UMUAI, 27, 313–350. https://doi.org/10.1007/s11257-017-9193-2 | Tổng quan mô hình người học và cách đánh giá (AUC, RMSE, log-loss, cách chia dữ liệu) | Hướng dẫn chọn metric và cách chia dữ liệu theo thời gian/learner | ★★★ Cơ sở cho thiết kế offline |
| A6 | Piech, C. et al. (2015). *Deep Knowledge Tracing.* NeurIPS 28. arXiv:1506.05908 (đã xác minh trên arXiv) | RNN/LSTM dự đoán đúng/sai | AUC cao hơn BKT trên các dataset công bố | ★ Không phù hợp quy mô nhỏ; nêu để giải thích vì sao **không** chọn |
| A7 | Khajah, M., Lindsey, R. V., & Mozer, M. C. (2016). *How deep is knowledge tracing?* EDM 2016. arXiv:1604.02416 | Mở rộng BKT và so với DKT | Mô hình đơn giản được mở rộng hợp lý đạt mức gần DKT | ★★ Lập luận "đơn giản là đủ" |
| A8 | Vie, J.-J., & Kashima, H. (2019). *Knowledge Tracing Machines: Factorization Machines for Knowledge Tracing.* AAAI 33. https://doi.org/10.1609/aaai.v33i01.3301750 | Factorization machines tổng quát hoá IRT/AFM/PFA | Vượt các baseline trên dataset công bố | ★ Hướng mở rộng |
| A9 | Wauters, K., Desmet, P., & Van den Noortgate, W. (2010). *Adaptive item-based learning environments based on the item response theory: possibilities and challenges.* Journal of Computer Assisted Learning, 26(6). https://doi.org/10.1111/j.1365-2729.2010.00368.x | Bàn luận dùng IRT trong môi trường học (không phải kiểm tra) | Nêu thách thức: ít dữ liệu mỗi câu, cold start, độ khó thay đổi | ★★ Giải thích hạn chế b_q |
| A10 | Settles, B., & Meeder, B. (2016). *A Trainable Spaced Repetition Model for Language Learning.* ACL 2016. https://doi.org/10.18653/v1/P16-1174 | Duolingo: mô hình half-life regression; đánh giá **offline** (MAE, AUC) và **online** (A/B, tỉ lệ quay lại) | Mẫu tham chiếu cho việc kết hợp offline và online trong hệ học ngôn ngữ | ★★★ Mẫu thiết kế đánh giá hai tầng |

## B. Vùng độ khó tối ưu (cơ sở cho mục tiêu 70%)

| # | Tài liệu | Nội dung | Áp dụng |
|---|---|---|---|
| B1 | Wilson, R. C., Shenhav, A., Straccia, M., & Cohen, J. D. (2019). *The Eighty Five Percent Rule for optimal learning.* Nature Communications, 10. https://doi.org/10.1038/s41467-019-12552-4 | Phân tích lý thuyết với mô hình học dựa trên gradient cho bài toán phân loại nhị phân: tỉ lệ lỗi tối ưu khoảng 15,87%, tức độ chính xác khoảng 85% | ★★★ Có cơ sở để **đặt TARGET_CORRECT thành biến ablation (0,70 so với 0,85)**, thay vì khẳng định 70% là tối ưu. Lưu ý: kết quả là của mô hình học máy lý tưởng, không phải của người học IELTS |

## C. Đánh giá hệ đề xuất (tổng quát)

| # | Tài liệu | Nội dung | Áp dụng |
|---|---|---|---|
| C1 | Herlocker, J. L., Konstan, J. A., Terveen, L. G., & Riedl, J. T. (2004). *Evaluating collaborative filtering recommender systems.* ACM TOIS, 22(1), 5–53. https://doi.org/10.1145/963770.963772 | Phân loại nhiệm vụ đề xuất, metric và giới hạn của độ chính xác | ★★★ Chọn metric theo nhiệm vụ, không dùng tràn lan |
| C2 | Shani, G., & Gunawardana, A. (2011). *Evaluating Recommendation Systems.* In Recommender Systems Handbook, Springer. https://doi.org/10.1007/978-0-387-85820-3_8 | Ba kiểu thực nghiệm: offline, user study, online; các thuộc tính (coverage, novelty, diversity, robustness…) | ★★★ Khung ba tầng của framework |
| C3 | Gunawardana, A., & Shani, G. (2009). *A Survey of Accuracy Evaluation Metrics of Recommendation Tasks.* JMLR, 10. https://www.jmlr.org/papers/v10/gunawardana09a.html | Metric nào hợp với nhiệm vụ nào | ★★ |
| C4 | Järvelin, K., & Kekäläinen, J. (2002). *Cumulated gain-based evaluation of IR techniques.* ACM TOIS, 20(4). https://doi.org/10.1145/582415.582418 | Định nghĩa DCG/NDCG với relevance nhiều mức | ★★★ NDCG@3 trên nhãn chuyên gia |
| C5 | Cremonesi, P., Koren, Y., & Turrin, R. (2010). *Performance of recommender algorithms on top-N recommendation tasks.* RecSys 2010. https://doi.org/10.1145/1864708.1864721 | Metric top-N; baseline phổ biến mạnh bất ngờ | ★★ Baseline "phổ biến nhất" |
| C6 | Ferrari Dacrema, M., Cremonesi, P., & Jannach, D. (2019). *Are we really making much progress? A worrying analysis of recent neural recommendation approaches.* RecSys 2019. https://doi.org/10.1145/3298689.3347058 | Tái lập các mô hình neural so với baseline đơn giản được tinh chỉnh | Phần lớn mô hình tái lập được bị baseline đơn giản vượt | ★★★ Lập luận **không cần thêm ML phức tạp**, và **không được làm yếu baseline** |
| C7 | Beel, J., Genzmehr, M., Langer, S., Nürnberger, A., & Gipp, B. (2013). *A comparative analysis of offline and online evaluations…* RepSys Workshop. https://doi.org/10.1145/2532508.2532511 | So sánh kết quả offline và online trên cùng hệ | Offline có thể mâu thuẫn với online | ★★★ Lý do không dừng ở offline |
| C8 | Kaminskas, M., & Bridge, D. (2017). *Diversity, Serendipity, Novelty, and Coverage.* ACM TiiS, 7(1). https://doi.org/10.1145/2926720 | Định nghĩa và metric "ngoài độ chính xác" | ★★ Coverage, mức cá nhân hoá |
| C9 | Steck, H. (2018). *Calibrated recommendations.* RecSys 2018. https://doi.org/10.1145/3240323.3240372 | Calibration của danh sách đề xuất | ★ |
| C10 | Li, L., Chu, W., Langford, J., & Wang, X. (2011). *Unbiased offline evaluation of contextual-bandit-based news article recommendation algorithms.* WSDM 2011. https://doi.org/10.1145/1935826.1935878 | Replay offline không thiên lệch khi log được thu bằng **chính sách ngẫu nhiên** | ★★★ Lý do log có random ở tầng online mở đường cho đánh giá offline sau này |
| C11 | Kaufman, S., Rosset, S., Perlich, C. (2012). *Leakage in data mining.* ACM TKDD. https://doi.org/10.1145/2382577.2382579 | Định nghĩa và cách phòng rò rỉ dữ liệu | ★★★ Cắt theo thời gian khi tính b_q |

## D. Đánh giá lấy người dùng làm trung tâm

| # | Tài liệu | Nội dung | Áp dụng |
|---|---|---|---|
| D1 | Pu, P., Chen, L., & Hu, R. (2011). *A user-centric evaluation framework for recommender systems.* RecSys 2011. https://doi.org/10.1145/2043932.2043962 | Bộ câu hỏi ResQue: perceived accuracy, usefulness, trust, intention | ★★★ Bảng hỏi người dùng |
| D2 | Knijnenburg, B. P., Willemsen, M. C., Gantner, Z., Soncu, H., & Newell, C. (2012). *Explaining the user experience of recommender systems.* UMUAI, 22. https://doi.org/10.1007/s11257-011-9118-4 | Khung lý thuyết: thuộc tính hệ thống, cảm nhận, trải nghiệm, hành vi | ★★ Tách "cảm nhận" khỏi "hành vi" |

## E. Hệ đề xuất trong giáo dục, lộ trình học

| # | Tài liệu | Nội dung | Áp dụng |
|---|---|---|---|
| E1 | Manouselis, N., Drachsler, H., Vuorikari, R., Hummel, H., & Koper, R. (2011). *Recommender Systems in Technology Enhanced Learning.* RS Handbook. https://doi.org/10.1007/978-0-387-85820-3_12 | Đặc thù đề xuất học tập: mục tiêu là học được, không phải "thích" | ★★★ Tách chất lượng đề xuất khỏi hiệu quả học |
| E2 | Drachsler, H., Verbert, K., Santos, O. C., & Manouselis, N. (2015). *Panorama of Recommender Systems to Support Learning.* RS Handbook (2nd ed.). https://doi.org/10.1007/978-1-4899-7637-6_12 | Tổng quan các hệ TEL và cách đánh giá | ★★ |
| E3 | Erdt, M., Fernández, A., & Rensing, C. (2015). *Evaluating Recommender Systems for Technology Enhanced Learning: A Quantitative Survey.* IEEE TLT, 8(4). https://doi.org/10.1109/TLT.2015.2438867 | Khảo sát định lượng cách các hệ TEL được đánh giá | Nhiều nghiên cứu dừng ở offline hoặc khảo sát, ít đo hiệu quả học tập | ★★★ Đặt đề tài vào bối cảnh và nêu đóng góp |
| E4 | Nabizadeh, A. H., Leal, J. P., Rafsanjani, H. N., & Shah, R. R. (2020). *Learning path personalization and recommendation methods: A survey of the state-of-the-art.* Expert Systems with Applications, 159. https://doi.org/10.1016/j.eswa.2020.113596 | Tổng quan phương pháp cá nhân hoá lộ trình và cách đánh giá | ★★★ |
| E5 | Doroudi, S., Aleven, V., & Brunskill, E. (2019). *Where's the Reward? A Review of Reinforcement Learning for Instructional Sequencing.* IJAIED, 29. https://doi.org/10.1007/s40593-019-00187-x | Tổng quan RL cho sắp xếp nội dung học; nhấn mạnh so với baseline hợp lý | ★★ Lý do không chọn RL, và lý do cần baseline mạnh |

## F. Hiệu quả học tập, thiết kế thực nghiệm, thống kê

| # | Tài liệu | Nội dung | Áp dụng |
|---|---|---|---|
| F1 | Kulik, J. A., & Fletcher, J. D. (2016). *Effectiveness of Intelligent Tutoring Systems: A Meta-Analytic Review.* Review of Educational Research, 86(1). https://doi.org/10.3102/0034654315581420 | Meta-analysis các đánh giá ITS có đối chứng | Hệ ITS cải thiện kết quả học có ý nghĩa; effect size khác nhau theo loại bài kiểm tra | ★★ Mốc so sánh effect size |
| F2 | VanLehn, K. (2011). *The Relative Effectiveness of Human Tutoring, Intelligent Tutoring Systems, and Other Tutoring Systems.* Educational Psychologist, 46(4). https://doi.org/10.1080/00461520.2011.611369 | Tổng hợp so sánh | ★★ |
| F3 | Kraft, M. A. (2020). *Interpreting Effect Sizes of Education Interventions.* Educational Researcher. https://doi.org/10.3102/0013189X20912798 | Đề xuất mốc diễn giải effect size cho can thiệp giáo dục: nhỏ hơn nhiều so với mốc 0,2/0,5/0,8 của Cohen | ★★★ **Tính cỡ mẫu thực tế** (effect size kỳ vọng nhỏ) |
| F4 | Vickers, A. J., & Altman, D. G. (2001). *Analysing controlled trials with baseline and follow up measurements.* BMJ, 323. https://doi.org/10.1136/bmj.323.7321.1123 | ANCOVA với pre-test làm hiệp biến, ưu hơn so sánh điểm chênh | ★★★ Phân tích H4 |
| F5 | Kohavi, R., Longbotham, R., Sommerfield, D., & Henne, R. M. (2009). *Controlled experiments on the web: survey and practical guide.* DMKD, 18. https://doi.org/10.1007/s10618-008-0114-1 | A/B test: random theo user, OEC, kiểm tra A/A | ★★★ Thiết kế online |
| F6 | Klasnja, P. et al. (2015). *Microrandomized trials: An experimental design for developing just-in-time adaptive interventions.* Health Psychology, 34(Suppl). https://doi.org/10.1037/hea0000305 | Random lặp lại trong cùng một người ở mỗi điểm quyết định | ★★★ **Tăng power khi ít người dùng**: random theo từng lần gợi ý |
| F7 | Rosenbaum, P. R., & Rubin, D. B. (1983). *The central role of the propensity score in observational studies for causal effects.* Biometrika, 70(1). https://doi.org/10.1093/biomet/70.1.41 | Điều chỉnh thiên lệch chọn trong dữ liệu quan sát | ★★ Phân tích phụ, không thay được random |
| F8 | Faul, F., Erdfelder, E., Lang, A.-G., & Buchner, A. (2007). *G\*Power 3.* Behavior Research Methods, 39. https://doi.org/10.3758/BF03193146 | Công cụ tính cỡ mẫu | ★★★ |
| F9 | Benjamini, Y., & Hochberg, Y. (1995). *Controlling the False Discovery Rate.* JRSS B, 57(1). https://doi.org/10.1111/j.2517-6161.1995.tb02031.x | Hiệu chỉnh khi kiểm định nhiều lần | ★★★ Nhiều metric, nhiều baseline |
| F10 | Bates, D., Mächler, M., Bolker, B., & Walker, S. (2015). *Fitting Linear Mixed-Effects Models Using lme4.* JSS, 67(1). https://doi.org/10.18637/jss.v067.i01 | Mô hình hỗn hợp (hiệu ứng ngẫu nhiên theo learner/rater) | ★★ Phân tích micro-randomized và đánh giá chuyên gia |

## G. Độ tin cậy giữa người đánh giá, độ phù hợp đo lường

| # | Tài liệu | Áp dụng |
|---|---|---|
| G1 | Koo, T. K., & Li, M. Y. (2016). *A Guideline of Selecting and Reporting Intraclass Correlation Coefficients for Reliability Research.* J. Chiropractic Medicine, 15(2). https://doi.org/10.1016/j.jcm.2016.02.012. Mốc: < 0,5 kém; 0,5–0,75 trung bình; 0,75–0,9 tốt; > 0,9 rất tốt. Khuyến nghị ≥ 30 mẫu và ≥ 3 người đánh giá | ★★★ ICC cho thang Likert |
| G2 | Landis, J. R., & Koch, G. G. (1977). *The Measurement of Observer Agreement for Categorical Data.* Biometrics, 33(1). https://doi.org/10.2307/2529310 | ★★ Mốc diễn giải κ |
| G3 | Hayes, A. F., & Krippendorff, K. (2007). *Answering the Call for a Standard Reliability Measure for Coding Data.* Communication Methods and Measures, 1(1). https://doi.org/10.1080/19312450709336664 | ★★★ Krippendorff's α: chịu được dữ liệu thiếu và thang thứ bậc |
| G4 | Bland, J. M., & Altman, D. G. (1986). *Statistical methods for assessing agreement between two methods of clinical measurement.* The Lancet. https://doi.org/10.1016/S0140-6736(86)90837-8 | ★★★ So band placement với band bài đầy đủ |

## H. Đánh giá mô hình học máy

| # | Tài liệu | Áp dụng |
|---|---|---|
| H1 | Fawcett, T. (2006). *An introduction to ROC analysis.* Pattern Recognition Letters, 27(8). https://doi.org/10.1016/j.patrec.2005.10.010 | ★★★ AUC |
| H2 | Dietterich, T. G. (1998). *Approximate Statistical Tests for Comparing Supervised Classification Learning Algorithms.* Neural Computation, 10(7). https://doi.org/10.1162/089976698300017197 | ★★ Kiểm định so sánh mô hình |
| H3 | Demšar, J. (2006). *Statistical Comparisons of Classifiers over Multiple Data Sets.* JMLR, 7, 1–30. https://jmlr.org/papers/v7/demsar06a.html | ★★ Wilcoxon / Friedman khi so nhiều mô hình |

---

## Tổng hợp: rút ra gì cho đề tài

1. **Tách ba câu hỏi khác nhau** (C2, E1, D2):
   - mô hình có đo đúng người học không;
   - đề xuất có phù hợp không;
   - người học có tiến bộ nhờ đề xuất không.

   Mỗi câu cần dữ liệu và metric khác nhau. Đây là xương sống của framework (xem 03, 04).
2. **Elo/Rasch được đánh giá chuẩn bằng dự đoán câu trả lời kế tiếp** (A1, A5): AUC, log-loss/RMSE, chia dữ liệu theo thời gian. Hệ thống làm được việc này ngay với dữ liệu sẵn có.
3. **Baseline phải mạnh và công bằng** (C6, E5). PFA/hồi quy logistic, Decision Tree, Naive Bayes đều có chỗ dùng hợp lý: làm **baseline dự đoán**, không phải làm bộ đề xuất. Đây là cách trả lời gợi ý của hội đồng.
4. **Offline không đủ** (C7, E3). Cần nhãn chuyên gia (user-independent ground truth) và thực nghiệm online có random.
5. **Ít người dùng** thì dùng micro-randomization (F6) và ANCOVA (F4) để tăng power. Effect size giáo dục thường nhỏ (F3), nên phải trung thực về power.
6. **Mục tiêu 70%** có tài liệu lý thuyết đề xuất mức khác (B1). Đây là lý do đưa nó vào ablation, không phải để khẳng định.
