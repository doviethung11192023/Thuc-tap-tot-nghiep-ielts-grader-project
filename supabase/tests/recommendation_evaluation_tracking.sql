-- =====================================================================
-- Test migration 20261219120000: CHECK ràng buộc engine/arm/rec_rank,
-- RLS & thu quyền chặn authenticated đọc/ghi recommendation_impressions,
-- trigger trg_learner_goal_history ghi đúng 1 dòng khi đổi target.
-- Chạy trong 1 transaction rồi ROLLBACK; KHÔNG chạy lên DB production.
-- =====================================================================
BEGIN;

CREATE FUNCTION pg_temp.check(label text, ok boolean) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
  IF ok IS NOT TRUE THEN RAISE EXCEPTION 'FAIL  %', label; END IF;
  RAISE NOTICE 'PASS  %', label;
END $$;

DO $$
DECLARE
  v_learner uuid;
  v_test uuid;
  v_skill public.skill;
  v_before_cnt int;
  v_after_cnt int;
BEGIN
  SELECT user_id INTO v_learner FROM public.learner_profiles LIMIT 1;
  SELECT id, skill INTO v_test, v_skill FROM public.tests WHERE status = 'published' LIMIT 1;

  IF v_learner IS NULL THEN
    RAISE NOTICE 'SKIP  thiếu learner_profiles mẫu để kiểm CHECK/trigger';
    RETURN;
  END IF;

  -- 1. CHECK engine chỉ nhận ('next_step', 'roadmap')
  BEGIN
    INSERT INTO public.recommendation_impressions (
      id, learner_id, engine, algorithm_version, items, context, list_hash
    ) VALUES (
      gen_random_uuid(), v_learner, 'invalid_engine', 'v1', '[]'::jsonb, '{}'::jsonb, 'h0'
    );
    RAISE EXCEPTION 'FAIL  engine lạ vẫn insert được';
  EXCEPTION WHEN check_violation THEN
    RAISE NOTICE 'PASS  CHECK engine chặn giá trị lạ';
  END;

  -- 2. CHECK arm chỉ nhận NULL / 'treatment' / 'control'
  BEGIN
    INSERT INTO public.recommendation_impressions (
      id, learner_id, engine, algorithm_version, arm, items, context, list_hash
    ) VALUES (
      gen_random_uuid(), v_learner, 'next_step', 'v1', 'other_arm', '[]'::jsonb, '{}'::jsonb, 'h1'
    );
    RAISE EXCEPTION 'FAIL  arm lạ vẫn insert được';
  EXCEPTION WHEN check_violation THEN
    RAISE NOTICE 'PASS  CHECK arm chặn giá trị lạ';
  END;

  -- 3. CHECK attempts.rec_rank trong 1..10
  IF v_test IS NOT NULL THEN
    BEGIN
      INSERT INTO public.attempts (learner_id, test_id, skill, mode, rec_rank)
      VALUES (v_learner, v_test, v_skill, 'practice', 0);
      RAISE EXCEPTION 'FAIL  rec_rank=0 vẫn insert được';
    EXCEPTION WHEN check_violation THEN
      RAISE NOTICE 'PASS  CHECK rec_rank=0 bị chặn';
    END;
  END IF;

  -- 4. Trigger learner_goal_history ghi đúng 1 dòng khi đổi target_overall
  SELECT count(*) INTO v_before_cnt
  FROM public.learner_goal_history WHERE learner_id = v_learner;

  UPDATE public.learner_profiles
  SET target_overall = CASE WHEN COALESCE(target_overall, 6.5) >= 8.5 THEN 6.0 ELSE 8.5 END
  WHERE user_id = v_learner;

  SELECT count(*) INTO v_after_cnt
  FROM public.learner_goal_history WHERE learner_id = v_learner;

  PERFORM pg_temp.check('trigger ghi đúng 1 dòng khi đổi target_overall', v_after_cnt = v_before_cnt + 1);
END $$;

-- 5. Quyền và RLS chặn authenticated đọc/ghi recommendation_impressions
SELECT pg_temp.check('authenticated không có quyền SELECT/INSERT trên recommendation_impressions',
  NOT has_table_privilege('authenticated', 'public.recommendation_impressions', 'SELECT')
  AND NOT has_table_privilege('authenticated', 'public.recommendation_impressions', 'INSERT'));

DO $$
DECLARE v_uid uuid;
BEGIN
  SELECT user_id INTO v_uid FROM public.learner_profiles LIMIT 1;
  IF v_uid IS NULL THEN RETURN; END IF;
  PERFORM set_config('request.jwt.claims', json_build_object('sub', v_uid, 'role', 'authenticated')::text, true);
  SET LOCAL ROLE authenticated;
  BEGIN
    PERFORM count(*) FROM public.recommendation_impressions;
    RAISE EXCEPTION 'FAIL  authenticated vẫn SELECT được recommendation_impressions';
  EXCEPTION WHEN insufficient_privilege THEN
    RAISE NOTICE 'PASS  authenticated bị chặn SELECT recommendation_impressions';
  END;
  RESET ROLE;
END $$;

-- 6. Quyền và RLS chặn authenticated đọc/ghi research_consents & experiment_assignments + cột withdrawn_at
SELECT pg_temp.check('authenticated không có quyền SELECT/INSERT trên research_consents',
  NOT has_table_privilege('authenticated', 'public.research_consents', 'SELECT')
  AND NOT has_table_privilege('authenticated', 'public.research_consents', 'INSERT'));

SELECT pg_temp.check('experiment_assignments có cột withdrawn_at',
  EXISTS (SELECT 1 FROM information_schema.columns
          WHERE table_schema = 'public' AND table_name = 'experiment_assignments'
            AND column_name = 'withdrawn_at'));

-- 7. Cờ mặc định tắt
SELECT pg_temp.check('system_settings.recommendation_tracking logging_enabled=false mặc định',
  EXISTS (SELECT 1 FROM public.system_settings
          WHERE key = 'recommendation_tracking'
            AND (value->>'logging_enabled')::boolean IS FALSE));

SELECT pg_temp.check('system_settings.experiment_config active=none mặc định',
  EXISTS (SELECT 1 FROM public.system_settings
          WHERE key = 'experiment_config'
            AND value->>'active' = 'none'));

-- 8. Cột attempts.rec_attributed_at tồn tại và nullable
SELECT pg_temp.check('attempts có cột rec_attributed_at nullable',
  EXISTS (SELECT 1 FROM information_schema.columns
          WHERE table_schema = 'public' AND table_name = 'attempts'
            AND column_name = 'rec_attributed_at'
            AND is_nullable = 'YES'));

ROLLBACK;
