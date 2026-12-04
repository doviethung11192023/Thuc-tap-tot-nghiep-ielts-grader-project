"""Dynamic, role-scoped Knowledge Base builder & action allowlists for MoonBot · Hướng dẫn."""
from typing import Any, Dict, List

from app.services.expert.expert_policy_config import DEFAULT_EXPERT_COMPLETENESS_RULES, DEFAULT_EXPERT_RPS_CONFIG
from app.services.learning_profile.baseline_service import get_placement_config_cached
from app.services.learning_profile.gamification_config import (
    DEFAULT_LEARNER_GAMIFICATION_CONFIG,
    get_gamification_config,
)
from app.services.tutor.tutor_config_store import DEFAULT_AI_TUTOR_CONFIG, get_tutor_config_cached

STUDENT_ALLOWED_ROUTES: List[str] = [
    "/learning-profile",
    "/learning-profile/placement",
    "/test-practice",
    "/test-practice/history",
    "/history",
    "/profile",
]
STUDENT_ALLOWED_TARGETS: List[str] = [
    "lp-banner",
    "lp-streak",
    "lp-next-step",
    "lp-bands-radar",
    "lp-badges",
    "tp-mock-launcher",
    "tp-direct-tests",
    "tp-by-type-grid",
    "tp-history-widget",
    "writing-lab-cta",
]
STUDENT_ALLOWED_TOURS: List[str] = [
    "tour-learning-profile",
    "tour-test-practice",
    "tour-review-loop",
]

EXPERT_ALLOWED_ROUTES: List[str] = ["/expert/assignments", "/expert/profile"]
EXPERT_ALLOWED_TARGETS: List[str] = ["expert-queue-list"]
EXPERT_ALLOWED_TOURS: List[str] = ["tour-expert-flow"]

ADMIN_ALLOWED_ROUTES: List[str] = [
    "/admin/statistics",
    "/admin/tests",
    "/admin/reviews",
    "/admin/users",
    "/admin/ai-services",
    "/admin/ai-services/keys",
    "/admin/ai-services/models",
    "/admin/ai-services/prompts",
    "/admin/ai-services/runs",
    "/admin/ai-services/usage",
    "/admin/ai-gap",
    "/admin/audit-logs",
    "/admin/logs",
    "/admin/settings",
]
ADMIN_ALLOWED_TARGETS: List[str] = ["admin-kpi-overview", "admin-tutor-telemetry"]
ADMIN_ALLOWED_TOURS: List[str] = ["tour-admin-ops"]


def _safe_cfg(fn, fallback: Dict[str, Any]) -> Dict[str, Any]:
    try:
        data = fn()
        return data if isinstance(data, dict) else dict(fallback)
    except Exception:
        return dict(fallback)


