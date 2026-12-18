# Antigravity Task 05 — Pipeline phân tích Tầng 3 (funnel) và Tầng 4 (MRT + pilot RCT), kiểm chứng bằng dữ liệu mô phỏng, cùng protocol tiền đăng ký

> Người lập: Claude (planner/reviewer). Người thực hiện: Antigravity. Ngày: 18/12/2026.
> Phạm vi: CHỈ `evaluation/` (code phân tích + test) và `research/evaluation/` (tài liệu).
> KHÔNG sửa `backend/`, `frontend/`, `ai-engine/`, `supabase/`. KHÔNG ghi DB. KHÔNG commit/push.
> KHÔNG đụng `evaluation/data/vignettes_frozen_2026-12-18/`, `data/expert/`, `reports/tier2_*`, `research/evaluation/defense/`.

## 0. Bối cảnh

- Tầng 1, 2 đã xong. Tầng 3, 4 đã có thiết kế (đọc trước): `research/evaluation/04_PROPOSED_EVALUATION_FRAMEWORK.md` §4–6, `05_EXPERIMENTAL_DESIGN.md` §1, §5–9, `07_IMPLEMENTATION_ROADMAP.md` §3.1 (schema bảng log).
- Hệ thống **chưa có người dùng thật** và **chưa có bảng log** (bảng sẽ được làm ở Task 06 trên nhánh riêng, chưa deploy). Vì vậy task này chuẩn bị **sẵn toàn bộ phân tích**, kiểm chứng tính đúng của pipeline trên **dữ liệu mô phỏng có hiệu ứng biết trước**, và khi chạy với DB thật thì báo rõ "chưa có dữ liệu".
- Quy tắc tuyệt đối của nghiên cứu: **không dùng dữ liệu mô phỏng để tuyên bố hệ thống hiệu quả**. Mọi output từ mô phỏng phải gắn nhãn `data_origin = "simulated"` và banner cảnh báo.

## 1. Schema dữ liệu đầu vào (phải khớp Task 06; KHÔNG tự đổi tên cột)

`recommendation_impressions`: `id uuid, learner_id uuid, engine text ('next_step'|'roadmap'), algorithm_version text, experiment_key text NULL, arm text NULL ('treatment'|'control'), priority_skill text, weak_spot jsonb, items jsonb [{rank, test_id, parts, kind, predicted_correct, match_score}], context jsonb, list_hash text, created_at timestamptz`.

`attempts` thêm 2 cột: `rec_impression_id uuid NULL`, `rec_rank smallint NULL`. (Các cột cũ dùng: `id, learner_id, test_id, skill, mode, status, started_at, submitted_at, band`.)

`experiment_assignments`: `learner_id, experiment_key, arm, consent_at, assigned_at` (PK learner_id + experiment_key).

`answers` (đã có; xem `lr_response_dataset.py` cách đọc đúng/sai theo `question_type`).

## 2. File cần tạo (mỗi file < 200 dòng, snake_case, docstring tiếng Anh hoặc Việt, comment giải thích "vì sao")

### 2.1 `evaluation/tier34_data_readers.py`
- Đọc qua `db_readonly_connection.py` (READ ONLY session) — không tạo kết nối khác.
- Hàm `table_exists(conn, name)`, `column_exists(conn, table, col)`.
- `load_impressions(conn)`, `load_rec_attempts(conn)`, `load_assignments(conn)`, `load_target_type_answers(conn)` → `pandas.DataFrame`, hoặc `None` nếu bảng/cột chưa tồn tại.
- Pseudonymize `learner_id` bằng đúng hàm HMAC đã có trong `lr_response_dataset.py` (import lại, không viết lại). Không có email/tên trong DataFrame.
- Loại tài khoản test: đọc danh sách loại trừ từ `evaluation/config/excluded_learners.txt` (mỗi dòng 1 **pseudonym**; tạo file mẫu rỗng có comment; file này git-ignored qua `data/`? → đặt ở `evaluation/data/config/excluded_learners.txt` để tự git-ignore).

### 2.2 `evaluation/tier3_funnel_metrics.py`
Theo 04 §4, tính theo impression, cluster theo learner:
- `start_rate_24h`: impression có ≥ 1 attempt mang `rec_impression_id` đó, `started_at` ≤ impression + 24 giờ.
- `valid_completion`: trong các attempt bắt đầu từ gợi ý, tỉ lệ `status` hợp lệ đã chấm (dùng cùng tiêu chí hợp lệ BR-38 mà `lr_response_dataset.py` đang dùng; ghi rõ trong docstring).
- `follow_rate_7d`: impression mà trong 7 ngày learner có attempt **trùng `test_id`** với một item đã hiển thị (kể cả không đi qua link).
- `retention_7d`: learner quay lại (attempt bất kỳ) trong (impression, impression + 7 ngày].
- `rank_position`: phân bố `rec_rank` (1/2/3) của attempt bắt đầu từ gợi ý.
- Mỗi tỉ lệ có **cluster bootstrap theo learner** 95% CI (5000 lần, seed 20261218) — tái sử dụng hàm bootstrap đã có nếu có (tìm trong `tier2_statistics.py`/`run_tier1_*`), không nhân bản code.
- Tách theo `engine` và theo `arm` (nếu có). Ghi chú bắt buộc trong output: "so sánh giữa arm chỉ có nghĩa nhân quả khi arm được random (Tầng 4)".

