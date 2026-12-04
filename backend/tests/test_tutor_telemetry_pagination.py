"""Regression tests for Admin AI Tutor telemetry trace buffer and pagination support."""
import pytest

from app.services.tutor import tutor_telemetry_store as store


@pytest.mark.asyncio
async def test_telemetry_report_keeps_more_than_30_traces_up_to_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    """Report must expose >30 recent traces (no 30-row cap) up to MAX_RECENT_TRACES (200)."""
    monkeypatch.setattr(store, "_mem_daily", {})
    monkeypatch.setattr(store, "_mem_traces", {})
    ns = "test_pagination_ns"

    for i in range(35):
        await store.record_llm_turn_telemetry(
            None,
            namespace=ns,
            data={"message_id": f"m-{i}", "skill": "reading", "prompt_tokens": 100, "completion_tokens": 50},
        )

    report = await store.get_llm_telemetry_report(None, namespace=ns)
    assert len(report["recent_traces"]) == 35
    assert report["recent_traces"][0]["message_id"] == "m-34"
    assert report["recent_traces"][-1]["message_id"] == "m-0"


@pytest.mark.asyncio
async def test_telemetry_ring_buffer_caps_at_200(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ring buffer must cap cleanly at MAX_RECENT_TRACES (200) without unbounded growth."""
    monkeypatch.setattr(store, "_mem_daily", {})
    monkeypatch.setattr(store, "_mem_traces", {})
    ns = "test_cap_200_ns"

    for i in range(store.MAX_RECENT_TRACES + 5):
        await store.record_llm_turn_telemetry(
            None,
            namespace=ns,
            data={"message_id": f"m-{i}", "skill": "listening", "prompt_tokens": 80, "completion_tokens": 20},
        )

    report = await store.get_llm_telemetry_report(None, namespace=ns)
    assert len(report["recent_traces"]) == store.MAX_RECENT_TRACES
    assert report["recent_traces"][0]["message_id"] == f"m-{store.MAX_RECENT_TRACES + 4}"
