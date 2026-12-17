"""Audio Listening Mock phát một lần: tải lại trang không đặt lại mốc phát (BR-07)."""
from datetime import datetime, timedelta, timezone

import pytest

from app.core.domain_errors import ConflictError, InvalidRequestError, NotFoundError
from app.services.practice import mock_audio_playback as playback
from tests.fake_supabase import FakeSupabase


def _iso(**delta) -> str:
    return (datetime.now(timezone.utc) + timedelta(**delta)).isoformat()


def _attempt(**changes):
    return {"id": "a1", "test_id": "t1", "skill": "listening", "mode": "mock", "status": "in_progress",
            "started_at": _iso(minutes=-5), "deadline_at": _iso(minutes=30), **changes}


@pytest.fixture
def fake(monkeypatch):
    client = FakeSupabase(sections=[{"id": "s1", "test_id": "t1"}, {"id": "other", "test_id": "t2"}],
                          attempt_sections=[])
    monkeypatch.setattr(playback, "db", lambda: client)
    return client


def test_first_play_records_the_start_time(fake):
    assert playback.record_audio_play(_attempt(), "s1")["elapsed_sec"] < 2
    assert fake.tables["attempt_sections"][0]["audio_played_at"]


def test_playing_again_after_reload_keeps_the_first_start_time(fake):
    first = _iso(seconds=-100)
    fake.tables["attempt_sections"].append({"attempt_id": "a1", "section_id": "s1", "audio_played_at": first})
    assert playback.record_audio_play(_attempt(), "s1")["elapsed_sec"] >= 100
    assert fake.tables["attempt_sections"][0]["audio_played_at"] == first
    assert playback.played_sections(_attempt())["s1"] >= 100


def test_section_with_autosaved_answers_still_records_first_play(fake):
    fake.tables["attempt_sections"].append({"attempt_id": "a1", "section_id": "s1", "audio_played_at": None})
    assert playback.played_sections(_attempt()) == {}
    playback.record_audio_play(_attempt(), "s1")
    assert "s1" in playback.played_sections(_attempt())


@pytest.mark.parametrize("changes, error", [
    ({"mode": "practice"}, InvalidRequestError),
    ({"skill": "reading"}, InvalidRequestError),
    ({"status": "scored"}, ConflictError),
    ({"deadline_at": _iso(minutes=-5)}, ConflictError),
])
def test_refused_outside_an_open_listening_mock(fake, changes, error):
    with pytest.raises(error):
        playback.record_audio_play(_attempt(**changes), "s1")


def test_section_of_another_test_is_refused(fake):
    with pytest.raises(NotFoundError):
        playback.record_audio_play(_attempt(), "other")
    assert fake.tables["attempt_sections"] == []
