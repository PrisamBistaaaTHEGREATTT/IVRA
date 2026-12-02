"""CLI wrapper to prepare the Faster-Whisper model without installing IVRA as a package."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from ivra.download_models import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
