# Antigravity Task 07 — Đồng ý tham gia, gán nhánh thực nghiệm (A/A, MRT, RCT) và nhánh đối chứng — trên CÙNG nhánh riêng, cờ tắt

> Người lập: Claude (planner/reviewer). Người thực hiện: Antigravity. Ngày: 19/12/2026.
> Làm tiếp trên worktree `E:/Thuc tap tot nghiep/ielts-grader-eval-tracking`, nhánh `feat/recommendation-evaluation-tracking` (đã có commit `6feea9c` của Task 06, đã được Claude nghiệm thu).
> Giữ nguyên ràng buộc: **KHÔNG push, KHÔNG chạy migration/SQL lên Supabase, KHÔNG deploy, KHÔNG sửa repo chính**, cờ tắt mặc định. Commit cục bộ (conventional commits, không nhắc AI).
> Đọc trước: `research/evaluation/12_TIER3_TIER4_PROTOCOL_AND_ANALYSIS_PLAN.md` (§2–4, §6, §8), `research/evaluation/consent/phieu-dong-y-tham-gia-nghien-cuu.md` (đọc từ repo chính, KHÔNG chép thư mục `research/` vào worktree), `05_EXPERIMENTAL_DESIGN.md` §1, §7.

## 0. Sửa nhỏ từ nghiệm thu Task 06 (làm trước)
1. `backend/tests/test_recommendation_tracking.py` chạy **riêng** bị lỗi collection do import vòng tròn **có sẵn từ `4a21ea5`** (`next_step_builder → journey_data_readers → learning_profile.valid_study_day → learning_profile/__init__ → overview_aggregator → next_step_builder`). KHÔNG sửa cấu trúc import production. Chỉ sửa test: import `app.services.learning_profile` (hoặc `app.main`) trước khi import `next_step_builder`, kèm comment giải thích. Nghiệm thu: `pytest tests/test_recommendation_tracking.py -q` chạy riêng pass. Áp dụng cùng cách cho mọi test mới của Task 07.
2. `tracking_settings.get_tracking_settings`: khi đọc DB lỗi, **cache giá trị tắt 30 s** (hiện không cache → mỗi request lại gọi DB khi DB đang lỗi). Thêm test.
3. ADR-35: thêm 1 câu "Mục Engine B ở chế độ exam/Mock không gắn `rec` vào attempt (chỉ practice); được đo qua follow-rate".

## 1. Thiết kế (đã chốt — không tự đổi)

### 1.1 Một thực nghiệm tại một thời điểm
Cờ `system_settings.experiment_config` (khoá mới, mặc định tắt):
```json
{"active": "none", "aa_key": "aa_v1", "mrt_key": "mrt_next_step_v1", "rct_key": "rct_roadmap_v1",
 "p_treatment": 0.5, "starts_at": null, "ends_at": null, "consent_version": "v1"}
```
- `active ∈ {"none","aa","mrt","rct"}`. Không chạy chồng MRT và RCT (tránh nhiễu chéo, 05 §7). Ngoài `[starts_at, ends_at]` → coi như `"none"`.
- Cache 120 s như `tracking_settings`; lỗi đọc → `"none"` (fail-safe = không thực nghiệm), cache 30 s.
- Thực nghiệm chỉ áp dụng khi **cả** `recommendation_tracking.logging_enabled = true` (không log thì không phân tích được); nếu không → coi như `"none"`.

### 1.2 Đồng ý tham gia (opt-in)
- Migration **sửa trực tiếp** file chưa từng áp `supabase/migrations/20261219120000_recommendation_evaluation_tracking.sql` (được phép vì chưa chạy ở bất kỳ DB nào; ghi rõ trong commit message):
  - Bảng `public.research_consents (learner_id uuid PK REFERENCES learner_profiles(user_id) ON DELETE CASCADE, consent_version text NOT NULL, consented_at timestamptz NOT NULL, withdrawn_at timestamptz NULL, updated_at timestamptz NOT NULL DEFAULT now())`, RLS bật, không policy, REVOKE ALL anon/authenticated.
  - `experiment_assignments`: thêm `withdrawn_at timestamptz NULL`.
  - Seed `experiment_config` như §1.1 (`ON CONFLICT DO NOTHING`).
  - Cập nhật `supabase/tests/recommendation_evaluation_tracking.sql` cho bảng/cột mới (vẫn **không chạy**).
