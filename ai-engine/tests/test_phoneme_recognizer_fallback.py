"""Unit tests for Phase 2: self-healing temp cache_dir fallback on HF cache OSError."""
import sys
from types import SimpleNamespace

import pytest

from services.service_admin import service_health
from services.speaking import phoneme_recognizer


class _FakeModel:
    def to(self, device: str):
        self.device = device
        return self

    def eval(self):
        return self


def test_phoneme_loader_recovers_with_temp_cache_dir_when_hf_home_broken(monkeypatch, tmp_path):
    fallback_dir = str(tmp_path / "hf_cache_phoneme")
    monkeypatch.setattr(phoneme_recognizer, "_FALLBACK_CACHE_DIR", fallback_dir)
    monkeypatch.setattr(phoneme_recognizer, "_model", None)
    monkeypatch.setattr(phoneme_recognizer, "_processor", None)
    monkeypatch.setattr(phoneme_recognizer, "_configure_espeak", lambda: None)
    monkeypatch.setattr(
        phoneme_recognizer,
        "get_settings",
        lambda: SimpleNamespace(speech_device="cpu", speech_phoneme_model="facebook/wav2vec2-lv-60-espeak-cv-ft"),
    )
    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(cuda=SimpleNamespace(is_available=lambda: False)))
    monkeypatch.setattr(service_health, "_load_failures", {})

    calls = []

    class FakeProcessor:
        def __init__(self, feature_extractor=None, tokenizer=None):
            self.feature_extractor = feature_extractor
            self.tokenizer = tokenizer

        @staticmethod
        def from_pretrained(name):
            calls.append(("proc", {}))
            raise OSError("Unable to load vocabulary from file")

    class FakeFE:
        @staticmethod
        def from_pretrained(name, **kwargs):
            calls.append(("fe", kwargs))
            if kwargs.get("cache_dir") != fallback_dir:
                raise OSError("Unable to load vocabulary from file")
            return "fe-fallback"

    class FakeTok:
        @staticmethod
        def from_pretrained(name, **kwargs):
            calls.append(("tok", kwargs))
            if kwargs.get("cache_dir") != fallback_dir:
                raise OSError("Unable to load vocabulary from file")
            return "tok-fallback"

    class FakeCTC:
        @staticmethod
        def from_pretrained(name, **kwargs):
            calls.append(("ctc", kwargs))
            if kwargs.get("cache_dir") != fallback_dir:
                raise OSError("Unable to load vocabulary from file")
            return _FakeModel()

    monkeypatch.setitem(
        sys.modules,
        "transformers",
        SimpleNamespace(
            Wav2Vec2Processor=FakeProcessor,
            Wav2Vec2FeatureExtractor=FakeFE,
            Wav2Vec2PhonemeCTCTokenizer=FakeTok,
            Wav2Vec2ForCTC=FakeCTC,
        ),
    )

    model, proc = phoneme_recognizer._load()

    assert model.device == "cpu"
    assert proc.feature_extractor == "fe-fallback"
    assert proc.tokenizer == "tok-fallback"
    assert ("fe", {"cache_dir": fallback_dir, "force_download": True}) in calls
    assert ("tok", {"cache_dir": fallback_dir, "force_download": True}) in calls
    assert ("ctc", {"cache_dir": fallback_dir, "force_download": True}) in calls
