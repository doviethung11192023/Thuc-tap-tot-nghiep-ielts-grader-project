BEGIN;
UPDATE public.system_settings SET value = '{"logging_enabled": false}'::jsonb WHERE key = 'recommendation_tracking';
UPDATE public.system_settings
   SET value = '{"active": "none", "aa_key": "aa_v1", "mrt_key": "mrt_next_step_v1", "rct_key": "rct_roadmap_v1", "p_treatment": 0.5, "starts_at": null, "ends_at": null, "consent_version": "v1"}'::jsonb
 WHERE key = 'experiment_config';
COMMIT;
