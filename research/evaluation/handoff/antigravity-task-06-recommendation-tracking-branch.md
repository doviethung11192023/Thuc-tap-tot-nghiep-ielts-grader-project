# Antigravity Task 06 — Ghi log hiển thị/bắt đầu từ gợi ý (Tầng 3) trên NHÁNH RIÊNG, cờ tắt mặc định

> Người lập: Claude (planner/reviewer). Người thực hiện: Antigravity. Ngày: 18/12/2026.
> Quyết định của chủ dự án (18/12): code production cho Tầng 3–4 **chỉ trên nhánh riêng**, **KHÔNG merge, KHÔNG chạy migration lên Supabase, KHÔNG deploy trước 26/12**. Phiên bản đang chạy (commit `4a21ea5`) là phiên bản đã được đánh giá ở Tầng 1–2, phải giữ nguyên.
> Task này chỉ làm **logging** (Tầng 3). Phần gán nhóm ngẫu nhiên, nhánh đối chứng và form đồng ý là **Task 07** (làm sau khi Task 06 được nghiệm thu).

## 0. Thiết lập worktree (BẮT BUỘC, không làm trên thư mục hiện tại)

Thư mục hiện tại đang ở nhánh `fix/learning-rules-badge-grace` và có nhiều file chưa commit (`evaluation/`, `research/`, …) — **không được** checkout/stash/sửa ở đó.

```bash
cd "E:/Thuc tap tot nghiep/ielts-grader-project"
git worktree add "../ielts-grader-eval-tracking" -b feat/recommendation-evaluation-tracking 4a21ea5
cd "../ielts-grader-eval-tracking"
```
- Mọi sửa đổi chỉ trong `../ielts-grader-eval-tracking`.
- Được **commit cục bộ** trên nhánh `feat/recommendation-evaluation-tracking` (conventional commits, không nhắc AI). **KHÔNG push**, không mở PR.
- Backend test dùng venv sẵn có: `"E:/Thuc tap tot nghiep/ielts-grader-project/backend/.venv/Scripts/python.exe" -m pytest tests -q` chạy với cwd = `../ielts-grader-eval-tracking/backend`.
- Frontend: `npm ci` trong `../ielts-grader-eval-tracking/frontend` rồi chạy lint/tsc/check:structure/build.
- **Không đọc/in `.env`.** Backend test dùng fake Supabase (`backend/tests/fake_supabase.py`), không cần `.env` thật; nếu thiếu biến môi trường thì xem `backend/tests/conftest.py` cách test đang set.

## 1. Migration (CHỈ tạo file, KHÔNG chạy)

`supabase/migrations/20261219120000_recommendation_evaluation_tracking.sql` — một transaction, chỉ **thêm** (additive), code cũ vẫn chạy khi đã áp migration:

1. `public.recommendation_impressions` đúng schema ở `research/evaluation/07_IMPLEMENTATION_ROADMAP.md` §3.1 với 2 điều chỉnh:
   - `id uuid PRIMARY KEY` **không** default — id do backend sinh **tất định** (xem §2.2), để cùng danh sách trong cùng ngày cho cùng id.
   - Bỏ unique index theo biểu thức ngày (đã thay bằng id tất định). Thêm index `(learner_id, created_at DESC)`.
   - `engine` CHECK `('next_step','roadmap')`; `arm` CHECK `arm IS NULL OR arm IN ('treatment','control')`.
   - `ENABLE ROW LEVEL SECURITY`, **không** policy cho client (backend service role là nơi ghi duy nhất).
2. `public.attempts`: `ADD COLUMN IF NOT EXISTS rec_impression_id uuid REFERENCES public.recommendation_impressions(id) ON DELETE SET NULL`, `ADD COLUMN IF NOT EXISTS rec_rank smallint CHECK (rec_rank BETWEEN 1 AND 10)`.
   - Kiểm tra trước: `attempts` có trigger/policy/view nào liệt kê cột tường minh không (grep `supabase/migrations`) → nếu có view `SELECT *` bị ảnh hưởng thì ghi chú trong báo cáo.
3. `public.learner_goal_history` (07 §3.1) + trigger `AFTER INSERT OR UPDATE OF target_overall, target_listening, target_reading, target_writing, target_speaking, test_date ON public.learner_profiles` ghi 1 dòng (append-only). Kiểm tra tên cột thật của `learner_profiles` trong migration hiện có trước khi viết; tên sai → sửa theo schema thật và ghi lại.
4. `public.experiment_assignments` (07 §3.1) — **chỉ tạo bảng** để Task 07 dùng; RLS bật, không policy.
5. Cờ: `INSERT INTO public.system_settings (key, value) VALUES ('recommendation_tracking', '{"logging_enabled": false}'::jsonb) ON CONFLICT (key) DO NOTHING;` (kiểm tra cột thật của `system_settings` trong migration cũ).

