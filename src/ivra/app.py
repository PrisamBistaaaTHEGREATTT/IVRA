"""Application entry point."""

from __future__ import annotations

import logging

from ivra.config import Settings
from ivra.logging_config import configure_logging
from ivra.ui.tkinter_app import run_desktop_app


def main() -> int:
    """Load configuration and start IVRA."""
    try:
        settings = Settings.from_env()
        configure_logging(settings)
        logging.getLogger(__name__).info(
            "Starting IVRA %s using %s.", "2.0.0", settings.asr_backend
        )
        run_desktop_app(settings)
        return 0
    except Exception as exc:
        logging.exception("IVRA startup failed.")
        print(f"IVRA could not start: {exc}")
        return 1
