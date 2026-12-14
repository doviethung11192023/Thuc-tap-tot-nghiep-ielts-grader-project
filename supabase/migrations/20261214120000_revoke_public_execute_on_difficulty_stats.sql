-- Rà soát bảo mật 2026-12-14 (docs/security-audit-stride-owasp-2026-12-14.md, lỗi #2).
--
-- get_question_difficulty_stats là SECURITY DEFINER (đọc vượt RLS bảng answers). Migration 20261204150000
-- chỉ REVOKE FROM PUBLIC, nhưng Supabase cấp EXECUTE thẳng cho anon và authenticated qua default
-- privileges, nên ai có anon key (công khai trong bundle frontend) cũng gọi được qua /rest/v1/rpc.
-- Core gọi bằng service_role nên thu quyền không ảnh hưởng tính năng Next-Step.
REVOKE EXECUTE ON FUNCTION public.get_question_difficulty_stats(uuid[]) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.get_question_difficulty_stats(uuid[]) TO service_role;

-- Gốc lỗi: hàm mới trong schema public tự có EXECUTE cho anon/authenticated. Từ nay hàm mới đóng mặc định;
-- hàm nào cần cho Learner gọi (hoặc dùng trong policy RLS) phải GRANT tường minh trong migration của nó.
-- Không đụng hàm đã có (owns_attempt, can_read_evaluation, test_is_published... đang dùng trong policy).
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC, anon, authenticated;
