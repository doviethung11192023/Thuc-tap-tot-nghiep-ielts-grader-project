#!/usr/bin/env python3
"""Deep analyzer for MoonLab IELTS moonlab.live.har and route-health.json."""
from __future__ import annotations

import json
import math
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
HAR_PATH = ROOT / "loadtest" / "har" / "moonlab.live.har"
HEALTH_PATH = ROOT / "tools" / "network-har-audit" / "results" / "route-health.json"
LIGHTHOUSE_PATH = ROOT / "tools" / "lighthouse-audit" / "results" / "full-261205" / "summary.json"
CATALOG_OUT = ROOT / "loadtest" / "har" / "api-catalog.json"
ANALYSIS_OUT = ROOT / "tools" / "network-har-audit" / "results" / "har-analysis.json"

UUID_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I)
NUM_SEG_RE = re.compile(r"/\d+(?=/|$)")


def normalize_api_path(url: str) -> tuple[str, str]:
    parsed = urlparse(url)
    path = UUID_RE.sub("{id}", parsed.path)
    path = NUM_SEG_RE.sub("/{id}", path)
    return f"{parsed.scheme}://{parsed.netloc}", path


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    idx = min(len(s) - 1, max(0, math.ceil((p / 100.0) * len(s)) - 1))
    return round(s[idx], 2)


def detect_role(pageref: str | None) -> str:
    if not pageref:
        return "unknown"
    return pageref.split("__", 1)[0] if "__" in pageref else "unknown"