### 2.3 `evaluation/tier4_mrt_analysis.py` (4a micro-randomized, Engine A L/R)
- Đơn vị: impression có `experiment_key` MRT và `arm` khác NULL.
- Outcome chính (05 H2b): tỉ lệ đúng trên các câu thuộc **dạng câu mục tiêu** (`weak_spot` của impression) trong **bài L/R hợp lệ kế tiếp trong 7 ngày**. Không có bài kế tiếp → outcome missing (báo số lượng, không impute).
- Outcome phụ: `followed` (nhị phân, như follow_rate_7d).
- Ước lượng chính: **GEE logistic** (statsmodels, `family=Binomial`, `cov_struct=Exchangeable`, `groups=learner`), outcome ở mức câu trả lời (đúng/sai) với cluster learner; báo **OR treatment vs control + 95% CI + p**. Phân tích nhạy: mức impression (tỉ lệ đúng) bằng GEE Gaussian.
- Kiểm tra bắt buộc trước khi báo OR:
  - **SRM** (sample ratio mismatch): chi-square số impression mỗi arm so với `p_treatment` (mặc định 0,5); p < 0,001 → in cảnh báo đỏ "random có thể lỗi, không diễn giải hiệu ứng".
  - Cân bằng hiệp biến giữa arm: `priority_skill`, `days_left`, số bài trước đó (standardized mean difference).
- `statsmodels` chưa cài: được phép `python -m pip install statsmodels` (chỉ môi trường dev; ghi phiên bản vào `meta` của output). Nếu không cài được → BLOCKED, báo lại, không tự viết GEE tay.

### 2.4 `evaluation/tier4_rct_analysis.py` (4b pilot RCT: Lộ trình cá nhân hoá vs B1)
- Đơn vị: learner trong `experiment_assignments` với `experiment_key` RCT.
- **ITT là phân tích chính** (mọi learner đã random, theo arm được gán).
- `pre` = band L/R hợp lệ tại/ngay trước ngày random (placement/mock gần nhất ≤ 14 ngày trước); `post` = band Mock L/R tuần 4 (cửa sổ ngày 24–35 sau random). Tham số hoá trong hằng số đầu file, ghi comment theo 05 §7.
- ANCOVA `post ~ arm + pre` bằng OLS với SE **HC3**; báo hệ số arm + 95% CI + p; **Hedges' g** (hiệu chỉnh) + 95% CI.
- Báo **attrition theo arm** (thiếu post), và CONSORT-like counts: random → có pre → có post.
- Nếu n < 33/nhóm: in rõ "PILOT — ước lượng effect size, không phải kiểm định khẳng định (05 §5)".
- Phân tích phụ (gắn nhãn exploratory): per-protocol (learner làm ≥ 2 buổi/tuần).

### 2.5 `evaluation/tier4_aa_and_srm_checks.py`
- `srm_check(counts, expected_p)`; `aa_test(df)`: khi hai arm giống hệt nhau (A/A, 05 §7 bước 2), so start_rate và outcome giữa arm → kỳ vọng không khác biệt.

### 2.6 `evaluation/tier4_power_analysis.py`
- Tái tạo **đúng** các số trong 05 §5 bằng công thức xấp xỉ chuẩn: t-test d=0,5/0,3/0,2 → 63/175/393 mỗi nhóm; ANCOVA ρ=0,7 → 33/89/200; MRT p0=0,60, OR=1,5, DE=1,7 (m=8, ICC=0,1) → ≈1.430 quyết định, ≈180 learner.
- Nếu số tính ra lệch khỏi tài liệu > 1 đơn vị (hoặc > 2% với MRT) → **không sửa tài liệu**, ghi chênh lệch vào báo cáo và nêu trong "câu hỏi chưa giải quyết".
- Thêm hàm "MDE với n hiện có": cho trước n mỗi nhóm → d nhỏ nhất phát hiện được (để nói thật khi chỉ có ít người).