def build_guide_knowledge(role: str) -> Dict[str, Any]:
    """Return grounded live rules & strict route/target/tour allowlists for the given role."""
    r = role if role in ("student", "expert", "admin") else "student"

    if r == "admin":
        t_cfg = _safe_cfg(get_tutor_config_cached, DEFAULT_AI_TUTOR_CONFIG)
        kb = (
            "1. Cổng Quản trị MoonLab (/admin/*):\n"
            "- /admin/statistics: KPI tăng trưởng học viên, khối lượng bài nộp và sức khỏe AI.\n"
            "- /admin/tests: Ngân hàng đề 4 kỹ năng (Full Tests & Micro theo dạng bài) + hiệu chỉnh IRT.\n"
            "- /admin/reviews: Điều phối bài chấm Writing/Speaking cho Chuyên gia.\n"
            "- /admin/settings: Cấu hình Gamification, Placement, AI Tutor & FinOps Telemetry.\n"
            "  + Bảng Telemetry hỗ trợ 2 namespace tách biệt: 'tutor' (Gia sư phòng luyện R/L) và 'guide' (MoonBot Hướng dẫn toàn trang).\n"
            f"  + Quota Gia sư AI hiện tại: {t_cfg.get('hourly_quota', 40)} lượt/giờ; Anti-spoiler mặc định: {t_cfg.get('anti_spoiler_mode', 'strict')}.\n"
            "2. Ràng buộc (Negative Capabilities): Không sửa trực tiếp RLS bảo mật từ UI; phải giữ tách biệt ngân sách tutor vs guide."
        )
        return {
            "role": "admin",
            "kb_markdown": kb,
            "allowed_routes": list(ADMIN_ALLOWED_ROUTES),
            "allowed_targets": list(ADMIN_ALLOWED_TARGETS),
            "allowed_tours": list(ADMIN_ALLOWED_TOURS),
        }

    if r == "expert":
        comp = DEFAULT_EXPERT_COMPLETENESS_RULES
        rps = DEFAULT_EXPERT_RPS_CONFIG
        kb = (
            "1. Cổng Chuyên gia MoonLab (/expert/*):\n"
            "- /expert/assignments: Hàng đợi bài Writing/Speaking chờ nhận & chấm theo SLA.\n"
            "- /expert/profile: Chỉ số RPS 30 ngày "
            f"(Chuẩn >= {rps.get('standard_threshold', 75)}, Vàng >= {rps.get('gold_threshold', 90)}, mục tiêu {rps.get('target_turnaround_hours', 24)}h).\n"
            "- Quy tắc đủ chuẩn nộp bài Writing: tối thiểu "
            f"{comp.get('min_criteria_count', 4)} tiêu chí, nhận xét >= {comp.get('min_overall_feedback_chars', 50)} ký tự, "
            f"ít nhất {comp.get('min_writing_annotations', 1)} inline annotation (trừ bài >= {comp.get('exempt_annotation_band', 8.5)}).\n"
            "2. Ràng buộc (Negative Capabilities): Chuyên gia không duyệt xuất bản đề thi hệ thống hay sửa cấu hình AI FinOps."
        )
        return {
            "role": "expert",
            "kb_markdown": kb,
            "allowed_routes": list(EXPERT_ALLOWED_ROUTES),
            "allowed_targets": list(EXPERT_ALLOWED_TARGETS),
            "allowed_tours": list(EXPERT_ALLOWED_TOURS),
        }

    g_cfg = _safe_cfg(get_gamification_config, DEFAULT_LEARNER_GAMIFICATION_CONFIG)
    p_cfg = _safe_cfg(get_placement_config_cached, {"listening_questions": 10, "reading_questions": 13, "duration_minutes": 15})
    t_cfg = _safe_cfg(get_tutor_config_cached, DEFAULT_AI_TUTOR_CONFIG)
    tiers = g_cfg.get("streak_tiers") or {"bronze": 3, "silver": 14, "gold": 30}

    kb = (
        "1. Bốn mốc hành trình Học viên MoonLab:\n"
        "- Bước 1: Làm bài Test đầu vào (/learning-profile/placement) gồm Listening & Reading "
        f"(thời lượng ~{p_cfg.get('duration_minutes', 15)} phút) để xác định Baseline Band.\n"
        "- Bước 2: Đặt Band mục tiêu & ngày thi tại Hồ sơ năng lực (/learning-profile?tab=overview) để kích hoạt Đề xuất bước tiếp theo.\n"
        "- Bước 3: Luyện đề tại Kho đề 4 kỹ năng (/test-practice?tab=explore) hoặc Kho bài tập theo dạng (/test-practice?tab=by-type).\n"
        "- Bước 4: Xem lại bài đã chấm 4 bước (Tổng quan Band -> Chi tiết câu đúng/sai -> Giải thích dẫn chứng -> Luyện lại dạng yếu / Xin Chuyên gia chấm Writing/Speaking).\n\n"
        "2. Công thức & Luật cốt lõi:\n"
        "- Overall IELTS 4 kỹ năng: trung bình cộng 4 kỹ năng làm tròn nấc 0.5 (.25 -> .5, .75 -> +1.0, .125 -> .0).\n"
        f"- Chuỗi Streak: hoàn thành >= {g_cfg.get('normal_daily_minutes', 15)} phút/ngày (chế độ Sprint trước thi {g_cfg.get('sprint_days_before_exam', 60)} ngày: {g_cfg.get('sprint_daily_minutes', 30)} phút/ngày); "
        f"mỗi {g_cfg.get('freeze_per_streak_days', 7)} ngày streak tích lũy thêm khiên đóng băng (tối đa {g_cfg.get('max_freezes_per_month', 2)}/tháng).\n"
        f"- Huy hiệu 3 tầng: Đồng ({tiers.get('bronze', 3)}d) / Bạc ({tiers.get('silver', 14)}d) / Vàng ({tiers.get('gold', 30)}d) cùng cột mốc Mastery & Breakthrough.\n"
        "- Practice vs Mock Exam: Practice hỗ trợ MoonBot Gia sư AI Anti-Spoiler 3 tầng ở Reading/Listening "
        f"(quota {t_cfg.get('hourly_quota', 40)} lượt/giờ); Mock Exam khóa toàn bộ AI và tính giờ nghiêm ngặt chuẩn phòng thi.\n\n"
        "3. Negative Capabilities (Tuyệt đối trung thực):\n"
        "- MoonLab chạy trên trình duyệt web & mobile web (chưa có app iOS/Android riêng trên Store).\n"
        "- MoonBot Hướng dẫn không chấm điểm thay AI Grader và không tiết lộ đáp án đề thi.\n"
        "- Học viên không thể truy cập cổng /admin hay /expert."
    )
    return {
        "role": "student",
        "kb_markdown": kb,
        "allowed_routes": list(STUDENT_ALLOWED_ROUTES),
        "allowed_targets": list(STUDENT_ALLOWED_TARGETS),
        "allowed_tours": list(STUDENT_ALLOWED_TOURS),
    }
