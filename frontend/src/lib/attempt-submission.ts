import { isAxiosError } from "axios";
import type { ClosedAttempt } from "@/hooks/useExamWorkspaceContent";
import type { AutosaveStatus } from "@/hooks/useServerAutosave";

/** Thông điệp backend trả khi bài đã được nộp (nộp ở tab khác, hoặc cron tự nộp khi hết giờ). */
export const ALREADY_SUBMITTED_DETAIL = "Bài thi đã được nộp trước đó";

export function apiErrorDetail(err: unknown): string | null {
  const detail = isAxiosError(err) ? err.response?.data?.detail : null;
  return typeof detail === "string" ? detail : null;
}

export function isAlreadySubmitted(err: unknown): boolean {
  return apiErrorDetail(err) === ALREADY_SUBMITTED_DETAIL;
}

/** Phân biệt đề thi không tồn tại / sai ID (404/400) với lỗi mất kết nối hoặc máy chủ. */
export function examLoadFailureMessage(
  contentErrorStatus?: number | null,
  attemptErrorStatus?: number | null
): string {
  const isInvalidOrMissing =
    contentErrorStatus === 404 ||
    contentErrorStatus === 400 ||
    attemptErrorStatus === 404 ||
    attemptErrorStatus === 400;
  if (isInvalidOrMissing) {
    return "Đề thi không tồn tại hoặc đường dẫn không hợp lệ.";
  }
  return "Không tải được đề thi. Hãy kiểm tra kết nối rồi tải lại trang.";
}

/** Nộp lỗi: không bao giờ chuyển sang trang kết quả giả; phân biệt mất mạng / chưa lưu lên server. */
export function submitFailureMessage(
  err: unknown,
  options?: { autosaveStatus?: AutosaveStatus; isOnline?: boolean }
): string {
  const detail = apiErrorDetail(err);
  if (detail) return detail;

  const isOffline =
    options?.isOnline === false ||
    (options?.isOnline !== true && typeof navigator !== "undefined" && navigator.onLine === false);
  const hasUnsyncedChanges =
    options?.autosaveStatus === "retrying" ||
    options?.autosaveStatus === "pending" ||
    options?.autosaveStatus === "saving";

  if (isOffline || hasUnsyncedChanges) {
    return "Đang mất kết nối mạng. Không đóng hoặc tải lại trang — bài viết hiện mới được giữ trên màn hình, hãy kết nối mạng lại rồi bấm Nộp bài.";
  }
  return "Chưa nộp được bài (có thể do mất kết nối). Bài làm vẫn được lưu trên máy chủ, hãy thử nộp lại.";
}

export function closedAttemptMessage(closed: ClosedAttempt): string {
  const at = closed.submitted_at ? new Date(closed.submitted_at).toLocaleString("vi-VN") : null;
  if (closed.status === "abandoned") {
    return closed.auto_submitted
      ? "Bài thi thử này đã hết giờ mà chưa có bài làm nào được lưu, nên không có kết quả."
      : "Bạn đã thoát khỏi bài thi thử này.";
  }
  return closed.auto_submitted
    ? `Bài thi thử đã được nộp tự động${at ? ` lúc ${at}` : ""}. Đang chuyển tới kết quả…`
    : "Bài thi thử này đã được nộp. Đang chuyển tới kết quả…";
}
