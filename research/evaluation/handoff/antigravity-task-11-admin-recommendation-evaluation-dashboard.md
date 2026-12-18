# Antigravity Task 11 — Trang Admin "Đánh giá gợi ý & cá nhân hoá"

> Người lập: Claude (planner/reviewer). Người thực hiện: Antigravity. Ngày: 19/12/2026.
> Bước 2/4 của kế hoạch deploy trước 26/12 (10 ✅ → **11** → 12 merge/deploy → 13 slide). Mốc chốt cứng: tối 22/12.
> Chủ dự án chốt: **chỉ Admin xem** (giống trang Thống kê hiện tại). Sau deploy chỉ bật `logging_enabled`, không bật thực nghiệm.

## 0. Nơi làm và ràng buộc
- **Code production:** worktree `E:/Thuc tap tot nghiep/ielts-grader-eval-tracking`, nhánh `feat/recommendation-evaluation-tracking` (HEAD `4cbe878`). Commit cục bộ, push nhánh khi §8 đạt. **KHÔNG merge / PR / deploy**.
- **Phân tích:** repo chính, nhánh `research/recommendation-evaluation` (HEAD `6e06aac`). Commit và push. Không commit các file không liên quan đã sửa từ trước (`CLAUDE.md`, `loadtest/…`, `tools/…`, `backend/scripts/seed_lan_demo.py`, `loadtest/har/moonlab.live.har`, `research/expert/`).
- **Không ghi DB, không áp migration.** Trang Admin chỉ **đọc**. Bật/tắt cờ đi qua route cài đặt **đã có**, có ghi audit (§3).
- **KHÔNG sửa** 5 file thuật toán và 2 migration đã có (`20261219120000…`, `20261219150000…`).
- **KHÔNG đọc hay dùng cột `attempts.rec_attributed_at`** trong code dashboard: migration của cột này chưa áp, chỉ được áp ở Task 12.
- Luật repo: route không gọi `db()`; dùng `async def` + `run_in_threadpool`; service raise `DomainError`; không `print()`; không file `.py` rời ở gốc `services/`; frontend không có file rời ở gốc `components/admin`, không import `@/utils` hay `@/mocks`; ESLint không thêm lỗi (mốc hiện tại: 0 errors, 189 warnings).
- Mọi file code < 200 dòng; comment giải thích "vì sao"; không nhắc mã task.
- **Trung thực:** mọi số hiển thị phải tính từ DB hoặc lấy từ snapshot kết quả có nguồn. Không số giả, không dữ liệu mẫu. Không có dữ liệu → hiện trạng thái rỗng và nói rõ lý do.

## 1. Snapshot kết quả Tầng 1–2 và kiểm chứng Tầng 3–4 (repo chính → worktree)
- Script mới `evaluation/export_evaluation_results_snapshot.py`: đọc `reports/tier1_results.json`, `reports/tier2_results.json`, `reports/tier34_pipeline_check.json`, `reports/simulated_verification.json`. Ghi **một** file JSON gọn vào `E:/Thuc tap tot nghiep/ielts-grader-eval-tracking/backend/app/services/recommendation_evaluation/evaluation_results_snapshot.json`, gồm:
  - `generated_at`, `source_commit` (repo chính), sha256 của từng file nguồn;
  - Tầng 1:
    - AUC của Elo so với các baseline trên tập thật (kèm số learner và số câu);
    - kết quả mô phỏng Elo so với Oracle;
    - nhãn `"Dữ liệu thật chủ yếu là tài khoản test — minh hoạ quy trình"`;
  - Tầng 2:
    - composite 3 phương pháp (mean, SD);
    - Friedman (χ², p, W);
    - 3 cặp so sánh (mean diff, CI, p Holm, r);
    - best-choice (count/20, Wilson CI);
    - điểm theo 6 tiêu chí;
    - độ ổn định (ICC composite/item kèm CI, exact %, best kept), nhãn `"Chấm lại cùng ngày — cận trên"`;
    - giới hạn: `"1 người đánh giá IELTS 8.0, 20 hồ sơ giả định"`;
  - Kiểm chứng Tầng 3–4 (6 kiểm chứng), nhãn `"DỮ LIỆU MÔ PHỎNG — kiểm chứng kỹ thuật, không phải kết quả hiệu quả"`.
- Test `evaluation/tests/test_evaluation_snapshot_export.py`, xuất ra `tmp_path`:
  - mọi số trong snapshot **bằng đúng** số trong các file nguồn;
  - có đủ 3 nhãn trung thực.
- Chạy script để tạo snapshot thật trong worktree. Đây là file dữ liệu tổng hợp, không có thông tin cá nhân, được commit.

