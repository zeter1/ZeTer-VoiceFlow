"""Run manual editor and benchmark requests and apply matching completions."""

import threading
import time

from ..config import GIGAAM_MODELS, UI_CHECK
from ..core.writing import render
from ..diagnostics import log_exception
from ..services.local_ai import preview
from ..services.text_processing.grammar import GrammarUnavailable
from ..worker_messages import WorkerMessageKind, put_worker_message

BUSY = {"benchmark": "Проверяю модель", "ai": "Локальный ИИ", "rewrite": "Обработка"}
GRAMMAR_WARNING = (
    "LanguageTool недоступен. Текст оставлен без изменений. Проверьте Java и повторите «Обработать»."
)


class BackgroundTasksMixin:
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
            grammar_failed = False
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
            except GrammarUnavailable as exc:
                grammar_failed = True
                log_exception("LanguageTool unavailable", exc.__cause__ or exc)
            except Exception as exc:
                log_exception("Background task failed", exc)
            put_worker_message(self.worker_queue, WorkerMessageKind.TASK_DONE, (kind, revision, result, grammar_failed))

        threading.Thread(target=work, daemon=True, name="VoiceFlow-Task").start()

    def task_done(self, kind, revision, result, grammar_failed=False):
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
        if kind != "benchmark" and revision != self.revision:
            self.notice("Текст изменился. Запустите обработку ещё раз.")
        elif grammar_failed:
            self.notice(GRAMMAR_WARNING, True)
        elif result is None:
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
        elif kind == "ai":
            self.web.send({"preview": result})
        else:
            if getattr(self, "problem", "") == GRAMMAR_WARNING:
                self.problem = ""
                self.notice("Обработка завершена")
            self.replace_document(self.raw, result)
        self.publish_state()
