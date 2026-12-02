"""Allowlisted Windows application launching and desktop input actions."""

from __future__ import annotations

import logging
import subprocess
from typing import Any

from ivra.commands.models import CommandIntent, CommandResult

logger = logging.getLogger(__name__)

# Only fixed executables are allowed. Spoken input is never passed to a shell.
APPROVED_APPLICATIONS: dict[str, tuple[str, ...]] = {
    "Notepad": ("notepad.exe",),
    "Calculator": ("calc.exe",),
    "Paint": ("mspaint.exe",),
    "File Explorer": ("explorer.exe",),
}


class DesktopController:
    """Execute the Phase 1 action set through a narrowly scoped desktop interface."""

    def __init__(self, automation: Any | None = None) -> None:
        self._automation = automation

    def _pyautogui(self) -> Any:
        if self._automation is None:
            try:
                import pyautogui
            except Exception as exc:
                raise RuntimeError(
                    "Desktop automation is unavailable. Install the project requirements "
                    "and run IVRA on Windows with an active desktop session."
                ) from exc
            pyautogui.FAILSAFE = True
            pyautogui.PAUSE = 0.15
            self._automation = pyautogui
        return self._automation

    def execute(self, intent: CommandIntent) -> CommandResult:
        """Execute one parsed intent; unknown or unapproved actions do nothing."""
        try:
            if intent.name == "open_app":
                executable = APPROVED_APPLICATIONS.get(intent.argument)
                if executable is None:
                    return CommandResult(
                        False,
                        f"{intent.argument} is not on the approved application list.",
                    )
                subprocess.Popen(list(executable), shell=False)
                return CommandResult(True, f"Opening {intent.argument}.")

            if intent.name == "unknown":
                return CommandResult(False, "I don't recognize that command. No action was taken.")

            automation = self._pyautogui()
            actions = {
                "click": lambda: automation.click(),
                "double_click": lambda: automation.doubleClick(),
                "right_click": lambda: automation.rightClick(),
                "scroll_up": lambda: automation.scroll(4),
                "scroll_down": lambda: automation.scroll(-4),
                "press_enter": lambda: automation.press("enter"),
                "press_escape": lambda: automation.press("esc"),
                "copy": lambda: automation.hotkey("ctrl", "c"),
                "paste": lambda: automation.hotkey("ctrl", "v"),
                "save": lambda: automation.hotkey("ctrl", "s"),
                "switch_window": lambda: automation.hotkey("alt", "tab"),
            }
            if intent.name in actions:
                actions[intent.name]()
                return CommandResult(True, "Done.")

            if intent.name == "type_text":
                if not intent.argument:
                    return CommandResult(False, "There is no text to type.")
                automation.write(intent.argument, interval=0.02)
                return CommandResult(True, "Text entered.")

            return CommandResult(False, "That command is not available.")
        except Exception:
            logger.exception("Desktop command failed: %s", intent.name)
            raise