## 2. Backend: `backend/app/services/recommendation_evaluation/` (thư mục mới)
- `__init__.py`.
- `evaluation_snapshot_reader.py`: đọc `evaluation_results_snapshot.json`. Thiếu file → trả `None`, không lỗi.
- `evaluation_data_readers.py`: đọc bằng supabase-py (service role) **trong cửa sổ ngày** `days ∈ {7, 30, 90}` (mặc định 30), giới hạn 20.000 dòng mỗi truy vấn. Nếu chạm giới hạn → kết quả có `truncated: true`. Đọc:
  - `recommendation_impressions`: `id, learner_id, engine, experiment_key, arm, priority_skill, weak_spot, items, created_at`;
  - `attempts` có `rec_impression_id` khác NULL: `id, learner_id, test_id, skill, status, rec_impression_id, rec_rank, started_at, submitted_at`;
  - attempts của các learner có impression trong cửa sổ (`learner_id in (...)`, `started_at`/`submitted_at` trong [đầu cửa sổ, cuối cửa sổ + 7 ngày]): `learner_id, test_id, status, started_at, submitted_at` (cho follow/retention);
  - `research_consents`, `experiment_assignments`, `learner_goal_history`: số đếm và phân bố;
  - cờ: dùng `tracking_settings` và `experiment_settings` đã có.
- **Loại tài khoản nội bộ:** khoá cài đặt mới `evaluation_excluded_learners` (mảng uuid, mặc định `[]`).
  - Thêm vào `_DEFAULT_SETTINGS_INJECT` (để hiện ở Admin › Cấu hình) và `ALLOWED_UPSERT_SETTINGS` trong `system_settings_service.py`.
  - Validator: mảng ≤ 500 phần tử, mỗi phần tử là uuid hợp lệ; sai → `DomainError` 400.
  - Mọi chỉ số loại các learner trong danh sách này. Response trả `excluded_count`.
- `funnel_aggregator.py`: định nghĩa **giống `evaluation/tier3_funnel_metrics.py`** (đọc file đó để khớp; không import chéo repo):
  - `impressions`, `learners`;
  - `start_and_keep_24h`: impression có attempt mang `rec_impression_id` của nó, `started_at` trong [ts, ts+24h]. Vì chưa có `rec_attributed_at`, bài làm tiếp có nguồn cũng được tính nếu `submitted_at` hoặc `started_at` rơi trong cửa sổ; ghi rõ trong docstring;
  - `valid_completion`: trong các attempt bắt đầu từ gợi ý, tỉ lệ `status` đã chấm;
  - `follow_7d`, `retention_7d`: dùng **thời điểm hoạt động** = `submitted_at` nếu có, ngược lại `started_at`, nằm trong (ts, ts+7d] (xem §6: cùng sửa ở evaluation);
  - `rank_distribution` 1/2/3;
  - tách theo `engine` và theo ngày VN (series cho biểu đồ).
- `experiment_aggregator.py`:
  - số đồng ý đang hiệu lực / đã rút;
  - impression theo `experiment_key × arm`;
  - SRM: chi-square so với `p_treatment`, công thức giống `tier4_aa_and_srm_checks.py`;
  - `experiment_assignments` theo key × arm.
  - Không trả learner id.
- `personalization_aggregator.py`:
  - phân bố `priority_skill` theo engine;
  - top 10 `weak_spot` (nhãn dạng câu hoặc tiêu chí);
  - độ đa dạng: số danh sách khác nhau trên số learner, số đề khác nhau được gợi ý;
  - goal history: số lần đổi mục tiêu, số learner đổi, phân bố `target_overall` hiện tại (nhóm theo band);
  - trung bình `predicted_correct` của Engine A (nếu có).
- `dashboard_service.py`: gộp 4 phần thành 4 payload. Cache Redis 60 giây theo khoá `admin:rec-eval:v1:{section}:{days}`, theo mẫu `STATISTICS_CACHE_KEY` trong `users_reviews_statistics.py`. Khi lưu `evaluation_excluded_learners` hoặc 2 cờ → xoá cache này.
- **Route mới** `backend/app/api/endpoints/admin/recommendation_evaluation.py`, đăng ký trong `api_router.py` với prefix `/admin`, tag `Admin Recommendation Evaluation`. Mọi route dùng `Depends(require_admin)`:
  - `GET /admin/recommendation-evaluation/overview?days=30`: cờ, thực nghiệm đang chạy, số đếm chính, snapshot Tầng 1–2 và kiểm chứng Tầng 3–4, `data_note`;
  - `GET …/funnel?days=30&engine=all|next_step|roadmap`;
  - `GET …/experiments?days=30`;
  - `GET …/personalization?days=30`.
  - `days` ngoài {7, 30, 90} → 400.
