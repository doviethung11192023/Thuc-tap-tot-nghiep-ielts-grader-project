-- =====================================================================
-- Verified Baseline Provenance + Quick Placement Assessment + Admin Difficulty Control
-- Removes reliance on arbitrary subjective student input_band while keeping legacy backfill transparent.
-- Preserves BR-10 content immutability: only operational metadata (difficulty, is_placement) is editable on published tests.
-- =====================================================================

-- 1. Verified Baseline Provenance on public.learner_profiles
ALTER TABLE public.learner_profiles
  ALTER COLUMN input_band DROP DEFAULT;

ALTER TABLE public.learner_profiles
  ADD COLUMN IF NOT EXISTS baseline_source TEXT NOT NULL DEFAULT 'unmeasured',
  ADD COLUMN IF NOT EXISTS baseline_listening NUMERIC(2,1),
  ADD COLUMN IF NOT EXISTS baseline_reading NUMERIC(2,1),
  ADD COLUMN IF NOT EXISTS baseline_writing NUMERIC(2,1),
  ADD COLUMN IF NOT EXISTS baseline_speaking NUMERIC(2,1),
  ADD COLUMN IF NOT EXISTS baseline_verified_at TIMESTAMPTZ,
  ADD COLUMN IF NOT EXISTS baseline_verified_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL;

ALTER TABLE public.learner_profiles
  DROP CONSTRAINT IF EXISTS learner_profiles_baseline_source_check,
  ADD CONSTRAINT learner_profiles_baseline_source_check
    CHECK (baseline_source IN ('unmeasured', 'placement_test', 'auto_first_valid', 'admin_verified', 'legacy_self_reported'));

ALTER TABLE public.learner_profiles
  DROP CONSTRAINT IF EXISTS learner_profiles_baseline_listening_check,
  ADD CONSTRAINT learner_profiles_baseline_listening_check
    CHECK (baseline_listening IS NULL OR (baseline_listening >= 0 AND baseline_listening <= 9 AND mod(baseline_listening * 2, 1) = 0));

ALTER TABLE public.learner_profiles
  DROP CONSTRAINT IF EXISTS learner_profiles_baseline_reading_check,
  ADD CONSTRAINT learner_profiles_baseline_reading_check
    CHECK (baseline_reading IS NULL OR (baseline_reading >= 0 AND baseline_reading <= 9 AND mod(baseline_reading * 2, 1) = 0));

ALTER TABLE public.learner_profiles
  DROP CONSTRAINT IF EXISTS learner_profiles_baseline_writing_check,
  ADD CONSTRAINT learner_profiles_baseline_writing_check
    CHECK (baseline_writing IS NULL OR (baseline_writing >= 0 AND baseline_writing <= 9 AND mod(baseline_writing * 2, 1) = 0));

ALTER TABLE public.learner_profiles
  DROP CONSTRAINT IF EXISTS learner_profiles_baseline_speaking_check,
  ADD CONSTRAINT learner_profiles_baseline_speaking_check
    CHECK (baseline_speaking IS NULL OR (baseline_speaking >= 0 AND baseline_speaking <= 9 AND mod(baseline_speaking * 2, 1) = 0));

-- Backfill existing non-null subjective input_band rows explicitly as legacy_self_reported
UPDATE public.learner_profiles
SET baseline_source = 'legacy_self_reported'
WHERE input_band IS NOT NULL
  AND baseline_source = 'unmeasured';

-- 2. Placement flag on public.tests + BR-10 whitelist for operational metadata (difficulty, is_placement)
ALTER TABLE public.tests
  ADD COLUMN IF NOT EXISTS is_placement BOOLEAN NOT NULL DEFAULT FALSE;

CREATE INDEX IF NOT EXISTS idx_tests_placement
  ON public.tests(skill, is_placement)
  WHERE status = 'published' AND is_placement = TRUE;

CREATE OR REPLACE FUNCTION public.block_published_edit() RETURNS trigger
LANGUAGE plpgsql SET search_path = '' AS $$
DECLARE
  st public.content_status;
BEGIN
  IF TG_TABLE_NAME = 'tests' THEN
    IF OLD.status = 'draft' THEN
      RETURN CASE WHEN TG_OP = 'DELETE' THEN OLD ELSE NEW END;
    END IF;
    -- BR-10: Đề published không sửa được nội dung/câu hỏi/đáp án; chỉ cho đổi metadata vận hành
    IF TG_OP = 'UPDATE' AND OLD.status = 'published'
       AND (to_jsonb(NEW) - 'status' - 'test_set_id' - 'allowed_mode' - 'difficulty' - 'is_placement')
         = (to_jsonb(OLD) - 'status' - 'test_set_id' - 'allowed_mode' - 'difficulty' - 'is_placement')
       AND NEW.status IN ('published', 'archived') THEN
      RETURN NEW;
    END IF;
    RAISE EXCEPTION 'Test % is %; copy it to a new version to edit (BR-10)', OLD.id, OLD.status
      USING ERRCODE = 'check_violation';
  END IF;

  SELECT status INTO st FROM public.tests
  WHERE id = public.content_test_id(TG_TABLE_NAME, to_jsonb(CASE WHEN TG_OP = 'INSERT' THEN NEW ELSE OLD END));
  IF st IN ('published', 'archived') THEN
    RAISE EXCEPTION 'Content of a % test cannot be changed (BR-10)', st USING ERRCODE = 'check_violation';
  END IF;
  RETURN CASE WHEN TG_OP = 'DELETE' THEN OLD ELSE NEW END;
END $$;

-- 3. Quick Placement Sessions table
CREATE TABLE IF NOT EXISTS public.placement_sessions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  learner_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  status TEXT NOT NULL DEFAULT 'in_progress' CHECK (status IN ('in_progress', 'completed', 'abandoned')),
  listening_test_id UUID REFERENCES public.tests(id) ON DELETE SET NULL,
  listening_section_id UUID,
  reading_test_id UUID REFERENCES public.tests(id) ON DELETE SET NULL,
  reading_section_id UUID,
  listening_raw INT,
  listening_total INT,
  listening_band NUMERIC(2,1),
  reading_raw INT,
  reading_total INT,
  reading_band NUMERIC(2,1),
  overall_band NUMERIC(2,1),
  irt_theta NUMERIC(5,2),
  breakdown JSONB NOT NULL DEFAULT '{}'::jsonb,
  started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  completed_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_placement_sessions_learner
  ON public.placement_sessions(learner_id, started_at DESC);

ALTER TABLE public.placement_sessions ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Learners can read own placement sessions" ON public.placement_sessions;
CREATE POLICY "Learners can read own placement sessions"
  ON public.placement_sessions
  FOR SELECT
  USING (auth.uid() = learner_id);

-- 4. Default Placement Configuration in system_settings
INSERT INTO public.system_settings (key, value, updated_at)
VALUES (
  'placement_config',
  '{
    "enabled": true,
    "retake_cooldown_days": 30,
    "listening_questions_target": 10,
    "reading_questions_target": 13,
    "min_answered_ratio": 0.5,
    "duration_minutes": 12,
    "auto_lock_first_valid_attempt": true
  }'::jsonb,
  now()
)
ON CONFLICT (key) DO NOTHING;
