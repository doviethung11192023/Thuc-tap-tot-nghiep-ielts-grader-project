# Antigravity Task 09 — Áp migration Tầng 3–4 lên DB production và chạy thử nhánh ở local (có điểm DỪNG)

> Người lập: Claude (planner/reviewer). Người thực hiện: Antigravity. Ngày: 19/12/2026.
> **Chủ dự án đã đồng ý (19/12)** áp migration `20261219120000_recommendation_evaluation_tracking.sql` lên DB production **duy nhất** và chạy thử nhánh `feat/recommendation-evaluation-tracking` ở máy local.
> Tài liệu gốc: `research/evaluation/runbook-apply-tracking-migration-and-local-trial.md` (đọc toàn bộ trước khi làm).
> Task chia **3 giai đoạn**. Hết mỗi giai đoạn phải **DỪNG, báo cáo**, và chỉ làm giai đoạn sau khi chủ dự án dán lại câu "Claude đã duyệt giai đoạn N".

## Quy tắc tuyệt đối (vi phạm = dừng ngay và báo)
1. **KHÔNG in, log, chép vào báo cáo hay commit** bất kỳ giá trị nào trong `backend/.env` hoặc `frontend/.env.local` (URL DB, key, secret). Chỉ được đọc giá trị bên trong code Python, như `evaluation/db_readonly_connection.py::_db_url()` đang làm.
2. Chỉ được ghi vào DB qua script runner ở §1.3, với **danh sách file được phép** cố định. Không chạy SQL tự soạn ngoài các file đó.
3. **KHÔNG sửa file migration** `20261219120000_…sql` (sau khi áp là bất biến).
4. KHÔNG push, KHÔNG merge, KHÔNG deploy, KHÔNG sửa code ở repo chính (`backend/`, `frontend/`, `supabase/` của `E:/Thuc tap tot nghiep/ielts-grader-project`).
5. **KHÔNG chạy `arq` worker** ở local (cron sẽ chạy trên dữ liệu thật).
6. Bất kỳ bước nào ra kết quả khác kỳ vọng → **DỪNG**, không tự sửa DB, báo nguyên văn lỗi (đã che thông tin nhạy cảm).

---

## GIAI ĐOẠN 1 — Áp migration và kiểm chứng (làm trong repo chính `evaluation/` + đọc file từ worktree)

### 1.1 Kiểm tra trước — `evaluation/ops_tracking_migration_checks.py` (mới, < 200 dòng)
- Dùng **`db_readonly_connection.query`** (chỉ đọc). Hai chế độ: `--phase pre` và `--phase post`.
- `pre` phải đúng **tất cả**, nếu không thì exit 1 và DỪNG:
  - 4 bảng `recommendation_impressions`, `learner_goal_history`, `research_consents`, `experiment_assignments` **chưa tồn tại**;
  - `attempts` chưa có cột `rec_impression_id`, `rec_rank`;
  - domain `public.band` tồn tại; chưa có hàm `log_learner_goal_history`; `learner_profiles` chưa có trigger nào;
  - `system_settings` chưa có khoá `recommendation_tracking`, `experiment_config`;
  - không có transaction nào treo > 30 giây (`pg_stat_activity`, cùng DB).
- `post` phải đúng **tất cả**:
  - 4 bảng tồn tại và RLS bật (`pg_class.relrowsecurity`);
  - `attempts` có 2 cột mới, đều nullable;
  - trigger `trg_learner_goal_history` tồn tại trên `learner_profiles`; hàm `log_learner_goal_history` là `SECURITY DEFINER`;
  - `has_table_privilege('authenticated', …, 'SELECT')` = false cho cả 4 bảng mới;
  - 2 khoá setting tồn tại với `logging_enabled=false` và `active="none"`;
  - **số dòng `attempts` và `learner_profiles` không đổi so với lúc `pre`** (lưu số đếm `pre` vào `evaluation/data/ops/pre_counts.json` — thư mục `data/` đã git-ignore).
- In bảng PASS/FAIL từng mục; exit 0 nếu tất cả PASS.

### 1.2 Sao lưu
- Ghi `evaluation/data/ops/pre_snapshot.json` (chỉ đọc): danh sách cột của `attempts`, `learner_profiles`; danh sách trigger; toàn bộ dòng `system_settings` **trừ** các khoá bí mật (bỏ mọi khoá có chữ `key`, `secret`, `token`, `password` trong tên hoặc giá trị là chuỗi dài > 40 ký tự — chỉ giữ tên khoá cho các dòng này).
- Ghi rõ trong báo cáo: chủ dự án tự kiểm tra Supabase Dashboard › Database › Backups (Antigravity không có quyền dashboard).

