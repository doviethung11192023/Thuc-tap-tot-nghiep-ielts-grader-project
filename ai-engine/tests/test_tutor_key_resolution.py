"""Tests cho cơ chế phân giải API Key của MoonBot Tutor (Override > Service AI DashScope > .env)."""
from types import SimpleNamespace

from services.tutor import streaming_service as tss
from services.runtime_config.runtime_config_model import RuntimeConfig


def test_resolve_api_key_precedence(monkeypatch):
    fake_settings = SimpleNamespace(
        qwen_api_key="env-qwen-key",
        llm_api_key="env-llm-key",
        groq_api_key="env-groq-key",
        gemini_api_key="env-gem-key",
        default_llm_model="qwen-flash",
        default_base_url="https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
        langfuse_public_key="pk",
        langfuse_secret_key="sk",
    )
    monkeypatch.setattr(tss, "get_settings", lambda: fake_settings)

    # 1. Không có DashScope runtime key -> fallback sang .env QWEN_API_KEY
    monkeypatch.setattr(tss, "current_runtime_config", lambda: RuntimeConfig())
    assert tss._resolve_api_key("qwen", None) == "env-qwen-key"
    assert tss.get_env_provider_status()["qwen"]["configured"] is True

    # 2. Có DashScope key trong Service AI (/admin/ai-services) -> ưu tiên hơn .env khi .env rỗng hoặc đang override
    rt_with_dash = RuntimeConfig.model_validate({"keys": {"dashscope": "service-ai-dash-key"}})
    monkeypatch.setattr(tss, "current_runtime_config", lambda: rt_with_dash)
    assert tss._resolve_api_key("qwen", None) == "service-ai-dash-key"

    # Ngay cả khi .env rỗng hoàn toàn, Tutor vẫn nhận ra Qwen đã configured nhờ Service AI
    empty_settings = SimpleNamespace(
        qwen_api_key="",
        llm_api_key="",
        groq_api_key="",
        gemini_api_key="",
        default_llm_model="qwen-flash",
        default_base_url="https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
        langfuse_public_key="",
        langfuse_secret_key="",
    )
    monkeypatch.setattr(tss, "get_settings", lambda: empty_settings)
    assert tss.get_env_provider_status()["qwen"]["configured"] is True
    assert tss._resolve_api_key("qwen", None) == "service-ai-dash-key"

    # 3. Tutor secret override rõ ràng luôn ưu tiên cao nhất
    assert tss._resolve_api_key("qwen", "tutor-override-key") == "tutor-override-key"
