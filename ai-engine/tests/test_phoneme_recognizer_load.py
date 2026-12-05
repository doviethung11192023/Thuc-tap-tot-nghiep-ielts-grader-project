"""Tests for resilient wav2vec2 phoneme model loading and health recovery."""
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


@pytest.fixture
def patched_ml_deps(monkeypatch):
    monkeypatch.setattr(phoneme_recognizer, "_model", None)
    monkeypatch.setattr(phoneme_recognizer, "_processor", None)
    monkeypatch.setattr(phoneme_recognizer, "_configure_espeak", lambda: None)
    monkeypatch.setattr(
        phoneme_recognizer,
        "get_settings",
        lambda: SimpleNamespace(speech_device="cpu", speech_phoneme_model="facebook/wav2vec2-lv-60-espeak-cv-ft"),
    )
    fake_torch = SimpleNamespace(cuda=SimpleNamespace(is_available=lambda: False))
    monkeypatch.setitem(sys.modules, "torch", fake_torch)
    monkeypatch.setattr(service_health, "_load_failures", {})


def test_normal_load_clears_prior_phoneme_failure(monkeypatch, patched_ml_deps):
    service_health.record_load_failure("phoneme", OSError("Unable to load vocabulary from file"))

    class FakeProcessor:
        @staticmethod
        def from_pretrained(name):
            return ("proc", name)

    class FakeCTC:
        @staticmethod
        def from_pretrained(name):
            return _FakeModel()

    fake_transformers = SimpleNamespace(
        Wav2Vec2Processor=FakeProcessor,
        Wav2Vec2FeatureExtractor=object,
        Wav2Vec2PhonemeCTCTokenizer=object,
        Wav2Vec2ForCTC=FakeCTC,
    )
    monkeypatch.setitem(sys.modules, "transformers", fake_transformers)

    model, proc = phoneme_recognizer._load()
    assert model.device == "cpu"
    assert proc[0] == "proc"
    assert "phoneme" not in service_health._load_failures


def test_processor_falls_back_to_explicit_phoneme_tokenizer_on_oserror(monkeypatch, patched_ml_deps):
    calls = []

    class FakeProcessor:
        def __init__(self, feature_extractor=None, tokenizer=None):
            self.feature_extractor = feature_extractor
            self.tokenizer = tokenizer

        @staticmethod
        def from_pretrained(name):
            raise OSError("Unable to load vocabulary from file")

    class FakeFE:
        @staticmethod
        def from_pretrained(name, **kwargs):
            calls.append(("fe", kwargs))
            return "fe"

    class FakeTok:
        @staticmethod
        def from_pretrained(name, **kwargs):
            calls.append(("tok", kwargs))
            return "tok"

    class FakeCTC:
        @staticmethod
        def from_pretrained(name):
            return _FakeModel()

    fake_transformers = SimpleNamespace(
        Wav2Vec2Processor=FakeProcessor,
        Wav2Vec2FeatureExtractor=FakeFE,
        Wav2Vec2PhonemeCTCTokenizer=FakeTok,
        Wav2Vec2ForCTC=FakeCTC,
    )
    monkeypatch.setitem(sys.modules, "transformers", fake_transformers)

    _, proc = phoneme_recognizer._load()
    assert proc.feature_extractor == "fe"
    assert proc.tokenizer == "tok"
    assert calls == [("fe", {}), ("tok", {})]


def test_explicit_load_retries_with_force_download_when_cache_corrupt(monkeypatch, patched_ml_deps):
    calls = []

    class FakeProcessor:
        def __init__(self, feature_extractor=None, tokenizer=None):
            self.feature_extractor = feature_extractor
            self.tokenizer = tokenizer

        @staticmethod
        def from_pretrained(name):
            raise OSError("Unable to load vocabulary from file")

    class FakeFE:
        @staticmethod
        def from_pretrained(name, **kwargs):
            calls.append(("fe", kwargs))
            return "fe"

    class FakeTok:
        @staticmethod
        def from_pretrained(name, **kwargs):
            calls.append(("tok", kwargs))
            if not kwargs.get("force_download"):
                raise OSError("Unable to load vocabulary from file")
            return "tok-fresh"

    class FakeCTC:
        @staticmethod
        def from_pretrained(name, **kwargs):
            calls.append(("ctc", kwargs))
            if not kwargs.get("force_download"):
                raise OSError("corrupt weights")
            return _FakeModel()

    fake_transformers = SimpleNamespace(
        Wav2Vec2Processor=FakeProcessor,
        Wav2Vec2FeatureExtractor=FakeFE,
        Wav2Vec2PhonemeCTCTokenizer=FakeTok,
        Wav2Vec2ForCTC=FakeCTC,
    )
    monkeypatch.setitem(sys.modules, "transformers", fake_transformers)

    model, proc = phoneme_recognizer._load()
    assert model.device == "cpu"
    assert proc.tokenizer == "tok-fresh"
    assert ("tok", {"force_download": True}) in calls
    assert ("ctc", {"force_download": True}) in calls