### 1.3 Runner ghi DB — `evaluation/ops_apply_sql_with_write_access.py` (mới, < 200 dòng)
- Đọc URL DB giống `db_readonly_connection._db_url()` (import lại hàm, không viết lại, **không in**).
- Chỉ chạy file nằm trong **ALLOWLIST** (đường dẫn tuyệt đối, so khớp chính xác):
  1. `E:/Thuc tap tot nghiep/ielts-grader-eval-tracking/supabase/migrations/20261219120000_recommendation_evaluation_tracking.sql`
  2. `E:/Thuc tap tot nghiep/ielts-grader-eval-tracking/supabase/tests/recommendation_evaluation_tracking.sql`
  3. `E:/Thuc tap tot nghiep/ielts-grader-project/evaluation/ops_sql/cleanup_tracking_trial_data.sql` (tạo ở §3.2)
  4. `E:/Thuc tap tot nghiep/ielts-grader-project/evaluation/ops_sql/rollback_tracking_migration.sql` (tạo ngay bây giờ, nội dung **đúng nguyên văn** runbook §7 — **KHÔNG chạy** trừ khi Claude/chủ dự án yêu cầu)
- Bắt buộc cờ `--i-confirm-production`; thiếu → exit 2.
- Trước khi chạy: `SET lock_timeout = '5s'; SET statement_timeout = '60s';` trên cùng session. `autocommit=True` (file đã tự có `BEGIN/COMMIT` hoặc `ROLLBACK`). Thực thi **toàn bộ nội dung file trong một lần `cursor.execute`**.
- In ra tất cả `conn.notices` (dòng `PASS …` / `FAIL …` của SQL test) và kết quả "OK" hoặc lớp lỗi + thông báo lỗi Postgres (không in URL).
- Ghi log chạy (thời gian, file, sha256 file, kết quả) vào `evaluation/data/ops/apply_log.jsonl`.

### 1.4 Trình tự chạy giai đoạn 1
```bash
cd "E:/Thuc tap tot nghiep/ielts-grader-project/evaluation"
PYTHONIOENCODING=utf-8 python ops_tracking_migration_checks.py --phase pre        # phải exit 0
sha256sum "E:/Thuc tap tot nghiep/ielts-grader-eval-tracking/supabase/migrations/20261219120000_recommendation_evaluation_tracking.sql"
git -C "E:/Thuc tap tot nghiep/ielts-grader-eval-tracking" status --short          # phải sạch
PYTHONIOENCODING=utf-8 python ops_apply_sql_with_write_access.py --i-confirm-production \
  "E:/Thuc tap tot nghiep/ielts-grader-eval-tracking/supabase/migrations/20261219120000_recommendation_evaluation_tracking.sql"
PYTHONIOENCODING=utf-8 python ops_tracking_migration_checks.py --phase post       # phải exit 0
PYTHONIOENCODING=utf-8 python ops_apply_sql_with_write_access.py --i-confirm-production \
  "E:/Thuc tap tot nghiep/ielts-grader-eval-tracking/supabase/tests/recommendation_evaluation_tracking.sql"   # mọi dòng PASS, kết thúc ROLLBACK
PYTHONIOENCODING=utf-8 python ops_tracking_migration_checks.py --phase post       # chạy lại: vẫn PASS, số dòng không đổi (SQL test đã rollback)
```
- Nếu migration lỗi (ví dụ `lock timeout`): **không thử lại quá 1 lần**, chờ 2 phút rồi thử lại đúng 1 lần; vẫn lỗi → DỪNG.
- Nếu SQL test có dòng `FAIL` → DỪNG (chưa chạy rollback, báo Claude).

### ⛔ DỪNG GIAI ĐOẠN 1 — Báo cáo
- Output đầy đủ của 4 lệnh (đã che bí mật), sha256 file migration, nội dung `apply_log.jsonl`.
- Thời điểm áp (giờ VN).
- Nhắc chủ dự án làm **smoke test trên trang production thật** (Antigravity không làm bước này): mở dashboard bằng tài khoản test → 2 thẻ gợi ý hiện bình thường; bắt đầu rồi thoát 1 bài practice; **đổi mục tiêu và lưu** → lưu được. Sau đó Claude kiểm tra `learner_goal_history`.

