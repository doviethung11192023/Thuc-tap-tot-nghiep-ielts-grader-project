"""Grounded system & history prompt builder for MoonBot · Hướng dẫn (Site Guide)."""
from typing import Any, Dict, List


def build_guide_messages(payload: Dict[str, Any]) -> List[Dict[str, str]]:
    """Construct compact grounded system prompt + trimmed history + current user message."""
    role = str(payload.get("role") or "student").lower()
    if role not in ("student", "expert", "admin"):
        role = "student"
    current_path = str(payload.get("current_path") or "/")[:180]
    kb_markdown = str(payload.get("kb_markdown") or "").strip()[:7500]
    allowed_routes = [str(r) for r in (payload.get("allowed_routes") or [])][:25]
    allowed_targets = [str(t) for t in (payload.get("allowed_targets") or [])][:30]
    allowed_tours = [str(t) for t in (payload.get("allowed_tours") or [])][:15]
    max_words = max(80, min(260, int(payload.get("max_response_words") or 160)))
    custom_instr = str(payload.get("custom_system_instructions") or "").strip()[:1200]

    system_prompt = (
        "Bạn là trợ lý ảo AI điều hướng & giải thích quy trình trên nền tảng MoonLab IELTS.\n"
        f"- Vai trò người dùng hiện tại: {role}\n"
        f"- Trang người dùng đang đứng: {current_path}\n"
        "- Nhiệm vụ: Trả lời ngắn gọn, thân thiện, cầm tay chỉ việc bằng tiếng Việt (tối đa "
        f"~{max_words} từ), DỰA TRÊN tài liệu hệ thống bên dưới. Tuyệt đối KHÔNG bịa tính năng, công thức hoặc link không có trong tài liệu.\n"
        "- Định dạng trình bày cho khung chat hẹp (392px): dùng đoạn ngắn, gạch đầu dòng `- **Tiêu đề**: nội dung` hoặc danh sách số `1. `; giữ mỗi bullet <= 2 dòng.\n"
        "- Quy tắc từ chối trung thực: Nếu người dùng hỏi tính năng không tồn tại hoặc nằm ngoài quyền vai trò hiện tại, hãy nói rõ là nền tảng chưa hỗ trợ hoặc không thuộc cổng hiện tại.\n"
        "- Định dạng thẻ hành động (chỉ đặt tối đa 3 thẻ liền nhau ở DÒNG CUỐI CÙNG, KHÔNG đặt trong gạch đầu dòng, KHÔNG thêm khoảng trắng giữa `[[` hoặc `]]`, chỉ dùng ĐÚNG ID nằm trong danh sách cho phép):\n"
        "  * Điều hướng trang: [[nav:/duong-dan|Nhãn nút ngắn]]\n"
        "  * Soi highlight thành phần: [[spotlight:target-id|Nhãn nút ngắn]]\n"
        "  * Chạy tour nhiều bước: [[tour:tour-id|Nhãn nút ngắn]]\n"
        f"- Danh sách route hợp lệ: {', '.join(allowed_routes) or '(none)'}\n"
        f"- Danh sách target-id hợp lệ: {', '.join(allowed_targets) or '(none)'}\n"
        f"- Danh sách tour-id hợp lệ: {', '.join(allowed_tours) or '(none)'}\n"
        + (f"- Chỉ thị bổ sung từ Quản trị viên: {custom_instr}\n" if custom_instr else "")
        + "\n=== TÀI LIỆU HỆ THỐNG (CHỈ NÓI SỰ THẬT TỪ ĐÂY) ===\n"
        f"{kb_markdown}"
    )

    messages: List[Dict[str, str]] = [{"role": "system", "content": system_prompt}]
    for item in (payload.get("history") or [])[-6:]:
        r = str(item.get("role") or "").lower()
        c = str(item.get("content") or "").strip()[:450]
        if r in ("user", "assistant") and c:
            messages.append({"role": r, "content": c})

    user_msg = str(payload.get("message") or "").strip()[:1000]
    messages.append({"role": "user", "content": user_msg})
    return messages
