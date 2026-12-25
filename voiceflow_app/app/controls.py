"""Validated UI preferences and manual background tasks."""

from dataclasses import replace
import os
import threading
import time

from ..audio_devices import get_input_devices, resolve_input_label
from ..config import GIGAAM_MODELS, UI_CHECK
from ..core.preferences import checked, CHOICES, PROFILES, PUBLIC
from ..core.writing import render
from ..diagnostics import log_exception
from ..hotkey_config import pretty_hotkey
from ..services.local_ai import preview
from ..settings import SettingsStore
from ..windows_startup import is_windows_startup_enabled, set_windows_startup_enabled
from ..worker_messages import WorkerMessageKind, put_worker_message

PRESETS = (
    ("Быстрее", "base", "Быстро", 1),
    ("Баланс", "small", "Точно", 2),
    ("Качество", "medium", "Максимальная точность", 3),
)
BUSY = {"benchmark": "Проверяю модель", "ai": "Локальный ИИ", "rewrite": "Обработка"}


class ControlsMixin:
    def refresh_microphones(self):
        try:
            self.microphone_options = [(0, "Тестовый микрофон")] if UI_CHECK else get_input_devices()
            matched = resolve_input_label(self.settings.microphone_label, self.microphone_options)
            if matched is None:
                self.notice("Сохранённый микрофон не найден. Выберите устройство и проверьте звук.", True)
            elif not UI_CHECK and matched != self.settings.microphone_label:
                self.settings.microphone_label = matched
                self.notice("Микрофон найден. Windows изменила номер или формат устройства.")
        except Exception as exc:
            log_exception("Microphone enumeration failed", exc)
            self.notice("Не удалось получить список микрофонов.", True)
        self.publish_settings()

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

    def send_history(self, query="", offset=0):
        if type(query) is not str or len(query) > 500 or type(offset) is not int or not 0 <= offset <= 1000000:
            raise ValueError("query")
        rows = self.history.records(self.settings.history_days, query, offset)
        self.web.send({"records": rows[:50], "more": len(rows) > 50, "offset": offset})

    def start_task(self, kind):
        if self.busy or self.recording or self.finalizing_recording or self.mic_test:
            self.notice("Дождитесь окончания записи или обработки")
            return
        settings = self.settings
        text, raw, revision = self.text, self.raw or self.text, self.revision
        if kind != "benchmark" and not text.strip() and not raw.strip():
            self.notice("Сначала запишите или введите текст")
            return
        if kind == "benchmark" and not self.ensure_model():
            return
        if kind == "ai" and (UI_CHECK or not settings.local_ai or not settings.ai_model):
            self.notice("Укажите установленную локальную модель в настройках", True)
            return
        model, quality = self.planned_model, self._stream_quality(self._runtime_settings_snapshot())
        self.busy = BUSY[kind]
        self.publish_state()

        def work():
            result = None
            try:
                if kind == "benchmark":
                    if UI_CHECK:
                        raise ValueError("test mode")
                    from ..cuda_runtime import TEST_CLIP, recognized_probe

                    from ..services.gigaam import RUSSIAN_PROBE, recognized_russian

                    giga = model in GIGAAM_MODELS
                    clip, check = (RUSSIAN_PROBE, recognized_russian) if giga else (TEST_CLIP, recognized_probe)
                    opts = dict(
                        model_name=model,
                        device=settings.inference_device,
                        compute_type=settings.compute_type,
                        quality=quality,
                        streaming=True,
                        use_vad_filter=False,
                        language="ru" if giga else "en",
                    )
                    self.transcriber.transcribe(clip, **opts)
                    started = time.monotonic()
                    response = self.transcriber.transcribe(clip, **opts)
                    if not check(response):
                        raise RuntimeError("Bad speech response")
                    result = round((time.monotonic() - started) * 1000)
                elif kind == "ai":
                    result = preview(settings.ai_model, text, settings.mode)
                else:
                    result = render(self.cleaner, raw, settings, draft=True, grammar=settings.deep_grammar)
            except Exception as exc:
                log_exception("Background task failed", exc)
            put_worker_message(self.worker_queue, WorkerMessageKind.TASK_DONE, (kind, revision, result))

        threading.Thread(target=work, daemon=True, name="VoiceFlow-Task").start()

    def prepare_model(self):
        if (
            UI_CHECK
            or self.warming
            or self.busy
            or self.recording
            or self.finalizing_recording
            or not self.settings.onboarded
        ):
            return
        key = (self.planned_model, self.settings.inference_device, self.settings.compute_type)
        if key == self.prepared_key or key[0] not in self.installed:
            return
        self.warming = key

        def prepare():
            ok = False
            try:
                self.transcriber.prepare(*key)
                ok = True
            except Exception as exc:
                log_exception("Model preparation failed", exc)
            put_worker_message(self.worker_queue, WorkerMessageKind.TASK_DONE, ("prepare", key, ok))

        threading.Thread(target=prepare, name="VoiceFlow-Prepare", daemon=True).start()

    def task_done(self, kind, revision, result):
        if kind == "prepare":
            if revision == self.warming:
                self.warming = None
                self.prepared_key = revision
                if revision[0] == self.planned_model:
                    if not result:
                        self.notice("Не удалось подготовить модель. Проверьте файлы в каталоге.", True)
                    else:
                        self.publish_settings()
            return
        self.busy = ""
        if result is None:
            self.notice(
                {
                    "ai": "Не получен ответ от локальной модели Ollama. Проверьте её имя и состояние.",
                    "benchmark": "Проверка не удалась. Проверьте доступность модели и устройства.",
                    "rewrite": "Не удалось обработать текст.",
                }[kind],
                True,
            )
        elif kind == "benchmark":
            self.publish_settings()
            self.web.send({"benchmark": result})
        elif revision != self.revision:
            self.notice("Текст изменился. Запустите обработку ещё раз.")
        elif kind == "ai":
            self.web.send({"preview": result})
        else:
            self.replace_document(self.raw, result)
        self.publish_state()

    def ensure_model(self):
        if UI_CHECK or self.planned_model in self.installed:
            return True
        self.show_main_window()
        self.web.send({"needModel": self.planned_model})
        return False

    def install_model(self, name):
        if UI_CHECK or self.installer.child is not None or (name in self.installed and name not in GIGAAM_MODELS):
            return
        self.installer.start(name)
        self.publish_settings()

    def poll_install(self):
        outcome = self.installer.poll()
        if outcome is None:
            return
        from ..services.models import available

        self.installed = available()
        self.publish_settings()
        if outcome == "ok":
            self.prepared_key = None
            self.notice("Файлы модели проверены. Модель готова к работе.")
        else:
            self.notice("Загрузка прервана. Проверьте сеть и свободное место, затем повторите.", True)
