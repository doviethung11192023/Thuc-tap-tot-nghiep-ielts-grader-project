"""Duyệt lịch sử ngày học: kỷ lục chuỗi và phần thưởng phục hồi nhẹ, suy ra từ bài làm nên không cần lưu CSDL."""
from datetime import date, timedelta


def analyze_study_runs(
    active_dates: set[str], repaired_dates: set[str], grace_dates: set[str], max_gap_days: int,
) -> tuple[int, int, dict[str, int]]:
    """Trả về (chuỗi thật dài nhất, kỷ lục hiển thị gồm thưởng, {ngày quay lại: số ngày được cộng})."""
    run = bonus = longest_run = longest_display = 0
    bonus_by_start: dict[str, int] = {}
    prev: date | None = None
    for cur in sorted(date.fromisoformat(d) for d in active_dates):
        missed = (cur - prev).days - 1 if prev else 0
        bridged = prev is not None and all(
            (prev + timedelta(days=k)).isoformat() in repaired_dates for k in range(1, missed + 1)
        )
        if bridged:
            run += 1
        else:
            iso = cur.isoformat()
            earned = prev is not None and 1 <= missed <= max_gap_days and run >= 2 and iso in grace_dates
            bonus = max(1, run // 2) if earned else 0
            if bonus:
                bonus_by_start[iso] = bonus
            run = 1
        longest_run = max(longest_run, run)
        longest_display = max(longest_display, run + bonus)
        prev = cur
    return longest_run, longest_display, bonus_by_start