- `data_note` (bắt buộc ở mọi payload):
  - nếu số learner có impression < 30 → `"Dữ liệu hiện chủ yếu từ tài khoản nội bộ; chỉ dùng để kiểm tra hệ thống, không phải bằng chứng hiệu quả với người học."`;
  - nếu cờ log tắt → `"Ghi log đang tắt; số liệu chỉ gồm giai đoạn đã bật."`

## 3. Bật/tắt cờ từ trang Admin (qua route đã có)
- Dùng route cài đặt hiện có (`PUT …/core/settings/{key}`, chỉ Admin, có audit). Thêm **validator** trong `save_system_setting`:
  - `recommendation_tracking`: chỉ đúng khoá `logging_enabled` (bool);
  - `experiment_config`: `active ∈ {none, aa, mrt, rct}`; `p_treatment` trong (0, 1); `starts_at`/`ends_at` là null hoặc ISO có múi giờ và `ends_at > starts_at`; các key `aa_key/mrt_key/rct_key/consent_version` là chuỗi không rỗng.
  - Sai → `DomainError` 400.
- Sau khi lưu 2 khoá này: xoá cache trong tiến trình của `tracking_settings`/`experiment_settings` (gọi hàm clear sẵn có) và cache dashboard.
- Test: validator đúng/sai; có ghi audit; non-admin bị 403.

## 4. Frontend
- Trang `frontend/src/app/admin/recommendation-evaluation/page.tsx`. Thêm mục sidebar trong `components/layout/AdminSidebar.tsx`: `{ href: "/admin/recommendation-evaluation", label: "Đánh giá gợi ý", icon: <icon lucide phù hợp> }`, ngay sau "Thống kê".
- Thư mục component `components/admin/recommendation-evaluation/`; dùng lại `components/admin/statistics/KpiCard.tsx` và recharts như trang Thống kê.
- Service `services/admin-recommendation-evaluation.ts`; types `types/admin-recommendation-evaluation.ts`.
- Bộ chọn cửa sổ 7/30/90 ngày (mặc định 30). **4 tab:**
  1. **Tổng quan 4 tầng:**
     - bảng trạng thái 4 tầng, cùng nội dung slide 2;
     - KPI Tầng 1 và Tầng 2 từ snapshot (composite 3 phương pháp, best-choice 12/5/3, Friedman, ICC kèm nhãn "cận trên");
     - biểu đồ cột composite;
     - khối "Kiểm chứng pipeline (mô phỏng)" có nhãn cảnh báo;
     - footer nguồn: `generated_at`, `source_commit`.
  2. **Hành vi (Tầng 3):**
     - KPI impressions, learners, `start_and_keep_24h`, `valid_completion`, `follow_7d`, `retention_7d`;
     - biểu đồ funnel (cột ngang);
     - biểu đồ đường theo ngày (impressions và lượt bắt đầu từ gợi ý);
     - cột phân bố rank 1/2/3;
     - bộ lọc engine.
  3. **Thực nghiệm (Tầng 4):**
     - trạng thái cờ và thực nghiệm (badge "Đang tắt" / "Đang chạy: A/A …");
     - số đồng ý / đã rút;
     - bảng impression theo nhánh, kèm SRM (p, cảnh báo đỏ nếu p < 0,001);
     - **khu điều khiển:**
       - công tắc "Ghi log gợi ý" (`logging_enabled`);
       - chọn thực nghiệm `none/aa/mrt/rct` kèm `starts_at`/`ends_at`;
       - mọi thay đổi có hộp xác nhận nêu rõ hệ quả; riêng bật `mrt`/`rct` phải gõ lại chữ "BẬT THỰC NGHIỆM";
       - dòng nhắc: "Chỉ bật thực nghiệm khi có người học thật đã đồng ý".
  4. **Cá nhân hoá & mục tiêu:**
     - phân bố kỹ năng ưu tiên theo engine (cột nhóm);
     - top dạng câu yếu được gợi ý;
     - độ đa dạng danh sách;
     - lịch sử đổi mục tiêu (số lần, phân bố band).
- Banner `data_note` luôn hiện ở đầu trang, màu vàng, khi backend trả về.
- Trạng thái loading / lỗi / rỗng rõ ràng, ví dụ: "Chưa có lượt hiển thị nào trong 30 ngày — ghi log đang tắt".
- Không hiển thị learner id hay email ở bất kỳ đâu.
- Chạy: `npm run lint` (không tăng so với 0 errors / 189 warnings), `npx tsc --noEmit`, `npm run check:structure`, `npm run build`, `node --experimental-strip-types --test src/lib/attempt-submission.test.mjs`.

