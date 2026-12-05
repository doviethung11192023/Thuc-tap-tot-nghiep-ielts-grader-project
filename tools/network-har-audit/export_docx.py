#!/usr/bin/env python3
"""Convert Markdown summary report to cleanly formatted Times New Roman A4 Word (.docx)."""
from __future__ import annotations

import re
import sys
from pathlib import Path
from docx import Document
from docx.shared import Cm, Pt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from docx_styles import (
    ACCENT_HEX,
    MUTED_RGB,
    TEXT_RGB,
    add_bottom_divider,
    add_formatted_runs,
    add_styled_table,
    apply_tnr_font,
    configure_document,
    set_paragraph_box,
)

ROOT = Path(__file__).resolve().parents[2]
SRC_MD = ROOT / "docs" / "tong-hop-kiem-thu-hieu-nang-va-k6-moonlab.md"
OUT_DOCX = ROOT / "docs" / "tong-hop-kiem-thu-hieu-nang-va-k6-moonlab.docx"

SEP_ROW_RE = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?\s*$")
NUM_ITEM_RE = re.compile(r"^(\d+)\.\s+(.*)$")


def parse_table_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [c.strip() for c in stripped.split("|")]


def add_heading_line(doc: Document, level: int, text: str) -> None:
    h = doc.add_heading("", level=level)
    sizes = {1: 17.5, 2: 14.0, 3: 12.5}
    add_formatted_runs(h, text, base_size=sizes.get(level, 12.0), base_bold=True)
    for r in h.runs:
        apply_tnr_font(r, size_pt=sizes.get(level, 12.0), bold=True)
        r.font.color.rgb = doc.styles[f"Heading {level}"].font.color.rgb
    if level == 1:
        add_bottom_divider(h)


def convert_markdown_to_docx(md_path: Path, docx_path: Path) -> None:
    lines = md_path.read_text(encoding="utf-8").splitlines()
    doc = Document()
    configure_document(doc)

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        if stripped == "---":
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(6)
            add_bottom_divider(p, color_hex="CBD5E1", size="6")
            i += 1
            continue

        # Fenced code / prompt block
        if stripped.startswith("```"):
            i += 1
            code_lines = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.4)
            p.paragraph_format.right_indent = Cm(0.4)
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.15
            set_paragraph_box(p, fill_hex="F3F4F6", full_border_hex="CBD5E1")
            r = p.add_run("\n".join(code_lines))
            apply_tnr_font(r, size_pt=10.0, color=TEXT_RGB)
            continue

        # Headings (#, ##, ###)
        hm = re.match(r"^(#{1,3})\s+(.*)$", stripped)
        if hm:
            add_heading_line(doc, len(hm.group(1)), hm.group(2).strip())
            i += 1
            continue

        # Blockquote callout
        if stripped.startswith(">"):
            quote_parts = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                q = lines[i].strip().lstrip(">").strip()
                if q:
                    quote_parts.append(q)
                i += 1
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.4)
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(6)
            set_paragraph_box(p, fill_hex="FDF2F2", border_left_hex=ACCENT_HEX)
            for idx, qp in enumerate(quote_parts):
                if idx > 0:
                    p.add_run().add_break()
                add_formatted_runs(p, qp, base_size=11.0, base_color=TEXT_RGB)
            continue

        # Markdown Table
        if "|" in stripped and i + 1 < len(lines) and SEP_ROW_RE.match(lines[i + 1]):
            table_rows = [parse_table_row(lines[i])]
            i += 2
            while i < len(lines) and "|" in lines[i] and lines[i].strip():
                table_rows.append(parse_table_row(lines[i]))
                i += 1
            add_styled_table(doc, table_rows)
            continue

        # Bullet list (top-level or nested)
        bm = re.match(r"^(\s*)[-*]\s+(.*)$", line)
        if bm:
            indent_lvl = len(bm.group(1)) // 2
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.75 + indent_lvl * 0.55)
            p.paragraph_format.first_line_indent = Cm(-0.35)
            p.paragraph_format.space_after = Pt(3)
            bullet_char = "•  " if indent_lvl == 0 else "◦  "
            br = p.add_run(bullet_char)
            apply_tnr_font(br, size_pt=12.0, bold=True, color=TEXT_RGB)
            add_formatted_runs(p, bm.group(2).strip(), base_size=12.0, base_color=TEXT_RGB)
            i += 1
            continue

        # Numbered list
        nm = NUM_ITEM_RE.match(stripped)
        if nm:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.75)
            p.paragraph_format.first_line_indent = Cm(-0.45)
            p.paragraph_format.space_after = Pt(3)
            nr = p.add_run(f"{nm.group(1)}. ")
            apply_tnr_font(nr, size_pt=12.0, bold=True, color=TEXT_RGB)
            add_formatted_runs(p, nm.group(2).strip(), base_size=12.0, base_color=TEXT_RGB)
            i += 1
            continue

        # Regular paragraph (including italic note lines)
        p = doc.add_paragraph()
        is_note = stripped.startswith("*(") and stripped.endswith(")*")
        add_formatted_runs(p, stripped, base_size=11.0 if is_note else 12.0,
                           base_color=MUTED_RGB if is_note else TEXT_RGB)
        i += 1

    docx_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(docx_path))
    print(f"Saved Word document: {docx_path} ({docx_path.stat().st_size} bytes)")


if __name__ == "__main__":
    convert_markdown_to_docx(SRC_MD, OUT_DOCX)
