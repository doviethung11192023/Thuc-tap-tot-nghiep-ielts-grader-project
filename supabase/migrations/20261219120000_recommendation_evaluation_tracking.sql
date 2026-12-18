-- =====================================================================
-- Migration: Ghi nhận hiển thị gợi ý & lượt bắt đầu từ gợi ý (Tầng 3–4)
-- Chỉ bổ sung bảng/cột mới (additive); giữ nguyên schema và hành vi code cũ.
-- Cờ system_settings.recommendation_tracking tắt mặc định (logging_enabled=false).
-- =====================================================================
BEGIN;

CREATE TABLE IF NOT EXISTS public.recommendation_impressions (
  id                uuid PRIMARY KEY,  -- backend sinh tất định theo uuid5(learner_id, engine, list_hash, ngày VN)
  learner_id        uuid NOT NULL REFERENCES public.learner_profiles(user_id) ON DELETE CASCADE,
  engine            text NOT NULL CHECK (engine IN ('next_step', 'roadmap')),
  algorithm_version text NOT NULL,
  experiment_key    text,
  arm               text CHECK (arm IS NULL OR arm IN ('treatment', 'control')),
  priority_skill    text,
  weak_spot         jsonb,
  items             jsonb NOT NULL,
  context           jsonb NOT NULL,
  list_hash         text NOT NULL,
  created_at        timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_rec_impressions_learner_created
  ON public.recommendation_impressions (learner_id, created_at DESC);

ALTER TABLE public.recommendation_impressions ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.recommendation_impressions FROM anon, authenticated;

ALTER TABLE public.attempts
  ADD COLUMN IF NOT EXISTS rec_impression_id uuid REFERENCES public.recommendation_impressions(id) ON DELETE SET NULL,
  ADD COLUMN IF NOT EXISTS rec_rank smallint CHECK (rec_rank BETWEEN 1 AND 10);

CREATE TABLE IF NOT EXISTS public.learner_goal_history (
  id                bigserial PRIMARY KEY,
  learner_id        uuid NOT NULL REFERENCES public.learner_profiles(user_id) ON DELETE CASCADE,
  target_overall    public.band,
  target_listening  public.band,
  target_reading    public.band,
  target_writing    public.band,
  target_speaking   public.band,
  test_date         date,
  changed_at        timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE public.learner_goal_history ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.learner_goal_history FROM anon, authenticated;

CREATE OR REPLACE FUNCTION public.log_learner_goal_history() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = '' AS $$
BEGIN
  IF TG_OP = 'INSERT'
     OR NEW.target_overall   IS DISTINCT FROM OLD.target_overall
     OR NEW.target_listening IS DISTINCT FROM OLD.target_listening
     OR NEW.target_reading   IS DISTINCT FROM OLD.target_reading
     OR NEW.target_writing   IS DISTINCT FROM OLD.target_writing
     OR NEW.target_speaking  IS DISTINCT FROM OLD.target_speaking
     OR NEW.test_date        IS DISTINCT FROM OLD.test_date THEN
    INSERT INTO public.learner_goal_history (
      learner_id, target_overall, target_listening, target_reading,
      target_writing, target_speaking, test_date
    ) VALUES (
      NEW.user_id, NEW.target_overall, NEW.target_listening, NEW.target_reading,
      NEW.target_writing, NEW.target_speaking, NEW.test_date
    );
  END IF;
  RETURN NEW;
END $$;

REVOKE ALL ON FUNCTION public.log_learner_goal_history() FROM PUBLIC, anon, authenticated;

DROP TRIGGER IF EXISTS trg_learner_goal_history ON public.learner_profiles;
CREATE TRIGGER trg_learner_goal_history
  AFTER INSERT OR UPDATE OF target_overall, target_listening, target_reading, target_writing, target_speaking, test_date
  ON public.learner_profiles
  FOR EACH ROW EXECUTE FUNCTION public.log_learner_goal_history();

CREATE TABLE IF NOT EXISTS public.research_consents (
  learner_id      uuid PRIMARY KEY REFERENCES public.learner_profiles(user_id) ON DELETE CASCADE,
  consent_version text NOT NULL,
  consented_at    timestamptz NOT NULL,
  withdrawn_at    timestamptz,
  updated_at      timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE public.research_consents ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.research_consents FROM anon, authenticated;

CREATE TABLE IF NOT EXISTS public.experiment_assignments (
  learner_id      uuid NOT NULL REFERENCES public.learner_profiles(user_id) ON DELETE CASCADE,
  experiment_key  text NOT NULL,
  arm             text NOT NULL CHECK (arm IN ('treatment', 'control')),
  consent_at      timestamptz NOT NULL,
  assigned_at     timestamptz NOT NULL DEFAULT now(),
  withdrawn_at    timestamptz,
  PRIMARY KEY (learner_id, experiment_key)
);

ALTER TABLE public.experiment_assignments ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.experiment_assignments FROM anon, authenticated;

INSERT INTO public.system_settings (key, value)
VALUES
  ('recommendation_tracking', '{"logging_enabled": false}'::jsonb),
  (
    'experiment_config',
    '{"active": "none", "aa_key": "aa_v1", "mrt_key": "mrt_next_step_v1", "rct_key": "rct_roadmap_v1", "p_treatment": 0.5, "starts_at": null, "ends_at": null, "consent_version": "v1"}'::jsonb
  )
ON CONFLICT (key) DO NOTHING;

NOTIFY pgrst, 'reload schema';

COMMIT;
