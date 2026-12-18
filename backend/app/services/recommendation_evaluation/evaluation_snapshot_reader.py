"""Đọc snapshot kết quả Tầng 1-2 và kiểm chứng Tầng 3-4 đóng gói sẵn (chỉ đọc)."""
import json
import logging
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)
SNAPSHOT_PATH = Path(__file__).resolve().parent / "evaluation_results_snapshot.json"


def load_evaluation_snapshot(path: Path = SNAPSHOT_PATH) -> Optional[dict[str, Any]]:
    """Trả về dict snapshot nếu tồn tại và hợp lệ; thiếu file hoặc lỗi đọc trả về None."""
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except Exception as exc:
        logger.warning("Không đọc được snapshot đánh giá %s (fail-open): %s", path, exc)
        return None
