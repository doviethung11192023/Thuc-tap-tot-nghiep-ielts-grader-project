"""Unit & Security tests (EB-01..EB-06, SEC-01) cho Huy hiệu cạnh tên (Option 1) và an ninh SVG."""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.domain_errors import ForbiddenError, InvalidRequestError
from app.services.admin import learner_audit_service
from app.services.learning_profile import equipped_badge_service, gamification_state_store, valid_study_day
from app.services.practice.learning_profile_readers import DEFAULT_ROADMAP_CONFIG


REPO_ROOT = Path(__file__).resolve().parents[2]
LEARNER_BADGES_DIR = REPO_ROOT / "frontend" / "public" / "badges" / "learner"
APP_ICON_SVG = REPO_ROOT / "frontend" / "src" / "app" / "icon.svg"

FORBIDDEN_SVG_TAGS = frozenset(
    {"script", "foreignobject", "iframe", "object", "embed", "style", "handler", "animate", "set"}
)
FORBIDDEN_URI_RE = re.compile(r"(javascript:|vbscript:|data:|https?://|//)", re.IGNORECASE)


def _sample_badges_payload(*unlocked_ids: str) -> dict:
    unlocked_set = set(unlocked_ids)
    return {
        "badges": [
            {
                "id": bid,
                "pillar": meta["pillar"],
                "tier": meta["tier"],
                "title": meta["title"],
                "unlocked": bid in unlocked_set,
            }
            for bid, meta in equipped_badge_service.BADGE_CATALOG_META.items()
        ]
    }


def test_eb_01_smart_auto_equip_picks_highest_tier_and_pillar():
    payload = _sample_badges_payload("streak_bronze", "mastery_silver", "breakthrough_gold", "streak_gold")
    resolved = equipped_badge_service.resolve_equipped_badge(payload, stored_badge_id=None)
    assert resolved is not None
    assert resolved["id"] == "breakthrough_gold"

    # Khi chỉ mở khóa huy hiệu đồng/bạc, ưu tiên Bạc > Đồng và Bứt phá > Thành thạo > Kiên trì
    payload2 = _sample_badges_payload("streak_bronze", "mastery_silver", "breakthrough_silver")
    resolved2 = equipped_badge_service.resolve_equipped_badge(payload2, stored_badge_id=None)
    assert resolved2 is not None
    assert resolved2["id"] == "breakthrough_silver"


def test_eb_02_explicit_none_hides_badge_even_when_gold_unlocked():
    payload = _sample_badges_payload("streak_gold", "breakthrough_gold")
    assert equipped_badge_service.resolve_equipped_badge(payload, stored_badge_id="none") is None


def test_eb_03_equip_unlocked_badge_persists_and_clears_admin_cache(monkeypatch):
    persisted: list[tuple[str, str | None]] = []
    admin_cleared = {"count": 0}

    monkeypatch.setattr(
        "app.services.learning_profile.overview_aggregator.compute_learning_profile_overview",
        lambda uid: {"badges": _sample_badges_payload("streak_bronze", "mastery_silver")},
    )
    monkeypatch.setattr(
        gamification_state_store,
        "update_equipped_badge_id",
        lambda uid, bid: persisted.append((uid, bid)) or {"equipped_badge_id": bid},
    )
    monkeypatch.setattr(
        "app.services.learning_profile.common.clear_admin_analytics_cache",
        lambda: admin_cleared.__setitem__("count", admin_cleared["count"] + 1),
    )

    out = equipped_badge_service.equip_learner_badge("u-123", "streak_bronze")
    assert persisted == [("u-123", "streak_bronze")]
    assert admin_cleared["count"] == 1
    assert out["equipped_badge_id"] == "streak_bronze"
    assert out["equipped_badge"]["title"] == "Khởi động Bền bỉ"

    unpinned = equipped_badge_service.equip_learner_badge("u-123", None)
    assert persisted[-1] == ("u-123", "none")
    assert admin_cleared["count"] == 2
    assert unpinned == {"equipped_badge_id": "none", "equipped_badge": None}


def test_eb_04_equip_locked_badge_rejected_for_anti_spoofing(monkeypatch):
    monkeypatch.setattr(
        "app.services.learning_profile.overview_aggregator.compute_learning_profile_overview",
        lambda uid: {"badges": _sample_badges_payload("streak_bronze")},
    )
    with pytest.raises(ForbiddenError):
        equipped_badge_service.equip_learner_badge("u-123", "breakthrough_gold")


def test_eb_05_equip_invalid_or_path_traversal_id_rejected():
    for bad in ("../../etc/passwd", "streak_platinum", "<script>alert(1)</script>", "rank_4_hoc_gia"):
        with pytest.raises(InvalidRequestError):
            equipped_badge_service.equip_learner_badge("u-123", bad)