def main() -> None:
    if not HAR_PATH.exists():
        raise FileNotFoundError(f"HAR not found: {HAR_PATH}")

    har = json.loads(HAR_PATH.read_text(encoding="utf-8"))
    entries = har.get("log", {}).get("entries", [])

    api_groups: dict[tuple[str, str, str, str], dict] = {}
    asset_stats = defaultdict(lambda: {"count": 0, "total_bytes": 0, "no_cache": 0})
    errors: list[dict] = []
    slow_requests: list[dict] = []
    large_payloads: list[dict] = []
    missing_cache_apis: list[dict] = []
    page_api_counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))

    for e in entries:
        req = e.get("request", {})
        res = e.get("response", {})
        url = req.get("url", "")
        method = req.get("method", "GET")
        status = int(res.get("status") or 0)
        time_ms = float(e.get("time") or 0.0)
        content = res.get("content") or {}
        body_size = int(res.get("bodySize") if (res.get("bodySize") or -1) > 0 else content.get("size") or 0)
        mime = (content.get("mimeType") or "").split(";")[0].strip().lower()
        role = detect_role(e.get("pageref"))
        origin, norm_path = normalize_api_path(url)
        res_headers = {h["name"].lower(): h["value"] for h in res.get("headers", []) if "name" in h}
        cache_ctrl = res_headers.get("cache-control", "")
        content_enc = res_headers.get("content-encoding", "")

        is_api = "/api/" in norm_path or "supabase.co" in origin
        if status >= 400 or status == 0:
            errors.append({
                "role": role,
                "method": method,
                "url": url,
                "norm_path": norm_path,
                "status": status,
                "time_ms": round(time_ms, 1),
            })

        if time_ms >= 500:
            slow_requests.append({
                "role": role,
                "method": method,
                "url": url,
                "norm_path": norm_path,
                "status": status,
                "time_ms": round(time_ms, 1),
                "size_kb": round(body_size / 1024, 1),
            })

        if body_size >= 100 * 1024:
            large_payloads.append({
                "role": role,
                "url": url,
                "mime": mime,
                "size_kb": round(body_size / 1024, 1),
                "encoding": content_enc or "none",
            })

        if is_api:
            key = (role, method, origin, norm_path)
            grp = api_groups.setdefault(key, {
                "role": role,
                "method": method,
                "origin": origin,
                "path": norm_path,
                "count": 0,
                "errors": 0,
                "statuses": defaultdict(int),
                "latencies": [],
                "sizes": [],
                "cache_headers": set(),
                "sample_urls": [],
            })
            grp["count"] += 1
            if status >= 400 or status == 0:
                grp["errors"] += 1
            grp["statuses"][str(status)] += 1
            grp["latencies"].append(time_ms)
            grp["sizes"].append(body_size)
            if cache_ctrl:
                grp["cache_headers"].add(cache_ctrl)
            if len(grp["sample_urls"]) < 2 and url not in grp["sample_urls"]:
                grp["sample_urls"].append(url)

            if e.get("pageref"):
                page_api_counts[e["pageref"]][f"{method} {url}"] += 1
            if method == "GET" and status == 200 and not cache_ctrl:
                missing_cache_apis.append({"role": role, "path": norm_path, "origin": origin})
        else:
            bucket = "font" if "font" in mime or ".woff" in url else (
                "js" if "javascript" in mime or url.endswith(".js") else (
                    "css" if "css" in mime else (
                        "image" if mime.startswith("image/") else (
                            "audio" if mime.startswith("audio/") else "other"
                        )
                    )
                )
            )
            asset_stats[bucket]["count"] += 1
            asset_stats[bucket]["total_bytes"] += max(0, body_size)
            if not cache_ctrl:
                asset_stats[bucket]["no_cache"] += 1

    api_catalog = []
    for grp in api_groups.values():
        lats = grp["latencies"]
        sizes = grp["sizes"]
        api_catalog.append({
            "role": grp["role"],
            "method": grp["method"],
            "origin": grp["origin"],
            "path": grp["path"],
            "count": grp["count"],
            "errors": grp["errors"],
            "statuses": dict(grp["statuses"]),
            "avg_ms": round(sum(lats) / len(lats), 1),
            "p95_ms": percentile(lats, 95),
            "max_ms": round(max(lats), 1),
            "avg_kb": round((sum(sizes) / len(sizes)) / 1024, 2),
            "cache_headers": sorted(grp["cache_headers"]),
            "sample_urls": grp["sample_urls"],
        })
    api_catalog.sort(key=lambda x: (-x["p95_ms"], -x["count"]))

    duplicate_page_calls = []
    for pref, calls in page_api_counts.items():
        for sig, cnt in calls.items():
            if cnt > 1:
                duplicate_page_calls.append({"pageref": pref, "call": sig, "count": cnt})

    health = json.loads(HEALTH_PATH.read_text(encoding="utf-8")) if HEALTH_PATH.exists() else {"routes": []}
    lighthouse = json.loads(LIGHTHOUSE_PATH.read_text(encoding="utf-8")) if LIGHTHOUSE_PATH.exists() else {}

    CATALOG_OUT.parent.mkdir(parents=True, exist_ok=True)
    CATALOG_OUT.write_text(json.dumps({
        "generated_from": str(HAR_PATH.relative_to(ROOT)),
        "total_har_entries": len(entries),
        "unique_api_endpoints": len(api_catalog),
        "recommended_weights": {"student": 0.72, "public": 0.13, "expert": 0.08, "admin": 0.07},
        "endpoints": api_catalog,
    }, indent=2), encoding="utf-8")

    analysis = {
        "summary": {
            "total_har_entries": len(entries),
            "total_pages": len(har.get("log", {}).get("pages", [])),
            "unique_api_endpoints": len(api_catalog),
            "error_count": len(errors),
            "slow_request_count": len(slow_requests),
            "large_payload_count": len(large_payloads),
            "duplicate_page_call_count": len(duplicate_page_calls),
            "routes_audited": len(health.get("routes", [])),
            "lighthouse_available": bool(lighthouse),
        },
        "asset_breakdown": dict(asset_stats),
        "errors": errors,
        "slow_requests": sorted(slow_requests, key=lambda x: -x["time_ms"])[:40],
        "large_payloads": sorted(large_payloads, key=lambda x: -x["size_kb"])[:30],
        "duplicate_page_calls": sorted(duplicate_page_calls, key=lambda x: -x["count"])[:40],
        "missing_cache_apis_count": len(missing_cache_apis),
    }
    ANALYSIS_OUT.parent.mkdir(parents=True, exist_ok=True)
    ANALYSIS_OUT.write_text(json.dumps(analysis, indent=2), encoding="utf-8")
    print(f"Wrote {CATALOG_OUT} ({len(api_catalog)} unique endpoints) and {ANALYSIS_OUT}")
    print(json.dumps(analysis["summary"], indent=2))


if __name__ == "__main__":
    main()
