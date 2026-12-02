from ivra.commands.models import CommandIntent
from ivra.commands.parser import extract_wake_word, parse_command


def test_wake_word_is_required() -> None:
    assert parse_command("open Notepad") is None
    assert parse_command("Please click") is None


def test_wake_word_supports_letter_spaced_form() -> None:
    assert extract_wake_word("I V R A, click") == "click"
    assert parse_command("i.v.r.a open note pad") == CommandIntent("open_app", "Notepad")


def test_wake_word_must_be_at_the_start() -> None:
    assert parse_command("I said IVRA open Notepad") is None


def test_app_aliases_are_canonicalized() -> None:
    assert parse_command("IVRA open Notepad") == CommandIntent("open_app", "Notepad")
    assert parse_command("IVRA open note pad") == CommandIntent("open_app", "Notepad")
    assert parse_command("IVRA open calc") == CommandIntent("open_app", "Calculator")
    assert parse_command("IVRA open ms paint") == CommandIntent("open_app", "Paint")
    assert parse_command("IVRA open explorer") == CommandIntent("open_app", "File Explorer")


def test_type_command_preserves_case_and_punctuation() -> None:
    assert parse_command("IVRA type Hello, IVRA! Save this.") == CommandIntent(
        "type_text", "Hello, IVRA! Save this."
    )


def test_existing_commands_are_preserved() -> None:
    expected = {
        "IVRA click": "click",
        "IVRA left click": "click",
        "IVRA double click": "double_click",
        "IVRA right click": "right_click",
        "IVRA scroll up": "scroll_up",
        "IVRA scroll down": "scroll_down",
        "IVRA press enter": "press_enter",
        "IVRA press escape": "press_escape",
        "IVRA copy": "copy",
        "IVRA paste": "paste",
        "IVRA save": "save",
        "IVRA switch window": "switch_window",
        "IVRA stop listening": "stop_listening",
        "IVRA go to sleep": "stop_listening",
        "IVRA pause": "stop_listening",
    }
    for phrase, name in expected.items():
        assert parse_command(phrase) == CommandIntent(name)


def test_unknown_command_is_explicit_and_safe() -> None:
    assert parse_command("IVRA open browser") == CommandIntent("open_app", "browser")
    assert parse_command("IVRA delete all files") == CommandIntent("unknown", "delete all files")


def test_wake_only_is_supported() -> None:
    assert parse_command("IVRA") == CommandIntent("wake_only")