---

## GIAI ĐOẠN 2 — Dựng môi trường chạy thử nhánh ở local (chỉ sau khi Claude duyệt giai đoạn 1)

### 2.1 Backend (worktree)
```bash
cd "E:/Thuc tap tot nghiep/ielts-grader-eval-tracking/backend"
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
```
- Sao chép `E:/Thuc tap tot nghiep/ielts-grader-project/backend/.env` → `E:/Thuc tap tot nghiep/ielts-grader-eval-tracking/backend/.env` bằng lệnh copy file (**không `cat`, không mở in ra**). Xác nhận `git -C <worktree> check-ignore backend/.env` → bị ignore.
- `docker compose up -d redis` (từ worktree; nếu Redis của repo chính đã chạy trên cổng 6379 thì dùng chung, ghi lại).
- Chạy nền: `.venv/Scripts/uvicorn app.main:app --port 8000` (không `--reload` để ổn định). **Không chạy arq.**
- Kiểm tra: `curl -s http://localhost:8000/docs -o /dev/null -w "%{http_code}"` → 200. Nếu cổng 8000 đang bị chiếm → dùng 8010 và ghi lại.

### 2.2 Frontend (worktree)
- Sao chép `frontend/.env.local` từ repo chính sang worktree (copy file, không in).
- Tìm tên biến URL API mà frontend dùng (grep `process.env.NEXT_PUBLIC_` trong `frontend/src/lib`/`services`), rồi **chỉ sửa giá trị biến đó** trong `.env.local` của worktree thành `http://localhost:8000` (hoặc cổng ở §2.1) bằng thao tác thay dòng — **không in các dòng khác**. Báo cáo: tên biến đã sửa (không in giá trị cũ).
- Kiểm tra CORS: backend local cho phép origin `http://localhost:3000` (đọc cấu hình CORS trong `backend/app/main.py`/`core/config.py`, không in secret). Nếu không cho phép → DỪNG, báo lại (không tự sửa code).
- `npm run dev` chạy nền (cổng 3000; nếu bận thì 3001 và ghi lại).

### 2.3 Bật cờ cho bản thử (chỉ qua 1 file SQL có trong allowlist)
- Tạo `evaluation/ops_sql/enable_tracking_trial_flags.sql` và **thêm vào ALLOWLIST** của runner:
```sql
BEGIN;
UPDATE public.system_settings SET value = '{"logging_enabled": true}'::jsonb WHERE key = 'recommendation_tracking';
UPDATE public.system_settings
   SET value = jsonb_set(jsonb_set(jsonb_set(value, '{active}', '"aa"'),
               '{starts_at}', to_jsonb((now() - interval '1 hour')::text)),
               '{ends_at}',   to_jsonb((now() + interval '2 days')::text))
 WHERE key = 'experiment_config';
COMMIT;
```
- Trước khi viết: đọc `experiment_settings.py` trong worktree để chắc định dạng `starts_at/ends_at` mà code parse được (ISO có múi giờ). Nếu `now()::text` không parse được → dùng `to_char(... AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"')`. Viết test nhỏ (không cần DB) gọi hàm parse với chuỗi mẫu để chứng minh.
- Chạy qua runner. Ghi chú: code production (`main`) không đọc 2 khoá này → người dùng thật không bị ảnh hưởng.
- Chờ 2 phút (cache cờ 120 s) rồi gọi thử endpoint công khai/health để chắc backend local còn sống.

### ⛔ DỪNG GIAI ĐOẠN 2 — Báo cáo
- URL local frontend/backend, cổng thực tế, tên biến API đã sửa.
- Output `pip install` (dòng cuối), uvicorn khởi động (dòng "Application startup complete"), `npm run dev` ready.
- Xác nhận không chạy arq; danh sách tiến trình nền đã mở (PID) để tắt ở giai đoạn 3.
- Hướng dẫn chủ dự án thử (chủ dự án tự làm trên trình duyệt, đăng nhập **tài khoản test của nhóm**):
  1. Mở `http://localhost:3000` → trang hồ sơ năng lực: thấy thẻ **đồng ý tham gia nghiên cứu** → bấm "Xem đầy đủ" → "Đồng ý tham gia".
  2. Thẻ "Bước tiếp theo" và "Lộ trình cá nhân" vẫn hiện (chế độ A/A nên danh sách như thật).
  3. Bấm 1 gợi ý trong "Bước tiếp theo" → URL có `rec=` và `rank=` → bài bắt đầu → làm vài câu → nộp hoặc thoát.
  4. Quay lại, bấm "Rút khỏi nghiên cứu" → xác nhận.
  5. Báo Claude để kiểm tra DB (impression, attempt có `rec_impression_id`, consent có `withdrawn_at`, assignment).

