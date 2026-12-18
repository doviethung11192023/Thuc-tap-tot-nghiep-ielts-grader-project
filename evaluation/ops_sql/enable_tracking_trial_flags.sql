BEGIN;
UPDATE public.system_settings
   SET value = '{"logging_enabled": true}'::jsonb
 WHERE key = 'recommendation_tracking';
UPDATE public.system_settings
   SET value = jsonb_set(
         jsonb_set(
           jsonb_set(value, '{active}', '"aa"'),
           '{starts_at}',
           to_jsonb(to_char((now() - interval '1 hour') AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"'))
         ),
         '{ends_at}',
         to_jsonb(to_char((now() + interval '2 days') AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"'))
       )
 WHERE key = 'experiment_config';
COMMIT;
