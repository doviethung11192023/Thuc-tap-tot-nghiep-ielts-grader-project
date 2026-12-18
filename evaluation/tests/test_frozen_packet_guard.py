"""Read-only checksum and overwrite-guard tests for the frozen vignette packet."""
import hashlib
import subprocess
import sys
from pathlib import Path

import pytest

EVAL_DIR = Path(__file__).resolve().parent.parent
if str(EVAL_DIR) not in sys.path:
    sys.path.insert(0, str(EVAL_DIR))

from build_vignette_packet import FROZEN_SHA256  # noqa: E402


def test_frozen_packet_sha256_matches():
    """Read-only verification of frozen rater packet checksums against SHA256SUMS.txt."""
    if not FROZEN_SHA256.exists():
        pytest.skip("Frozen snapshot directory not present")
    frozen_dir = FROZEN_SHA256.parent
    for line in FROZEN_SHA256.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        exp_hex, name = line.split(None, 1)
        fname = name.lstrip("* ").strip()
        actual = hashlib.sha256((frozen_dir / fname).read_bytes()).hexdigest()
        assert actual == exp_hex, f"SHA-256 mismatch on frozen {fname}"


def test_cli_refuses_overwrite_without_force():
    """Manual CLI without --force must refuse overwriting data/vignettes/ when frozen exists."""
    if not FROZEN_SHA256.exists():
        pytest.skip("Frozen snapshot directory not present")
    proc = subprocess.run([sys.executable, "build_vignette_packet.py"], cwd=EVAL_DIR,
                          capture_output=True, encoding="utf-8")
    assert proc.returncode == 2 and "ghép cặp vòng 1–2" in proc.stdout