- Chỉ learner **đang đồng ý** (`consented_at` không NULL, `withdrawn_at` NULL, đúng `consent_version`) mới được đưa vào thực nghiệm. Người không đồng ý: hệ thống chạy **y như hiện tại** (chỉ log nếu cờ log bật).
- Rút lui: set `withdrawn_at` ở `research_consents` và mọi `experiment_assignments` của learner; từ đó **không** gán nhánh nữa và nhận lại gợi ý bình thường ngay (xoá cache Redis `next-step`/`overview` của learner — dùng cơ chế xoá cache đã có, tìm `_cache.pop(f"overview_` trong `grading.py` và `learning_profile_redis_cache.py`). Dữ liệu đã ghi giữ nguyên trừ khi learner yêu cầu xoá qua email (đúng phiếu đồng ý).

### 1.3 A/A (`active = "aa"`)
- Learner đồng ý → gán nhánh như MRT (§1.4) nhưng **cả hai nhánh nhận danh sách thật của Engine A**; impression ghi `experiment_key = aa_key`, `arm` như gán. Mục đích: kiểm tra random + log + SRM (12 §6).

### 1.4 MRT (`active = "mrt"`, chỉ Engine A, chỉ khi `priority_skill ∈ {listening, reading}`)
- **Đơn vị quyết định = learner × ngày VN** (khớp id impression tất định theo ngày; ~8 quyết định/learner theo 05 §5).
- Gán nhánh **tất định, kiểm toán được**: `u = int(sha256(f"{mrt_key}|{learner_id}|{vn_date}").hexdigest()[:8], 16) / 2**32`; `treatment` nếu `u < p_treatment`, ngược lại `control`. Hàm thuần, có test phân phối (10.000 learner-ngày giả → tỉ lệ ∈ [0,48; 0,52]).
- `treatment`: danh sách thật của `build_next_step` (không đổi).
- `control`: **3 phần đề hợp lệ cùng `priority_skill`**, áp **cùng bộ lọc 14 ngày** như `suggestion_picker.pick` (ưu tiên chưa làm trong 14 ngày; thiếu thì lấy đề làm lâu nhất), nhưng chọn **ngẫu nhiên đều** trong nhóm hợp lệ thay vì xếp theo độ khó dự đoán. RNG seed = cùng chuỗi `f"{mrt_key}|{learner_id}|{vn_date}"` (tái lập được).
  - Tái sử dụng hàm dựng ứng viên/parse có sẵn trong `suggestion_picker.py` / `next_step_rules.py` bằng **import**; **KHÔNG sửa** 2 file đó. Nếu ứng viên chỉ được dựng bên trong hàm private không gọi lại được → viết `control_arm_picker.py` dựng lại từ `data.catalog`/`data.attempts` theo đúng định nghĩa phần đề và ghi rõ trong báo cáo; test đối chiếu: mọi item control đều có trong tập ứng viên mà treatment có thể chọn.
  - Shape từng suggestion **giống hệt** treatment (cùng khoá, `kind`, `parts`, `test_title`, `last_done_at`), `predicted_correct = None` (không lộ nhánh qua số dự đoán), câu lý do dùng mẫu trung tính có sẵn cho kỹ năng (không bịa lý do cá nhân hoá). Nếu control không đủ 3 → lấy bao nhiêu có bấy nhiêu; 0 → trả danh sách treatment và ghi `arm = NULL` (quyết định không hợp lệ, không tính).
  - `priority_skill`, `weak_spot`, `reason` chính giữ nguyên (thẻ vẫn nói đúng kỹ năng ưu tiên) — chỉ danh sách bài đổi.
- Impression ghi `experiment_key = mrt_key`, `arm`. `list_hash` tính trên danh sách **thực sự hiển thị**.
- Engine B (Lộ trình cá nhân) **không đổi** khi `active = "mrt"`.

