# 07. Kiến trúc triển khai và lộ trình thực hiện

## 1. Nguyên tắc

1. **Evaluation Pipeline tách khỏi Recommendation Pipeline.** Pipeline đánh giá chạy offline, **chỉ đọc** dữ liệu, không ghi vào DB production và không import vào `backend/app`.
2. **Không sửa thuật toán production** trong thời gian đánh giá. Thay đổi production duy nhất là **log** (thêm bảng, thêm cột nullable) và **cờ thí nghiệm** (tắt mặc định).
3. **Đánh giá đúng code thật.** Adapter gọi thẳng các hàm thuần của production:
   - `learner_journey.next_step_rules.build_next_step`, `replay_abilities`;
   - `learning_profile.roadmap_matcher.score_candidate_tests`.

   Đã kiểm tra: các module này không import `db()`. Riêng `roadmap_aggregator._detect_ewma_weakness` gọi DB qua `common`, nên adapter phải tái hiện phần đọc dữ liệu từ snapshot và có unit test đối chiếu.
4. Tuân thủ quy ước repo:
   - migration mới có timestamp muộn hơn, chỉ thêm (additive), code cũ vẫn chạy;
   - backend là nơi ghi duy nhất;
   - không `print()`;
   - đổi thiết kế thì cập nhật `docs/source-of-truth.md` trong cùng commit. **ADR-23 hiện ghi "không thêm bảng"**, nên phải có ADR mới cho log đề xuất.

## 2. Kiến trúc

```mermaid
flowchart TB
  subgraph PROD[Production — Recommendation Pipeline]
    FE[Frontend] -->|GET next-step / learning-profile| API[Core API]
    API --> ENG[Engine A / B — không đổi]
    ENG --> LOG[ImpressionLogger fail-open]
    LOG --> RI[(recommendation_impressions)]
    FE -->|link ?rec=&rank=| ST[POST start attempt]
    ST --> AT[(attempts.rec_impression_id, rec_rank)]
    API --> EXP[ExperimentAssigner] --> EA[(experiment_assignments)]
    LP[(learner_profiles)] -->|trigger| GH[(learner_goal_history)]
  end
  subgraph EVAL[Evaluation Pipeline — offline, chỉ đọc]
    X[extract: snapshot read-only + HMAC] --> DS[(parquet + manifest)]
    DS --> T1[tier1: learner-model eval]
    DS --> PB[expert: pool builder + packet] --> EXR[(expert ratings.csv)]
    DS & EXR --> T2[tier2: ranking + agreement]
    DS --> T34[tier3/4: funnel, GLMM, ANCOVA]
    T1 & T2 & T34 --> R[report: results.json + report.md + figures]
    ADP[adapters gọi hàm thuần production] --> T1 & T2
  end
  RI & AT & EA & GH -.read-only.-> X
```

## 3. Thay đổi production (tối thiểu, có cờ)

### 3.1 Migration đề xuất (chưa tạo; cần duyệt)

```sql
-- supabase/migrations/2026XXXXXXXXXX_recommendation_impression_logging.sql
CREATE TABLE public.recommendation_impressions (
  id                uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  learner_id        uuid NOT NULL REFERENCES public.learner_profiles(user_id) ON DELETE CASCADE,
  engine            text NOT NULL CHECK (engine IN ('next_step', 'roadmap')),
  algorithm_version text NOT NULL,            -- vd 'next_step@2026-12-17' hoặc git sha
  experiment_key    text,                     -- NULL ngoài thực nghiệm
  arm               text,                     -- 'treatment' | 'control' | NULL
  priority_skill    text,
  weak_spot         jsonb,
  items             jsonb NOT NULL,           -- [{rank, test_id, parts, kind, predicted_correct, match_score}]
  context           jsonb NOT NULL,           -- {bands, gaps, days_left, n_attempts} để replay
  list_hash         text NOT NULL,            -- chống ghi trùng mỗi lần mở trang
  created_at        timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX uq_rec_impr_daily ON public.recommendation_impressions
  (learner_id, engine, list_hash, ((created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::date));
ALTER TABLE public.recommendation_impressions ENABLE ROW LEVEL SECURITY;   -- không policy cho client

ALTER TABLE public.attempts
  ADD COLUMN IF NOT EXISTS rec_impression_id uuid REFERENCES public.recommendation_impressions(id),
  ADD COLUMN IF NOT EXISTS rec_rank smallint;

CREATE TABLE public.learner_goal_history (     -- append-only, ghi bằng trigger khi learner_profiles đổi target/test_date
  id bigserial PRIMARY KEY, learner_id uuid NOT NULL, target_overall numeric(2,1),
  target_listening numeric(2,1), target_reading numeric(2,1), target_writing numeric(2,1),
  target_speaking numeric(2,1), test_date date, changed_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.experiment_assignments (
  learner_id uuid NOT NULL REFERENCES public.learner_profiles(user_id) ON DELETE CASCADE,
  experiment_key text NOT NULL, arm text NOT NULL, consent_at timestamptz NOT NULL,
  assigned_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY (learner_id, experiment_key)
);
```

