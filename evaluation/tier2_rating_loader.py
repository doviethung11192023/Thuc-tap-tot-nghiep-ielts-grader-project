"""Load, validate, and decode blinded Tier 2 rater Excel scoresheets.

Reads openpyxl scoresheets + key_round*.json without modifying or imputing missing
values; raises ValueError listing exact (scenario, column) defects on invalid input.
"""
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Optional

from openpyxl import load_workbook

CRITERIA = ("relevance", "personalization", "progression", "completeness", "feasibility", "goal_alignment")
REQUIRED_COLS = ("scenario_no", "label", *CRITERIA, "best_in_scenario", "note")
METHODS = ("engine_a", "engine_b", "b1")


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest of a file for audit metadata."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _parse_score(val: Any) -> Optional[int]:
    if isinstance(val, bool) or val is None:
        return None
    if isinstance(val, int) and 1 <= val <= 5:
        return val
    if isinstance(val, float) and val.is_integer() and 1 <= int(val) <= 5:
        return int(val)
    return None


def _parse_scenario_no(val: Any) -> Optional[int]:
    if isinstance(val, bool) or val is None:
        return None
    if isinstance(val, int):
        return val
    if isinstance(val, float) and val.is_integer():
        return int(val)
    return None


def _load_intent_map(vignettes_full_path: Optional[Path]) -> tuple[dict[str, str], dict[str, bool]]:
    if not vignettes_full_path or not vignettes_full_path.exists():
        return {}, {}
    data = json.loads(vignettes_full_path.read_text(encoding="utf-8"))
    intents = {s["id"]: s.get("intent", "") for s in data.get("scenarios", [])}
    prac = {s["id"]: bool(s.get("is_practice", False)) for s in data.get("scenarios", [])}
    return intents, prac


def load_and_validate_round(
    xlsx_path: Path,
    key_path: Path,
    vignettes_full_path: Optional[Path] = None,
    filter_practice: bool = True,
) -> dict[str, Any]:
    """Read scoresheet + key JSON, validate all 6 criteria & best choice, and decode labels."""
    wb = load_workbook(xlsx_path, data_only=True)
    ws = wb.active
    raw_rows = list(ws.iter_rows(values_only=True))
    if not raw_rows:
        raise ValueError(f"{xlsx_path.name}: File rỗng, thiếu dòng tiêu đề.")

    headers = [str(c).strip() if c is not None else "" for c in raw_rows[0]]
    col_idx = {h: i for i, h in enumerate(headers) if h}
    missing_cols = [c for c in REQUIRED_COLS if c not in col_idx]
    if missing_cols:
        raise ValueError(f"{xlsx_path.name}: Thiếu cột bắt buộc: {', '.join(missing_cols)}")

    key_list = json.loads(key_path.read_text(encoding="utf-8"))
    intents, prac_map = _load_intent_map(vignettes_full_path)
    key_by_no = {int(k["scenario_no"]): k for k in key_list}

    grouped: dict[int, dict[str, dict[str, Any]]] = defaultdict(dict)
    errors: list[str] = []
    for excel_row, vals in enumerate(raw_rows[1:], start=2):
        if all(v is None or str(v).strip() == "" for v in vals):
            continue
        sno = _parse_scenario_no(vals[col_idx["scenario_no"]])
        lbl = str(vals[col_idx["label"]] or "").strip().upper()
        if sno is None or sno not in key_by_no:
            errors.append(f"Dòng {excel_row}: scenario_no='{vals[col_idx['scenario_no']]}' không hợp lệ")
            continue
        if lbl in grouped[sno]:
            errors.append(f"Kịch bản {sno}, cột label: trùng nhãn '{lbl}'")
            continue
        grouped[sno][lbl] = {c: vals[col_idx[c]] for c in REQUIRED_COLS}

    rows_out: list[dict[str, Any]] = []
    scenarios_out: list[dict[str, Any]] = []
    for sno in sorted(key_by_no):
        kinfo = key_by_no[sno]
        vid = kinfo["vignette_id"]
        is_prac = bool(kinfo.get("is_practice", prac_map.get(vid, False)))
        if filter_practice and is_prac:
            continue
        lbl_rows = grouped.get(sno, {})
        if set(lbl_rows.keys()) != {"X", "Y", "Z"}:
            missing_lbls = sorted({"X", "Y", "Z"} - set(lbl_rows.keys()))
            errors.append(f"Kịch bản {sno} ({vid}): thiếu hoặc sai nhãn {missing_lbls} ở cột label")
            continue

        best_vals = []
        for lbl in ("X", "Y", "Z"):
            raw_best = lbl_rows[lbl].get("best_in_scenario")
            if raw_best is not None and str(raw_best).strip() != "":
                best_vals.append(str(raw_best).strip().upper())
        if len(best_vals) != 1 or best_vals[0] not in {"X", "Y", "Z"}:
            errors.append(f"Kịch bản {sno} ({vid}), cột best_in_scenario: phải có đúng 1 giá trị trong {{X,Y,Z}}, hiện có {best_vals}")
            best_lbl = None
        else:
            best_lbl = best_vals[0]

        sc_notes = []
        by_method: dict[str, Any] = {}
        sc_valid = True
        for lbl in ("X", "Y", "Z"):
            r = lbl_rows[lbl]
            scores: dict[str, int] = {}
            for crit in CRITERIA:
                parsed = _parse_score(r.get(crit))
                if parsed is None:
                    errors.append(f"Kịch bản {sno} ({vid}, nhãn {lbl}), cột {crit}: giá trị '{r.get(crit)}' không phải số nguyên 1–5")
                    sc_valid = False
                else:
                    scores[crit] = parsed
            note_txt = str(r.get("note") or "").strip()
            if note_txt:
                sc_notes.append(note_txt)
            if sc_valid and len(scores) == len(CRITERIA) and best_lbl is not None:
                method = kinfo["mapping"][lbl]
                comp = round(sum(scores.values()) / len(CRITERIA), 6)
                by_method[method] = {"scores": scores, "composite": comp, "label": lbl}
                rows_out.append({
                    "scenario_no": sno, "vignette_id": vid, "intent": intents.get(vid, ""),
                    "label": lbl, "method": method, "scores": scores, "composite": comp,
                    "best_method": kinfo["mapping"][best_lbl], "note": note_txt,
                })

        if sc_valid and best_lbl is not None and len(by_method) == 3:
            scenarios_out.append({
                "scenario_no": sno, "vignette_id": vid, "intent": intents.get(vid, ""),
                "best_method": kinfo["mapping"][best_lbl], "note": " | ".join(sc_notes),
                "by_method": by_method,
            })

    if errors:
        raise ValueError(f"Dữ liệu chấm không hợp lệ ({xlsx_path.name}):\n- " + "\n- ".join(errors))
    return {"sha256": sha256_file(xlsx_path), "rows": rows_out, "scenarios": scenarios_out}
