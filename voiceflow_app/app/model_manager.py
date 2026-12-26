"""Model preparation and installation state for the window."""

import threading

from ..config import GIGAAM_MODELS, UI_CHECK
from ..diagnostics import log_exception
from ..worker_messages import WorkerMessageKind, put_worker_message


class ModelManagerMixin:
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
