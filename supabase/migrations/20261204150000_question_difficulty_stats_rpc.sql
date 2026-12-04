-- Index covering + SQL RPC gộp thống kê độ khó theo câu hỏi cho lộ trình Next-Step (Spec 005, FR-021).
-- Chỉ trả aggregate (correct_count, total_count), tuyệt đối không lộ dữ liệu câu trả lời cá nhân.

CREATE INDEX IF NOT EXISTS idx_answers_question_scored
  ON public.answers (question_id, is_correct)
  WHERE is_correct IS NOT NULL;

CREATE OR REPLACE FUNCTION public.get_question_difficulty_stats(p_question_ids uuid[])
RETURNS TABLE (
  question_id uuid,
  correct_count bigint,
  total_count bigint
)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
  SELECT
    a.question_id,
    COUNT(*) FILTER (WHERE a.is_correct) AS correct_count,
    COUNT(*) AS total_count
  FROM public.answers a
  WHERE a.question_id = ANY(p_question_ids)
    AND a.is_correct IS NOT NULL
  GROUP BY a.question_id;
$$;

REVOKE ALL ON FUNCTION public.get_question_difficulty_stats(uuid[]) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.get_question_difficulty_stats(uuid[]) TO service_role;
