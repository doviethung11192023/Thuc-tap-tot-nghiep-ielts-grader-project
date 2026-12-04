"""Tests for user guide_preferences schemas, size guards & UserProfileResponse isolation."""
from unittest.mock import MagicMock
import pytest
from pydantic import ValidationError

from app.core.domain_errors import InvalidRequestError
from app.schemas.user import GuidePreferencesUpdate, UserProfileResponse
from app.services.practice import learner_profile_store as store


def test_user_profile_response_omits_guide_preferences():
    assert "guide_preferences" not in UserProfileResponse.model_fields


def test_guide_preferences_update_validation():
    ok = GuidePreferencesUpdate(
        completed_tours=["tour-learning-profile", "tour-learning-profile"],
        dismissed_nudges=["welcome-v1"],
        xray_default=True,
        last_tab="xray",
    )
    assert ok.completed_tours == ["tour-learning-profile"]
    assert ok.last_tab == "xray"

    with pytest.raises(ValidationError):
        GuidePreferencesUpdate(last_tab="invalid-tab")

    with pytest.raises(ValidationError):
        GuidePreferencesUpdate(completed_tours=["../bad<script>"])

    with pytest.raises(ValidationError):
        GuidePreferencesUpdate(completed_tours=[f"t-{i}" for i in range(55)])


def test_store_enforces_byte_cap_and_merges_safely(monkeypatch):
    fake_db = MagicMock()
    select_chain = fake_db.table.return_value.select.return_value.eq.return_value.limit.return_value
    select_chain.execute.return_value.data = [
        {"guide_preferences": {"completed_tours": ["tour-a"], "dismissed_nudges": [], "xray_default": False, "last_tab": "quests"}}
    ]
    fake_db.table.return_value.update.return_value.eq.return_value.execute.return_value.data = [{}]
    monkeypatch.setattr(store, "db", lambda: fake_db)

    merged = store.update_guide_preferences("user-1", {"xray_default": True, "last_tab": "ask"})
    assert merged["completed_tours"] == ["tour-a"]
    assert merged["xray_default"] is True
    assert merged["last_tab"] == "ask"

    huge_tours = [f"t{i:02d}_" + "x" * 74 for i in range(50)]
    monkeypatch.setattr(
        store,
        "get_guide_preferences",
        lambda _uid: {"completed_tours": [], "dismissed_nudges": [f"n{i:02d}_" + "b" * 74 for i in range(10)], "xray_default": False, "last_tab": "quests"},
    )
    with pytest.raises(InvalidRequestError):
        store.update_guide_preferences("user-1", {"completed_tours": huge_tours})
