"""Overall mục tiêu luôn suy ra từ 4 kỹ năng, không lệch được (vd. L8.5 R9 W8.5 S8 mà Overall 4.0)."""
from unittest.mock import MagicMock, patch

from app.services.practice import learner_profile_store as store


def test_derive_target_overall_uses_ielts_rounding():
    assert store.derive_target_overall([8.5, 9.0, 8.5, 8.0]) == 8.5   # 8.5 tròn
    assert store.derive_target_overall([6.5, 6.5, 6.5, 6.0]) == 6.5   # 6.375 -> 6.5
    assert store.derive_target_overall([6.0, 6.0, 6.0, 6.5]) == 6.0   # 6.125 -> 6.0
    assert store.derive_target_overall([7.0, 7.0, 7.0, 6.0]) == 7.0   # 6.75  -> 7.0


def _fake_db(existing_row: dict):
    db = MagicMock()
    table = db.return_value.table.return_value
    table.select.return_value.eq.return_value.execute.return_value.data = [existing_row]
    table.update.side_effect = lambda payload: MagicMock(eq=lambda *_: MagicMock(execute=lambda: MagicMock(data=[payload])))
    return db


def test_save_goals_overrides_inconsistent_overall_sent_by_client():
    with patch.object(store, "db", _fake_db({})):
        saved = store.save_goals("u1", {"target_overall": 4.0, "target_listening": 8.5, "target_reading": 9.0,
                                         "target_writing": 8.5, "target_speaking": 8.0})
    assert saved["target_overall"] == 8.5


def test_save_goals_merges_stored_skills_when_only_one_skill_changes():
    stored = {"target_listening": 7.0, "target_reading": 7.0, "target_writing": 6.0, "target_speaking": 6.0}
    with patch.object(store, "db", _fake_db(stored)):
        saved = store.save_goals("u1", {"target_writing": 7.0})
    assert saved["target_overall"] == 7.0   # (7+7+7+6)/4 = 6.75 -> 7.0