## 5. Test backend (worktree, file mới, tên theo kịch bản, mỗi file import `app.services.learning_profile` trước)
- `test_admin_recommendation_evaluation_funnel.py`: dữ liệu tay ≥ 3 learner:
  - impression có/không có attempt;
  - attempt ngoài 24 giờ;
  - attempt làm tiếp (started trước ts, submitted trong cửa sổ);
  - learner bị loại qua `evaluation_excluded_learners`.

  Mọi tỉ lệ khớp tính tay.
- `test_admin_recommendation_evaluation_experiments_personalization.py`: SRM 500/500 không báo, 600/400 báo; đếm đồng ý/rút; phân bố kỹ năng; goal history; không có learner id trong JSON response.
- `test_admin_recommendation_evaluation_routes.py`:
  - non-admin 403;
  - `days` sai 400;
  - đủ 4 route trả `data_note`;
  - snapshot thiếu → overview vẫn 200 với `snapshot: null`;
  - cache được xoá sau khi lưu cờ.
- Validator cài đặt (§3).
- Toàn bộ suite backend pass (mốc 624). Từng file mới chạy riêng pass. `test_architecture.py` pass.
- `git diff 4a21ea5 --stat` của 5 file thuật toán rỗng; `git diff 4cbe878 --stat` của 2 migration rỗng.

## 6. Sửa nhỏ ở phân tích (repo chính)
- `evaluation/tier3_funnel_metrics.py`: `follow_7d` và `retention_7d` hiện lấy mốc `rec_attributed_at → started_at → submitted_at`. Vì vậy một bài dở cũ được **nộp** trong 7 ngày nhưng không qua link sẽ **không** được tính, dù đó là "làm theo" thật. Đổi mốc thành **thời điểm hoạt động** = `submitted_at` nếu có và nằm sau ts, ngược lại `rec_attributed_at` / `started_at`.
- Thêm test tay cho ca này.
- Không ghi đè `reports/tier34_pipeline_check.*`. Nếu cần chạy pipeline check thì ra thư mục tạm, và báo 6 kiểm chứng.
- Dashboard (§2) phải dùng **cùng** định nghĩa này.

## 7. Kiểm tra giao diện ở local (tuỳ chọn nhưng khuyến nghị; theo kỷ luật Task 09)
- Chép `.env` của backend và frontend sang worktree bằng lệnh copy, không in nội dung; sửa URL API frontend thành localhost như Task 09.
- Chạy uvicorn (**không arq**) và `npm run dev`. Đăng nhập **tài khoản Admin** của nhóm, mở `/admin/recommendation-evaluation`, chụp 4 tab vào `research/evaluation/defense/admin_preview/tab1..4.png` (repo chính).
- **Không bật cờ**: dữ liệu hiện là 0 dòng, nên ảnh phải cho thấy trạng thái rỗng rõ ràng, và tab Tổng quan hiện đúng số Tầng 1–2.
- Xong: tắt server theo PID, **xoá 2 file `.env` đã chép**, xác nhận bằng `Test-Path`.

## 8. Nghiệm thu (Claude sẽ tự kiểm)
1. Backend toàn bộ pass (624 + test mới); từng file mới pass riêng; diff 5 file thuật toán và 2 migration rỗng.
2. Frontend: lint không tăng, tsc / check:structure / build / test node pass.
3. Evaluation: toàn bộ pass (mốc 41 + mới); frozen 7/7; `reports/tier34_pipeline_check.*` không đổi mtime; số trong snapshot khớp nguồn (test).
4. Response không chứa learner id hay email (test); có `data_note`; cache 60 giây; route chỉ Admin.
5. Validator cờ chặn được giá trị sai; lưu cờ có audit.
6. Ảnh 4 tab (nếu làm §7); 2 file `.env` trong worktree đã xoá; không tiến trình nào còn chạy.
7. Push 2 nhánh; `git status` sạch ở worktree; repo chính chỉ còn các file không liên quan có từ trước.

## 9. Báo cáo trả về
- Commit hash 2 nhánh, danh sách file và số dòng.
- Output test (backend trước/sau, từng file mới; evaluation; frontend checks, số lỗi lint trước/sau).
- Ví dụ JSON rút gọn của 4 route với dữ liệu test (không phải dữ liệu thật).
- Đường dẫn ảnh 4 tab (nếu có).
- Câu hỏi chưa giải quyết.
