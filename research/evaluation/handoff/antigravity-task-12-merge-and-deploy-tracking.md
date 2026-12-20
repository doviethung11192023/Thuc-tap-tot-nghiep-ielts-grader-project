# Antigravity Task 12 — Áp migration `rec_attributed_at`, merge nhánh tracking vào `main` và deploy (có điểm DỪNG)

> Người lập: Claude (planner/reviewer). Người thực hiện: Antigravity, cùng chủ dự án (các thao tác trên giao diện GitHub). Ngày: 19/12/2026.
> Bước 3/4 của kế hoạch (10 ✅ → 11 ✅ → **12** → 13 slide). **Mốc chốt cứng: tối 22/12.** Quá mốc mà production chưa ổn định thì rollback về `4a21ea5` và dừng.
> Chủ dự án đã đồng ý: merge, deploy, và sau deploy **chỉ bật `logging_enabled`** (không bật thực nghiệm).
> Mỗi giai đoạn kết thúc bằng **⛔ DỪNG**; chỉ làm tiếp khi chủ dự án dán "Claude đã duyệt giai đoạn X".

## Quy tắc tuyệt đối
1. Không in hay chép giá trị `.env`, secret GitHub, token, URL DB.
2. Ghi DB **chỉ** qua `evaluation/ops_apply_sql_with_write_access.py` với file trong ALLOWLIST.
3. **KHÔNG** sửa 5 file thuật toán, **KHÔNG** sửa 2 migration (`20261219120000…`, `20261219150000…`).
4. **KHÔNG** push trực tiếp lên `main`, **KHÔNG** force-push, **KHÔNG** bỏ qua CI hay hook (`--no-verify`), **KHÔNG** tắt hoặc sửa workflow để CI xanh.
5. Không merge nhánh `research/recommendation-evaluation` vào `main` (nhánh đó chỉ chứa tài liệu và code phân tích).
6. Bất kỳ bước nào khác kỳ vọng → **DỪNG**, báo nguyên văn lỗi (đã che bí mật).

## Bối cảnh đã kiểm chứng (Claude, 19/12)
- `main` = `4a21ea5`, tức phiên bản đã được đánh giá Tầng 1–2. Nhánh `feat/recommendation-evaluation-tracking` (HEAD `91fce94`) tách từ `4a21ea5`, nên merge không có xung đột.
- Migration `20261219120000` **đã áp** (18/12 23:58). Migration `20261219150000` (sha256 `e556fcf5…`) **chưa áp**.
- **Thứ tự bắt buộc:** áp `20261219150000` **trước** khi deploy backend mới. Backend mới chỉ ghi `rec_attributed_at` khi cờ log bật, nhưng vẫn áp trước để không có khoảng hở nào.
- `deploy-frontend.yml` tự deploy frontend lên Vercel **ngay khi** merge (không cần duyệt); backend (`deploy.yml`) phải chờ duyệt ở Environment `production`. Thứ tự này an toàn vì:
  - thẻ đồng ý trả `null` khi API lỗi;
  - `StartAttemptRequest` cũ (pydantic) bỏ qua trường `rec`/`rank` lạ;
  - trang Admin mới chỉ báo lỗi tải cho tới khi backend mới chạy.

  Dù vậy, **duyệt backend ngay** sau khi build xong.

---

## GIAI ĐOẠN A — Kiểm tra cuối trước khi đụng production (không ghi gì)
1. Worktree `E:/Thuc tap tot nghiep/ielts-grader-eval-tracking`: `git status` sạch; `git fetch origin`; `git rev-parse origin/main` = `4a21ea5…`; `git merge-base --is-ancestor origin/main HEAD` → đúng.
2. Chạy lại, báo số:
   - backend `pytest tests -q` (mốc 630);
   - frontend `npm ci && npm run lint` (không tăng so với 0/189), `npx tsc --noEmit`, `npm run check:structure`, `npm run build`, test node;
   - evaluation (repo chính) `pytest tests -q` (mốc 43).
