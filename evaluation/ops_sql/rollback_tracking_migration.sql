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