def test_eb_06_admin_analytics_embeds_equipped_badge_within_5_queries(monkeypatch):
    tables = {
        "profiles": [
            {"id": "u1", "email": "u1@test.com", "full_name": "Nguyen An", "is_active": True, "created_at": "2026-10-01T00:00:00Z"},
            {"id": "u2", "email": "u2@test.com", "full_name": "Tran Binh", "is_active": True, "created_at": "2026-10-01T00:00:00Z"},
        ],
        "learner_profiles": [
            {
                "user_id": "u1",
                "input_band": 5.5,
                "baseline_source": "placement_test",
                "target_overall": 7.0,
                "test_date": "2027-02-01",
                "learner_gamification_state": {"equipped_badge_id": "mastery_gold", "notified_badge_codes": ["streak_bronze"]},
            },
            {
                "user_id": "u2",
                "input_band": 5.0,
                "baseline_source": "placement_test",
                "target_overall": 6.5,
                "test_date": "2027-02-01",
                "learner_gamification_state": {"equipped_badge_id": "none", "notified_badge_codes": ["breakthrough_gold"]},
            },
        ],
        "attempt_results": [],
    }

    class _Query:
        def __init__(self, rows: list[dict]):
            self._rows = rows

        def select(self, *a, **kw): return self
        def eq(self, *a, **kw): return self
        def neq(self, *a, **kw): return self
        def in_(self, *a, **kw): return self
        def order(self, *a, **kw): return self
        def range(self, *a, **kw): return self
        @property
        def not_(self): return self
        def like(self, *a, **kw): return self
        def or_(self, *a, **kw): return self
        def execute(self): return SimpleNamespace(data=list(self._rows), count=len(self._rows))

    monkeypatch.setattr(learner_audit_service, "db", lambda: SimpleNamespace(table=lambda name: _Query(tables.get(name, []))))
    monkeypatch.setattr(valid_study_day, "db", lambda: SimpleNamespace(table=lambda name: _Query(tables.get(name, []))))
    monkeypatch.setattr(learner_audit_service, "get_from_cache", lambda k: None)
    monkeypatch.setattr(learner_audit_service, "set_to_cache", lambda *a, **kw: None)
    monkeypatch.setattr(learner_audit_service, "get_roadmap_config_cached", lambda: dict(DEFAULT_ROADMAP_CONFIG))
    monkeypatch.setattr(learner_audit_service, "get_all_published_tests", lambda: [])
    monkeypatch.setattr(learner_audit_service, "_warm_published_tests_bg", lambda: None)

    res = learner_audit_service.list_learners_analytics(page=1, limit=10)
    assert res["query_count"] <= 5
    by_id = {row["id"]: row for row in res["items"]}
    assert by_id["u1"]["equipped_badge"]["id"] == "mastery_gold"
    assert by_id["u2"]["equipped_badge"] is None


def test_sec_01_all_svg_assets_strictly_sanitized_and_option1_only():
    svg_files = sorted(LEARNER_BADGES_DIR.glob("*.svg"))
    assert len(svg_files) == 18, f"Expected 18 learner SVGs (9 unlocked + 9 locked), found {len(svg_files)}"
    assert all("rank_" not in p.name for p in svg_files), "Option 2 rank SVGs must NOT be shipped"
    assert APP_ICON_SVG.exists(), "frontend/src/app/icon.svg must exist"

    for svg_path in [*svg_files, APP_ICON_SVG]:
        raw = svg_path.read_text(encoding="utf-8")
        assert len(raw.encode("utf-8")) < 10240, f"{svg_path.name} exceeds 10KB"
        lowered = raw.lower()
        assert "<!doctype" not in lowered and "<!entity" not in lowered and "<?xml-stylesheet" not in lowered
        assert not FORBIDDEN_URI_RE.search(
            raw.replace("http://www.w3.org/2000/svg", "")
        ), f"Forbidden external/script URI found in {svg_path.name}"

        root = ET.fromstring(raw)
        assert root.tag.endswith("svg")
        assert root.attrib.get("viewBox"), f"Missing viewBox in {svg_path.name}"

        for el in root.iter():
            local_tag = el.tag.split("}")[-1].lower()
            assert local_tag not in FORBIDDEN_SVG_TAGS, f"Forbidden tag <{local_tag}> in {svg_path.name}"
            for attr_name, attr_val in el.attrib.items():
                attr_local = attr_name.split("}")[-1].lower()
                assert not attr_local.startswith("on"), f"Event handler {attr_local} in {svg_path.name}"
                if "style" == attr_local and "url(" in attr_val.lower():
                    raise AssertionError(f"url() in inline style attribute of {svg_path.name}")
