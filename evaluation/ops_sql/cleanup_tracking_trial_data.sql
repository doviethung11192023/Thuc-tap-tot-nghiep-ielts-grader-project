BEGIN;
UPDATE public.attempts SET rec_impression_id = NULL, rec_rank = NULL WHERE rec_impression_id IS NOT NULL;
DELETE FROM public.experiment_assignments;
DELETE FROM public.research_consents;
DELETE FROM public.recommendation_impressions;
COMMIT;
