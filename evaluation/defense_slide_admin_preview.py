"""Slide 8 (Admin evaluation dashboard preview) builder for the 8-slide defense deck."""
from pathlib import Path
from typing import Any, Callable, Optional

from PIL import Image
from pptx.util import Inches

EVAL_DIR = Path(__file__).resolve().parent
DEFAULT_ADMIN_PREVIEW_DIR = EVAL_DIR.parent / "research" / "evaluation" / "defense" / "admin_preview"

SLIDE8_BULLET = "• Số liệu Tầng 1–2 lấy tự động từ file kết quả; log Tầng 3–4 hiện chỉ từ tài khoản nội bộ — chỉ dùng để kiểm tra hệ thống."


def _place_fitted_image(slide: Any, img_path: Path, left: float, top: float, max_w: float, max_h: float) -> None:
    """Place image preserving aspect ratio centered inside (left, top, max_w, max_h)."""
    with Image.open(img_path) as im:
        w_px, h_px = im.size
    ratio = w_px / max(1, h_px)
    if ratio >= (max_w / max_h):
        w, h = max_w, max_w / ratio
        x, y = left, top + (max_h - h) / 2.0
    else:
        h, w = max_h, max_h * ratio
        x, y = left + (max_w - w) / 2.0, top
    slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def build_slide8_admin_preview(
    prs: Any,
    add_title: Callable,
    add_bullets: Callable,
    set_notes: Callable,
    admin_preview_dir: Optional[Path],
    note_text: str,
) -> None:
    """Append Slide 8 showing Admin tab1/tab2 screenshots (aspect-preserved) or fallback text."""
    s8 = prs.slides.add_slide(prs.slide_layouts[6])
    add_title(s8, 'Trang Admin "Đánh giá gợi ý"')
    tab1 = (admin_preview_dir / "tab1.png") if admin_preview_dir is not None else None
    tab2 = (admin_preview_dir / "tab2.png") if admin_preview_dir is not None else None

    if tab1 is not None and tab2 is not None and tab1.is_file() and tab2.is_file():
        # Stack vertically so wide cropped dashboard views (~3:1) stay legible on a projector.
        _place_fitted_image(s8, tab1, left=2.82, top=1.04, max_w=7.70, max_h=2.45)
        _place_fitted_image(s8, tab2, left=2.82, top=3.59, max_w=7.70, max_h=2.76)
        add_bullets(s8, [SLIDE8_BULLET], left=0.60, top=6.44, width=12.13, height=0.85, size=17)
    else:
        add_bullets(s8, ["[chưa có ảnh trang Admin]", SLIDE8_BULLET], left=0.65, top=1.55, width=12.0, height=4.8, size=20)
    set_notes(s8, note_text)