- Cờ: `system_settings.experiment_config = {"enabled": false, "key": null, "p_treatment": 0.5, "starts_at": null, "ends_at": null}`.
- Thêm SQL test tự rollback trong `supabase/tests/`: CHECK, unique theo ngày, RLS chặn client.

### 3.2 Module backend (đặt đúng cấu trúc thư mục)

| File mới | Vai trò |
|---|---|
| `backend/app/services/recommendation_tracking/impression_logger.py` | Ghi impression sau khi tính gợi ý. **Fail-open**: lỗi chỉ log warning, không làm hỏng dashboard. Chạy bằng `run_in_threadpool` |
| `backend/app/services/recommendation_tracking/experiment_assigner.py` | Gán nhánh. RCT: random một lần theo learner. Micro-random: random theo impression, seed = hash(impression_id). Lưu `arm` |
| `backend/app/services/recommendation_tracking/control_arm_picker.py` | Nhánh C: 3 phần đề hợp lệ cùng kỹ năng ưu tiên, cùng lọc 14 ngày, random đều |
| Sửa `next_step_builder.compute_next_step` | Gọi assigner và logger (thêm vài dòng; không đổi luật) |
| Sửa start attempt endpoint | Nhận `rec`, `rank` tuỳ chọn, ghi vào attempt. Kiểm tra impression thuộc đúng learner |
| `frontend/.../NextStepCard.tsx`, `PersonalizedRoadmapSection.tsx` | Thêm `?rec=<id>&rank=<n>` vào link |
| Consent UI | Một hộp đồng ý tham gia nghiên cứu (opt-in), có nút rút lui |

Test: unit test cho logger (fail-open, chống trùng), assigner (tỉ lệ nhánh xấp xỉ p, ổn định theo seed), control picker (chỉ chọn đề hợp lệ). Thêm test kiến trúc: route không gọi `db()`.

## 4. Evaluation Pipeline

```text
evaluation/                         # dự án Python riêng (uv), không deploy
  pyproject.toml                    # pandas, numpy, pyarrow, scikit-learn, scipy, statsmodels,
                                    # pingouin (ICC), krippendorff, matplotlib, pyyaml; tuỳ chọn pyBKT
  uv.lock                           # khoá phiên bản → tái lập
  config/
    tier1-learner-model.yaml        # mốc T, seed, mô hình, ablation
    tier2-expert-ranking.yaml
    tier4-online-experiment.yaml
  src/evaluation/
    extract/snapshot_exporter.py          # read-only role, HMAC learner_id, manifest + sha256
    datasets/response_dataset_builder.py  # 06 §3, lọc BR-38, data_origin
    adapters/engine_a_production_adapter.py   # gọi build_next_step / replay_abilities thật
    adapters/engine_b_production_adapter.py   # gọi score_candidate_tests thật
    models/non_personalized_baselines.py      # M0, M1
    models/learner_history_baselines.py       # M2, M3
    models/pfa_and_sklearn_baselines.py       # M5–M7
    recommenders/default_and_rule_baselines.py   # B1, B2
    recommenders/ml_ranker_baseline.py           # B3
    recommenders/ablation_variants.py            # AB1–AB8
    metrics/probability_metrics.py        # AUC, log-loss, Brier, ECE
    metrics/ranking_metrics.py            # NDCG@k, P@k, coverage, personalization, Kendall τ
    metrics/agreement_metrics.py          # ICC, α, κ, Bland–Altman
    stats/cluster_bootstrap.py, stats/hypothesis_tests.py, stats/power_analysis.py
    expert/candidate_pool_builder.py, expert/rating_packet_renderer.py, expert/ratings_loader.py
    simulate/rasch_learner_simulator.py   # CHỈ kiểm thử, gắn nhãn simulated
    reports/report_builder.py
  tests/                                  # metric so với giá trị tính tay; simulator sanity
  data/  reports/                         # git-ignored
```

**Lệnh chạy (ví dụ):**

```bash
cd evaluation
uv run python -m evaluation.extract --as-of 2026-12-21 --out data/2026-12-21
uv run python -m evaluation.tier1 --data data/2026-12-21 --config config/tier1-learner-model.yaml
uv run python -m evaluation.expert.pool --data data/2026-12-21 --n 40 --seed 20261217
uv run python -m evaluation.tier2 --data data/2026-12-21 --ratings data/expert/ratings.csv
uv run python -m evaluation.report --run <run_id>
```

