"""Single owner of worker completions, target checks and session gates."""

from dataclasses import replace
import queue
import time

from ..diagnostics import log_exception, log_category
from ..worker_messages import (
    StreamResultDisposition,
    StreamResultPayload,
    classify_stream_result,
    coerce_worker_message,
)


class WorkerDispatchMixin:
    def _handle_worker_message(self, msg_type, payload):
        if msg_type in ("global_hotkey_pressed", "global_hotkey_released"):
            self._handle_global_hotkey(payload, msg_type == "global_hotkey_pressed")
        elif msg_type == "external_toggle_recording":
            self.toggle_recording("hotkey", payload.target)
        elif msg_type == "external_show_window":
            self.show_main_window()
        elif msg_type == "external_hide_window":
            self.hide_main_window()
        elif msg_type == "external_exit":
            self.exit_application()
        elif msg_type == "task_done":
            self.task_done(*payload)
        elif msg_type == "stream_result":
            if not isinstance(payload, StreamResultPayload):
                payload = StreamResultPayload(*payload)
            if (
                classify_stream_result(
                    message_session_id=payload.session_id,
                    current_session_id=self.recording_session_id,
                    recorder_active=self.recording,
                    finalizing=self.finalizing_recording,
                )
                is StreamResultDisposition.ACCEPT
            ):
                self._accept_fragment(payload)
        elif msg_type == "drained" and payload == self.recording_session_id:
            if self.recording:
                self.stop_recording()
                self.notice("Распознавание прервалось. Проверьте микрофон и модель.", True)
            if self.finalizing_recording:
                self.finish_session()
        elif msg_type == "stream_warning" and payload.session_id == self.recording_session_id:
            if self.recording or self.finalizing_recording:
                self.notice("Ошибка распознавания. Проверьте загрузку модели и выбор устройства.", True)
                if self.recording:
                    self.stop_recording()

    def _accept_fragment(self, payload):
        target = self.update_target()
        # A previous window's late recognition belongs in recovery, never in the
        # new window, even if the user opted into following focus.
        active = target is not None and payload.commit_meta.get("first_frame", 0) >= getattr(
            self, "target_since_frame", 0
        )
        mode = self.settings.app_modes.get(self.current_app.casefold(), self.settings.mode)
        profile = replace(self.session_settings, mode=mode)
        commit_meta = payload.commit_meta
        plan = self.realtime_text_pipeline.plan_stream_result(
            payload.raw,
            payload.cleaned,
            previous_inserted_text=self.stream_inserted_text,
            origin="hotkey" if active else "main",
            stream_mode=payload.stream_mode,
            insert_edited_text=profile.insert_edited_text,
            settings=profile,
            commit_meta=commit_meta,
        )
        if plan.raw or plan.cleaned:
            self.append_fragment(plan.raw, plan.cleaned)
        if not active:
            if self.origin == "hotkey" and not self.draft_latched and plan.cleaned:
                self.keep_phrase(plan.cleaned if profile.insert_edited_text else plan.raw)
            return
        self.text_inserter.expected_target = self.voice_action_executor.expected_target = target
        self.text_inserter.field_guard = self.voice_action_executor.field_guard = getattr(self, "guard", None)
        self.text_inserter.input_method = profile.input_method
        if plan.insertion:
            delivery = self.realtime_delivery.deliver_insertion(plan.insertion)
            log_category(
                "insertion",
                "paste",
                ok=delivery.ok,
                session_id=payload.session_id,
                chars=len(plan.insertion.text),
            )
            if not delivery.ok:
                self.keep_phrase(
                    plan.insertion.paste_text
                    if plan.command and plan.command.get("kind") == "text"
                    else plan.insertion.text
                )
                return
            self.session_controller.record_commit(delivery.committed_text)
        if plan.execute_command:
            if self.block_commands:
                self.notice("Команда пропущена после неудачной вставки. Проверьте текст.", True)
                return
            outcome = self.realtime_delivery.execute_voice_command(plan.command)
            if plan.command.get("kind") == "text":
                suffix = str(plan.command["value"])
                self.append_fragment(suffix, suffix)
                if not outcome.ok:
                    self.keep_phrase(suffix)
            if not outcome.ok:
                self.notice("Команда не выполнена. Проверьте активное поле.", True)
            elif outcome.reset_message_context:
                self.session_controller.reset_commits()
                self.stream_context_reset_event.set()

    def keep_phrase(self, text):
        self.failure_id += 1
        self.failed_phrases[self.failure_id] = text
        self.block_commands = True
        self.publish_failures()

    def _poll_worker_queue(self):
        self.queue_job = None
        try:
            until = time.monotonic() + 0.018
            while not self.exit_requested and time.monotonic() < until:
                message = coerce_worker_message(self.worker_queue.get_nowait())
                self._handle_worker_message(message.kind.value, message.payload)
        except queue.Empty:
            pass
        except Exception as exc:
            log_exception("Worker event failed", exc)
            self.notice("Ошибка обработки. Проверьте черновик.", True)
        finally:
            if not self.exit_requested:
                self.queue_job = self.root.after(25, self._poll_worker_queue)
