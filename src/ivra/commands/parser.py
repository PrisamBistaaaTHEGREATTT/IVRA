"""Conservative parser for the small, approved IVRA command vocabulary."""

from __future__ import annotations

import re

from ivra.commands.models import CommandIntent

_WAKE_PATTERN = re.compile(r"^\s*i[\s._-]*v[\s._-]*r[\s._-]*a\b", re.IGNORECASE)
_SPACE_PATTERN = re.compile(r"\s+")

_APP_ALIASES = {
    "notepad": "Notepad",
    "note pad": "Notepad",
    "calculator": "Calculator",
    "calc": "Calculator",
    "paint": "Paint",
    "ms paint": "Paint",
    "microsoft paint": "Paint",
    "file explorer": "File Explorer",
    "explorer": "File Explorer",
}

_SIMPLE_COMMANDS = {
    "click": "click",
    "left click": "click",
    "double click": "double_click",
    "right click": "right_click",
    "scroll up": "scroll_up",
    "scroll down": "scroll_down",
    "press enter": "press_enter",
    "press escape": "press_escape",
    "copy": "copy",
    "paste": "paste",
    "save": "save",
    "switch window": "switch_window",
    "stop listening": "stop_listening",
    "go to sleep": "stop_listening",
    "pause": "stop_listening",
}


def extract_wake_word(transcript: str) -> str | None:
    """Return the text after a leading IVRA wake word, or None if absent.

    Accepts the usual spelling and letter-separated forms such as ``I V R A``.
    It deliberately does not accept fuzzy wake-word matches to reduce accidental actions.
    """
    match = _WAKE_PATTERN.match(transcript or "")
    if match is None:
        return None
    return transcript[match.end():].lstrip(" \t,.;:!?-")


def normalize_command(text: str) -> str:
    """Normalize spacing/case while preserving the payload of voice-typing commands."""
    return _SPACE_PATTERN.sub(" ", (text or "").strip()).lower().rstrip(" .,!?;")


def parse_command(transcript: str) -> CommandIntent | None:
    """Parse a transcript only when it begins with the IVRA wake word.

    ``None`` means the wake word was absent. Unknown commands remain explicit intents so
    the UI can explain that no action was taken.
    """
    command_text = extract_wake_word(transcript)
    if command_text is None:
        return None

    normalized = normalize_command(command_text)
    if not normalized:
        return CommandIntent(name="wake_only")

    if normalized.startswith("open "):
        requested_app = normalized[5:].strip()
        canonical = _APP_ALIASES.get(requested_app)
        return CommandIntent(name="open_app", argument=canonical or requested_app)

    if normalized.startswith("type "):
        # Preserve original case/punctuation for the text that will be typed.
        raw_command = command_text.strip()
        typed_text = raw_command[5:].strip() if raw_command[:5].lower() == "type " else ""
        if typed_text:
            return CommandIntent(name="type_text", argument=typed_text)
        return CommandIntent(name="unknown", argument=normalized)

    action = _SIMPLE_COMMANDS.get(normalized)
    if action:
        return CommandIntent(name=action)

    return CommandIntent(name="unknown", argument=command_text.strip())