### 1.5 RCT (`active = "rct"`, Lộ trình cá nhân hoá vs B1 giáo trình chung, 4 tuần)
- Gán **một lần / learner** khi learner đồng ý trong thời gian RCT đang chạy (hoặc ở lần xem dashboard đầu tiên sau khi RCT bật nếu đã đồng ý trước): random 1:1 tất định `sha256(f"{rct_key}|{learner_id}")`, ghi `experiment_assignments` (insert `ON CONFLICT DO NOTHING` — không bao giờ đổi nhánh). Ghi lỗi → fail-safe: learner không vào RCT lần này, thử lại lần sau.
- `treatment`: hệ thống như hiện tại (Engine A + Engine B).
- `control`: **cả hai thẻ** hiển thị giáo trình chung B1 (để không bị nhiễm từ thẻ còn lại):
  - B1 = đề practice (`allowed_mode ∈ {practice, both}`) đã publish, sắp theo `(created_at, id)` từng kỹ năng, xen kẽ L→R→W→S, bỏ đề learner **đã từng làm**, lấy 3 đề kế tiếp. Đây là đúng định nghĩa B1 đã dùng ở Tầng 2 (`evaluation/vignette_engine_adapters.py::run_b1_default` trong repo chính — đọc để đối chiếu, KHÔNG import từ evaluation).
  - Module mới `backend/app/services/recommendation_tracking/default_curriculum_b1.py` (hàm thuần trên catalog + attempts).
  - Thẻ "Bước tiếp theo" ở nhánh control: `suggestions` = 3 đề B1 (cả đề, `parts = []`, `kind = "practice"`), câu lý do trung tính "Bài tiếp theo trong giáo trình chung". Thẻ "Lộ trình cá nhân": `recommended_tests` = 3 đề B1 cùng shape hiện có (`action_type: "link"`, `link` practice), lý do trung tính. Các phần khác của dashboard (band, biểu đồ, chẩn đoán kỹ năng) **giữ nguyên**.
  - Impression cả 2 engine ghi `experiment_key = rct_key`, `arm`.
- Learner rút lui → hết RCT ngay (§1.2), phân tích ITT vẫn giữ theo nhánh đã gán (đúng 12 §7).

### 1.6 Nơi gắn vào code (tối thiểu)
- Module mới trong `backend/app/services/recommendation_tracking/`: `experiment_settings.py`, `research_consent_service.py`, `experiment_assigner.py`, `control_arm_picker.py`, `default_curriculum_b1.py` (mỗi file < 200 dòng).
- `next_step_builder.compute_next_step`: sau `build_next_step(data)` → gọi một hàm `apply_next_step_experiment(user_id, result, data) -> (result, experiment_key, arm)` rồi mới `log_impression(..., experiment_key=..., arm=...)`. Mở rộng `log_impression` nhận 2 tham số tuỳ chọn này (mặc định `None`, giữ tương thích test Task 06).
- `overview_aggregator`: tương tự cho Engine B (`apply_roadmap_experiment`). Không sửa `compute_personalized_roadmap`.
- **Cờ tắt / `active = "none"` / learner không đồng ý → output giống hệt Task 06** (test chứng minh, so với snapshot).
- Route mới trong `backend/app/api/endpoints/student_practice/analytics.py` (route không gọi `db()`):
  - `GET /learning-profile/research-consent` → `{status: "none"|"consented"|"withdrawn", consent_version, experiment_active: bool}` (không trả nhánh cho learner — không lộ arm).
  - `POST /learning-profile/research-consent` body `{action: "accept"|"withdraw", consent_version}` → `ok()`; sai version → `DomainError` 400.
  - Chỉ Learner (như `start_attempt`), dùng `run_in_threadpool` nếu handler `async`.

### 1.7 Frontend
- `frontend/src/components/learning-profile/ResearchConsentCard.tsx`: thẻ nhỏ trên trang hồ sơ năng lực (cạnh NextStepCard), **chỉ hiện khi `experiment_active = true`** hoặc learner đã đồng ý (để còn nút rút lui). Nội dung lấy đúng ý chính của phiếu đồng ý (mục đích, việc phải làm, dữ liệu, ẩn danh, rút lui bất kỳ lúc nào), có liên kết "Xem đầy đủ" mở modal toàn văn. Email để `[email nhóm]` (chủ dự án điền sau). Nút "Đồng ý tham gia" / "Rút khỏi nghiên cứu" (xác nhận trước khi rút). Không nút nào tự bật mặc định; không làm phiền (đóng thẻ → nhớ trong `localStorage` 7 ngày nếu chưa quyết định).
- `services/learning-profile.ts`: 2 hàm gọi API; `types/learning-profile.ts`: type tương ứng. Sau khi đồng ý/rút lui → refetch next-step + overview.
- Không đổi giao diện NextStepCard / PersonalizedRoadmapSection (control dùng cùng shape).
- Lint không tăng (189 warnings, 0 errors), `tsc`, `check:structure`, `build`, test node phải pass.