### 2.7 `evaluation/simulate_tier34_synthetic_logs.py`
- Sinh log **giả lập** cùng schema §1, có tham số hiệu ứng biết trước: `true_or_mrt`, `true_d_rct`, số learner, số quyết định/learner, ICC learner, tỉ lệ attrition, p_treatment.
- Ghi vào `evaluation/data/simulated_t34/` (git-ignored), mọi bảng có cột `data_origin = "simulated"`. Seed cố định 20261218.
- **Không bao giờ** ghi vào `data/` khác, không trộn với dữ liệu thật; reader thật phải từ chối DataFrame có `data_origin == "simulated"` khi chạy chế độ thật.

### 2.8 `evaluation/run_tier34_pipeline_check.py` (kiểm chứng pipeline trên mô phỏng)
Chạy và ghi `evaluation/reports/tier34_pipeline_check.md` + `.json`, dòng đầu là banner:
`> ⚠️ DỮ LIỆU MÔ PHỎNG — chỉ kiểm chứng pipeline phân tích. KHÔNG phải kết quả hiệu quả của hệ thống trên người học thật.`
Các kiểm chứng (số replicate tham số hoá; mặc định ghi trong file):
1. **Sai số loại I MRT:** `true_or=1` × 200 replicate → tỉ lệ p<0,05 trong [0,02; 0,09].
2. **Độ phủ CI MRT:** `true_or=1,5` × 200 replicate → CI 95% chứa 1,5 ở [0,90; 0,98]; ước lượng trung bình log-OR lệch < 0,1.
3. **Power RCT:** `true_d=0,5`, 33/nhóm, ρ=0,7 × 500 replicate → power thực nghiệm trong [0,70; 0,90] (khớp 05 §5).
4. **Sai số loại I RCT:** `true_d=0` → [0,02; 0,09].
5. **SRM:** mô phỏng arm lệch 60/40 với n lớn → SRM phải báo lỗi; 50/50 → không báo.
6. **Funnel:** với tỉ lệ start/follow đặt trước, ước lượng nằm trong CI.
- Thời gian chạy toàn bộ < 10 phút; nếu lâu hơn thì giảm replicate và ghi rõ.

### 2.9 `evaluation/run_tier34_analysis.py` (chế độ dữ liệu thật)
- Đọc DB read-only. Nếu bảng/cột chưa có → in `Tầng 3–4: chưa có dữ liệu (bảng recommendation_impressions chưa tồn tại). Pipeline đã sẵn sàng, xem reports/tier34_pipeline_check.md.` và **exit 2**, không tạo report số.
- Nếu có bảng nhưng 0 dòng → tương tự, exit 2.
- Khi có dữ liệu: ghi `reports/tier34_report.md/.json` (funnel + MRT + RCT + SRM + power/MDE), có meta: thời gian, git commit, số learner sau loại trừ, `algorithm_version` các impression.
- `sys.stdout.reconfigure(encoding="utf-8")` như `run_tier2_vignette_analysis.py`.

### 2.10 Tests `evaluation/tests/test_tier34_pipeline.py`
- Funnel trên DataFrame nhỏ tính tay (≥ 3 learner, có attempt ngoài 24 giờ, có attempt không qua link) → đúng từng tỉ lệ.
- Outcome MRT chọn đúng "bài L/R hợp lệ kế tiếp trong 7 ngày" và đúng dạng câu mục tiêu (case: bài thứ 2 mới hợp lệ; bài ngoài 7 ngày bị bỏ).
- ANCOVA + Hedges g so với giá trị tính tay trên dữ liệu nhỏ (sai số < 1e-6 cho hệ số; g so với công thức).
- Power: khớp 33/89/200 và 63/175/393.
- SRM: 500/500 không báo; 600/400 báo.
- Reader thật từ chối DataFrame `data_origin="simulated"`.
- `run_tier34_analysis.py` trên DB hiện tại → exit 2 và thông báo "chưa có dữ liệu" (subprocess, `encoding="utf-8"`, `PYTHONIOENCODING=utf-8` như test cũ).
- Pipeline check chạy nhanh trong test (replicate nhỏ, vd 20) chỉ để kiểm tra không lỗi — **không** assert ngưỡng thống kê ở test nhanh.
- Mọi test ghi vào `tmp_path`; fixture mtime trong `conftest.py` phải tiếp tục pass (thêm `data/simulated_t34` vào danh sách theo dõi nếu fixture có danh sách; script mô phỏng trong test phải ghi tmp_path).

## 3. Tài liệu cần tạo

