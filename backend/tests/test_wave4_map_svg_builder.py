"""Regression tests for Listening map SVG XML validity and escaping."""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from wave4_map_svg_builder import build_all_listening_map_svgs  # noqa: E402


def test_all_listening_map_svgs_are_valid_xml() -> None:
    """Every generated SVG map must parse without XML syntax errors."""
    maps = build_all_listening_map_svgs()
    assert len(maps) == 4
    for gid, svg_bytes in maps.items():
        root = ET.fromstring(svg_bytes)
        assert root.tag.endswith("svg"), f"Invalid root tag for {gid}: {root.tag}"


def test_test9_resort_map_escapes_ampersand() -> None:
    """Test 9 Listening Sec 2 label containing '&' must be escaped as '&amp;'."""
    maps = build_all_listening_map_svgs()
    svg_text = maps["34755b41-9b03-42e3-a664-7f2d771471f0"].decode("utf-8")
    assert "Slides &amp; Diving (Centre)" in svg_text
    assert "Slides & Diving" not in svg_text
