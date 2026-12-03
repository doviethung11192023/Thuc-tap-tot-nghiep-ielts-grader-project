-- MoonBot Site Guide: store per-user onboarding/guide preferences server-side (ADR-10: Core API service_role writes only).
ALTER TABLE public.profiles
    ADD COLUMN IF NOT EXISTS guide_preferences JSONB NOT NULL DEFAULT '{}'::jsonb;

ALTER TABLE public.profiles
    DROP CONSTRAINT IF EXISTS profiles_guide_preferences_max_size_check;

ALTER TABLE public.profiles
    ADD CONSTRAINT profiles_guide_preferences_max_size_check
    CHECK (pg_column_size(guide_preferences) <= 4096);
