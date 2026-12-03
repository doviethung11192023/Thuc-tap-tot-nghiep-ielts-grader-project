"""Tests for Lottie mascot validation, R2/local import/delete & Site Guide admin config."""
import json
from unittest.mock import MagicMock
import pytest

from app.core.domain_errors import InvalidRequestError
from app.services.guide import guide_config_store as gcs
from app.services.guide import mascot_library_store as mls

VALID_LOTTIE = {
    "v": "5.9.0",
    "fr": 30,
    "ip": 0,
    "op": 60,
    "w": 500,
    "h": 500,
    "layers": [
        {
            "ty": 4,
            "nm": "Shape",
            "ks": {"o": {"a": 1, "k": [{"t": 0, "s": [0], "o": {"x": [0.4], "y": [0.0]}}]}},
        }
    ],
    "assets": [],
}


def test_validate_lottie_allows_bezier_x_and_rejects_js_expressions():
    meta = mls.validate_lottie_json(json.dumps(VALID_LOTTIE).encode("utf-8"))
    assert meta["layers"] == 1
    assert meta["fps"] == 30.0

    with_svg_filter = json.loads(json.dumps(VALID_LOTTIE))
    with_svg_filter["meta"] = {"filterSize": {"x": "-4.4%", "y": "-4.4%", "width": "108.8%", "height": "108.8%"}}
    with_svg_filter["layers"][0]["ef"] = [{"ty": 29, "fs": {"x": "-100%", "y": "-100%", "width": "300%", "height": "300%"}}]
    assert mls.validate_lottie_json(json.dumps(with_svg_filter).encode("utf-8"))["layers"] == 1

    with_expr = json.loads(json.dumps(VALID_LOTTIE))
    with_expr["layers"][0]["ks"]["o"]["x"] = "var $bm_rt = time * 10;"
    with pytest.raises(InvalidRequestError, match="Expression"):
        mls.validate_lottie_json(json.dumps(with_expr).encode("utf-8"))

    with_ext_url = json.loads(json.dumps(VALID_LOTTIE))
    with_ext_url["assets"] = [{"id": "img0", "u": "https://evil.example/", "p": "a.png"}]
    with pytest.raises(InvalidRequestError, match="URL"):
        mls.validate_lottie_json(json.dumps(with_ext_url).encode("utf-8"))

    with pytest.raises(InvalidRequestError, match="512 KB"):
        mls.validate_lottie_json(b"x" * (mls.MAX_LOTTIE_BYTES + 1))


@pytest.mark.asyncio
async def test_import_url_blocks_ssrf_and_untrusted_hosts():
    with pytest.raises(InvalidRequestError):
        await mls.import_mascot_url("admin-1", "BadHost", "https://evil.example.com/test.json")
    with pytest.raises(InvalidRequestError):
        await mls.import_mascot_url("admin-1", "Loopback", "http://127.0.0.1:8000/test.json")


def test_import_and_delete_custom_mascot_enforces_in_use_guard(monkeypatch, tmp_path):
    stored_registry = []
    monkeypatch.setattr(mls, "_read_custom_registry", lambda: list(stored_registry))
    monkeypatch.setattr(mls, "_write_custom_registry", lambda items, _uid: stored_registry.__setitem__(slice(None), items))

    monkeypatch.setattr(mls.r2_storage, "local_fallback_dir", tmp_path)
    monkeypatch.setattr(mls.r2_storage, "account_id", "")
    monkeypatch.setattr(mls.r2_storage, "access_key", "")
    monkeypatch.setattr(mls.r2_storage, "secret_key", "")
    monkeypatch.setattr(mls.r2_storage, "bucket_name", "")

    created = mls.import_mascot_bytes("admin-1", "CyberDroid <b>X</b>", json.dumps(VALID_LOTTIE).encode("utf-8"))
    assert created["id"].startswith("custom_")
    assert "<" not in created["name"]
    assert mls.load_mascot_bytes(created["id"]) is not None

    with pytest.raises(InvalidRequestError, match="đang được chọn"):
        mls.delete_custom_mascot("admin-1", created["id"], {created["id"]})

    assert mls.delete_custom_mascot("admin-1", created["id"], set()) is True
    assert mls.load_mascot_bytes(created["id"]) is None


def test_guide_config_validation_and_public_projection(monkeypatch):
    monkeypatch.setattr(gcs, "list_all_mascots", lambda: list(mls.BUILTIN_MASCOTS.values()))
    cfg = gcs.validate_guide_config({
        "enabled": True,
        "enabled_roles": ["student", "invalid"],
        "bot_name": "MoonGuide Pro",
        "mascot_id": "preset:owl",
        "hourly_quota": 500,
    })
    assert cfg["enabled_roles"] == ["student"]
    assert cfg["hourly_quota"] == 200
    assert cfg["mascot_id"] == "preset:owl"

    pub = gcs.extract_public_guide_config(cfg)
    assert pub["mascot_url"] == "/animations/site-guide-owl.json"
    assert "custom_system_instructions" not in pub


def test_write_custom_registry_matches_system_settings_columns(monkeypatch):
    captured = {}

    class _Chain:
        def upsert(self, payload, on_conflict=None):
            captured["payload"] = payload
            captured["on_conflict"] = on_conflict
            return self

        def execute(self):
            return MagicMock(data=[captured["payload"]])

    class _Db:
        def table(self, name):
            captured["table"] = name
            return _Chain()

    monkeypatch.setattr(mls, "db", lambda: _Db())
    mls._write_custom_registry([], "00000000-0000-0000-0000-000000000001")
    assert captured["table"] == "system_settings"
    assert "description" not in captured["payload"]
    assert captured["payload"]["admin_role"] == "admin"
    assert captured["payload"]["updated_by"] == "00000000-0000-0000-0000-000000000001"
