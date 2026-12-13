-- Revoke breakthrough_gold badges that may have been awarded before 4-skill + verified-baseline(+0.5) checks.
-- Run AFTER deploying the updated backend code. Deserving learners will automatically re-unlock on next overview visit.
-- Recommend backing up affected rows first:
--   SELECT user_id, notified_badge_codes, equipped_badge_id
--   FROM public.learner_gamification_state
--   WHERE 'breakthrough_gold' = ANY (notified_badge_codes)
--      OR equipped_badge_id = 'breakthrough_gold';

UPDATE public.learner_gamification_state
SET notified_badge_codes = array_remove(notified_badge_codes, 'breakthrough_gold'),
    equipped_badge_id = NULLIF(equipped_badge_id, 'breakthrough_gold'),
    updated_at = now()
WHERE 'breakthrough_gold' = ANY (notified_badge_codes)
   OR equipped_badge_id = 'breakthrough_gold';
