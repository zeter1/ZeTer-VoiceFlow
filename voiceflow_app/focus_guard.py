"""Windows field guard. Never requests a caption, value, selection or document content."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import queue
import threading
from dataclasses import dataclass

from .windows_insertion import get_paste_target


@dataclass(frozen=True)
class Field:
    identity: tuple
    protected: bool = False


def load_automation():
    import clr
    from pathlib import Path
    from System.Runtime.InteropServices import RuntimeEnvironment

    wpf = Path(RuntimeEnvironment.GetRuntimeDirectory()) / "WPF"
    for assembly in ("WindowsBase", "UIAutomationTypes", "UIAutomationClient"):
        library = wpf / (assembly + ".dll")
        clr.AddReference(str(library) if library.is_file() else assembly)
    from System.Windows.Automation import AutomationElement

    return AutomationElement


def _read_field():
    from System.Windows.Automation import AutomationElement, ControlType, ValuePattern

    focus = AutomationElement.FocusedElement
    if focus is None:
        return None
    attrs = focus.Current
    protected = attrs.IsPassword or not attrs.IsEnabled
    if not protected:
        kind = attrs.ControlType.Id
        # Avoid Enter/Delete actions on buttons, menu items or a read-only edit.
        value = focus.GetCurrentPropertyValue(AutomationElement.IsValuePatternAvailableProperty)
        readonly = value and focus.GetCurrentPropertyValue(ValuePattern.IsReadOnlyProperty)
        protected = bool(
            readonly
            or (
                kind not in (ControlType.Edit.Id, ControlType.Document.Id)
                and not (value and kind in (ControlType.Custom.Id, ControlType.ComboBox.Id))
            )
        )
    return Field((int(attrs.ProcessId), *tuple(focus.GetRuntimeId())), bool(protected))


class Inspector:
    """Use one separate automation thread. Never wait indefinitely for another app."""

    def __init__(self):
        self.jobs = queue.Queue(maxsize=2)
        threading.Thread(target=self._run, name="VoiceFlow-Focus", daemon=True).start()

    def _run(self):
        try:
            load_automation()
        except Exception as exc:
            from .diagnostics import log_exception

            log_exception("Field inspection unavailable", exc)
            return
        while True:
            job = self.jobs.get()
            if job is None:
                return
            target, result = job
            field = None
            try:
                if target == get_paste_target():
                    field = _read_field()
                if target != get_paste_target():
                    field = None
            except Exception:
                field = None
            result.put(field)

    def request(self, target):
        result = queue.Queue(1)
        try:
            self.jobs.put_nowait((target, result))
        except queue.Full:
            result.put(None)
        return result

    def close(self):
        try:
            self.jobs.put_nowait(None)
        except queue.Full:
            # Drop queued observations, never wait on a stalled third-party control.
            while True:
                try:
                    self.jobs.get_nowait()
                except queue.Empty:
                    break
            self.jobs.put_nowait(None)


def take(result, timeout=0.2):
    try:
        return result.get(timeout=timeout)
    except queue.Empty:
        return None


class Guard:
    def __init__(self, inspector, target):
        self.inspector = inspector
        self.target = target
        self.initial = inspector.request(target)
        self.field = None
        self.at_stop = None
        self.pending = None

    def observe(self):
        """Nonblocking field-change detection for windows that share one HWND."""
        if self.initial is not None:
            if self.initial.empty():
                return None
            self.field = self.initial.get_nowait()
            self.initial = None
        if self.pending is None:
            self.pending = self.inspector.request(self.target)
            return None
        if self.pending.empty():
            return None
        current = self.pending.get_nowait()
        self.pending = self.inspector.request(self.target)
        if current == self.field and current and not current.protected:
            return "same"
        if current and not current.protected:
            return "changed"
        return "blocked"

    def seal(self):
        # Record the focused element on release, before the final transcription.
        # The inspector is asynchronous so stopping the microphone never waits for UIA.
        self.at_stop = self.inspector.request(self.target)

    def accepts(self):
        if self.initial is not None:
            self.field = take(self.initial)
            self.initial = None
        # Do not ignore an in-flight observation when delivering a fragment.
        changed = False
        for attr in ("pending", "at_stop"):
            request = getattr(self, attr)
            if request is not None:
                if take(request) != self.field:
                    changed = True
                    # Keep the initial identity for a later return while live.
                    # A lost field at stop invalidates all remaining deliveries.
                    if self.at_stop is not None:
                        self.field = None
                setattr(self, attr, None)
        if changed or not self.field or self.field.protected:
            return False
        current = take(self.inspector.request(self.target))
        return current == self.field and self.target == get_paste_target()


def native_edit(hwnd):
    if not hwnd:
        return False
    name = ctypes.create_unicode_buffer(128)
    ctypes.windll.user32.GetClassNameW(wintypes.HWND(hwnd), name, len(name))
    return name.value.casefold() == "edit"


def replace_native(hwnd, text):
    """Use EM_REPLACESEL on ordinary Edit controls, without touching the clipboard."""
    user = ctypes.windll.user32
    handle = wintypes.HWND(hwnd)
    if not native_edit(hwnd) or not user.IsWindowEnabled(handle):
        return False
    style = user.GetWindowLongW(handle, -16)
    if style & (0x20 | 0x800 | 0x2000):  # password, read-only, numeric
        return False
    multiline = bool(style & 4)
    if not multiline and ("\n" in text or "\r" in text):
        return False
    data = text.replace("\r\n", "\n").replace("\n", "\r\n")
    buffer = ctypes.create_unicode_buffer(data)
    result = ctypes.c_size_t()
    # Do not retry on timeout: the receiver might process the first message later.
    return bool(user.SendMessageTimeoutW(handle, 0xC2, 1, ctypes.byref(buffer), 0x2, 350, ctypes.byref(result)))
