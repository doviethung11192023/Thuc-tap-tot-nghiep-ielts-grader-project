# Runbook — Áp migration Tầng 3–4 lên DB production duy nhất và chạy thử nhánh ở máy local

> Lập ngày 19/12/2026 (Claude). Chỉ thực hiện khi chủ dự án đã đồng ý rõ ràng.
> Migration: `../ielts-grader-eval-tracking/supabase/migrations/20261219120000_recommendation_evaluation_tracking.sql` (nhánh `feat/recommendation-evaluation-tracking`, commit `a4f1904`).
> **Sau khi đã áp lên DB: KHÔNG sửa file migration này nữa.** Thay đổi schema về sau phải nằm trong một migration mới.

## 0. Kiểm tra trước (Claude đã chạy qua kết nối chỉ đọc, 19/12)
- Chưa tồn tại `recommendation_impressions`, `learner_goal_history`, `research_consents`, `experiment_assignments`.
- `attempts` chưa có cột `rec_impression_id` và `rec_rank`.
- `public.band` đã có; chưa có hàm tên `log_learner_goal_history`.
- `learner_profiles` chưa có trigger nào; `attempts` có 1 trigger `check_attempt_start` (không liên quan cột mới).
- `system_settings` chưa có 2 khoá `recommendation_tracking`, `experiment_config`.
- Quy mô: 264 attempts, 29 learner. Không có transaction nào treo quá 30 giây. Postgres 17.6.

## 1. Ảnh hưởng thật lên production

| Thay đổi | Ảnh hưởng lên app đang chạy (code `main` = `4a21ea5`) | Rủi ro |
|---|---|---|
| 4 bảng mới | Code cũ không đọc | Không |
| 2 cột nullable ở `attempts` | Code cũ insert không có cột → NULL | Thấp. Cần khoá `attempts` trong thời gian rất ngắn; có `lock_timeout` 5 giây nên nếu bị kẹt sẽ tự huỷ chứ không treo app |
| **Trigger trên `learner_profiles`** | **Có chạy thật**: mỗi lần learner lưu mục tiêu sẽ ghi thêm 1 dòng `learner_goal_history` | Thấp nhưng **không bằng 0**: nếu trigger lỗi thì việc lưu mục tiêu lỗi theo. Hàm là `SECURITY DEFINER`, `search_path=''`, kiểu dữ liệu khớp → phải smoke test ở bước 4 |
| 2 khoá `system_settings` (tắt) | Hiện trong trang Admin › Cấu hình hệ thống; code `main` không đọc | Không |
| Gợi ý Engine A/B | Không đổi (code `main` không đổi) | Không; kết quả Tầng 1–2 vẫn đúng với phiên bản đang chạy |

## 2. (Khuyến nghị) Sao lưu
Migration không sửa hay xoá dòng nào đã có, nên script hoàn tác ở §6 đưa schema về đúng như cũ. Dù vậy, nếu gói Supabase có Backups (Dashboard › Database › Backups) thì kiểm tra có bản sao gần nhất. Nếu có `pg_dump` thì chạy từ terminal của bạn (không gửi URL DB cho ai):
```bash
pg_dump "$SUPABASE_DB_URL" --schema=public -Fc -f backup_before_tracking_20261219.dump
```

## 3. Áp migration (bạn tự chạy; Claude chỉ có quyền chỉ đọc)
**Cách A — Supabase Dashboard › SQL Editor:**
1. Dán dòng `SET lock_timeout = '5s';` lên đầu.
2. Dán toàn bộ nội dung file migration (đã có `BEGIN; … COMMIT;`).
3. Bấm Run. Nếu báo lỗi thì không có gì được áp, vì toàn bộ nằm trong một transaction.

**Cách B — psql:**
```bash
PGOPTIONS='-c lock_timeout=5s' psql "$SUPABASE_DB_URL" -v ON_ERROR_STOP=1 \
  -f "../ielts-grader-eval-tracking/supabase/migrations/20261219120000_recommendation_evaluation_tracking.sql"
```

## 4. Kiểm tra sau khi áp
1. Báo Claude để chạy lại các kiểm tra chỉ đọc ở §0: 4 bảng, 2 cột, trigger và 2 khoá cài đặt phải có đủ.
2. **Smoke test production** (trên trang thật, bằng tài khoản test của nhóm):
   - mở dashboard: thẻ "Bước tiếp theo" và "Lộ trình cá nhân" vẫn hiện như cũ;
   - bắt đầu 1 bài practice, rồi thoát;
   - **đổi mục tiêu rồi lưu**: phải lưu được. Claude kiểm tra `learner_goal_history` có thêm đúng 1 dòng.
