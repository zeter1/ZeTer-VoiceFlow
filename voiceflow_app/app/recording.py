"""Record to the local draft or send new fragments to a focused external window."""

from dataclasses import replace
import time

from ..config import GIGAAM_MODELS, UI_CHECK
from ..diagnostics import log_exception, log_category
from ..settings import RuntimeSettings
from ..windows_insertion import application_name, get_paste_target


class RecordingMixin:
    def _runtime_settings_snapshot(self):
        settings = self.session_settings if self.recording else self.settings
        values = {key: getattr(settings, key) for key in RuntimeSettings.__dataclass_fields__}
        if settings.whisper_model in GIGAAM_MODELS:
            values.update(language="ru" if settings.whisper_model.startswith("gigaam-v3") else "auto",
                          inference_device="cpu", compute_type="int8")
        return RuntimeSettings(**values)

    def _cpu_realtime_path_expected(self, runtime_settings: RuntimeSettings) -> bool:
        if runtime_settings.whisper_model in GIGAAM_MODELS:
            return True
        candidates = self.transcriber.backend_candidates(
            runtime_settings.inference_device,
            runtime_settings.compute_type,
        )
        return self.transcriber.fallback or not candidates or candidates[0][0] == "cpu"

    def _streaming_model_name(self, runtime_settings: RuntimeSettings) -> str:
        # A manual model selection is authoritative, including CPU use.
        return runtime_settings.whisper_model

    def _select_microphone(self):
        if UI_CHECK:
            return True
        if self.settings.microphone_label and not self.refresh_microphones(before_capture=True):
            return False
        label = self.settings.microphone_label
        devices = {name: idx for idx, name in self.microphone_options}
        self.recorder.device = devices[label] if label else None
        self.recorder.take_peak()
        self.level = self.last_peak = self.audio_warnings = 0
        return True

    def toggle_recording(self, origin="main", captured_target=None, *, held=False):
        if self.recording:
            if not held:
                self.stop_recording(released_at=captured_target)
            return
        if self.finalizing_recording or self.busy or self.mic_test:
            self.notice("Дождитесь окончания обработки или проверки микрофона", True)
            return
        if not self.ensure_model():
            return
        self.target_since_frame = 0
        self.paste_target = captured_target
        name = application_name(captured_target) if origin == "hotkey" else ""
        self.origin = "hotkey" if name else "main"
        self.guard = self._focus_guard(captured_target) if name else None
        self.current_app = self.started_app = name
        self.paused = self.draft_latched = False
        self.session_settings = replace(
            self.settings,
            mode=self.settings.app_modes.get(name.casefold(), self.settings.mode),
            delivery="phrase" if held else self.settings.delivery,
        )
        self.problem = ""
        self.block_commands = False
        try:
            if not self._select_microphone():
                return
            session_id = self.session_controller.start_capture()
            self.record_started_at = time.monotonic()
            self.held_session = session_id if held else None
            self.duration = 0
            self._start_worker()
        except Exception as exc:
            self.session_controller.recover_idle()
            self.held_session = self.record_started_at = None
            log_exception("Could not start recording", exc)
            self.refresh_microphones()
            self.notice("Микрофон недоступен. Выберите устройство и проверьте доступ в Windows.", True)
            return
        log_category("recording", "started", session_id=session_id, origin=self.origin)
        self.replace_document("", "", remember=True)
        self.publish_state()

    def _focus_guard(self, target):
        if not getattr(self, "inspector", None):
            return None
        from ..focus_guard import Guard

        return Guard(self.inspector, target)

    def _mark_target_boundary(self):
        recorder = getattr(self, "recorder", None)
        if recorder and hasattr(recorder, "mark_input_change"):
            self.target_since_frame = recorder.mark_input_change()
        self.session_controller.reset_commits()
        if getattr(self, "stream_context_reset_event", None) is not None:
            self.stream_context_reset_event.set()

    def update_target(self, *, sample_field=False):
        if self.origin != "hotkey" or self.draft_latched:
            return None
        target = get_paste_target()
        name = application_name(target)
        changed = target != self.paste_target
        policy = self.session_settings.focus_policy
        # Some editors reuse one HWND across many different text fields.
        observation = None
        if not changed and getattr(self, "guard", None) and not getattr(self, "finalizing_recording", False):
            if sample_field:
                observation = self.guard.observe()
                if observation in ("changed", "blocked"):
                    changed = True
            elif self.paused:
                return None
            elif policy == "pause" and not name:
                changed = True
        # A late result must never resume delivery after stop lost the input target.
        if getattr(self, "finalizing_recording", False) and (changed or self.paused or not name):
            self.paused = True
            self.current_app = ""
            return None
        if changed and policy == "draft":
            self.draft_latched = True
        was_paused = getattr(self, "paused", False)
        self.paused = (
            not name
            or observation == "blocked"
            or (policy == "pause" and changed)
            or (
                was_paused
                and not changed
                and getattr(self, "guard", None) is not None
                and observation != "same"
            )
        )
        if self.paused or self.draft_latched:
            if not was_paused:
                self._mark_target_boundary()
            self.current_app = ""
            return None
        if changed or was_paused:
            self._mark_target_boundary()
            self.paste_target = target
            self.guard = self._focus_guard(target)
        self.current_app = name
        return target

    def stop_recording(self, *, released_at=None):
        if not self.recording:
            return
        target = self.update_target()
        if self.origin == "hotkey" and not self.draft_latched:
            if target is None or released_at is not None and target != released_at:
                self.paused = True
            elif self.guard:
                self.guard.seal()
        self.duration = time.monotonic() - self.record_started_at
        self.record_started_at = None
        self.finalizing_recording = True
        self.held_session = None
        try:
            self.session_controller.stop_capture(discard_frames=False)
        except Exception as exc:
            log_exception("Microphone stop failed", exc)
            if self.origin == "hotkey":
                self.paused = True  # Keep the entire remaining phrase, including command words.
            self.block_commands = True
            self.notice("Ошибка при остановке микрофона. Проверьте последние слова в черновике.", True)
        finally:
            self.streaming_stop_event.set()
        self.publish_state()

    def finish_session(self):
        self.finalizing_recording = self.paused = False
        self.session_controller.discard_frames()
        log_category(
            "recording",
            "stopped",
            session_id=self.recording_session_id,
            duration=round(self.duration, 2),
            chars=len(self.text),
        )
        try:
            self.history.store(
                self.settings.history_days,
                self.raw,
                self.text,
                self.duration,
                self.started_app or "Черновик",
                self.session_settings.mode,
            )
        except Exception as exc:
            log_exception("History write failed", exc)
            self.notice("Текст остался в редакторе. Не удалось сохранить историю.", True)
        if self.transcriber.fallback:
            self.publish_settings()
        if not self.text and not self.raw and not self.problem:
            self.notice("Речь не распознана. Проверьте звук или произнесите более длинную фразу.")
        if not self.panel_only and not self.problem and not self.failed_phrases:
            self.notifications.hide()

    def check_audio_health(self):
        if UI_CHECK or not (self.recording or self.mic_test):
            return
        if self.recorder.disconnected:
            if self.recording:
                self.block_commands = True
                self.stop_recording()
            else:
                self.test_microphone()
            self.notice("Пропал сигнал устройства. Проверьте подключение и обновите список микрофонов.", True)
        elif self.recorder.overflows > self.audio_warnings:
            self.audio_warnings = self.recorder.overflows
            self.block_commands = True
            self.notice("Часть звука пропущена. Проверьте текст и выберите режим «Быстрее».", True)

    def test_microphone(self):
        if self.recording or self.finalizing_recording or self.busy:
            return
        if self.mic_test:
            try:
                self.recorder.stop_discard()
            finally:
                self.mic_test = None
            self.web.send({"micResult": self.signal_label(self.test_peak)})
            return
        try:
            if not self._select_microphone():
                return
            self.test_peak = 0
            self.recorder.start()
            self.mic_test = time.monotonic()
        except Exception as exc:
            log_exception("Microphone test failed", exc)
            self.notice("Не удалось открыть микрофон. Проверьте устройство и разрешения.", True)

    @staticmethod
    def signal_label(peak):
        if peak > 0.975:
            return "Перегрузка · отодвиньте микрофон"
        if peak < 0.003:
            return "Нет сигнала"
        if peak < 0.035:
            return "Тихо · подойдите ближе"
        return "Хороший уровень"
