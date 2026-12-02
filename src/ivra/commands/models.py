"""Typed command and execution result models."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CommandIntent:
    """A parsed, wake-word-qualified command."""

    name: str
    argument: str = ""


@dataclass(frozen=True, slots=True)
class CommandResult:
    """User-facing result from a command execution attempt."""

    success: bool
    message: str
