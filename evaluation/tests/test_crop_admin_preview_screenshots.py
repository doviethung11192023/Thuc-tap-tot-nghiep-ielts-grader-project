"""Unit tests for idempotent Admin dashboard screenshot cropping."""
import hashlib
import sys
from pathlib import Path

import pytest
from PIL import Image

EVAL_DIR = Path(__file__).resolve().parent.parent
if str(EVAL_DIR) not in sys.path:
    sys.path.insert(0, str(EVAL_DIR))

from crop_admin_preview_screenshots import CROP_BOXES, crop_admin_screenshots  # noqa: E402


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_crop_admin_screenshots_outputs_expected_sizes_and_preserves_originals(tmp_path: Path) -> None:
    """Cropping synthetic 1918x920 images produces exact CROP_BOXES sizes without altering original/."""
    orig_dir = tmp_path / "original"
    orig_dir.mkdir()
    before_hashes: dict[str, str] = {}
    for idx, name in enumerate(CROP_BOXES, start=1):
        src = orig_dir / name
        Image.new("RGB", (1918, 920), color=(20 * idx, 50, 80)).save(src, format="PNG")
        before_hashes[name] = _sha256(src)

    sizes = crop_admin_screenshots(tmp_path)

    assert set(sizes.keys()) == set(CROP_BOXES.keys())
    for name, box in CROP_BOXES.items():
        expected_size = (box[2] - box[0], box[3] - box[1])
        out_path = tmp_path / name
        assert out_path.is_file()
        assert sizes[name] == expected_size
        with Image.open(out_path) as cropped:
            assert cropped.size == expected_size
        assert _sha256(orig_dir / name) == before_hashes[name]

    # Running a second time must remain idempotent and keep exact sizes and original hashes.
    sizes_second = crop_admin_screenshots(tmp_path)
    assert sizes_second == sizes
    for name in CROP_BOXES:
        assert _sha256(orig_dir / name) == before_hashes[name]


def test_crop_admin_screenshots_raises_on_missing_originals(tmp_path: Path) -> None:
    """Missing original screenshots must raise FileNotFoundError with explicit filename."""
    (tmp_path / "original").mkdir()
    Image.new("RGB", (1918, 920)).save(tmp_path / "original" / "tab1.png", format="PNG")

    with pytest.raises(FileNotFoundError, match="tab2.png"):
        crop_admin_screenshots(tmp_path)