**Tái lập:**
- `run_id = sha256(config + manifest snapshot + git commit backend + uv.lock)`.
- `results.json` lưu mọi số liệu kèm CI. `report.md` sinh tự động từ `results.json`; không chép số bằng tay.
- Seed cố định. Snapshot bất biến (checksum).
- Người khác chạy lại cùng `run_id` phải ra cùng số.

**Bảo mật:**
- Dùng role Postgres chỉ đọc. Salt HMAC đặt trong `.env` riêng, không commit.
- `data/` git-ignored. Không đưa dữ liệu cá nhân cho chuyên gia, chỉ đưa snapshot ẩn danh.

**Báo cáo hoặc dashboard:** báo cáo Markdown/HTML tĩnh là đủ cho luận văn. Trang Admin "Evaluation" là tuỳ chọn sau (YAGNI).

## 5. Lộ trình

| Giai đoạn | Nội dung | Ưu tiên | Độ phức tạp | Phụ thuộc | Tiêu chí nghiệm thu |
|---|---|---|---|---|---|
| **G0** Quyết định & kiểm kê | Chạy SQL kiểm kê (01 §7) trên bản sao; chốt các câu hỏi mở (mục 7) | P0 | Thấp | Quyền đọc DB | Có bảng số liệu thật; quyết định làm Tầng 4 hay không |
| **G1** Pipeline + Tầng 1 | extract, dataset, adapter, M0–M8, metric, bootstrap; ablation Elo; 1b, 1c, 1d | P0 | Trung bình | G0 | Test metric pass; adapter cho kết quả **trùng** production trên ≥ 20 learner; báo cáo Tầng 1 có CI; chạy lại ra cùng số |
| **G2** Log hành vi | migration, logger, link `rec`, goal history, test, cập nhật source-of-truth (ADR mới) | P0, **bắt đầu sớm nhất** vì dữ liệu cần thời gian tích luỹ | Trung bình | duyệt thiết kế | Impression ghi đúng, không trùng; dashboard p95 không chậm hơn đáng kể; tắt được bằng cờ |
| **G3** Tầng 2 chuyên gia | pool, gói thông tin, rubric, pilot 5 snapshot, chấm 40, phân tích | P0 | Trung bình | G1, 3 chuyên gia | ICC/α được báo cáo; NDCG@3, Friedman/Wilcoxon cho 5 phương pháp |
| **G4** Ablation & độ nhạy | AB1–AB8 trên nhãn Tầng 2 và Tầng 1 | P1 | Thấp | G1, G3 | Bảng đóng góp từng thành phần; hole rate < 10% |
| **G5** Thực nghiệm online | consent, A/A, micro-random, pilot RCT, phân tích | P1 | Cao | G2, số người dùng | A/A không lệch; báo cáo effect size và CI; ghi rõ pilot nếu thiếu power |
| **G6** Tổng hợp luận văn | Chương Evaluation, cập nhật 08, slide | P0 | Thấp | G1, G3 (+G5 nếu có) | Mọi số liệu trong luận văn truy được về `run_id` |

Tối thiểu cho buổi bảo vệ tới: **G0 + G1 + G3**, và G2 đã chạy (có dữ liệu sơ bộ L3). G5 trình bày là pilot đang chạy hoặc là kế hoạch có tính toán cỡ mẫu.

## 6. Việc **không** làm trong giai đoạn này

- Không thay Engine A/B bằng mô hình ML trong production.
- Không gộp hai engine, không sửa ngưỡng hay trọng số **trước khi** có kết quả ablation. Sau khi có bằng chứng thì đề xuất thay đổi bằng ADR riêng.
- Các điểm có thể sửa **sau** khi có bằng chứng:
  - thống nhất hai công thức độ khó (`journey` so với `rasch_calibration`);
  - thêm ngưỡng số câu cho EWMA của Engine B;
  - thay `tests.difficulty` gán tay bằng độ khó thực nghiệm.

## 7. Quyết định cần chủ dự án chốt

1. Ngày bảo vệ lại: quyết định có kịp G5 (4 tuần thực nghiệm) không.
2. Có đồng ý thêm bảng log, tức thay đổi ADR-23 "không thêm bảng"?
3. Có 3 chuyên gia độc lập không? Là ai?
4. Có quyền đọc bản sao DB production không? Tài khoản test cần loại được liệt kê ở đâu?
5. Đánh giá cả Engine B hay chỉ Engine A? Đề xuất: cả hai.
6. Có cần xin phép đạo đức hoặc consent theo quy định của trường không?
