"""OpenXML styling helpers for clean Times New Roman A4 Word (.docx) export."""
from __future__ import annotations

import re
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

FONT_NAME = "Times New Roman"
ACCENT_HEX = "8B1E1E"
ACCENT_RGB = RGBColor(0x8B, 0x1E, 0x1E)
TEXT_RGB = RGBColor(0x1E, 0x29, 0x3B)
MUTED_RGB = RGBColor(0x47, 0x55, 0x69)
LINK_RGB = RGBColor(0x1D, 0x4E, 0xD8)
CONTENT_WIDTH_CM = 16.5


def apply_tnr_font(target, size_pt: float | None = None, bold: bool | None = None,
                   italic: bool | None = None, color: RGBColor | None = None) -> None:
    """Force Times New Roman across all 4 OpenXML font slots to prevent Vietnamese font glitches."""
    font = target.font
    font.name = FONT_NAME
    if size_pt is not None:
        font.size = Pt(size_pt)
    if bold is not None:
        font.bold = bold
    if italic is not None:
        font.italic = italic
    if color is not None:
        font.color.rgb = color
    rPr = target._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for slot in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(slot), FONT_NAME)


def configure_document(doc) -> None:
    """Configure A4 page, margins, base styles, and running header/footer with page numbers."""
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.0)
    sec.bottom_margin = Cm(2.0)
    sec.left_margin = Cm(2.5)
    sec.right_margin = Cm(2.0)
    sec.different_first_page_header_footer = False

    normal = doc.styles["Normal"]
    apply_tnr_font(normal, size_pt=12, color=TEXT_RGB)
    normal.paragraph_format.line_spacing = 1.25
    normal.paragraph_format.space_after = Pt(5)

    for lvl, sz, sb, sa in [(1, 18, 8, 8), (2, 14, 14, 5), (3, 12.5, 10, 4)]:
        st = doc.styles[f"Heading {lvl}"]
        apply_tnr_font(st, size_pt=sz, bold=True, color=ACCENT_RGB)
        st.paragraph_format.space_before = Pt(sb)
        st.paragraph_format.space_after = Pt(sa)
        st.paragraph_format.keep_with_next = True

    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hr = hp.add_run("MoonLab IELTS — Báo cáo Kiểm thử Toàn Hệ thống, HAR & Grafana k6")
    apply_tnr_font(hr, size_pt=9.5, italic=True, color=MUTED_RGB)

    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for text, fld in [("Trang ", None), ("", "PAGE"), (" / ", None), ("", "NUMPAGES")]:
        if fld:
            add_field_run(fp, fld)
        else:
            r = fp.add_run(text)
            apply_tnr_font(r, size_pt=9.5, color=MUTED_RGB)


def add_field_run(paragraph, field_name: str) -> None:
    r = paragraph.add_run()
    apply_tnr_font(r, size_pt=9.5, color=MUTED_RGB)
    for tag, val in [("begin", None), ("instr", f" {field_name} "), ("separate", None), ("end", None)]:
        if tag == "instr":
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = val
            r._r.append(it)
        else:
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), tag)
            r._r.append(fc)


def set_paragraph_box(p, fill_hex: str, border_left_hex: str | None = None,
                      full_border_hex: str | None = None) -> None:
    pPr = p._p.get_or_add_pPr()
    pPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{fill_hex}"/>'))
    if border_left_hex:
        pPr.append(parse_xml(
            f'<w:pBdr {nsdecls("w")}><w:left w:val="single" w:sz="24" w:space="8" w:color="{border_left_hex}"/></w:pBdr>'
        ))
    elif full_border_hex:
        sides = "".join(
            f'<w:{s} w:val="single" w:sz="6" w:space="6" w:color="{full_border_hex}"/>'
            for s in ("top", "left", "bottom", "right")
        )
        pPr.append(parse_xml(f'<w:pBdr {nsdecls("w")}>{sides}</w:pBdr>'))


def add_bottom_divider(p, color_hex: str = ACCENT_HEX, size: str = "12") -> None:
    pPr = p._p.get_or_add_pPr()
    pPr.append(parse_xml(
        f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="{size}" w:space="4" w:color="{color_hex}"/></w:pBdr>'
    ))


INLINE_RE = re.compile(
    r"(<br\s*/?>|\[[^\]]+\]\([^)]+\)|\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)",
    re.IGNORECASE,
)


