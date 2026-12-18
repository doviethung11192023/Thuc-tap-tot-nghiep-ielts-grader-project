# Antigravity Task 10 — Gắn nguồn gợi ý cho bài làm tiếp và lưu thời điểm gắn nguồn

> Người lập: Claude (planner/reviewer). Người thực hiện: Antigravity. Ngày: 19/12/2026.
> Bối cảnh: đây là bước 1/4 của kế hoạch merge và deploy trước 26/12 (10 sửa đo lường → 11 trang Admin → 12 merge/deploy → 13 slide). Chủ dự án đã đồng ý merge và deploy; trang Admin chỉ Admin xem.
> Chạy thử ngày 19/12 trên DB production cho thấy: **3/3 lần bấm gợi ý đều mở lại bài practice dở**, nên `rec_impression_id` không được ghi (`research/evaluation/12_TIER3_TIER4_PROTOCOL_AND_ANALYSIS_PLAN.md` §12, giới hạn 1). Task này sửa giới hạn đó.

## 0. Nơi làm và ràng buộc
- **Code production:** worktree `E:/Thuc tap tot nghiep/ielts-grader-eval-tracking`, nhánh `feat/recommendation-evaluation-tracking` (HEAD `79d4a80`, đã push). Commit cục bộ; **được push nhánh này** sau khi mọi kiểm tra ở §5 đạt (push nhánh không kích hoạt CI/deploy, vì workflow chỉ chạy trên `main`). **KHÔNG merge, KHÔNG mở PR, KHÔNG deploy** (đó là Task 12).
- **Code phân tích:** repo chính `E:/Thuc tap tot nghiep/ielts-grader-project`, nhánh `research/recommendation-evaluation`. Commit cục bộ và push nhánh này.
- **KHÔNG áp migration mới lên DB** trong task này (Task 12 áp, theo đúng thứ tự). Không ghi DB.
- **KHÔNG sửa** 5 file thuật toán: `learner_journey/next_step_rules.py`, `suggestion_picker.py`, `journey_constants.py`, `learning_profile/roadmap_matcher.py`, `roadmap_strategies.py`. `git diff 4a21ea5` của 5 file này phải rỗng.
- **KHÔNG sửa** migration `20261219120000_recommendation_evaluation_tracking.sql` (đã áp lên DB, bất biến).
- Không in hay đọc giá trị `.env`. Backend test chạy bằng Python hệ thống và 3 biến môi trường giả như Task 06/07 (`SUPABASE_URL=http://fake.local SUPABASE_KEY=fake SUPABASE_JWT_SECRET=fake`), hoặc bằng `backend/.venv` của worktree (đã tạo ở Task 09).
- Mọi file code < 200 dòng (file có sẵn > 200 dòng: chỉ thêm tối thiểu, báo số dòng). Comment giải thích "vì sao", không nhắc mã task/phase.

## 1. Migration mới (CHỈ tạo file, KHÔNG chạy)
`supabase/migrations/20261219150000_attempt_rec_attributed_at.sql`:
```sql
-- Thời điểm một attempt được gắn nguồn gợi ý. Tạo mới thì bằng started_at;
-- mở lại bài dở từ một gợi ý thì là lúc bấm. Cần để tính "bắt đầu trong 24 giờ"
-- đúng cả khi bài được tạo trước lượt hiển thị.
BEGIN;
ALTER TABLE public.attempts ADD COLUMN IF NOT EXISTS rec_attributed_at timestamptz;
-- Backfill an toàn: các dòng đã có nguồn (hiện 0 dòng trên production) lấy started_at.
UPDATE public.attempts SET rec_attributed_at = started_at
 WHERE rec_impression_id IS NOT NULL AND rec_attributed_at IS NULL;
NOTIFY pgrst, 'reload schema';
COMMIT;
```
- Cập nhật `supabase/tests/recommendation_evaluation_tracking.sql`: thêm 1 check `rec_attributed_at` tồn tại và nullable (file test vẫn kết thúc bằng `ROLLBACK`).
- Thêm vào ALLOWLIST của `evaluation/ops_apply_sql_with_write_access.py` (repo chính) đường dẫn tuyệt đối của migration mới, để Task 12 áp được. **Không chạy.**
- Mở rộng `evaluation/ops_tracking_migration_checks.py` thêm `--phase post-attributed-at`: cột tồn tại, nullable, số dòng `attempts` không đổi. **Không chạy với DB trong task này** (chỉ chạy `--help` hoặc unit test không cần DB).

## 2. Backend (worktree)

