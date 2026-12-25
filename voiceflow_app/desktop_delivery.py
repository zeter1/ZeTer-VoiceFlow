"""Desktop text-insertion and voice-action adapters.

This module is the concrete side-effect boundary. Application/realtime logic
depends on stdlib-only ports from app.ports instead of importing pyautogui,
clipboard or Windows focus helpers directly.
"""

from __future__ import annotations

import time
from typing import Callable

from .app.ports import DeliveryResult, TextInsertionPort

try:
    import pyperclip
except Exception:
    pyperclip = None

try:
    import pyautogui
except Exception:
    pyautogui = None


def _default_target_getter() -> object:
    from .windows_insertion import get_paste_target

    return get_paste_target()


def _default_paste_sender() -> bool:
    from .windows_insertion import send_ctrl_v_native

    return send_ctrl_v_native()


def _target_handle(target: object, name: str) -> int | None:
    value = getattr(target, name, None)
    try:
        result = int(value or 0)
        return result or None
    except Exception:
        return None


class CurrentTargetTextInsertionAdapter:
    def __init__(
        self,
        *,
        clipboard: object = pyperclip,
        target_getter: Callable[[], object] = _default_target_getter,
        paste_sender: Callable[[], bool] = _default_paste_sender,
        sleep: Callable[[float], None] = time.sleep,
    ):
        self.clipboard = clipboard
        self.target_getter = target_getter
        self.paste_sender = paste_sender
        self.sleep = sleep
        self.expected_target = None
        self.field_guard = None
        self.input_method = "paste"

    def paste_current(self, text: str) -> DeliveryResult:
        text = str(text or "")
        if text == "":
            return DeliveryResult(ok=False, code="empty_text", error="No text to paste")
        target = self.target_getter()
        if self.expected_target is not None and target != self.expected_target:
            return DeliveryResult(ok=False, code="target_changed")
        try:
            if self.field_guard and not self.field_guard.accepts():
                return DeliveryResult(ok=False, code="field_changed")
            if self.target_getter is _default_target_getter:
                from .focus_guard import native_edit, replace_native

                if native_edit(target.focus_hwnd):
                    ok = self.target_getter() == target and replace_native(target.focus_hwnd, text)
                    return DeliveryResult(
                        ok=ok,
                        code="direct" if ok else "protected_field",
                        foreground_hwnd=target.foreground_hwnd,
                        focus_hwnd=target.focus_hwnd,
                    )
                if self.input_method == "type":
                    from .windows_insertion import send_unicode

                    ok = self.field_guard is not None and send_unicode(text, target)
                    return DeliveryResult(ok=ok, code="type" if ok else "typing_unavailable")
            if self.clipboard is None:
                return DeliveryResult(ok=False, code="pyperclip_missing", error="pyperclip is not installed")
            copy = getattr(self.clipboard, "copy")
            copy(text)
            self.sleep(0.025)
            if target != self.target_getter():
                return DeliveryResult(ok=False, code="target_changed")
            if self.field_guard and not self.field_guard.accepts():
                return DeliveryResult(ok=False, code="field_changed")
            if self.target_getter is _default_target_getter:
                if self.clipboard.paste() != text or self.target_getter() != target:
                    return DeliveryResult(ok=False, code="clipboard_changed")
            if not self.paste_sender():
                raise RuntimeError("Не удалось отправить Ctrl+V")
            return DeliveryResult(
                ok=True,
                code="pasted",
                foreground_hwnd=_target_handle(target, "foreground_hwnd"),
                focus_hwnd=_target_handle(target, "focus_hwnd"),
            )
        except Exception as exc:
            return DeliveryResult(
                ok=False,
                code="paste_failed",
                error=str(exc) or type(exc).__name__,
                foreground_hwnd=_target_handle(target, "foreground_hwnd"),
                focus_hwnd=_target_handle(target, "focus_hwnd"),
            )


class CurrentTargetVoiceActionAdapter:
    def __init__(
        self,
        text_inserter: TextInsertionPort,
        *,
        automation: object = pyautogui,
        target_getter: Callable[[], object] = _default_target_getter,
        sleep: Callable[[float], None] = time.sleep,
    ):
        self.text_inserter = text_inserter
        self.automation = automation
        self.target_getter = target_getter
        self.sleep = sleep
        self.expected_target = None
        self.field_guard = None

    def execute(self, command: dict[str, object]) -> DeliveryResult:
        kind = str(command.get("kind", ""))
        value = command.get("value")

        if kind == "text":
            return self.text_inserter.paste_current(str(value or ""))

        target = self.target_getter()
        if self.expected_target is not None and target != self.expected_target:
            return DeliveryResult(ok=False, code="target_changed")
        if self.automation is None:
            return DeliveryResult(
                ok=False,
                code="pyautogui_missing",
                error="pyautogui is not installed",
                foreground_hwnd=_target_handle(target, "foreground_hwnd"),
                focus_hwnd=_target_handle(target, "focus_hwnd"),
            )

        def run_action(action_kind: str, action_value: object) -> None:
            if self.target_getter is _default_target_getter:
                from .windows_insertion import modifiers_pressed

                if modifiers_pressed():
                    raise RuntimeError("modifier held")
            if target != self.target_getter():
                raise RuntimeError("target changed")
            if self.field_guard and not self.field_guard.accepts():
                raise RuntimeError("field changed")
            if action_kind == "key":
                getattr(self.automation, "press")(str(action_value))
                return
            if action_kind == "hotkey" and isinstance(action_value, (tuple, list)):
                getattr(self.automation, "hotkey")(*(str(part) for part in action_value))
                return
            raise ValueError(f"Unsupported voice action: {action_kind}")

        try:
            self.sleep(0.025)
            if kind in {"key", "hotkey"}:
                run_action(kind, value)
            elif kind == "sequence" and isinstance(value, (tuple, list)):
                for step in value:
                    if not isinstance(step, (tuple, list)) or len(step) != 2:
                        raise ValueError(f"Bad voice action step: {step!r}")
                    run_action(str(step[0]), step[1])
                    self.sleep(0.025)
            else:
                raise ValueError(f"Unsupported voice action: {kind}")
            return DeliveryResult(
                ok=True,
                code="voice_action_sent",
                foreground_hwnd=_target_handle(target, "foreground_hwnd"),
                focus_hwnd=_target_handle(target, "focus_hwnd"),
            )
        except Exception as exc:
            return DeliveryResult(
                ok=False,
                code="voice_action_failed",
                error=str(exc) or type(exc).__name__,
                foreground_hwnd=_target_handle(target, "foreground_hwnd"),
                focus_hwnd=_target_handle(target, "focus_hwnd"),
            )