3. `git diff 4a21ea5 --stat` 5 file thuật toán → rỗng; `sha256sum` 2 migration → `4ad9da31…` và `e556fcf5…`.
4. Gắn tag cho phiên bản đã đánh giá (truy vết khi bảo vệ):
   ```bash
   git tag -a evaluated-2026-12-18 4a21ea5 -m "Version evaluated in Tier 1-2 (vignette rating 18/12/2026)"
   git push origin evaluated-2026-12-18
   ```
   (Workflow chỉ chạy khi push branch `main`, nên push tag không kích hoạt CI hay deploy. Kiểm tra lại phần `on:` của cả 3 workflow trước khi push tag.)
5. Quét bí mật trong diff sẽ merge: `git diff 4a21ea5..HEAD` không chứa chuỗi giống key/token/URL DB/email thật (báo lệnh và kết quả).

### ⛔ DỪNG A — Báo cáo: các số test, hash, kết quả quét, tag đã push.

---

## GIAI ĐOẠN B — Áp migration `20261219150000_attempt_rec_attributed_at.sql`
```bash
cd "E:/Thuc tap tot nghiep/ielts-grader-project/evaluation"
PYTHONIOENCODING=utf-8 python ops_tracking_migration_checks.py --phase cleaned          # trạng thái hiện tại phải đạt
PYTHONIOENCODING=utf-8 python ops_apply_sql_with_write_access.py --i-confirm-production \
  "E:/Thuc tap tot nghiep/ielts-grader-eval-tracking/supabase/migrations/20261219150000_attempt_rec_attributed_at.sql"
PYTHONIOENCODING=utf-8 python ops_tracking_migration_checks.py --phase post-attributed-at  # cột có, nullable, số dòng attempts không đổi
PYTHONIOENCODING=utf-8 python ops_apply_sql_with_write_access.py --i-confirm-production \
  "E:/Thuc tap tot nghiep/ielts-grader-eval-tracking/supabase/tests/recommendation_evaluation_tracking.sql"   # mọi dòng PASS, ROLLBACK
```
- Lỗi `lock timeout` → chờ 2 phút, thử lại **1 lần**; vẫn lỗi → DỪNG.
- Sau khi áp: trong worktree sửa `docs/source-of-truth.md` §7/§12 "migration `20261219150000` đã áp ngày <ngày VN>", commit, push nhánh.

### ⛔ DỪNG B — Báo cáo output 4 lệnh, dòng mới trong `apply_log.jsonl`, commit tài liệu. Claude sẽ kiểm tra độc lập (số cột `attempts` = 16, số dòng không đổi).

---

## GIAI ĐOẠN C — PR, CI, merge, deploy (chủ dự án thao tác trên GitHub; Antigravity hướng dẫn và theo dõi)
1. **Chủ dự án** mở PR trên GitHub: base `main` ← compare `feat/recommendation-evaluation-tracking`. Antigravity soạn sẵn tiêu đề và mô tả PR (không nhắc AI):
   - tiêu đề: `feat: recommendation evaluation tracking, consent, experiments and admin dashboard (flags off)`;
   - mô tả:
     - tóm tắt ADR-35/36;
     - "5 file thuật toán không đổi";
     - "2 migration đã áp lên DB (ngày …)";
     - "cờ tắt mặc định";
     - cách rollback: Actions › Deploy › Run workflow, `image_tag` = SHA đầy đủ của `4a21ea5`;
     - danh sách test đã chạy.
2. Chờ CI (`ci.yml`) chạy trên PR. Báo trạng thái từng job: Backend, AI engine, Frontend, Security, Docker build.
   - **Job đỏ do code của nhánh** → DỪNG, báo log lỗi (đã che bí mật); Claude viết bản sửa.
   - **Job đỏ do yếu tố ngoài nhánh** (ví dụ `pip-audit`/`npm audit` báo lỗ hổng gói có sẵn từ `4a21ea5`) → **DỪNG**, báo nguyên văn. **Không tự nâng gói hay tắt kiểm tra.** Claude và chủ dự án sẽ quyết định.
