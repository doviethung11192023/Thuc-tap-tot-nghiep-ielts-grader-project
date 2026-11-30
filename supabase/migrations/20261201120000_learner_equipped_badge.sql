-- Option 1: Unified Equippable Achievement Badge
-- NULL = Smart Auto-Equip (highest unlocked badge); 'none' = explicitly hidden by learner;
-- otherwise one of the 9 canonical learner badge IDs.
ALTER TABLE public.learner_gamification_state
    ADD COLUMN IF NOT EXISTS equipped_badge_id TEXT;

ALTER TABLE public.learner_gamification_state
    DROP CONSTRAINT IF EXISTS learner_gamification_state_equipped_badge_check;

ALTER TABLE public.learner_gamification_state
    ADD CONSTRAINT learner_gamification_state_equipped_badge_check CHECK (
        equipped_badge_id IS NULL OR equipped_badge_id IN (
            'none',
            'streak_bronze', 'streak_silver', 'streak_gold',
            'mastery_bronze', 'mastery_silver', 'mastery_gold',
            'breakthrough_bronze', 'breakthrough_silver', 'breakthrough_gold'
        )
    );
