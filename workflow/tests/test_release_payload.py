from __future__ import annotations

from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).parents[2]
SCRIPT = ROOT / "workflow" / "scripts" / "validate_release_payload.py"


def test_release_payload_is_closed_and_complete() -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(ROOT)],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )

    assert result.returncode == 0, result.stderr
    assert "verified 8151 SOTA cells (209 problems x 3 seeds x 13 methods)" in (
        result.stdout
    )
    assert "verified sealed JCC calibration (4 systems)" in result.stdout