### 2.1 `recommendation_tracking/attempt_attribution.py`
Thêm hàm `attach_rec_to_open_attempt(user_id, attempt, rec, rank) -> bool`:
- Chỉ xử lý khi `attempt["mode"] == "practice"` và `attempt.get("rec_impression_id")` là `None`.
- Kiểm tra hợp lệ bằng đúng `resolve_rec_attribution(user_id, attempt["test_id"], rec, rank)` đã có (đúng chủ, đúng đề, rank 1–10, uuid hợp lệ).
- Hợp lệ → `UPDATE attempts SET rec_impression_id, rec_rank, rec_attributed_at = now_utc().isoformat() WHERE id = attempt.id AND learner_id = user_id AND rec_impression_id IS NULL` (supabase-py: `.update({...}).eq("id", …).eq("learner_id", …).is_("rec_impression_id", "null")`). Điều kiện `IS NULL` chống ghi đè khi hai tab bấm cùng lúc.
- **Fail-open:** mọi exception chỉ `logger.warning`, trả `False`; không bao giờ làm hỏng việc làm tiếp bài.
- Không làm gì nếu attempt đã có nguồn (giữ nguồn đầu tiên); trả `False`.

### 2.2 `practice/practice_attempt_lifecycle.py::start_attempt`
- Nhánh `if open_res.data:` → sau khi lấy `attempt`, nếu `mode == "practice" and rec` thì gọi `attach_rec_to_open_attempt(...)`. Không đổi giá trị trả về của hàm.
- Nhánh tạo mới (practice, có nguồn hợp lệ) → thêm `insert_row["rec_attributed_at"] = start.isoformat()` cùng lúc với 2 cột đã có. **Chỉ thêm khi có nguồn hợp lệ**, như 2 cột hiện tại.
- Vì nguồn chỉ hợp lệ khi lượt hiển thị tồn tại, mà lượt hiển thị chỉ có khi cờ log bật, nên khi cờ tắt thì code **không bao giờ** ghi 3 cột này. Ghi rõ điều này bằng comment, vì nó bảo đảm an toàn kể cả khi code chạy trước migration.

### 2.3 Test backend
Sửa và thêm vào `backend/tests/test_recommendation_tracking.py` (tách file mới `test_resumed_attempt_attribution.py` nếu vượt 200 dòng; nhớ import `app.services.learning_profile` trước như các file test khác):
1. Bài dở chưa có nguồn + rec hợp lệ → 3 cột được ghi; `rec_attributed_at` không None; `started_at` giữ nguyên.
2. Bài dở **đã có nguồn** + rec mới hợp lệ → không ghi đè (giữ rec, rank, attributed_at cũ). Đây là thay cho assert cũ "không ghi đè rec_rank thành 5": giữ nguyên ý nghĩa assert đó.
3. Bài dở + rec của learner khác / test khác / rank 0 / uuid rác → không ghi, attempt vẫn trả về bình thường.
4. Update ném exception → `start_attempt` vẫn trả kết quả làm tiếp, có log warning.
5. Bài dở mode `mock` → không gắn nguồn.
6. Tạo mới có nguồn → có `rec_attributed_at` bằng `started_at`.
7. Cờ log tắt (không có impression) → không cột nào được ghi ở cả 2 nhánh.
- Nếu `backend/tests/fake_supabase.py` chưa hỗ trợ `.is_(col, "null")` trong `update` → bổ sung vào fake (file hỗ trợ test, được phép sửa) kèm 1 test cho chính fake.
- Toàn bộ test backend pass; mỗi file test liên quan chạy riêng cũng pass; `test_architecture.py` pass.

### 2.4 Tài liệu trong worktree (`docs/source-of-truth.md`)
- ADR-35: thay câu về làm tiếp bằng: "Mở lại bài practice dở từ một gợi ý: gắn nguồn nếu bài chưa có nguồn (giữ nguồn đầu tiên), ghi `rec_attributed_at`; Mock vẫn đo qua follow-rate."
- §7: thêm cột `attempts.rec_attributed_at` (migration `20261219150000`, chưa áp).
- §12: ghi "migration `20261219150000` đã tạo, chưa áp".

## 3. Phân tích (repo chính `evaluation/`)
- `tier34_data_readers.py::load_rec_attempts`: đọc thêm `rec_attributed_at` **nếu cột tồn tại** (dùng `column_exists`; thiếu cột thì điền NaT, không lỗi).
- `tier3_funnel_metrics.py`:
  - "bắt đầu trong 24 giờ" dùng `attributed_ts = rec_attributed_at` nếu có, ngược lại `started_at`; điều kiện `impression_ts <= attributed_ts <= impression_ts + 24h`. **Lưu ý:** điều kiện cũ chỉ kiểm `started_at <= t24`, nên bài tạo trước lượt hiển thị cũng bị tính. Sửa luôn cận dưới.
  - Thêm chỉ số mô tả `resumed_share`: tỉ lệ attempt có nguồn mà `started_at < impression_ts` (bài làm tiếp), kèm số đếm.
  - Đổi nhãn chỉ số trong output thành `start_and_keep_rate_24h` (kèm giữ khoá cũ `start_rate_24h` làm alias để không vỡ code khác) đúng như doc 12 §12 giới hạn 2.