---

## GIAI ĐOẠN 3 — Dọn dẹp và cập nhật tài liệu (chỉ sau khi Claude duyệt giai đoạn 2 và chủ dự án thử xong)

### 3.1 Tắt cờ — `evaluation/ops_sql/disable_tracking_flags.sql` (thêm vào allowlist)
```sql
BEGIN;
UPDATE public.system_settings SET value = '{"logging_enabled": false}'::jsonb WHERE key = 'recommendation_tracking';
UPDATE public.system_settings
   SET value = '{"active": "none", "aa_key": "aa_v1", "mrt_key": "mrt_next_step_v1", "rct_key": "rct_roadmap_v1", "p_treatment": 0.5, "starts_at": null, "ends_at": null, "consent_version": "v1"}'::jsonb
 WHERE key = 'experiment_config';
COMMIT;
```

### 3.2 Xoá dữ liệu thử — `evaluation/ops_sql/cleanup_tracking_trial_data.sql` (nguyên văn runbook §6.2)
- Chạy qua runner **sau** khi tắt cờ. Không xoá `learner_goal_history`.

### 3.3 Tắt môi trường local
- Dừng uvicorn và `npm run dev` theo PID đã ghi (chỉ các tiến trình do task này mở). Không dừng Redis nếu nó là của repo chính.
- **Xoá** 2 file `.env` đã chép vào worktree (`backend/.env`, `frontend/.env.local`) để không còn bản sao secret thừa. Giữ `.venv`.

### 3.4 Kiểm tra sau dọn dẹp — thêm `--phase cleaned` vào `ops_tracking_migration_checks.py`
- Hai cờ đã tắt (`logging_enabled=false`, `active="none"`).
- `recommendation_impressions`, `research_consents`, `experiment_assignments` = 0 dòng; `attempts` không còn dòng nào có `rec_impression_id`.
- Schema vẫn đủ (như `post`).

### 3.5 Cập nhật tài liệu
- Repo chính `research/evaluation/08_THESIS_DEFENSE_PREPARATION.md`:
  - §4 mục 4: thay "chưa áp migration" bằng "đã áp migration lên DB ngày <ngày VN> (chỉ thêm bảng/cột, cờ tắt); code ghi log và chia nhóm chưa được deploy".
  - Q15: thêm 1 câu "Schema đã có trên DB và đã chạy thử ở local bằng tài khoản test; dữ liệu thử đã xoá, cờ đã tắt; code chưa deploy cho người dùng."
- Worktree `docs/source-of-truth.md` §12 (trạng thái code) và đoạn ADR-35/36 nói "chưa áp migration": sửa thành "đã áp migration lên DB ngày <ngày>, code chưa deploy, cờ tắt". Commit cục bộ trên nhánh (conventional commit, không nhắc AI, **không push**).
- Chạy lại `cd evaluation && PYTHONIOENCODING=utf-8 python -m pytest tests -q` (phải pass như cũ) — vì doc 08 không do code sinh nên slide không đổi; **không** chạy lại `build_defense_evaluation_slides.py` trừ khi test yêu cầu.

### ⛔ DỪNG GIAI ĐOẠN 3 — Báo cáo
- Output `--phase cleaned`, nội dung `apply_log.jsonl` đầy đủ.
- PID đã dừng; xác nhận 2 file `.env` trong worktree đã xoá.
- Diff tài liệu (doc 08 và source-of-truth) và commit mới trên nhánh.
- Câu hỏi chưa giải quyết.

## File được tạo trong task (tất cả trong `evaluation/`, git chưa theo dõi, không chứa secret)
`ops_tracking_migration_checks.py`, `ops_apply_sql_with_write_access.py`, `ops_sql/rollback_tracking_migration.sql`, `ops_sql/enable_tracking_trial_flags.sql`, `ops_sql/disable_tracking_flags.sql`, `ops_sql/cleanup_tracking_trial_data.sql`; dữ liệu vận hành trong `evaluation/data/ops/` (git-ignored).