## 2. Test backend (file mới, tên theo kịch bản)
- `test_experiment_assignment.py`: phân phối MRT ≈ p; tất định (gọi lại → cùng nhánh); RCT không đổi nhánh khi gọi lại; rút lui → không gán, không áp control; ngoài `[starts_at, ends_at]` → none; `logging_enabled=false` → none; lỗi DB settings → none.
- `test_control_arm_and_b1.py`: control MRT chỉ chứa phần đề hợp lệ cùng kỹ năng, tôn trọng 14 ngày, cùng shape với treatment, `predicted_correct is None`, tái lập theo seed; B1 xen kẽ đúng L→R→W→S và bỏ đề đã làm (case tay: 2 kỹ năng, 3 đề, 1 đề đã làm); RCT control cả 2 engine đều là B1; Engine B không đổi khi MRT.
- `test_research_consent_routes.py`: GET/POST, sai version 400, rút lui xoá cache, không lộ `arm` trong response, route không gọi `db()` (test_architecture vẫn pass).
- Regression: `active="none"` → payload next-step và overview giống hệt Task 06.
- Toàn bộ test backend pass; mỗi file test mới chạy riêng được (§0.1).

## 3. Tài liệu (cùng commit)
- `docs/source-of-truth.md`: **ADR-36** "Thực nghiệm đánh giá hệ gợi ý: opt-in, một thực nghiệm tại một thời điểm, gán nhánh tất định theo hash, nhánh đối chứng MRT (ngẫu nhiên đều trong ứng viên hợp lệ) và RCT (B1 cho cả hai thẻ), cờ tắt mặc định". Ghi lý do: tái lập/kiểm toán được, không lộ nhánh, tránh nhiễm chéo; đánh đổi: hash tất định đoán được nếu biết khoá (chấp nhận vì không có động cơ gian lận và khoá là cấu hình server). Cập nhật §7 (bảng `research_consents`, cột `withdrawn_at`), FR liên quan, §12 trạng thái ("đã code trên nhánh, chưa áp migration, cờ tắt").
- Nêu rõ trong ADR: nhánh control vẫn là bài hợp lệ, learner tự chọn bài khác được, thời gian ngắn, có đồng ý và rút lui (đúng 08 Q10).

## 4. Ràng buộc (giữ như Task 06)
- `git diff 4a21ea5 -- backend/app/services/learner_journey/next_step_rules.py backend/app/services/learner_journey/suggestion_picker.py backend/app/services/learner_journey/journey_constants.py backend/app/services/learning_profile/roadmap_matcher.py backend/app/services/learning_profile/roadmap_strategies.py` **rỗng**.
- Không `print()`, không file rời ở gốc `services/`, route không gọi `db()`, services raise `DomainError`.
- Không đọc/in `.env`; test dùng fake Supabase + biến env giả như Task 06.
- Mọi file code < 200 dòng (file có sẵn > 200 dòng: chỉ thêm tối thiểu, báo số dòng).
- Không nhắc mã task/phase trong code, comment, tên file, commit.

## 5. Nghiệm thu (Claude sẽ tự kiểm trong worktree)
1. Commit mới trên nhánh, chưa có upstream; repo chính `git status` không đổi.
2. Toàn bộ backend test pass (báo trước/sau); 4 file test mới (kể cả `test_recommendation_tracking.py`) chạy riêng từng file đều pass.
3. Frontend: lint không tăng, tsc/check:structure/build/test node pass.
4. Diff 5 file luật rỗng.
5. Regression `active="none"` giống hệt Task 06.
6. Migration vẫn chỉ additive so với `4a21ea5`; SQL test cập nhật, ghi "chưa chạy".
7. ADR-36 có trong source-of-truth của nhánh.

## 6. Báo cáo trả về
- Commit + file + số dòng; output test (backend trước/sau, từng file test mới chạy riêng), frontend checks.
- Output 5 lệnh `git diff` (rỗng).
- Cách control MRT tái sử dụng logic ứng viên (import gì, hay dựng lại — vì sao).
- Ảnh chụp/mô tả ResearchConsentCard (nếu chạy được dev server không cần `.env` thật; nếu không thì bỏ qua, ghi rõ).
- Câu hỏi chưa giải quyết.