### 3.1 `research/evaluation/12_TIER3_TIER4_PROTOCOL_AND_ANALYSIS_PLAN.md` (tiền đăng ký, tiếng Việt)
Mục bắt buộc:
1. Mục tiêu và giả thuyết: H2b (4a), H4 (4b), H4′ chỉ mô tả; dẫn chiếu 05 §1, không viết lại khác nghĩa.
2. Thiết kế: 4a MRT (đơn vị quyết định, xác suất 0,5, nhánh C = 3 phần đề hợp lệ cùng kỹ năng ưu tiên, cùng lọc 14 ngày, random đều); 4b RCT 1:1 (Lộ trình cá nhân hoá vs B1 giáo trình chung), 4 tuần.
3. Đối tượng, tiêu chí chọn/loại (loại tài khoản test của nhóm bằng danh sách pseudonym), consent opt-in, rút lui bất kỳ lúc nào, dữ liệu sau rút lui xử lý thế nào.
4. Outcome chính/phụ, estimand, cửa sổ thời gian (chính xác như code §2.3–2.4).
5. Cỡ mẫu + MDE (số từ `tier4_power_analysis.py`), tuyên bố thẳng 4b là **pilot**.
6. Quy trình: A/A 3 ngày → SRM → bật thực nghiệm; không đổi thuật toán trong thời gian chạy; ghi `algorithm_version`.
7. Phân tích: GEE/ANCOVA/ITT/HC3/Hedges g, xử lý missing (không impute ở phân tích chính; phân tích nhạy ghi rõ), đa kiểm định (chỉ 1 outcome chính mỗi thực nghiệm), mọi phân tích ngoài kế hoạch gắn "exploratory".
8. Tiêu chí dừng (an toàn): dừng nếu SRM, nếu lỗi log > 5% impression, hoặc nếu dashboard p95 chậm rõ rệt.
9. Bảo mật: pseudonym HMAC, DB read-only cho phân tích, không đưa dữ liệu cá nhân ra ngoài.
10. Bảng kết quả mẫu **để trống** (không điền số giả).
11. "Kết luận được phép" (dẫn 04 §6) và câu **cấm**: "đã chứng minh hệ thống giúp người học tiến bộ" khi chưa có 4b đủ power.

### 3.2 `research/evaluation/consent/phieu-dong-y-tham-gia-nghien-cuu.md`
Phiếu đồng ý ngắn (≤ 1 trang) bằng tiếng Việt dễ hiểu: mục đích, việc người học phải làm (không thêm gì ngoài học bình thường; có thể nhận gợi ý khác nhau), thời gian 4 tuần, dữ liệu thu thập (lượt xem/bấm gợi ý, kết quả bài làm), ẩn danh, không ảnh hưởng quyền dùng app, rút lui bất kỳ lúc nào (nút trong app), liên hệ nhóm nghiên cứu (để trống `[email nhóm]`, KHÔNG điền email thật). Đây là nội dung mà Task 07 sẽ đưa vào UI.

## 4. Lệnh chạy và kiểm tra
```bash
cd evaluation
python -m pip install statsmodels           # nếu chưa có
PYTHONIOENCODING=utf-8 python tier4_power_analysis.py
PYTHONIOENCODING=utf-8 python run_tier34_pipeline_check.py
PYTHONIOENCODING=utf-8 python run_tier34_analysis.py ; echo "exit=$?"   # kỳ vọng exit=2 "chưa có dữ liệu"
PYTHONIOENCODING=utf-8 python -m pytest tests -q
cd data/vignettes_frozen_2026-12-18 && sha256sum -c SHA256SUMS.txt
```

## 5. Tiêu chí nghiệm thu (Claude sẽ tự kiểm)
1. Toàn bộ test cũ (29) + test mới pass; không đổi mtime `data/vignettes*`, `data/expert`, `reports/tier2_*`, `research/evaluation/defense`.
2. Frozen 7/7 OK.
3. `run_tier34_analysis.py` → exit 2, thông báo "chưa có dữ liệu"; không file `reports/tier34_report.*` nào được tạo.
4. `reports/tier34_pipeline_check.md` có banner mô phỏng ở dòng đầu; 6 kiểm chứng đều đạt ngưỡng (Claude sẽ chạy lại và so số).
5. Power khớp 05 §5 (hoặc chênh lệch được báo, không âm thầm sửa).
6. Không file nào ngoài `evaluation/` và `research/evaluation/` bị đổi (`git status`).
7. Không có chuỗi "đã chứng minh", "chuyên gia" (trừ phủ định), "hiệu quả" gắn với số mô phỏng trong tài liệu/report.
8. Mỗi file Python < 200 dòng.

## 6. Báo cáo trả về
- Danh sách file + số dòng; phiên bản statsmodels.
- Output pytest, sha256sum, exit code `run_tier34_analysis.py`.
- Bảng 6 kiểm chứng pipeline (giá trị đo được vs ngưỡng).
- Bảng power tính ra vs 05 §5.
- Câu hỏi chưa giải quyết.