`supabase/tests/recommendation_evaluation_tracking.sql`: test tự rollback (theo mẫu file có sẵn trong `supabase/tests/`) cho CHECK `engine`/`arm`/`rec_rank`, RLS chặn role `authenticated` đọc/ghi `recommendation_impressions`, trigger goal history ghi đúng 1 dòng khi đổi target. **KHÔNG chạy file này lên Supabase** (là DB thật). Ghi trong báo cáo: "SQL test chưa chạy — chờ môi trường staging".

## 2. Backend

### 2.1 Thư mục mới `backend/app/services/recommendation_tracking/` (không có file .py rời ở gốc `services/`)
- `__init__.py`
- `tracking_settings.py`: đọc `system_settings.recommendation_tracking`, cache 120 s theo đúng mẫu `get_roadmap_config_cached` (`learning_profile/common.py`). Lỗi đọc → coi như `logging_enabled = False`.
- `impression_id_builder.py`: `list_hash(engine, items)` = sha256 của JSON chuẩn hoá `[(rank, test_id, parts, kind)]`; `impression_id(learner_id, engine, list_hash, vn_date)` = `uuid5(NAMESPACE, f"{learner_id}|{engine}|{list_hash}|{vn_date}")` với `NAMESPACE` là hằng uuid cố định có comment. Ngày theo `Asia/Ho_Chi_Minh`.
- `impression_logger.py`:
  - `log_impression(user_id, engine, payload) -> str | None`: nếu cờ tắt → trả `None`, **không** ghi gì.
  - Bật: dựng dòng (items, priority_skill, weak_spot, context `{bands, gaps, days_left, n_attempts}` lấy từ payload sẵn có — không đọc thêm DB), `algorithm_version` = hằng `ALGORITHM_VERSION` trong module (giá trị `"next_step@4a21ea5"` / `"roadmap@4a21ea5"`; comment: phải đổi khi thuật toán đổi).
  - Ghi **bất đồng bộ, fail-open**: submit vào `ThreadPoolExecutor(max_workers=2)` cấp module; insert dạng upsert `on_conflict="id", ignore_duplicates=True`. Mọi exception chỉ `logger.warning(...)`, không raise, không `print()`.
  - Trả về id ngay (không chờ insert) để response không chậm (SC-003: dashboard < 2 s).
- `attempt_attribution.py`: `resolve_rec_attribution(user_id, test_id, rec, rank) -> tuple[str|None, int|None]`:
  - `rec` không phải uuid hợp lệ, hoặc `rank` ngoài 1..10 → `(None, None)`.
  - Đọc impression theo id; không tồn tại / `learner_id` khác user / `test_id` không có trong `items` → `(None, None)` (fail-open, **không** chặn việc làm bài, log debug).
  - Hợp lệ → `(rec, rank)`.

### 2.2 Sửa code hiện có (tối thiểu, không đổi luật gợi ý)
- `learner_journey/next_step_builder.py::compute_next_step`: sau `build_next_step(data)`, nếu kết quả có gợi ý → `result["impression_id"] = log_impression(user_id, "next_step", result)`. Không đổi gì khác. Giữ file < 200 dòng.
- Engine B: tại chỗ gọi `compute_personalized_roadmap` trong `learning_profile/overview_aggregator.py` (dòng ~75): sau khi có `roadmap_bundle`, gọi `log_impression(user_id, "roadmap", roadmap_bundle)`; nếu có id thì **thêm** `&rec=<id>&rank=<n>` vào `link` của từng mục gợi ý (rank theo thứ tự hiển thị, bắt đầu 1). Mục `action_type` khác `"link"` hoặc `link` rỗng → không sửa. Không đổi `roadmap_matcher.py`.
- `api/endpoints/student_practice/attempts.py`: `StartAttemptRequest` thêm `rec: Optional[str] = None`, `rank: Optional[int] = None`. Route không gọi `db()` (luật kiến trúc) → truyền xuống service.
- `practice/practice_attempt_lifecycle.py::start_attempt(user_id, test, mode, rec=None, rank=None)`: chỉ khi **tạo attempt mới** ở nhánh practice → gọi `resolve_rec_attribution` và thêm `rec_impression_id`, `rec_rank` vào dict insert **chỉ khi khác None** (để khi migration chưa áp thì insert cũ không có cột lạ → code chạy được cả trước và sau migration). Làm tiếp attempt dở → không ghi đè.
- Không sửa `mock_attempt_draw` (gợi ý Mock được đo qua follow_rate ở Tầng 3, ghi trong ADR).

### 2.3 Test backend (thư mục `backend/tests/`, tên mô tả kịch bản)
`test_recommendation_tracking.py` (tách file nếu > 200 dòng):
- Cờ tắt → `compute_next_step` không ghi bảng nào, payload **giống hệt** trước khi sửa trừ `impression_id = None` (so với snapshot từ fixture `learner_journey_fixtures.py`).
- Cờ bật → ghi đúng 1 dòng; gọi lại cùng ngày cùng danh sách → cùng id, không thêm dòng.
- Insert lỗi (fake ném exception) → `compute_next_step` vẫn trả kết quả, có log warning.
- `list_hash` ổn định với thứ tự key JSON khác nhau; đổi 1 test_id → hash khác.
- Attribution: rec hợp lệ → ghi; rec của learner khác / test_id không có trong items / uuid rác / rank 0 → `None`, attempt vẫn tạo được.
- Roadmap link: cờ bật → link có `rec=`/`rank=` đúng thứ tự; cờ tắt → link y nguyên.
- `test_architecture.py` hiện có phải pass (route không gọi `db()`, không `print()`, không file rời).
- **Toàn bộ** test backend cũ phải pass.

