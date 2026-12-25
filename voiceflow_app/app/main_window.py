"""VoiceFlow main application object assembled from focused behavior mixins."""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from typing import Optional

from ..config import APP_NAME, UI_CHECK
from ..history import History
from ..composition import ApplicationServices, build_default_application_services
from ..settings import SettingsStore
from ..windows import is_windows_startup_enabled
from .session_controller import HeadlessSessionController
from .actions import ActionsMixin
from .controls import ControlsMixin
from .hotkeys import HotkeyMixin
from .recording import RecordingMixin
from .realtime_delivery import RealtimeDeliveryController
from .realtime_text_pipeline import RealtimeTextPipeline
from .streaming import StreamingMixin
from .worker_dispatch import WorkerDispatchMixin
from .ui import UiMixin


class VoiceFlowOfflineApp(
    UiMixin,
    ControlsMixin,
    HotkeyMixin,
    RecordingMixin,
    StreamingMixin,
    WorkerDispatchMixin,
    ActionsMixin,
):
    @property
    def recording_session_id(self) -> int:
        return self.session_controller.session_id

    @property
    def stream_inserted_text(self) -> str:
        return self.session_controller.committed_text

    @property
    def stream_inserted_any(self) -> bool:
        return self.session_controller.inserted_any

    def __init__(self, root: tk.Tk, *, services: Optional[ApplicationServices] = None):
        self.root = root
        self.root.title(APP_NAME)
        self.root.minsize(460, 450)
        self.settings = SettingsStore.load()
        import re

        size = re.fullmatch(r"(\d+)x(\d+)(?:[+-]\d+[+-]\d+)?", self.settings.window_geometry)
        width, height = (int(size[1]), int(size[2])) if size else (1040, 760)
        self.root.geometry(
            f"{min(width, root.winfo_screenwidth())}x{min(height, root.winfo_screenheight() - 55)}"
        )
        if not UI_CHECK:
            self.settings.launch_at_startup = is_windows_startup_enabled()
        self.services = services or build_default_application_services()
        self.session_controller = HeadlessSessionController(
            self.services.recorder,
            self.services.transcriber,
            self.services.cleaner,
        )
        self.recorder = self.services.recorder
        self.transcriber = self.services.transcriber
        self.cleaner = self.services.cleaner
        self.text_inserter = self.services.text_inserter
        self.voice_action_executor = self.services.voice_action_executor
        self.realtime_text_pipeline = RealtimeTextPipeline(self.cleaner)
        self.realtime_delivery = RealtimeDeliveryController(
            self.text_inserter,
            self.voice_action_executor,
        )
        self.notifications = self.services.notification_factory(root)
        self.notifications.on_position_changed = self._panel_position
        self.notifications.on_open = self.show_main_window
        self.notifications.on_stop = self.stop_recording
        self.tray = self.services.tray_factory(self)
        from PIL import ImageTk
        from ..ui.icon import app_icon

        self.icon = ImageTk.PhotoImage(app_icon(), master=self.root)
        self.root.iconphoto(True, self.icon)
        self.tray_started = False
        self.worker_queue = queue.Queue()
        self.hotkey_poll_stop_event = threading.Event()
        self.streaming_stop_event = threading.Event()
        self.hotkey_poll_generation = 0
        self.capturing_key = self.exit_requested = self.finalizing_recording = False
        self.held_session = self.record_started_at = self.mic_test = None
        self.timer_job = self.queue_job = None
        from ..services.models import ModelInstall, available

        self.inspector = None
        self.guard = None
        self.installer = ModelInstall()
        self.installed = available()
        self.warming = self.prepared_key = None
        self.history = History()
        self.microphone_options = []
        self.raw = self.text = self.current_app = self.busy = self.problem = ""
        self.last = None
        self.revision = 0
        self.failed_phrases = {}
        self.failure_id = 0
        self.duration = self.level = self.last_peak = self.last_update = 0
        self.paused = self.draft_latched = self.panel_only = False
        self.origin = "main"
        self.session_settings = self.settings
        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self._poll_worker_queue()
        if not UI_CHECK:
            self.tray_started = self.tray.start()

    @property
    def recording(self):
        return self.record_started_at is not None
