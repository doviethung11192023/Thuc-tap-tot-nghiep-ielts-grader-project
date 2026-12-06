"""
Layer 3, audio channel: which phonemes are in the audio.

A CTC acoustic model decoded greedily has no language model and no dictionary, so it has no way
to "know" the likely word. That is the property this channel exists for: unlike the transcript,
its output is not pulled towards correct English.

Canonical phonemes for the intended words come from espeak, the same alphabet the model was
trained on, so the two sides of the comparison share one symbol set.
"""
from __future__ import annotations

import os
import re
import tempfile
import threading

import numpy as np

from services.speaking.audio_signal import SAMPLE_RATE
from services.speaking.phoneme_comparison import WordPhones
from services.speaking.speech_transcriber import clean_word
from settings.config import get_settings
from settings.logging import get_logger

logger = get_logger(__name__)

_STRESS_MARKS = re.compile("[ˈˌ͡‿ ]")
_FUNCTION_WORDS = frozenset(
    "a an the of to in on at for with by from and or but so if as is are was were be been am do does did "
    "have has had will would can could should may might must i you he she it we they me him her us them "
    "my your his its our their this that these those there not".split()
)
_model = None
_processor = None
_lock = threading.Lock()
_FALLBACK_CACHE_DIR = os.path.join(tempfile.gettempdir(), "hf_cache_phoneme")


def _log_cache_diagnostics(model_name: str, err: OSError) -> None:
    """Log HF_HOME existence and writeability to speed up VPS volume permission debugging."""
    hf_home = os.environ.get("HF_HOME") or os.path.expanduser("~/.cache/huggingface")
    exists = os.path.exists(hf_home)
    writable = os.access(hf_home, os.W_OK) if exists else False
    logger.warning(
        "HuggingFace load fallback triggered for %s (HF_HOME=%s, exists=%s, writable=%s): %s; retrying with cache_dir=%s",
        model_name,
        hf_home,
        exists,
        writable,
        err,
        _FALLBACK_CACHE_DIR,
    )


def _configure_espeak() -> None:
    """phonemizer finds espeak-ng through the library bundled by espeakng-loader, so no system install is needed."""
    import espeakng_loader
    from phonemizer.backend.espeak.wrapper import EspeakWrapper

    EspeakWrapper.set_library(espeakng_loader.get_library_path())
    EspeakWrapper.set_data_path(espeakng_loader.get_data_path())


def load_model() -> None:
    """Load wav2vec2 at startup, so the first test after a restart does not wait for it."""
    _load()


def _load_processor(model_name: str):
    """Load Wav2Vec2Processor with explicit phoneme tokenizer & cache-refresh fallback on OSError."""
    from transformers import (
        Wav2Vec2FeatureExtractor,
        Wav2Vec2PhonemeCTCTokenizer,
        Wav2Vec2Processor,
    )

    try:
        return Wav2Vec2Processor.from_pretrained(model_name)
    except OSError as err:
        logger.warning(
            "Wav2Vec2Processor.from_pretrained(%s) failed: %s; trying explicit components",
            model_name,
            err,
        )

    try:
        feature_extractor = Wav2Vec2FeatureExtractor.from_pretrained(model_name)
        tokenizer = Wav2Vec2PhonemeCTCTokenizer.from_pretrained(model_name)
        return Wav2Vec2Processor(feature_extractor=feature_extractor, tokenizer=tokenizer)
    except OSError as err:
        logger.warning(
            "Explicit wav2vec2 processor load failed for %s: %s; retrying with force_download=True",
            model_name,
            err,
        )

    try:
        feature_extractor = Wav2Vec2FeatureExtractor.from_pretrained(model_name, force_download=True)
        tokenizer = Wav2Vec2PhonemeCTCTokenizer.from_pretrained(model_name, force_download=True)
        return Wav2Vec2Processor(feature_extractor=feature_extractor, tokenizer=tokenizer)
    except OSError as err:
        _log_cache_diagnostics(model_name, err)
        os.makedirs(_FALLBACK_CACHE_DIR, exist_ok=True)
        feature_extractor = Wav2Vec2FeatureExtractor.from_pretrained(
            model_name, cache_dir=_FALLBACK_CACHE_DIR, force_download=True
        )
        tokenizer = Wav2Vec2PhonemeCTCTokenizer.from_pretrained(
            model_name, cache_dir=_FALLBACK_CACHE_DIR, force_download=True
        )
        return Wav2Vec2Processor(feature_extractor=feature_extractor, tokenizer=tokenizer)