def add_formatted_runs(paragraph, text: str, base_size: float = 12,
                       base_color: RGBColor = TEXT_RGB, base_bold: bool = False,
                       base_italic: bool = False) -> None:
    """Render inline Markdown (**bold**, *italic*, `code`, [label](url), <br/>) using Times New Roman."""
    pos = 0
    for m in INLINE_RE.finditer(text):
        if m.start() > pos:
            r = paragraph.add_run(text[pos:m.start()])
            apply_tnr_font(r, size_pt=base_size, bold=base_bold, italic=base_italic, color=base_color)
        tok = m.group(0)
        if tok.lower().startswith("<br"):
            paragraph.add_run().add_break()
        elif tok.startswith("["):
            inner = re.match(r"^\[([^\]]+)\]\(([^)]+)\)$", tok)
            label = inner.group(1) if inner else tok
            url = inner.group(2) if inner else ""
            # Strip nested backticks inside link label cleanly
            clean_label = label.replace("`", "")
            color = LINK_RGB if url.startswith("http") else ACCENT_RGB
            r = paragraph.add_run(clean_label)
            apply_tnr_font(r, size_pt=base_size, bold=base_bold, italic=base_italic, color=color)
        elif tok.startswith("**") and tok.endswith("**"):
            inner_txt = tok[2:-2]
            add_formatted_runs(paragraph, inner_txt, base_size=base_size, base_color=base_color,
                               base_bold=True, base_italic=base_italic)
        elif tok.startswith("*") and tok.endswith("*"):
            inner_txt = tok[1:-1]
            add_formatted_runs(paragraph, inner_txt, base_size=base_size, base_color=base_color,
                               base_bold=base_bold, base_italic=True)
        elif tok.startswith("`") and tok.endswith("`"):
            r = paragraph.add_run(tok[1:-1])
            apply_tnr_font(r, size_pt=max(9.5, base_size - 0.5), bold=base_bold,
                           italic=base_italic, color=ACCENT_RGB)
        pos = m.end()
    if pos < len(text):
        r = paragraph.add_run(text[pos:])
        apply_tnr_font(r, size_pt=base_size, bold=base_bold, italic=base_italic, color=base_color)


def compute_col_widths_cm(rows: list[list[str]]) -> list[float]:
    ncols = max(len(r) for r in rows)
    scores = [6.0] * ncols
    for r_idx, row in enumerate(rows):
        for c_idx in range(ncols):
            raw = row[c_idx] if c_idx < len(row) else ""
            plain = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", raw)
            plain = re.sub(r"[`*]", "", plain).replace("<br/>", " ")
            weight = len(plain) * (1.4 if r_idx == 0 else 1.0)
            scores[c_idx] = max(scores[c_idx], min(weight, 55.0))
    total = sum(scores) or 1.0
    widths = [max(1.8, (s / total) * CONTENT_WIDTH_CM) for s in scores]
    scale = CONTENT_WIDTH_CM / sum(widths)
    return [round(w * scale, 2) for w in widths]


def add_styled_table(doc, rows: list[list[str]]) -> None:
    if not rows:
        return
    ncols = max(len(r) for r in rows)
    col_widths = compute_col_widths_cm(rows)
    table = doc.add_table(rows=len(rows), cols=ncols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    tblPr = table._tbl.tblPr
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>'
        '<w:left w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>'
        '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>'
        '<w:right w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>'
        '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>'
        '</w:tblBorders>'
    ))

    for r_idx, row_data in enumerate(rows):
        tr = table.rows[r_idx]
        trPr = tr._tr.get_or_add_trPr()
        trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        is_header = r_idx == 0
        if is_header:
            trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
        fill_hex = ACCENT_HEX if is_header else ("F8FAFC" if r_idx % 2 == 0 else "FFFFFF")

        for c_idx in range(ncols):
            cell = tr.cells[c_idx]
            cell.width = Cm(col_widths[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            tcPr = cell._tc.get_or_add_tcPr()
            tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{fill_hex}"/>'))
            tcPr.append(parse_xml(
                f'<w:tcMar {nsdecls("w")}>'
                '<w:top w:w="90" w:type="dxa"/><w:bottom w:w="90" w:type="dxa"/>'
                '<w:left w:w="120" w:type="dxa"/><w:right w:w="120" w:type="dxa"/>'
                '</w:tcMar>'
            ))
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.15
            raw_cell = row_data[c_idx] if c_idx < len(row_data) else ""
            if is_header:
                add_formatted_runs(p, raw_cell, base_size=10.5, base_color=RGBColor(0xFF, 0xFF, 0xFF), base_bold=True)
            else:
                add_formatted_runs(p, raw_cell, base_size=10.0, base_color=TEXT_RGB, base_bold=False)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)
