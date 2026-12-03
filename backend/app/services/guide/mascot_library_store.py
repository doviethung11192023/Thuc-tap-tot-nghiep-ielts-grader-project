"""Custom & built-in Lottie Mascot Library Store (R2/local + strict schema/CSP validation)."""
import json
import re
import uuid
from collections import OrderedDict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import httpx

from app.core.domain_errors import InvalidRequestError
from app.db.supabase import db
from app.services.storage.r2_storage import r2_storage

MASCOTS_SETTING_KEY = "ai_mascots_library"
MAX_LOTTIE_BYTES = 512 * 1024
MAX_CUSTOM_MASCOTS = 20
_CUSTOM_ID_RE = re.compile(r"^custom_[a-f0-9]{8,16}$")
_ALLOWED_IMPORT_HOST_RE = re.compile(r"^(assets[a-z0-9-]*\.lottiefiles\.com|lottie\.host|cdn\.lottiefiles\.com)$", re.I)
_SVG_COORD_RE = re.compile(r"^-?\d+(?:\.\d+)?(?:%|px)?$")

BUILTIN_MASCOTS: Dict[str, Dict[str, Any]] = {
    "preset:robot": {
        "id": "preset:robot",
        "name": "MoonBot Robot (Gia sư AI)",
        "url": "/animations/ai-tutor-robot.json",
        "builtin": True,
        "size_kb": 48.5,
        "fps": 30,
        "layers": 18,
    },
    "preset:scifi_ai": {
        "id": "preset:scifi_ai",
        "name": "MoonGuide Sci-Fi AI (Robot quỹ đạo)",
        "url": "/animations/site-guide-scifi-ai.json",
        "builtin": True,
        "size_kb": 59.7,
        "fps": 30,
        "layers": 12,
    },
    "preset:holo_ai": {
        "id": "preset:holo_ai",
        "name": "MoonHolo AI (Trợ lý Hologram)",
        "url": "/animations/site-guide-holo-ai.json",
        "builtin": True,
        "size_kb": 98.6,
        "fps": 30,
        "layers": 9,
    },
    "preset:owl": {
        "id": "preset:owl",
        "name": "MoonOwl (Cú Thông Thái)",
        "url": "/animations/site-guide-owl.json",
        "builtin": True,
        "size_kb": 20.0,
        "fps": 30,
        "layers": 5,
    },
}

_BYTES_CACHE: "OrderedDict[str, bytes]" = OrderedDict()


def _has_string_expression(node: Any) -> bool:
    if isinstance(node, dict):
        x_val = node.get("x")
        if isinstance(x_val, str) and x_val.strip():
            # Lottie AI Studio exports SVG filter bounds using {"x": "-100%", "y": "-100%", "width": "300%", "height": "300%"}
            is_svg_bbox = "width" in node and "height" in node and _SVG_COORD_RE.match(x_val.strip())
            if not is_svg_bbox:
                return True
        return any(_has_string_expression(v) for v in node.values())
    if isinstance(node, list):
        return any(_has_string_expression(item) for item in node)
    return False


def validate_lottie_json(raw_bytes: bytes) -> Dict[str, Any]:
    """Validate pure-vector CSP-safe Lottie JSON (<= 512 KB, no JS expressions, no external URLs)."""
    if not raw_bytes:
        raise InvalidRequestError("File Lottie JSON rỗng.")
    if len(raw_bytes) > MAX_LOTTIE_BYTES:
        raise InvalidRequestError("File Lottie JSON vượt quá giới hạn 512 KB.")
    try:
        data = json.loads(raw_bytes.decode("utf-8"))
    except Exception:
        raise InvalidRequestError("File không phải định dạng JSON UTF-8 hợp lệ.")
    if not isinstance(data, dict):
        raise InvalidRequestError("Cấu trúc Lottie JSON không hợp lệ.")
    for req in ("v", "fr", "ip", "op", "w", "h", "layers"):
        if req not in data:
            raise InvalidRequestError(f"Thiếu trường bắt buộc '{req}' trong Lottie JSON.")
    layers = data.get("layers")
    if not isinstance(layers, list) or len(layers) == 0:
        raise InvalidRequestError("Lottie JSON không có layer hoạt ảnh.")
    if _has_string_expression(data):
        raise InvalidRequestError("File có chứa Lottie JS Expression nên không tương thích CSP/lottie_light. Hãy chọn file vector thuần.")
    for asset in (data.get("assets") or []):
        if isinstance(asset, dict):
            u = str(asset.get("u") or "").strip().lower()
            p = str(asset.get("p") or "").strip().lower()
            if u.startswith(("http://", "https://")) or p.startswith(("http://", "https://", "data:text/html")):
                raise InvalidRequestError("Không hỗ trợ Lottie chứa ảnh/script trỏ tới URL bên ngoài.")
    return {
        "size_kb": round(len(raw_bytes) / 1024.0, 1),
        "fps": round(float(data.get("fr") or 30), 1),
        "layers": len(layers),
    }


def _read_custom_registry() -> List[Dict[str, Any]]:
    try:
        rows = db().table("system_settings").select("value").eq("key", MASCOTS_SETTING_KEY).limit(1).execute().data or []
        val = rows[0].get("value") if rows else None
        return [x for x in val if isinstance(x, dict)] if isinstance(val, list) else []
    except Exception:
        return []


