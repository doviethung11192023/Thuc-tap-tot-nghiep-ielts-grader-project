"""Crop sensitive chrome and outdated footer blocks out of Admin dashboard screenshots."""
from pathlib import Path
from PIL import Image

EVAL_DIR = Path(__file__).resolve().parent
DEFAULT_PREVIEW_DIR = EVAL_DIR.parent / "research" / "evaluation" / "defense" / "admin_preview"

# (left, top, right, bottom) in source pixels; reads from original/ and writes cropped PNGs.
CROP_BOXES: dict[str, tuple[int, int, int, int]] = {
    "tab1.png": (300, 118, 1918, 625),
    "tab2.png": (300, 116, 1918, 692),
    "tab3.png": (300, 106, 1918, 862),
    "tab4.png": (300, 128, 1918, 632),
}


def crop_admin_screenshots(preview_dir: Path = DEFAULT_PREVIEW_DIR) -> dict[str, tuple[int, int]]:
    """Crop tab1..tab4 from preview_dir/original/ into preview_dir/ and return output sizes."""
    orig_dir = preview_dir / "original"
    missing = [str(orig_dir / name) for name in CROP_BOXES if not (orig_dir / name).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing original screenshot(s): {', '.join(missing)}")

    sizes: dict[str, tuple[int, int]] = {}
    for name, box in CROP_BOXES.items():
        src = orig_dir / name
        dst = preview_dir / name
        with Image.open(src) as im:
            cropped = im.crop(box)
            cropped.save(dst, format="PNG")
            sizes[name] = cropped.size
    return sizes


def main() -> None:
    """CLI entry point to crop Admin preview screenshots idempotently."""
    sizes = crop_admin_screenshots()
    for name, (w, h) in sizes.items():
        print(f"{name}: box={CROP_BOXES[name]} -> size=({w}, {h})")


if __name__ == "__main__":
    main()
