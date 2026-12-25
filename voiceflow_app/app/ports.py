"""Application-facing UI adapter ports.

The module is stdlib-only so headless tests can construct application services
without importing Tkinter, pystray or other desktop implementations.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional, Protocol


Position = Optional[tuple[int, int]]


class NotificationPort(Protocol):
    on_position_changed: Optional[Callable[[Optional[int], Optional[int]], None]]
    on_open: Callable[[], None]
    on_stop: Callable[[], None]

    def render(self, state, text, settings) -> None: ...
    def hide(self) -> None: ...
    def destroy(self) -> None: ...


class TrayPort(Protocol):
    @property
    def available(self) -> bool: ...

    def start(self) -> bool: ...

    def stop(self) -> None: ...


NotificationFactory = Callable[[object], NotificationPort]
TrayFactory = Callable[[object], TrayPort]


@dataclass(frozen=True)
class DeliveryResult:
    ok: bool
    code: str = ""
    error: str = ""
    foreground_hwnd: Optional[int] = None
    focus_hwnd: Optional[int] = None


class TextInsertionPort(Protocol):
    def paste_current(self, text: str) -> DeliveryResult: ...


class VoiceActionPort(Protocol):
    def execute(self, command: dict[str, object]) -> DeliveryResult: ...
