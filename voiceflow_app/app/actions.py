"""User actions with desktop side effects."""

import os
from pathlib import Path
import tempfile
from tkinter import filedialog, messagebox

from ..config import APP_NAME, UI_CHECK
from ..dependencies import pyperclip
from ..diagnostics import log_exception
from ..settings import SettingsStore


def export_text(path, text):
    path = Path(path)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8") as f:
            tmp = Path(f.name)
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)


class ActionsMixin:
    def copy_result(self, text):
        if not text:
            self.notice("Пока нечего копировать")
            return False
        if UI_CHECK:
            self.qa_clipboard = text
        else:
            try:
                pyperclip.copy(text)
            except Exception as exc:
                log_exception("Clipboard unavailable", exc)
                self.publish_failures()
                self.notice("Буфер обмена занят. Повторите копирование.", True)
                return False
        self.notice("Скопировано")
        return True

    def export_result(self, text):
        if not text or UI_CHECK:
            return
        path = filedialog.asksaveasfilename(
            parent=self.root,
            title="Сохранить текст",
            defaultextension=".txt",
            filetypes=[("Текст UTF-8", "*.txt")],
            confirmoverwrite=True,
        )
        if path:
            if Path(path).suffix.lower() != ".txt":
                self.notice("Выберите имя с расширением .txt", True)
                return
            export_text(path, text)
            self.notice("Текст сохранён")

    def _panel_position(self, x, y):
        self.settings.notification_x, self.settings.notification_y = x, y
        if not SettingsStore.save(self.settings):
            self.notice(SettingsStore.error, True)

    def show_main_window(self):
        self.panel_only = False
        self.notifications.hide()
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()
        self.publish_state()

    def hide_main_window(self, show_notification=False, *, panel=False):
        self.panel_only = panel or not self.tray_started
        if self.panel_only:
            self.publish_state()
        self.root.withdraw()

    def on_close(self):
        if self.tray_started:
            self.hide_main_window()
        elif (
            not UI_CHECK
            and (self.recording or self.text)
            and not messagebox.askyesno(
                APP_NAME, "Закрыть программу? Несохранённый черновик будет потерян.", parent=self.root
            )
        ):
            return
        else:
            self.exit_application()

    def exit_application(self, *, force=False):
        if self.exit_requested:
            return
        if (self.recording or self.finalizing_recording) and self.web.ready and not UI_CHECK and not force:
            if self.recording:
                self.stop_recording()
            if self.finalizing_recording:
                self.show_main_window()
                self.notice("Завершаю распознавание. После проверки текста выберите «Выход» ещё раз.")
                return
        self.exit_requested = True
        self.hotkey_poll_stop_event.set()
        for job in (self.timer_job, self.queue_job):
            if job:
                self.root.after_cancel(job)
        if self.recording:
            self.stop_recording()
        if self.mic_test:
            self.test_microphone()
        self.streaming_stop_event.set()
        if self.root.winfo_width() >= 460:
            self.settings.window_geometry = f"{self.root.winfo_width()}x{self.root.winfo_height()}"
        if self.web.ready:
            SettingsStore.save(self.settings)
        if self.inspector:
            self.inspector.close()
        self.installer.cancel()
        self.transcriber.close()
        self.web.close()
        self.notifications.destroy()
        if self.tray_started:
            self.tray.stop()
        self.root.destroy()
