"""Unit tests for MoonBot Site Guide action stream filter & grounded prompt builder."""
from services.guide_action_filter import _GuideActionStreamFilter
from services.guide_prompts import build_guide_messages


def test_action_filter_handles_chunk_splits_and_strips_raw_tags():
    f = _GuideActionStreamFilter(
        allowed_routes=["/learning-profile", "/test-practice"],
        allowed_targets=["lp-banner"],
        allowed_tours=["tour-learning-profile"],
    )
    chunks = [
        "Bạn hãy xem mục tiêu tại ",
        "[",
        "[spotlight:lp-b",
        "anner|Soi mục tiêu]",
        "] và mở ",
        "[[nav:/test-practice?tab=by-type|Kho theo dạng]]",
        " nhé!",
    ]
    visible = "".join(f.feed(c) for c in chunks) + f.flush()
    assert "[[" not in visible
    assert "]]" not in visible
    assert visible == "Bạn hãy xem mục tiêu tại  và mở  nhé!"
    assert f.actions == [
        {"type": "spotlight", "id": "lp-banner", "label": "Soi mục tiêu"},
        {"type": "nav", "id": "/test-practice?tab=by-type", "label": "Kho theo dạng"},
    ]


def test_action_filter_drops_unauthorized_and_malformed_tags():
    f = _GuideActionStreamFilter(
        allowed_routes=["/learning-profile"],
        allowed_targets=["lp-banner"],
        allowed_tours=[],
    )
    text = (
        "Thử [[nav:/admin/settings|Admin]] "
        "và [[nav:/learning-profile?foo=bar|BadQuery]] "
        "và [[spotlight:admin-kpi-overview|AdminKPI]] "
        "và [[tour:tour-admin-ops|AdminTour]] "
        "và [[nav:/learning-profile|<script>Hồ sơ</script>]] "
        "[[spotlight:unclosed"
    )
    visible = f.feed(text) + f.flush()
    assert "[[nav:" not in visible
    assert "unclosed" not in visible
    assert len(f.actions) == 1
    assert f.actions[0] == {"type": "nav", "id": "/learning-profile", "label": "scriptHồ sơ/script"}


def test_action_filter_preserves_normal_single_bracket():
    f = _GuideActionStreamFilter(["/learning-profile"], [], [])
    visible = f.feed("Điểm Band [7.5] là tốt.") + f.flush()
    assert visible == "Điểm Band [7.5] là tốt."
    assert f.actions == []


def test_action_filter_strips_and_collects_spaced_double_brackets():
    f = _GuideActionStreamFilter(
        allowed_routes=["/learning-profile/placement", "/learning-profile"],
        allowed_targets=["lp-banner"],
        allowed_tours=[],
    )
    chunks = [
        "1. **Làm bài Test đầu vào**:\n   - ",
        "[",
        " [nav:/learning-profile/placement|Bắt đầu ngay]",
        " ]",
        "\n   - ",
        "[ [spotlight:lp-banner | Soi Banner] ]",
        " [ [non-tag]",
    ]
    visible = "".join(f.feed(c) for c in chunks) + f.flush()
    assert "[nav:" not in visible
    assert "[spotlight:" not in visible
    assert "[ [non-tag]" in visible
    assert f.actions == [
        {"type": "nav", "id": "/learning-profile/placement", "label": "Bắt đầu ngay"},
        {"type": "spotlight", "id": "lp-banner", "label": "Soi Banner"},
    ]


def test_build_guide_messages_scopes_role_and_caps_history():
    history = [{"role": "user" if i % 2 == 0 else "assistant", "content": f"msg {i}"} for i in range(10)]
    msgs = build_guide_messages({
        "role": "invalid_role",
        "current_path": "/learning-profile",
        "kb_markdown": "Overall rounding BR",
        "allowed_routes": ["/learning-profile"],
        "allowed_targets": ["lp-banner"],
        "allowed_tours": ["tour-learning-profile"],
        "history": history,
        "message": "Làm sao đặt mục tiêu?",
    })
    assert msgs[0]["role"] == "system"
    assert "Vai trò người dùng hiện tại: student" in msgs[0]["content"]
    assert len(msgs) == 1 + 6 + 1
    assert msgs[-1]["content"] == "Làm sao đặt mục tiêu?"
