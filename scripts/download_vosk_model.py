"""Download the optional original Vosk English model."""

from __future__ import annotations

import sys
import urllib.request
import zipfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODEL_NAME = "vosk-model-small-en-us-0.15"
MODEL_URL = f"https://alphacephei.com/vosk/models/{MODEL_NAME}.zip"
MODEL_ROOT = PROJECT_ROOT / "models"
ARCHIVE_PATH = MODEL_ROOT / f"{MODEL_NAME}.zip"


def _download() -> None:
    MODEL_ROOT.mkdir(parents=True, exist_ok=True)
    if (MODEL_ROOT / MODEL_NAME).is_dir():
        print(f"Vosk model already exists: {MODEL_ROOT / MODEL_NAME}")
        return

    print(f"Downloading {MODEL_NAME} from the official Vosk model host...")
    with urllib.request.urlopen(MODEL_URL, timeout=60) as response, ARCHIVE_PATH.open("wb") as output:
        total = int(response.headers.get("Content-Length", "0"))
        downloaded = 0
        while chunk := response.read(1024 * 1024):
            output.write(chunk)
            downloaded += len(chunk)
            if total:
                print(f"\rDownloaded {downloaded / total:.0%}", end="", flush=True)
    print("\nExtracting model...")

    with zipfile.ZipFile(ARCHIVE_PATH) as archive:
        root = MODEL_ROOT.resolve()
        for member in archive.infolist():
            target = (MODEL_ROOT / member.filename).resolve()
            if root not in target.parents and target != root:
                raise RuntimeError(f"Unsafe path in downloaded ZIP: {member.filename}")
        archive.extractall(MODEL_ROOT)

    ARCHIVE_PATH.unlink(missing_ok=True)
    model_path = MODEL_ROOT / MODEL_NAME
    if not model_path.is_dir():
        raise RuntimeError("ZIP extraction completed but the expected Vosk model folder is missing.")
    print(f"Vosk model installed: {model_path}")


def main() -> int:
    try:
        _download()
        print("Set IVRA_ASR_BACKEND=vosk in .env to use this fallback.")
        return 0
    except Exception as exc:
        print(f"Vosk model download failed: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
