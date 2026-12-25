"""Windows foreground-target and native paste adapter."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
from dataclasses import dataclass
import time
from typing import Optional

from .config import IS_WINDOWS


@dataclass
class PasteTarget:
    """Window/control that had keyboard focus before dictation started."""

    foreground_hwnd: Optional[int] = None
    focus_hwnd: Optional[int] = None


if IS_WINDOWS:

    class GUITHREADINFO(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.DWORD),
            ("flags", wintypes.DWORD),
            ("hwndActive", wintypes.HWND),
            ("hwndFocus", wintypes.HWND),
            ("hwndCapture", wintypes.HWND),
            ("hwndMenuOwner", wintypes.HWND),
            ("hwndMoveSize", wintypes.HWND),
            ("hwndCaret", wintypes.HWND),
            ("rcCaret", wintypes.RECT),
        ]
else:
    GUITHREADINFO = None  # type: ignore[assignment]


def _as_int_hwnd(value: object) -> Optional[int]:
    try:
        hwnd = int(value or 0)
        return hwnd or None
    except Exception:
        return None


def get_paste_target() -> PasteTarget:
    """Capture the foreground window and focused child control on Windows."""
    if not IS_WINDOWS:
        return PasteTarget()

    try:
        user32 = ctypes.windll.user32
        foreground_hwnd = _as_int_hwnd(user32.GetForegroundWindow())
        focus_hwnd = None

        if foreground_hwnd:
            thread_id = user32.GetWindowThreadProcessId(foreground_hwnd, None)
            if thread_id and GUITHREADINFO is not None:
                gui = GUITHREADINFO()
                gui.cbSize = ctypes.sizeof(GUITHREADINFO)
                if user32.GetGUIThreadInfo(thread_id, ctypes.byref(gui)):
                    focus_hwnd = _as_int_hwnd(gui.hwndFocus)

        return PasteTarget(foreground_hwnd=foreground_hwnd, focus_hwnd=focus_hwnd)
    except Exception:
        return PasteTarget()


def _tap_alt_to_unlock_foreground() -> None:
    """Windows sometimes blocks SetForegroundWindow; a quick Alt tap unlocks it."""
    if not IS_WINDOWS:
        return
    try:
        user32 = ctypes.windll.user32
        VK_MENU = 0x12
        KEYEVENTF_KEYUP = 0x0002
        user32.keybd_event(VK_MENU, 0, 0, 0)
        time.sleep(0.01)
        user32.keybd_event(VK_MENU, 0, KEYEVENTF_KEYUP, 0)
    except Exception:
        pass


def restore_paste_target(target: Optional[PasteTarget]) -> bool:
    """Bring saved app/control back before sending Ctrl+V."""
    if not IS_WINDOWS or target is None or not target.foreground_hwnd:
        return False

    hwnd = target.foreground_hwnd
    focus_hwnd = target.focus_hwnd or hwnd

    try:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32

        if not user32.IsWindow(hwnd):
            return False
        if focus_hwnd and not user32.IsWindow(focus_hwnd):
            focus_hwnd = hwnd

        SW_RESTORE = 9
        SW_SHOWMAXIMIZED = 3
        was_maximized = bool(user32.IsZoomed(hwnd))
        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, SW_RESTORE)

        current_thread_id = kernel32.GetCurrentThreadId()
        target_thread_id = user32.GetWindowThreadProcessId(hwnd, None)
        foreground_hwnd = user32.GetForegroundWindow()
        foreground_thread_id = user32.GetWindowThreadProcessId(foreground_hwnd, None) if foreground_hwnd else 0

        attached_target = False
        attached_foreground = False

        if target_thread_id and target_thread_id != current_thread_id:
            attached_target = bool(user32.AttachThreadInput(current_thread_id, target_thread_id, True))
        if foreground_thread_id and foreground_thread_id != current_thread_id:
            attached_foreground = bool(user32.AttachThreadInput(current_thread_id, foreground_thread_id, True))

        try:
            _tap_alt_to_unlock_foreground()
            # Do not restore non-minimized windows: it can shrink maximized Chrome/Telegram.
            user32.BringWindowToTop(hwnd)
            user32.SetForegroundWindow(hwnd)
            user32.SetActiveWindow(hwnd)
            if focus_hwnd:
                try:
                    user32.SetFocus(focus_hwnd)
                except Exception:
                    pass
            if was_maximized and not user32.IsZoomed(hwnd):
                user32.ShowWindow(hwnd, SW_SHOWMAXIMIZED)
        finally:
            if attached_target:
                user32.AttachThreadInput(current_thread_id, target_thread_id, False)
            if attached_foreground:
                user32.AttachThreadInput(current_thread_id, foreground_thread_id, False)

        time.sleep(0.08)
        return True
    except Exception:
        return False


def is_paste_target_active(target: Optional[PasteTarget]) -> bool:
    if not IS_WINDOWS or target is None or not target.foreground_hwnd:
        return False
    try:
        user32 = ctypes.windll.user32
        foreground_hwnd = _as_int_hwnd(user32.GetForegroundWindow())
        return foreground_hwnd == target.foreground_hwnd
    except Exception:
        return False


def modifiers_pressed():
    return IS_WINDOWS and any(
        ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000 for vk in (0x10, 0x11, 0x12, 0x5B, 0x5C)
    )


def send_ctrl_v_native() -> bool:
    """Check that the entire chord was accepted by Windows, with no replay."""
    if not IS_WINDOWS:
        return False
    return _send_chord(ctypes.windll.user32)


def _input_layout():
    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [
            ("vk", wintypes.WORD),
            ("scan", wintypes.WORD),
            ("flags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("extra", wintypes.WPARAM),
        ]

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [
            ("x", wintypes.LONG),
            ("y", wintypes.LONG),
            ("data", wintypes.DWORD),
            ("flags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("extra", wintypes.WPARAM),
        ]

    class InputUnion(ctypes.Union):
        _fields_ = [("keyboard", KEYBDINPUT), ("mouse", MOUSEINPUT)]

    class INPUT(ctypes.Structure):
        _fields_ = [("type", wintypes.DWORD), ("value", InputUnion)]

    return INPUT, KEYBDINPUT


_INPUT, _KEY = _input_layout()


def send_unicode(text, expected_target):
    """Type a short, single-line fragment. Never turn speech into shortcut keys."""
    if not IS_WINDOWS or not text or len(text) > 1024 or any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return False
    data = text.encode("utf-16-le")
    codes = (ctypes.c_uint16 * (len(data) // 2)).from_buffer_copy(data)
    events = (_INPUT * (len(codes) * 2))()
    for i, unit in enumerate(codes):
        for release in (0, 1):
            item = events[2 * i + release]
            item.type = 1
            item.value.keyboard = _KEY(0, unit, 4 | (2 if release else 0), 0, 0)
    if modifiers_pressed() or not expected_target or get_paste_target() != expected_target:
        return False
    send = ctypes.windll.user32.SendInput
    send.argtypes = [wintypes.UINT, ctypes.POINTER(_INPUT), ctypes.c_int]
    send.restype = wintypes.UINT
    return send(len(events), events, ctypes.sizeof(_INPUT)) == len(events)


def _send_chord(user32):
    INPUT, KEYBDINPUT = _INPUT, _KEY

    def key(vk, up=False):
        item = INPUT()
        item.type = 1
        item.value.keyboard = KEYBDINPUT(vk, 0, 2 if up else 0, 0, 0)
        return item

    if any(user32.GetAsyncKeyState(vk) & 0x8000 for vk in (0x10, 0x11, 0x12, 0x5B, 0x5C)):
        return False
    send = user32.SendInput
    send.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
    send.restype = wintypes.UINT
    ctrl, v = 0x11, 0x56
    inputs = (INPUT * 4)(key(ctrl), key(v), key(v, True), key(ctrl, True))
    sent = send(4, inputs, ctypes.sizeof(INPUT))
    if 0 < sent < 4:
        release = [key(v, True), key(ctrl, True)] if sent == 2 else [key(ctrl, True)]
        send(len(release), (INPUT * len(release))(*release), ctypes.sizeof(INPUT))
    return sent == 4


def application_name(target):
    """Only the executable base name. Never read or persist window captions."""
    import os

    if not IS_WINDOWS or not target or not target.foreground_hwnd or not target.focus_hwnd:
        return ""
    pid = wintypes.DWORD()
    ctypes.windll.user32.GetWindowThreadProcessId(wintypes.HWND(target.foreground_hwnd), ctypes.byref(pid))
    if not pid.value or pid.value == os.getpid():
        return ""
    kernel = ctypes.windll.kernel32
    kernel.OpenProcess.restype = wintypes.HANDLE
    handle = kernel.OpenProcess(0x1000, False, pid.value)
    if not handle:
        return ""
    try:
        size = wintypes.DWORD(32768)
        path = ctypes.create_unicode_buffer(size.value)
        if kernel.QueryFullProcessImageNameW(wintypes.HANDLE(handle), 0, path, ctypes.byref(size)):
            return os.path.basename(path.value)
        return ""
    finally:
        kernel.CloseHandle(wintypes.HANDLE(handle))