3. SQL test (tự ROLLBACK, không để lại dữ liệu): file ghi "KHÔNG chạy lên production" là vì lúc viết giả định có staging. Vì chỉ có 1 DB, có thể chạy nó trong SQL Editor; lệnh `ROLLBACK` cuối file huỷ mọi thay đổi. Nếu có dòng `FAIL` thì dừng lại và báo Claude.

## 5. Chạy thử nhánh ở local (trỏ vào DB production)
- **Backend** (worktree chưa có venv):
  ```bash
  cd "E:/Thuc tap tot nghiep/ielts-grader-eval-tracking/backend"
  python -m venv .venv && .venv/Scripts/pip install -r requirements.txt
  ```
  Tự chép `backend/.env` từ repo chính sang `ielts-grader-eval-tracking/backend/.env` (file bị git-ignore; đừng dán nội dung cho ai). Sau đó chạy:
  ```bash
  docker compose up -d redis
  .venv/Scripts/uvicorn app.main:app --reload --port 8000
  ```
- **KHÔNG chạy `arq` worker ở local.** Worker có cron (nhắc streak, …) sẽ chạy trên dữ liệu thật, gây trùng với server production. Bản thử chỉ cần API và frontend; L/R chấm đồng bộ nên vẫn thử được.
- **Frontend:** chép `frontend/.env.local` sang worktree và **kiểm tra URL API trỏ tới `http://localhost:8000`**. Nếu vẫn trỏ production API thì bạn đang thử code cũ, không phải nhánh này. Sau đó chạy `npm run dev`.
- **Bật cờ để thấy tính năng** (Admin › Cấu hình hệ thống, hoặc SQL):
  - `recommendation_tracking` → `{"logging_enabled": true}`;
  - muốn thấy thẻ đồng ý: `experiment_config.active` → `"aa"`, `starts_at` / `ends_at` bao quanh thời điểm hiện tại.

  Code production (`main`) **không đọc** 2 khoá này, nên người dùng thật không bị ảnh hưởng. Chỉ backend local mới phản ứng; cache cờ là 120 giây.
- Chỉ đăng nhập bằng **tài khoản test của nhóm**.

## 6. Dọn dẹp sau khi thử (BẮT BUỘC trước khi merge/deploy nhánh)
1. Đặt lại cờ: `logging_enabled = false`, `active = "none"`. Nếu quên, lúc deploy nhánh thì thực nghiệm sẽ bật ngay.
2. Xoá dữ liệu thử để không lẫn vào Tầng 3–4:
   ```sql
   BEGIN;
   UPDATE public.attempts SET rec_impression_id = NULL, rec_rank = NULL WHERE rec_impression_id IS NOT NULL;
   DELETE FROM public.experiment_assignments;
   DELETE FROM public.research_consents;
   DELETE FROM public.recommendation_impressions;
   COMMIT;
   ```
   (`learner_goal_history` là lịch sử mục tiêu thật, nên giữ lại.)

## 7. Hoàn tác toàn bộ (chỉ khi cần)
Script này xoá mọi bảng và cột mới **cùng dữ liệu trong đó**:
```sql
BEGIN;
SET LOCAL lock_timeout = '5s';
DROP TRIGGER IF EXISTS trg_learner_goal_history ON public.learner_profiles;
DROP FUNCTION IF EXISTS public.log_learner_goal_history();
ALTER TABLE public.attempts DROP COLUMN IF EXISTS rec_rank, DROP COLUMN IF EXISTS rec_impression_id;
DROP TABLE IF EXISTS public.experiment_assignments, public.research_consents,
                     public.learner_goal_history, public.recommendation_impressions;
DELETE FROM public.system_settings WHERE key IN ('recommendation_tracking', 'experiment_config');
NOTIFY pgrst, 'reload schema';
COMMIT;
```

## 8. Cập nhật tài liệu sau khi áp
- `08_THESIS_DEFENSE_PREPARATION.md` §4 mục 4 đang ghi "chưa áp migration". Sau khi áp, sửa thành "đã áp migration (chỉ thêm bảng/cột, cờ tắt); code ghi log và chia nhóm chưa được deploy".
- Câu 15: thêm ý "schema đã có trên DB, nhưng code và cờ chưa bật cho người dùng".
- Slide 7 vẫn đúng ("nhánh riêng, cờ tắt"), miễn là cờ được đặt lại về tắt.
