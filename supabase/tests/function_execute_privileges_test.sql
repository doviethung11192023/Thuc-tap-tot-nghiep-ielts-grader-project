-- Kiểm quyền gọi hàm sau migration 20261214120000. Chỉ đọc catalog, an toàn chạy trên DB thật.
-- psql "$SUPABASE_DB_URL" -v ON_ERROR_STOP=1 -f supabase/tests/function_execute_privileges_test.sql
DO $$
BEGIN
  IF has_function_privilege('anon', 'public.get_question_difficulty_stats(uuid[])', 'EXECUTE')
     OR has_function_privilege('authenticated', 'public.get_question_difficulty_stats(uuid[])', 'EXECUTE') THEN
    RAISE EXCEPTION 'anon/authenticated vẫn gọi được get_question_difficulty_stats';
  END IF;
  IF NOT has_function_privilege('service_role', 'public.get_question_difficulty_stats(uuid[])', 'EXECUTE') THEN
    RAISE EXCEPTION 'service_role mất quyền gọi get_question_difficulty_stats';
  END IF;
  RAISE NOTICE 'function_execute_privileges_test: OK';
END $$;

-- Liệt kê hàm SECURITY DEFINER mà anon gọi được, để rà tay (mong đợi: không có hàm đọc dữ liệu người dùng).
SELECT p.oid::regprocedure AS anon_callable_security_definer
  FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
 WHERE n.nspname = 'public' AND p.prosecdef AND has_function_privilege('anon', p.oid, 'EXECUTE')
 ORDER BY 1;