## 3. Frontend (chỉ truyền tham số, không đổi giao diện)
- `types/learning-profile.ts`: `LearnerNextStep` thêm `impression_id?: string | null`.
- `components/learning-profile/NextStepCard.tsx::practiceHref(s, rank, impressionId)`: thêm `&rec=<id>&rank=<n>` khi có `impressionId`. Cần truyền `nextStep.impression_id` và chỉ số (1-based) vào.
- `PersonalizedRoadmapSection.tsx`: không cần sửa (link đã có tham số từ backend) — kiểm tra lại link vẫn hoạt động khi có thêm query.
- `services/student-test-practice.ts::startTestAttempt(testId, mode, skill, rec?, rank?)` → gửi `rec`, `rank` khi có.
- 3 trang `test-practice/{listening,reading,writing}/[testId]/page.tsx` và `hooks/useExamWorkspaceContent.ts`: đọc `searchParams.get('rec')`, `searchParams.get('rank')` (parseInt, bỏ nếu NaN) và truyền vào `startTestAttempt`. Speaking: kiểm tra `SpeakingWorkspace.tsx` có gọi start với test_id từ gợi ý không; nếu có thì làm tương tự, nếu không thì ghi chú.
- Không thêm `@/utils` hoặc `@/mocks` import; không tạo file rời ở gốc `components/admin`, `components/exam`.
- Chạy: `npm run lint` (không thêm lỗi mới so với `4a21ea5` — so số lỗi trước/sau), `npx tsc --noEmit`, `npm run check:structure`, `npm run build`, và `node --experimental-strip-types --test src/lib/attempt-submission.test.mjs`.

## 4. Tài liệu (cùng commit với code, theo CLAUDE.md)
- `docs/source-of-truth.md`:
  - Thêm **ADR-35**: "Ghi log hiển thị gợi ý và lượt bắt đầu từ gợi ý cho đánh giá hệ gợi ý (Tầng 3), cờ tắt mặc định" — nội dung: bảng mới, id tất định uuid5 theo ngày, ghi bất đồng bộ fail-open, attribution không chặn làm bài, Mock đo qua follow-rate, `algorithm_version`; Lý do/đánh đổi: ADR-23 ghi "tính lúc xem, không lưu" — ADR-35 **không** đổi cách tính gợi ý, chỉ lưu bản ghi đã hiển thị để đánh giá; dữ liệu học tập cá nhân → RLS không policy, xoá theo learner (CASCADE).
  - Cập nhật FR-08/§7 database (bảng mới, 2 cột mới ở `attempts`) và §12 trạng thái code: "đã code trên nhánh `feat/recommendation-evaluation-tracking`, chưa áp migration, cờ tắt".
- Không sửa `research/`, `evaluation/` trong worktree này.

## 5. Ràng buộc
- KHÔNG đổi bất kỳ luật/ngưỡng/trọng số nào của Engine A/B (`next_step_rules.py`, `suggestion_picker.py`, `roadmap_*`, `journey_constants.py`). `git diff 4a21ea5 -- backend/app/services/learner_journey/next_step_rules.py backend/app/services/learner_journey/suggestion_picker.py backend/app/services/learning_profile/roadmap_matcher.py backend/app/services/learning_profile/roadmap_strategies.py` phải **rỗng**.
- KHÔNG chạy migration, KHÔNG gọi Supabase thật, KHÔNG push, KHÔNG sửa thư mục repo chính.
- Mỗi file code < 200 dòng; comment giải thích "vì sao", không nhắc mã task/phase.

## 6. Tiêu chí nghiệm thu (Claude sẽ tự kiểm trong worktree)
1. `git -C ../ielts-grader-eval-tracking log --oneline 4a21ea5..HEAD` có commit; nhánh chưa có upstream (`git branch -vv`).
2. Backend: toàn bộ test pass (báo số trước/sau), test mới pass.
3. Frontend: tsc, check:structure, build pass; số lỗi lint không tăng.
4. Diff 4 file luật ở §5 rỗng.
5. Cờ tắt → payload `next-step` giống hệt bản cũ trừ `impression_id: null` (test chứng minh).
6. Migration chỉ additive; insert attempt cũ không phụ thuộc cột mới.
7. Repo chính: `git status` không đổi so với trước task (Claude sẽ so).
8. ADR-35 có trong `docs/source-of-truth.md` của nhánh.

## 7. Báo cáo trả về
- Danh sách commit + file + số dòng.
- Output test backend (số pass trước/sau), frontend checks (số lỗi lint trước/sau).
- Output 4 lệnh `git diff` ở §5 (phải rỗng).
- Các chỗ schema thật khác với 07 §3.1 và cách đã xử lý.
- Câu hỏi chưa giải quyết.