def _load_ctc_model(model_name: str):
    """Load Wav2Vec2ForCTC with a force_download retry and writable temp cache fallback on OSError."""
    from transformers import Wav2Vec2ForCTC

    try:
        return Wav2Vec2ForCTC.from_pretrained(model_name)
    except OSError as err:
        logger.warning(
            "Wav2Vec2ForCTC.from_pretrained(%s) failed: %s; retrying with force_download=True",
            model_name,
            err,
        )
    try:
        return Wav2Vec2ForCTC.from_pretrained(model_name, force_download=True)
    except OSError as err:
        _log_cache_diagnostics(model_name, err)
        os.makedirs(_FALLBACK_CACHE_DIR, exist_ok=True)
        return Wav2Vec2ForCTC.from_pretrained(
            model_name, cache_dir=_FALLBACK_CACHE_DIR, force_download=True
        )


def _load():
    global _model, _processor
    with _lock:
        if _model is None:
            import torch

            _configure_espeak()
            settings = get_settings()
            device = "cuda" if settings.speech_device != "cpu" and torch.cuda.is_available() else "cpu"
            _processor = _load_processor(settings.speech_phoneme_model)
            _model = _load_ctc_model(settings.speech_phoneme_model).to(device).eval()
            from services.service_admin.service_health import clear_load_failure
            clear_load_failure("phoneme")
        return _model, _processor


def recognize_phonemes(samples: np.ndarray) -> list[str]:
    """Greedy CTC decoding: the best symbol per frame, repeats collapsed, blanks dropped."""
    import torch

    model, processor = _load()
    inputs = processor(samples, sampling_rate=SAMPLE_RATE, return_tensors="pt", padding=True)
    with torch.inference_mode():
        logits = model(inputs.input_values.to(model.device)).logits[0]
    token_ids = torch.argmax(logits, dim=-1).tolist()
    tokenizer = processor.tokenizer
    phones: list[str] = []
    previous = None
    for token_id in token_ids:
        if token_id != previous and token_id != tokenizer.pad_token_id:
            phones.append(tokenizer.convert_ids_to_tokens(token_id))
        previous = token_id
    return [phone for phone in (_STRESS_MARKS.sub("", p) for p in phones) if phone and phone != "|"]


def _vocabulary() -> list[str]:
    _, processor = _load()
    symbols = [s for s in processor.tokenizer.get_vocab() if not s.startswith("<")]
    return sorted(symbols, key=len, reverse=True)


def split_ipa(ipa: str, symbols: list[str]) -> tuple[str, ...]:
    """Longest-match split into the model's own symbols, so 'aɪ' stays one phoneme."""
    text = _STRESS_MARKS.sub("", ipa)
    phones: list[str] = []
    position = 0
    while position < len(text):
        symbol = next((s for s in symbols if text.startswith(s, position)), None)
        if symbol is None:
            position += 1       # a symbol the model has no token for cannot be compared
            continue
        phones.append(symbol)
        position += len(symbol)
    return tuple(phones)


def canonical_words(words: list[str]) -> list[WordPhones]:
    """Dictionary pronunciation of each intended word. Word boundaries stay, so errors map back to words."""
    from phonemizer import phonemize

    _load()
    cleaned = [w for w in (clean_word(word) for word in words) if w]
    if not cleaned:
        return []
    ipa_list = phonemize(cleaned, language="en-us", backend="espeak", strip=True, with_stress=False,
                         preserve_punctuation=False)
    symbols = _vocabulary()
    return [WordPhones(word, split_ipa(ipa, symbols), word not in _FUNCTION_WORDS)
            for word, ipa in zip(cleaned, ipa_list)]
