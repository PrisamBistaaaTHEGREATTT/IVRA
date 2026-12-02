from unittest.mock import patch

from ivra.actions.desktop import APPROVED_APPLICATIONS, DesktopController
from ivra.commands.models import CommandIntent


class FakeAutomation:
    def __init__(self):
        self.calls = []

    def click(self): self.calls.append(("click",))
    def doubleClick(self): self.calls.append(("doubleClick",))
    def rightClick(self): self.calls.append(("rightClick",))
    def scroll(self, amount): self.calls.append(("scroll", amount))
    def press(self, key): self.calls.append(("press", key))
    def hotkey(self, *keys): self.calls.append(("hotkey", *keys))
    def write(self, text, interval): self.calls.append(("write", text, interval))


def test_all_phase_one_apps_remain_allowlisted() -> None:
    assert set(APPROVED_APPLICATIONS) == {"Notepad", "Calculator", "Paint", "File Explorer"}


def test_open_app_uses_fixed_executable_without_shell(monkeypatch) -> None:
    received = {}

    def fake_popen(args, shell):
        received["args"] = args
        received["shell"] = shell

    monkeypatch.setattr("ivra.actions.desktop.subprocess.Popen", fake_popen)
    result = DesktopController().execute(CommandIntent("open_app", "Notepad"))
    assert result.success
    assert received == {"args": ["notepad.exe"], "shell": False}


def test_unapproved_app_does_not_launch(monkeypatch) -> None:
    monkeypatch.setattr(
        "ivra.actions.desktop.subprocess.Popen",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("must not launch")),
    )
    result = DesktopController().execute(CommandIntent("open_app", "cmd"))
    assert not result.success
    assert "not on the approved" in result.message


def test_mouse_and_keyboard_actions_use_automation_adapter() -> None:
    automation = FakeAutomation()
    controller = DesktopController(automation=automation)

    assert controller.execute(CommandIntent("click")).success
    assert controller.execute(CommandIntent("scroll_down")).success
    assert controller.execute(CommandIntent("type_text", "Hello!")).success
    assert automation.calls == [
        ("click",),
        ("scroll", -4),
        ("write", "Hello!", 0.02),
    ]


def test_unknown_command_does_not_call_desktop_automation() -> None:
    automation = FakeAutomation()
    result = DesktopController(automation=automation).execute(
        CommandIntent("unknown", "delete files")
    )
    assert not result.success
    assert automation.calls == []