3. CI xanh → **chủ dự án** bấm "Merge pull request" (merge commit, giống lịch sử repo). Ghi lại SHA merge.
4. Theo dõi Actions:
   - `Deploy frontend (Vercel)` tự chạy;
   - `Deploy` build → smoke → Trivy → push GHCR → **chờ duyệt**.

   **Chủ dự án** vào Actions › Deploy › Review deployments › Approve `production` ngay khi job deploy chờ. `deploy.sh` trên VPS có smoke test và tự rollback nếu lỗi.
5. Ghi lại: thời điểm frontend deploy xong, thời điểm backend deploy xong, kết quả smoke, tag đang chạy.

### ⛔ DỪNG C — Báo cáo trạng thái CI từng job, SHA merge, kết quả 2 workflow deploy. Nếu deploy backend thất bại và đã tự rollback → báo, không thử lại.

---

## GIAI ĐOẠN D — Kiểm tra production sau deploy, rồi chỉ bật ghi log
1. **Chủ dự án** smoke test trên trang thật (tài khoản test của nhóm), cờ vẫn tắt:
   - dashboard learner: 2 thẻ gợi ý hiện bình thường; **không** thấy thẻ đồng ý (vì thực nghiệm đang `none`);
   - bắt đầu một bài practice từ "Bước tiếp theo", làm 1–2 câu, nộp;
   - đổi mục tiêu và lưu;
   - đăng nhập Admin → menu "Đánh giá gợi ý" → 4 tab tải được, banner `data_note` hiện, tab Tổng quan có số Tầng 1–2.
2. Báo Claude. Claude kiểm DB (chỉ đọc):
   - không có impression mới (vì cờ tắt);
   - bài nộp không có `rec_*`;
   - `learner_goal_history` thêm dòng.
3. Sau khi Claude xác nhận, **chủ dự án** bật ghi log ngay trên trang Admin (tab Thực nghiệm › công tắc "Ghi log gợi ý" → xác nhận). Có ghi audit; **không** chọn thực nghiệm (để `none`).
4. Chờ khoảng 2 phút (cache cờ 120 giây). Chủ dự án mở lại dashboard learner, bấm một gợi ý chưa có bài dở (hoặc bài dở, giờ cũng được gắn nguồn), làm và nộp.
5. Claude kiểm DB:
   - có impression `experiment_key = NULL`;
   - attempt có `rec_impression_id`, `rec_rank`, `rec_attributed_at`;
   - tab "Hành vi" trên Admin hiện đúng số đó.
6. Thêm các tài khoản test của nhóm vào `evaluation_excluded_learners` **chỉ khi** chủ dự án muốn. Lưu ý: hiện hầu như mọi learner là tài khoản nhóm, loại hết thì dashboard sẽ trống; nên giữ nguyên và để banner nói rõ.

### ⛔ DỪNG D — Báo cáo kết quả smoke test và giờ bật cờ.

## Rollback (chỉ khi Claude hoặc chủ dự án yêu cầu)
- **Bước 0, nhanh nhất:** tắt cờ trên trang Admin, hoặc chạy `evaluation/ops_sql/disable_tracking_flags.sql` qua runner. Code mới khi cờ tắt chạy y như bản cũ.
- **Backend:** Actions › Deploy › Run workflow › `image_tag` = SHA đầy đủ của `4a21ea5` → duyệt.
- **Frontend:** Vercel Dashboard › Deployments › bản trước merge › "Instant Rollback" (chủ dự án làm).
- **DB:** không cần đảo migration (code cũ chạy được với schema mới). Chỉ dùng `rollback_tracking_migration.sql` khi có chỉ đạo rõ ràng.

## Báo cáo cuối task
SHA merge, thời điểm deploy 2 phía, kết quả CI, kết quả smoke, giờ bật log, các lỗi gặp và cách xử lý, câu hỏi chưa giải quyết.