- `simulate_tier34_synthetic_logs.py`: sinh thêm `rec_attributed_at`, và một tỉ lệ nhỏ bài làm tiếp (started_at trước impression) để pipeline có ca này.
- Test `tests/test_tier34_pipeline.py`: thêm ca tay cho (a) bài làm tiếp được tính đúng theo `rec_attributed_at`; (b) bài tạo trước lượt hiển thị và **không** có `rec_attributed_at` thì không tính vào 24 giờ; (c) `resumed_share` đúng.
- Chạy lại `run_tier34_pipeline_check.py` **ra thư mục tạm** (`--out-dir` trong `%TEMP%`) để chứng minh 6 kiểm chứng vẫn đạt. **KHÔNG ghi đè** `reports/tier34_pipeline_check.*`, vì slide 7 đang đọc file đó. Báo cáo kết quả 6 kiểm chứng mới so với cũ.
- `research/evaluation/12_TIER3_TIER4_PROTOCOL_AND_ANALYSIS_PLAN.md` §12: giới hạn 1 thêm dòng "Đã sửa trên nhánh ngày 19/12 (gắn nguồn khi mở lại bài dở, lưu `rec_attributed_at`); có hiệu lực sau khi deploy". Giới hạn 2 giữ nguyên.

## 4. Lệnh chạy
```bash
# worktree
cd "E:/Thuc tap tot nghiep/ielts-grader-eval-tracking/backend"
SUPABASE_URL=http://fake.local SUPABASE_KEY=fake SUPABASE_JWT_SECRET=fake python -m pytest tests -q
for f in test_recommendation_tracking test_experiment_assignment test_control_arm_and_b1 test_research_consent_routes; do SUPABASE_URL=http://fake.local SUPABASE_KEY=fake SUPABASE_JWT_SECRET=fake python -m pytest tests/$f.py -q; done
git -C .. diff 4a21ea5 --stat -- backend/app/services/learner_journey/next_step_rules.py backend/app/services/learner_journey/suggestion_picker.py backend/app/services/learner_journey/journey_constants.py backend/app/services/learning_profile/roadmap_matcher.py backend/app/services/learning_profile/roadmap_strategies.py supabase/migrations/20261219120000_recommendation_evaluation_tracking.sql
# repo chính
cd "E:/Thuc tap tot nghiep/ielts-grader-project/evaluation"
PYTHONIOENCODING=utf-8 python -m pytest tests -q
PYTHONIOENCODING=utf-8 python run_tier34_pipeline_check.py --out-dir "%TEMP%/tier34_check_task10"
(cd data/vignettes_frozen_2026-12-18 && sha256sum -c SHA256SUMS.txt)
```
(Không cần chạy frontend checks, vì task này không sửa frontend.)

## 5. Nghiệm thu (Claude sẽ tự kiểm)
1. Lệnh `git diff --stat` ở §4 rỗng: 5 file thuật toán và migration đã áp không đổi.
2. Backend: toàn bộ pass (báo số trước/sau: trước = 617), 7 ca §2.3 có test và pass; từng file chạy riêng pass.
3. Evaluation: toàn bộ pass (trước = 37); pipeline check ra thư mục tạm 6/6 đạt; `reports/tier34_pipeline_check.*` **không đổi mtime**; frozen 7/7.
4. Migration mới chỉ thêm cột (và backfill 0 dòng); chưa áp; có trong allowlist.
5. Commit cục bộ ở cả 2 nhánh rồi push; `git status` sạch ở worktree; repo chính chỉ còn các file sửa từ trước không liên quan (`CLAUDE.md`, `loadtest/…`, `tools/…`, `backend/scripts/seed_lan_demo.py`, `loadtest/har/moonlab.live.har`, `research/expert/`). **Không được commit các file đó.**

## 6. Báo cáo trả về
- Commit hash 2 nhánh + danh sách file + số dòng.
- Output test (backend trước/sau, từng file; evaluation), output `git diff --stat`, bảng 6 kiểm chứng pipeline (cũ vs mới, ghi rõ chạy ra thư mục tạm).
- Nội dung migration mới và sha256 của nó.
- Câu hỏi chưa giải quyết.
