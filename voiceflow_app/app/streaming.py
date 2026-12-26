"""Construct an immutable worker for one capturing session."""

import threading

from ..config import STREAM_FINAL_CHUNK_ON_STOP
from ..core.realtime_policy import build_realtime_timing
from ..diagnostics import log_exception
from ..settings import RuntimeSettings
from ..worker_messages import WorkerMessageKind, put_worker_message, StreamWarningPayload
from .realtime_text_pipeline import RealtimeTextConfig
from .realtime_worker import RealtimeWorkerConfig, RealtimeWorkerEngine


class StreamingMixin:
    def _stream_quality(self, runtime_settings: RuntimeSettings) -> str:
        if runtime_settings.realtime_fast_quality:
            return "Быстро"
        return runtime_settings.recognition_quality

    def _start_worker(self):
        origin, session_id = self.origin, self.recording_session_id
        mode = "Вставлять фрагментами" if origin == "hotkey" else "Только превью"
        runtime_settings = self._runtime_settings_snapshot()
        self.streaming_stop_event = stop_event = threading.Event()
        self.stream_context_reset_event = threading.Event()
        wait_release = self.held_session == session_id or (
            origin == "hotkey" and self.session_settings.delivery == "phrase"
        )
        timing = build_realtime_timing(
            runtime_settings.realtime_speed_profile,
            runtime_settings.realtime_chunk_seconds,
            use_vad_filter=runtime_settings.use_vad_filter,
            cpu_path_expected=self._cpu_realtime_path_expected(runtime_settings),
        )
        # With follow enabled, only dispatch knows which profile owns a fragment.
        modes = {self.settings.mode, *self.settings.app_modes.values()}
        mixed = (
            origin == "hotkey" and self.session_settings.focus_policy == "follow"
            and "Дословно" in modes and len(modes) > 1
        )
        text_config = RealtimeTextConfig(
            mode="Чистый текст" if mixed else runtime_settings.mode,
            language=runtime_settings.language,
            custom_terms=runtime_settings.custom_terms,
        )
        engine = RealtimeWorkerEngine(
            recorder=self.recorder,
            session_controller=self.session_controller,
            message_queue=self.worker_queue,
            config=RealtimeWorkerConfig(
                session_id=session_id,
                origin=origin,
                mode=mode,
                language=runtime_settings.language,
                model_name=self._streaming_model_name(runtime_settings),
                quality=self._stream_quality(runtime_settings),
                custom_terms=runtime_settings.custom_terms,
                inference_device=runtime_settings.inference_device,
                compute_type=runtime_settings.compute_type,
                speed_profile=runtime_settings.realtime_speed_profile,
                timing=timing,
                final_chunk_on_stop=STREAM_FINAL_CHUNK_ON_STOP,
            ),
            start_frame_index=0,
            context_reset_event=self.stream_context_reset_event,
            clean_chunk=lambda raw_text, keep_sentence_end: self.realtime_text_pipeline.clean_for_commit(
                raw_text,
                text_config,
                keep_sentence_end=keep_sentence_end,
            ),
            dedupe_chunk=self.realtime_text_pipeline.dedupe_chunk,
            literal_fallback=self.realtime_text_pipeline.literal_text if mixed else None,
        )

        def run():
            try:
                # A held modifier must not turn a paste into a different shortcut.
                if wait_release:
                    stop_event.wait()
                engine.run(stop_event)
            except Exception as exc:
                log_exception("Stream worker terminated", exc, session_id=session_id)
                put_worker_message(
                    self.worker_queue, WorkerMessageKind.STREAM_WARNING, StreamWarningPayload(session_id, exc)
                )
            finally:
                put_worker_message(self.worker_queue, WorkerMessageKind.DRAINED, session_id)

        threading.Thread(target=run, daemon=True, name="VoiceFlow-Recognition").start()
