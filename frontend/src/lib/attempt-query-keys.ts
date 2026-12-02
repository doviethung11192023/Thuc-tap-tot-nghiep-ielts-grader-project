export const ATTEMPT_SUMMARY_KEY = (attemptId?: string) =>
  ["attempt-summary", attemptId ?? ""] as const;

export const ATTEMPT_DETAIL_KEY = (attemptId?: string) =>
  ["attempt-detail", attemptId ?? ""] as const;

export const ESSAY_RESULT_KEY = (essayId: string) =>
  ["essay-result", essayId] as const;

/** Bài đã chấm xong gần như bất biến: cache 5 phút giúp quay lại Tổng kết / Chi tiết 0ms. */
export const REVIEW_STALE_TIME_MS = 5 * 60_000;
