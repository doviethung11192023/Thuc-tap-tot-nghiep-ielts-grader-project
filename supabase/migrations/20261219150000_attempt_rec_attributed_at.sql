-- Thời điểm một attempt được gắn nguồn gợi ý. Tạo mới thì bằng started_at;
-- mở lại bài dở từ một gợi ý thì là lúc bấm. Cần để tính "bắt đầu trong 24 giờ"
-- đúng cả khi bài được tạo trước lượt hiển thị.
BEGIN;
ALTER TABLE public.attempts ADD COLUMN IF NOT EXISTS rec_attributed_at timestamptz;
-- Backfill an toàn: các dòng đã có nguồn (hiện 0 dòng trên production) lấy started_at.
UPDATE public.attempts SET rec_attributed_at = started_at
 WHERE rec_impression_id IS NOT NULL AND rec_attributed_at IS NULL;
NOTIFY pgrst, 'reload schema';
COMMIT;
