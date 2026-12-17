-- Overall mục tiêu phải khớp 4 kỹ năng. Trước đây form cho chọn Overall riêng nên có hàng
-- L8.5 R9 W8.5 S8 mà Overall 4.0. Từ nay backend tự tính; migration này sửa các hàng cũ.
-- Làm tròn IELTS: trung bình là bội của 0.125 nên floor(avg*2 + 0.5)/2 cho đúng .25→.5, .75→1.
UPDATE public.learner_profiles
SET target_overall = floor(((target_listening + target_reading + target_writing + target_speaking) / 4.0) * 2 + 0.5) / 2
WHERE target_listening IS NOT NULL
  AND target_reading IS NOT NULL
  AND target_writing IS NOT NULL
  AND target_speaking IS NOT NULL
  AND target_overall IS DISTINCT FROM
      floor(((target_listening + target_reading + target_writing + target_speaking) / 4.0) * 2 + 0.5) / 2;
