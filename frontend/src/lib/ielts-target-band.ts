/**
 * Overall mục tiêu suy ra từ 4 kỹ năng (cùng quy tắc với backend `derive_target_overall`):
 * trung bình 4 band, làm tròn IELTS (.25 lên .5, .75 lên 1). Không cho người học chọn Overall riêng,
 * tránh trường hợp mục tiêu kỹ năng 8.5 mà Overall 4.0.
 */
export function roundIeltsBand(v: number): number {
  const w = Math.floor(v);
  const r = Math.round((v - w) * 10000) / 10000;
  return r < 0.25 ? w : r < 0.75 ? w + 0.5 : w + 1;
}

export function deriveTargetOverall(l: number, r: number, w: number, s: number): number {
  return roundIeltsBand((l + r + w + s) / 4);
}

/** Band mục tiêu hợp lệ (backend chỉ nhận 4.0 – 9.0). */
export const TARGET_BAND_OPTIONS = [4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0, 8.5, 9.0];