def _write_custom_registry(items: List[Dict[str, Any]], user_id: str) -> None:
    payload = {
        "key": MASCOTS_SETTING_KEY,
        "value": items,
        "updated_by": user_id,
        "admin_role": "admin",
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    db().table("system_settings").upsert(payload, on_conflict="key").execute()


def list_all_mascots() -> List[Dict[str, Any]]:
    customs = [{**item, "builtin": False, "url": f"/api/v1/guide/mascots/{item['id']}.json"} for item in _read_custom_registry()]
    return list(BUILTIN_MASCOTS.values()) + customs


def resolve_mascot_url(mascot_id: Optional[str], default_preset: str = "preset:scifi_ai") -> str:
    mid = str(mascot_id or "").strip() or default_preset
    if mid in BUILTIN_MASCOTS:
        return BUILTIN_MASCOTS[mid]["url"]
    if _CUSTOM_ID_RE.match(mid):
        if any(c.get("id") == mid for c in _read_custom_registry()):
            return f"/api/v1/guide/mascots/{mid}.json"
    return BUILTIN_MASCOTS[default_preset]["url"]


def import_mascot_bytes(user_id: str, name: str, raw_bytes: bytes) -> Dict[str, Any]:
    clean_name = re.sub(r"[<>\"'`]", "", (name or "").strip())[:60]
    if len(clean_name) < 2:
        raise InvalidRequestError("Tên nhân vật cần ít nhất 2 ký tự.")
    registry = _read_custom_registry()
    if len(registry) >= MAX_CUSTOM_MASCOTS:
        raise InvalidRequestError(f"Đã đạt giới hạn tối đa {MAX_CUSTOM_MASCOTS} nhân vật tùy chỉnh. Hãy xóa bớt trước khi thêm mới.")
    meta = validate_lottie_json(raw_bytes)
    mascot_id = f"custom_{uuid.uuid4().hex[:12]}"
    storage_key = f"mascots/{mascot_id}.json"
    r2_storage.upload_file(raw_bytes, storage_key, content_type="application/json")
    entry = {
        "id": mascot_id,
        "name": clean_name,
        "storage_key": storage_key,
        "size_kb": meta["size_kb"],
        "fps": meta["fps"],
        "layers": meta["layers"],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    registry.append(entry)
    _write_custom_registry(registry, user_id)
    _BYTES_CACHE[mascot_id] = raw_bytes
    if len(_BYTES_CACHE) > 24:
        _BYTES_CACHE.popitem(last=False)
    return {**entry, "builtin": False, "url": f"/api/v1/guide/mascots/{mascot_id}.json"}


async def import_mascot_url(user_id: str, name: str, url: str) -> Dict[str, Any]:
    clean_url = (url or "").strip()
    parsed = urlparse(clean_url)
    host = (parsed.hostname or "").lower().rstrip(".")
    if not clean_url or parsed.scheme != "https" or not _ALLOWED_IMPORT_HOST_RE.match(host):
        raise InvalidRequestError("URL import chỉ chấp nhận HTTPS từ assets*.lottiefiles.com hoặc lottie.host.")
    chunks: List[bytes] = []
    total = 0
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=False) as client:
            async with client.stream("GET", clean_url) as resp:
                if resp.status_code != 200:
                    raise InvalidRequestError(f"Không tải được file từ URL (HTTP {resp.status_code}).")
                async for part in resp.aiter_bytes():
                    total += len(part)
                    if total > MAX_LOTTIE_BYTES:
                        raise InvalidRequestError("File tải về vượt quá giới hạn 512 KB.")
                    chunks.append(part)
    except InvalidRequestError:
        raise
    except Exception:
        raise InvalidRequestError("Không thể tải file Lottie JSON từ URL đã nhập.")
    return import_mascot_bytes(user_id, name, b"".join(chunks))


def load_mascot_bytes(mascot_id: str) -> Optional[bytes]:
    if not _CUSTOM_ID_RE.match(mascot_id):
        return None
    cached = _BYTES_CACHE.get(mascot_id)
    if cached is not None:
        _BYTES_CACHE.move_to_end(mascot_id)
        return cached
    raw = r2_storage.read_file_bytes(f"mascots/{mascot_id}.json")
    if raw is not None:
        _BYTES_CACHE[mascot_id] = raw
        if len(_BYTES_CACHE) > 24:
            _BYTES_CACHE.popitem(last=False)
    return raw


def delete_custom_mascot(user_id: str, mascot_id: str, in_use_ids: set[str]) -> bool:
    if not _CUSTOM_ID_RE.match(mascot_id):
        raise InvalidRequestError("Không thể xóa nhân vật mặc định của hệ thống.")
    if mascot_id in in_use_ids:
        raise InvalidRequestError("Nhân vật này đang được chọn cho MoonBot Gia sư hoặc MoonGuide Hướng dẫn.")
    registry = _read_custom_registry()
    next_reg = [item for item in registry if item.get("id") != mascot_id]
    if len(next_reg) == len(registry):
        return False
    _write_custom_registry(next_reg, user_id)
    r2_storage.delete_file(f"mascots/{mascot_id}.json")
    _BYTES_CACHE.pop(mascot_id, None)
    return True
