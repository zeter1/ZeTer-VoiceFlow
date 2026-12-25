"""Windows polling produces tagged edges. All session actions run on the Tk thread."""

import ctypes
import threading
import time

from ..config import (
    UI_CHECK,
    WINDOWS_HOTKEY_MIN_EDGE_GAP_SECONDS,
    WINDOWS_HOTKEY_VK,
    WINDOWS_HOTKEY_POLL_INTERVAL_SECONDS,
    WINDOWS_HOTKEY_RELEASE_STABLE_SECONDS,
)
from ..core.hotkey_state import HotkeyEdgeState, advance_hotkey_edge
from ..hotkey_config import hotkey_to_windows_vk_options
from ..windows import get_paste_target
from ..worker_messages import WorkerMessageKind, put_worker_message, HotkeyPressedPayload


class Chord:
    """Reject extra Ctrl/Alt/Shift/Win and suppress their release tail."""

    def __init__(self, options):
        self.options = options
        modifiers = tuple(WINDOWS_HOTKEY_VK[k] for k in ("ctrl", "shift", "alt", "windows"))
        self.keys = [group for group in options if group not in modifiers]
        self.extra = [group for group in modifiers if group not in options]
        self.rejected = False

    def pressed(self, get, active):
        def down(group):
            return any(get(vk) & 0x8000 for vk in group)

        if not self.keys or not all(down(group) for group in self.keys):
            self.rejected = False
            return False
        if not active and any(down(group) for group in self.extra):
            self.rejected = True
        return not self.rejected and all(down(group) for group in self.options)


class HotkeyMixin:
    def _setup_hotkey(self):
        self.hotkey_poll_stop_event.set()
        self.hotkey_poll_generation += 1
        if UI_CHECK or self.exit_requested or self.capturing_key:
            return
        generation, key = self.hotkey_poll_generation, self.settings.hotkey
        self.hotkey_poll_stop_event = stop = threading.Event()
        options = hotkey_to_windows_vk_options(key)

        def poll():
            state = HotkeyEdgeState()
            get = ctypes.windll.user32.GetAsyncKeyState
            chord = Chord(options)
            released_at = None
            armed = False
            while not stop.wait(WINDOWS_HOTKEY_POLL_INTERVAL_SECONDS):
                down = chord.pressed(get, state.is_down)
                if not armed:
                    armed = not down
                    continue
                edge = advance_hotkey_edge(
                    state,
                    all_down=down,
                    now=time.monotonic(),
                    min_edge_gap_seconds=min(0.24, WINDOWS_HOTKEY_MIN_EDGE_GAP_SECONDS),
                    release_stable_seconds=WINDOWS_HOTKEY_RELEASE_STABLE_SECONDS,
                )
                state = edge.state
                if edge.event == "release_started":
                    released_at = get_paste_target()
                if edge.event in ("press", "rearmed"):
                    pressed = edge.event == "press"
                    kind = (
                        WorkerMessageKind.GLOBAL_HOTKEY_PRESSED
                        if pressed
                        else WorkerMessageKind.GLOBAL_HOTKEY_RELEASED
                    )
                    put_worker_message(
                        self.worker_queue,
                        kind,
                        HotkeyPressedPayload(key, get_paste_target() if pressed else released_at, generation),
                    )

        threading.Thread(target=poll, daemon=True, name="VoiceFlow-Hotkey").start()

    def _handle_global_hotkey(self, payload, pressed):
        if (
            self.capturing_key
            or payload.generation != self.hotkey_poll_generation
            or payload.hotkey != self.settings.hotkey
        ):
            return
        if pressed:
            self.toggle_recording("hotkey", payload.target, held=self.settings.trigger == "hold")
        elif self.held_session is not None and self.held_session == self.recording_session_id:
            self.stop_recording(released_at=payload.target)
