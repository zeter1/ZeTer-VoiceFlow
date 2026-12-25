"""Local UI protocol. The web page cannot choose files or invoke arbitrary code."""

from tkinter import messagebox
import time

from ..config import APP_NAME, UI_CHECK
from ..diagnostics import log_exception
from ..settings import SettingsStore
from ..core.writing import parse_speech, expand
from ..ui.webview_host import WebViewHost


class UiMixin:
    def _build_ui(self):
        self.planned_model = ""
        self.block_commands = False
        self.web = WebViewHost(self.root, self.web_action, self.web_failed)

    def web_failed(self, error):
        log_exception("WebView2 unavailable", error)
        self.root.deiconify()
        if not UI_CHECK:
            messagebox.showerror(
                APP_NAME,
                "Не открылся интерфейс. Проверьте Microsoft Edge WebView2 Runtime "
                "и зависимости из requirements.txt.",
                parent=self.root,
            )
        self.exit_application(force=True)

    def notice(self, text, error=False):
        if error:
            self.problem = text
            self.error_deadline = time.monotonic() + 7
        self.web.send({"notice": text, "error": error})

    def publish_failures(self):
        self.web.send({"failed": list(self.failed_phrases.items())})
        if self.failed_phrases:
            self.error_deadline = time.monotonic() + 10

    def replace_document(self, raw, text, remember=False):
        if remember and (self.raw or self.text):
            self.last = self.raw, self.text
        self.raw, self.text = raw, text
        self.revision += 1
        self.web.send(
            {"document": [raw, text], "revision": self.revision, "restore": bool(self.last), "reset": remember}
        )

    def append_fragment(self, raw, text):
        def join(current, piece):
            return (
                " "
                if current
                and piece
                and not current[-1].isspace()
                and not piece[0].isspace()
                and piece[0] not in ".,!?:;"
                else ""
            ) + piece

        a, b = join(self.raw, raw), join(self.text, text)
        self.raw += a
        self.text += b
        self.web.send({"append": [a, b], "revision": self.revision})

    def publish_state(self):
        if self.exit_requested or not self.web.ready:
            return
        now = time.monotonic()
        if self.recording:
            self.duration = now - self.record_started_at
            if now - self.last_update > 0.15:
                self.update_target(sample_field=True)
                self.last_update = now
        level = self.recorder.take_peak() if self.mic_test or self.recording else 0
        self.level = max(level, self.level * 0.84)
        if self.mic_test:
            self.test_peak = max(level, self.test_peak)
            if now - self.mic_test > 5:
                self.test_microphone()
        active = self.recording or self.finalizing_recording
        target = self.current_app if active and self.current_app else "Черновик"
        if self.draft_latched:
            target = "Черновик"
        elif self.paused:
            target = "Вставка на паузе"
        elif self.held_session and self.origin == "hotkey":
            target = "После отпускания · " + target
        elif active and self.origin == "hotkey" and self.session_settings.delivery == "phrase":
            target = "После остановки · " + target
        secs = int(self.duration)
        engine = self.transcriber.active_backend_label
        state = dict(
            recording=self.recording,
            finalizing=self.finalizing_recording,
            busy=self.busy,
            warming=self.warming[0] if self.warming else "",
            external=active and self.origin == "hotkey" and not self.draft_latched,
            pending=len(self.failed_phrases),
            target=target,
            paused=self.paused,
            testing=bool(self.mic_test),
            level=round(level, 4),
            signal=self.signal_label(self.level),
            clock=f"{secs // 60:02d}:{secs % 60:02d}",
            engine=engine if engine != "not loaded" else "",
            model=self.transcriber.active_model,
            latency=round(1000 * self.transcriber.elapsed_seconds),
            fallback=self.transcriber.fallback,
            compatible=getattr(self.transcriber, "compatibility_mode", False),
            problem=self.problem,
            mode=self.settings.app_modes.get(self.current_app.casefold(), self.settings.mode)
            if active
            else self.settings.mode,
        )
        self.web.send({"state": state})
        warning = (bool(self.failed_phrases) or bool(self.problem)) and now < getattr(self, "error_deadline", 0)
        if self.panel_only or ((active or warning) and self.settings.show_notifications):
            self.notifications.render(state, self.text[-120:], self.settings)
        else:
            self.notifications.hide()

    def _tick(self):
        self.timer_job = None
        try:
            self.check_audio_health()
            self.poll_install()
            self.prepare_model()
            self.publish_state()
        except Exception as exc:
            log_exception("Status refresh failed", exc)
        finally:
            if not self.exit_requested:
                self.timer_job = self.root.after(70 if self.recording or self.mic_test else 300, self._tick)

    def web_action(self, msg):
        try:
            self._dispatch(msg)
        except Exception as exc:
            log_exception("UI action failed", exc)
            self.notice("Не удалось выполнить действие. Проверьте параметры и доступ к файлам.", True)
            self.publish_settings()

    def _dispatch(self, m):
        action = m["action"]
        value = m.get("value")
        if action == "ready" and self.timer_job is None:
            if not UI_CHECK:
                from ..focus_guard import Inspector

                self.inspector = Inspector()
            self.refresh_microphones()
            self._setup_hotkey()
            self._tick()
            if SettingsStore.recovery_notice:
                self.notice(SettingsStore.recovery_notice, True)
            if self.history.path.exists():
                self.history.records(self.settings.history_days)
        elif action == "install":
            self.install_model(value)
        elif action == "cancelInstall":
            self.installer.cancel()
            self.publish_settings()
            self.notice("Загрузка остановлена")
        elif action == "checkModels":
            from ..services.models import available

            self.installed = available()
            self.publish_settings()
        elif action == "set":
            self.apply_settings(value)
        elif action == "preset":
            self.choose_preset(value)
        elif action == "startup":
            self.set_startup(value)
        elif action == "capture" and not self.recording:
            self.capturing_key = value is True
            self._setup_hotkey()
        elif action == "refresh":
            self.refresh_microphones()
        elif action == "test":
            self.test_microphone()
        elif action == "draft" and (self.recording or self.finalizing_recording):
            self.draft_latched = True
            self.paused = False
            self.current_app = ""
            self.publish_state()
        elif action == "record":
            self.toggle_recording()
        elif action == "panel":
            self.hide_main_window(panel=True)
        elif action == "center":
            self._panel_position(None, None)
            self.notifications.hide()
        elif (
            action == "edit"
            and type(value) is str
            and m.get("revision") == self.revision
            and not (self.recording or self.finalizing_recording or self.busy)
        ):
            self.text = value
        elif action == "copy" and type(value) is str:
            self.copy_result(value)
        elif action == "export" and type(value) is str:
            self.export_result(value)
        elif action == "recover" and type(value) is int and value in self.failed_phrases:
            if self.copy_result(self.failed_phrases[value]):
                self.failed_phrases.pop(value)
                self.publish_failures()
        elif action == "history":
            self.send_history(m.get("query", ""), m.get("offset", 0))
        elif action in ("delete", "load", "copyRecord") and type(value) is int:
            if action == "delete":
                self.history.delete(value)
                self.send_history(m.get("query", ""), m.get("offset", 0))
            elif action == "copyRecord":
                self.copy_result(self.history.read(value)[1])
            elif not self.recording and not self.finalizing_recording and not self.busy:
                self.replace_document(*self.history.read(value), remember=True)
        elif (
            action in ("clear", "restore")
            and not self.recording
            and not self.finalizing_recording
            and not self.busy
        ):
            if action == "clear":
                self.replace_document("", "", True)
            elif self.last:
                self.replace_document(*self.last, remember=True)
        elif action in ("ai", "rewrite", "benchmark"):
            self.start_task(action)
        elif action == "simulate" and type(value) is str and len(value) <= 1000:
            body, cmd = parse_speech(
                value, enabled=self.settings.commands_enabled, guard=self.settings.guard_commands
            )
            self.web.send(
                {
                    "simulation": (body + " · " if body else "") + "Команда «" + cmd["label"] + "»"
                    if cmd
                    else "Останется текстом — " + value
                }
            )
        elif action == "tryWords" and type(value) is str and len(value) <= 1000:
            self.web.send({"example": expand(value, self.settings.aliases, self.settings.snippets)})
        elif action == "dismiss":
            self.problem = ""
