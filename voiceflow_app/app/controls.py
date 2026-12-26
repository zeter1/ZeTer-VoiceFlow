"""Microphones, validated preferences and startup controls."""

from dataclasses import replace
import os

from ..audio_devices import get_input_devices, resolve_input_label
from ..config import UI_CHECK
from ..core.preferences import checked, CHOICES, PROFILES, PUBLIC
from ..diagnostics import log_exception
from ..hotkey_config import pretty_hotkey
from ..settings import SettingsStore
from ..windows_startup import is_windows_startup_enabled, set_windows_startup_enabled
from .background_tasks import BackgroundTasksMixin
from .history_actions import HistoryActionsMixin
from .model_manager import ModelManagerMixin

PRESETS = (
    ("Быстрее", "base", "Быстро", 1),
    ("Баланс", "small", "Точно", 2),
    ("Качество", "medium", "Максимальная точность", 3),
)


class ControlsMixin(BackgroundTasksMixin, HistoryActionsMixin, ModelManagerMixin):
    def refresh_microphones(self, *, before_capture=False):
        previous = self.microphone_options
        saved = self.settings.microphone_label
        try:
            self.microphone_options = [(0, "Тестовый микрофон")] if UI_CHECK else get_input_devices()
        except Exception as exc:
            self.microphone_options = []
            log_exception("Microphone enumeration failed", exc)
            self.notice("Не удалось получить список микрофонов.", True)
            self.publish_settings()
            return False
        matched = resolve_input_label(saved, self.microphone_options)
        if matched is None:
            self.notice("Не удалось однозначно определить микрофон. Выберите устройство и проверьте звук.", True)
        elif not UI_CHECK and matched != saved:
            self.settings.microphone_label = matched
            self.notice("Микрофон найден. Windows изменила номер или формат устройства.")
        if not before_capture or previous != self.microphone_options or matched != saved:
            self.publish_settings()
        return matched is not None

    def publish_settings(self):
        runtime = self._runtime_settings_snapshot()
        cpu = self._cpu_realtime_path_expected(runtime)
        self.planned_model = self._streaming_model_name(runtime)
        if self.transcriber.fallback:
            cpu = True
        self.web.send(
            {
                "settings": {k: getattr(self.settings, k) for k in PUBLIC},
                "startup": self.settings.launch_at_startup,
                "choices": CHOICES,
                "profiles": PROFILES,
                "installed": self.installed,
                "installing": self.installer.name,
                "planned": self.planned_model,
                "cpu": cpu,
                "threads": os.cpu_count() or 1,
                "preferred": 0 if cpu and (os.cpu_count() or 1) < 6 else 1,
                "key": pretty_hotkey(self.settings.hotkey),
                "devices": [name for _, name in self.microphone_options],
            }
        )

    def apply_settings(self, changes):
        if not isinstance(changes, dict) or not changes:
            raise ValueError("preferences")
        if (self.recording or self.finalizing_recording or self.mic_test or self.busy) and not set(changes) <= {
            "theme",
            "font_size",
            "panel_size",
            "pinned",
            "panel_opacity",
            "show_notifications",
            "onboarded",
        }:
            self.notice("Завершите запись или проверку перед сменой настроек.", True)
            self.publish_settings()
            return
        values = {k: checked(k, v) for k, v in changes.items()}
        updated = replace(self.settings, **values)
        if not SettingsStore.save(updated):
            self.notice(SettingsStore.error, True)
            self.publish_settings()
            return
        self.settings = updated
        if "hotkey" in changes:
            self.capturing_key = False
            self._setup_hotkey()
        if "history_days" in changes:
            self.send_history()
        self.publish_settings()
        if set(changes) & {"aliases", "snippets", "app_modes", "custom_terms"}:
            self.notice("Сохранено")

    def choose_preset(self, index):
        if type(index) is not int or index not in range(len(PRESETS)):
            raise ValueError("preset")
        profile, model, quality, interval = PRESETS[index]
        self.apply_settings(
            dict(
                realtime_speed_profile=profile,
                whisper_model=model,
                recognition_quality=quality,
                realtime_chunk_seconds=interval,
                realtime_fast_quality=index == 0,
            )
        )

    def set_startup(self, value):
        if UI_CHECK or type(value) is not bool:
            return
        set_windows_startup_enabled(value)
        self.settings.launch_at_startup = is_windows_startup_enabled()
        self.publish_settings()
        if self.settings.launch_at_startup != value:
            self.notice("Не удалось изменить автозапуск.", True)
