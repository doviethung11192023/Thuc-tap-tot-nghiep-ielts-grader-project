"""Verification tests for the 25-vignette blind rater packet (Tasks 01 + 01b + 03b)."""
import copy
import json
import re
import sys
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path

import openpyxl
import pytest

EVAL_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = EVAL_DIR.parent / "backend"
for p in (EVAL_DIR, BACKEND_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from app.services.learner_journey.current_band_calculator import current_bands  # noqa: E402
from app.services.learner_journey.next_step_rules import JourneyInputs, build_next_step  # noqa: E402
from build_vignette_packet import build_all  # noqa: E402
from vignette_catalog_loader import load_vignette_catalog  # noqa: E402
from vignette_engine_adapters import run_b1_default  # noqa: E402
from vignette_excel_renderer import COLUMNS  # noqa: E402
from vignette_scenario_specs import NOW_ISO, SCENARIO_SPECS  # noqa: E402

FORBIDDEN_CI = [r"engine", r"next\s*step", r"roadmap", r"lộ\s*trình\s*cá\s*nhân",
                r"hệ\s*thống\s*đề\s*xuất", r"mặc\s*định", r"match_score", r"slot_label"]
LIST_NO_DIFF = [r"%", r"độ\s*khó", r"người\s*làm\s*đúng", r"\beasy\b", r"\bmedium\b", r"\bhard\b"]


@pytest.fixture(scope="module")
def built_dir(tmp_path_factory) -> Path:
    """Build packets solely inside pytest tmp directory without touching data/vignettes/."""
    d = tmp_path_factory.mktemp("vignettes_pkt")
    build_all(out_dir=d, report_path=None)
    return d


def _load_json(base: Path, name: str):
    return json.loads((base / name).read_text(encoding="utf-8"))


class _ClassTextExtractor(HTMLParser):
    def __init__(self, target_class: str):
        super().__init__()
        self.target, self.depth, self.chunks = target_class, 0, []

    def handle_starttag(self, tag, attrs):
        cls = dict(attrs).get("class", "")
        if self.depth > 0:
            self.depth += 1
        elif tag == "div" and self.target in cls.split():
            self.depth = 1

    def handle_endtag(self, tag):
        if self.depth > 0:
            self.depth -= 1

    def handle_data(self, data):
        if self.depth > 0:
            self.chunks.append(data)


def _extract_class_text(html_text: str, cls: str) -> str:
    parser = _ClassTextExtractor(cls)
    parser.feed(html_text)
    return "\n".join(parser.chunks)


def test_engine_a_fidelity_with_production(built_dir):
    """Engine A output in vignettes_full.json must match direct build_next_step() calls."""
    cat = load_vignette_catalog()
    by_id = {s["id"]: s for s in _load_json(built_dir, "vignettes_full.json")["scenarios"]}
    now = datetime.fromisoformat(NOW_ISO)
    for vid in ("V03", "V06", "V19"):
        s = by_id[vid]
        direct = build_next_step(JourneyInputs(
            goal=s["goal"], attempts=s["attempts"], now=now, catalog=cat["catalog_a"],
            lr_answers=s["lr_answers"], difficulty=cat["difficulty_map"],
            criterion_rows=s["criterion_rows"], writing_task_rows=s["writing_task_rows"], mock_pool=s["mock_pool"],
        ))
        assert s["raw_outputs"]["engine_a"] == direct


def test_current_bands_match_specs(built_dir):
    """Synthesized attempt histories must reproduce exact spec current bands."""
    spec_by_id = {s["id"]: s for s in SCENARIO_SPECS}
    for s in _load_json(built_dir, "vignettes_full.json")["scenarios"]:
        cb = current_bands(s["attempts"], s["goal"])
        for sk, cfg in spec_by_id[s["id"]]["skills"].items():
            assert cb[sk]["band"] == (None if cfg is None else cfg["band"])


def test_no_forbidden_leaks_in_html(built_dir):
    """Blind rater HTML packets must not contain method-leaking words."""
    for fname in ("rater_packet_round1.html", "rater_packet_round2.html"):
        text = (built_dir / fname).read_text(encoding="utf-8")
        for pat in FORBIDDEN_CI:
            assert not re.search(pat, text, flags=re.IGNORECASE), f"Forbidden '{pat}' in {fname}"
        assert not re.search(r"\bAI\b", text), f"Forbidden 'AI' in {fname}"


def test_valid_blinding_keys(built_dir):
    """Each scenario maps X/Y/Z 1-to-1 to the 3 methods and varies across V01-V20."""
    k1, k2 = _load_json(built_dir, "key_round1.json"), _load_json(built_dir, "key_round2.json")
    assert len(k1) == 25 and len(k2) == 5
    for row in k1 + k2:
        assert set(row["mapping"].keys()) == {"X", "Y", "Z"}
        assert set(row["mapping"].values()) == {"engine_a", "engine_b", "b1"}
    perms = {tuple(r["mapping"][l] for l in ("X", "Y", "Z")) for r in k1 if not r["is_practice"]}
    assert len(perms) > 1
    assert len({r["vignette_id"] for r in k2}) == 5


def test_reproducibility(tmp_path):
    """Running build_all() twice into tmp_path must produce byte-identical outputs."""
    d1, d2 = tmp_path / "r1", tmp_path / "r2"
    build_all(out_dir=d1, report_path=None)
    build_all(out_dir=d2, report_path=None)
    assert (d1 / "vignettes_full.json").read_text(encoding="utf-8") == (d2 / "vignettes_full.json").read_text(encoding="utf-8")
    assert (d1 / "key_round1.json").read_text(encoding="utf-8") == (d2 / "key_round1.json").read_text(encoding="utf-8")


def test_valid_published_tests(built_dir):
    """All suggested test_ids must belong to published tests with valid allowed_mode."""
    by_id = {t["id"]: t for t in load_vignette_catalog()["catalog_a"]}
    for s in _load_json(built_dir, "vignettes_full.json")["scenarios"]:
        for items in s["normalized_outputs"].values():
            for it in items:
                if it["kind"] == "mock_random":
                    assert it["test_id"] is None
                else:
                    assert it["test_id"] in by_id and by_id[it["test_id"]]["allowed_mode"] in ("practice", "both")


def test_b1_not_personalized(built_dir):
    """B1 must return identical suggestions when only goal/bands/weakness change."""
    cat = load_vignette_catalog()
    s_v03 = next(s for s in _load_json(built_dir, "vignettes_full.json")["scenarios"] if s["id"] == "V03")
    base_sc = {"attempts_asc": s_v03["attempts"], "goal": s_v03["goal"], "bands": s_v03["bands"]}
    alt_sc = copy.deepcopy(base_sc)
    alt_sc["goal"]["target_overall"] = 8.5
    alt_sc["bands"]["reading"]["band"] = 4.0
    assert run_b1_default(base_sc, cat) == run_b1_default(alt_sc, cat)


def test_b1_advances_with_history(built_dir):
    """Adding an attempt for B1's first suggestion must drop it from the next B1 list."""
    cat = load_vignette_catalog()
    s_v01 = next(s for s in _load_json(built_dir, "vignettes_full.json")["scenarios"] if s["id"] == "V01")
    before = run_b1_default({"attempts_asc": list(s_v01["attempts"])}, cat)
    first_id = before["suggestions"][0]["test"]["id"]
    new_att = {"id": "att-extra", "test_id": first_id, "skill": before["suggestions"][0]["skill"],
               "mode": "practice", "status": "scored", "submitted_at": "2026-12-17T10:00:00+07:00"}
    after = run_b1_default({"attempts_asc": list(s_v01["attempts"]) + [new_att]}, cat)
    after_ids = [x["test"]["id"] for x in after["suggestions"]]
    assert first_id not in after_ids and len(after_ids) == 3


def test_html_lists_have_no_difficulty_info(built_dir):
    """Recommendation lists block in HTML must not show percentages or difficulty words."""
    for fname in ("rater_packet_round1.html", "rater_packet_round2.html"):
        lists_txt = _extract_class_text((built_dir / fname).read_text(encoding="utf-8"), "lists")
        assert lists_txt.strip()
        for pat in LIST_NO_DIFF:
            assert not re.search(pat, lists_txt, flags=re.IGNORECASE), f"Difficulty leak '{pat}' in {fname}"


def test_scoresheets_six_criteria_and_round2_rows(built_dir):
    """Scoresheets must have 6 criterion columns (no difficulty) and exact row counts."""
    for fname, exp_rows in (("rater_scoresheet_round1.xlsx", 75), ("rater_scoresheet_round2.xlsx", 15)):
        ws = openpyxl.load_workbook(built_dir / fname).active
        headers = [ws.cell(row=1, column=c).value for c in range(1, ws.max_column + 1)]
        assert headers == COLUMNS and "difficulty" not in headers
        assert ws.max_row - 1 == exp_rows


def test_round2_instructions_text(built_dir):
    """Round 2 cover page must state 5 profiles and omit Round 1 training text."""
    guide_txt = _extract_class_text((built_dir / "rater_packet_round2.html").read_text(encoding="utf-8"), "guide")
    assert "5 hồ sơ" in guide_txt
    assert "25 hồ sơ" not in guide_txt and "luyện tập để quen" not in guide_txt
