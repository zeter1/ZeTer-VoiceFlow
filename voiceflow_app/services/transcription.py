"""Local Whisper and GigaAM recognition with a shared one-model cache."""

from __future__ import annotations

import os
from pathlib import Path
from io import BytesIO
import re
import threading
import time
import traceback
from typing import Any, Callable, Optional

from ..config import (
    GIGAAM_MODELS,
    LOCAL_WHISPER_MODEL,
    WHISPER_MODEL_OPTIONS,
)
from ..cuda_runtime import BackendRuntime, CudaRuntimeProbe
from ..dependencies import WhisperModel
from ..diagnostics import log_exception, log_info, log_warning


class LocalTranscriber:
    def __init__(
        self,
        *,
        backend_runtime: Optional[BackendRuntime] = None,
        model_factory: Optional[Callable[..., Any]] = None,
    ):
        self._backend_runtime = backend_runtime or CudaRuntimeProbe()
        self._use_cache = model_factory is None
        self._model_factory = model_factory if model_factory is not None else WhisperModel
        self._models: dict[tuple[str, str, str], Any] = {}
        self._failed_backends: set[tuple[str, str, str]] = set()
        self._lock = threading.RLock()
        self._transcribe_lock = threading.Lock()
        self.active_backend_label = "not loaded"
        self.active_model = ""
        self.elapsed_seconds = 0.0
        self.fallback = False
        self._closed = False
        self.compatibility_mode = False

    def close(self):
        self._closed = True
        close = getattr(self._backend_runtime, "close", None)
        if close:
            close()

    def prepare(self, model, device, compute_type):
        self._load_model(model, device, compute_type)

    def _normalize_model_name(self, model_name: str) -> str:
        return model_name if model_name in WHISPER_MODEL_OPTIONS else LOCAL_WHISPER_MODEL

    def backend_candidates(self, device_option: str, compute_type_option: str) -> list[tuple[str, str]]:
        return self._device_compute_candidates(device_option, compute_type_option)

    def _device_compute_candidates(self, device_option: str, compute_type_option: str) -> list[tuple[str, str]]:
        plan = self._backend_runtime.plan_candidates(device_option, compute_type_option)
        if plan.missing_runtime_dlls:
            log_warning(
                "CUDA dependencies are not available; using CPU backend",
                requested_device=device_option,
                requested_compute=compute_type_option,
                missing=list(plan.missing_runtime_dlls),
                hint="Install CUDA 12.x and add CUDA/cuDNN bin folders to PATH",
            )
        return list(plan.candidates)

    def _cuda_preflight_ok(self, model_name: str, cand_compute: str) -> tuple[bool, str]:
        result = self._backend_runtime.preflight(model_name, cand_compute)
        if result.cached:
            log_info(
                "CUDA runtime already verified; skipping repeated preflight",
                model=model_name,
                compute_type=cand_compute,
            )
        elif result.ok:
            log_info("CUDA preflight succeeded", model=model_name, compute_type=cand_compute)
        else:
            log_warning(
                "CUDA preflight failed",
                model=model_name,
                compute_type=cand_compute,
                returncode=result.returncode,
                details=result.details[-1200:],
            )
        return result.ok, result.details

    def _load_model(self, model_name: str, device: str = "auto", compute_type: str = "auto") -> Any:
        with self._lock:
            return self._select_model(model_name, device, compute_type)

    def _select_model(self, model_name, device, compute_type):
        if model_name in GIGAAM_MODELS:
            from .gigaam import load

            if self._closed:
                raise RuntimeError("Transcriber closing")
            key = (model_name, "cpu", "int8")
            if key not in self._models:
                self._models.clear()
                self._models[key] = load(model_name)
                self.elapsed_seconds = 0.0
            self.active_backend_label = "cpu/int8"
            self.active_model = model_name
            self.fallback = self.compatibility_mode = False
            return self._models[key]
        if self._model_factory is None:
            raise RuntimeError("Не установлен faster-whisper. Выполни: pip install faster-whisper")
        model_name = self._normalize_model_name(model_name)
        errors: list[str] = []
        for cand_device, cand_compute in self._device_compute_candidates(device, compute_type):
            if self._closed:
                raise RuntimeError("Transcriber closing")
            key = (model_name, cand_device, cand_compute)
            if key in self._failed_backends:
                continue
            try:
                if cand_device == "cuda" and key not in self._models:
                    ok, details = self._cuda_preflight_ok(model_name, cand_compute)
                    if not ok:
                        self._failed_backends.add(key)
                        errors.append(f"{cand_device}/{cand_compute}: CUDA preflight failed: {details}")
                        log_warning(
                            "Skipping CUDA backend after failed preflight",
                            model=model_name,
                            device=cand_device,
                            compute_type=cand_compute,
                            details=details,
                        )
                        continue

                if key not in self._models:
                    kwargs = {
                        "device": cand_device,
                        "compute_type": cand_compute,
                    }
                    if cand_device == "cpu":
                        # Use both threads on dual-core systems. Limit oversubscription on larger CPUs.
                        kwargs["cpu_threads"] = max(1, min(6, os.cpu_count() or 4))
                    log_info(
                        "Loading Whisper model", model=model_name, device=cand_device, compute_type=cand_compute
                    )
                    self._models.clear()
                    source = model_name
                    if self._use_cache:
                        from .models import snapshot

                        source = snapshot(model_name)
                        kwargs["local_files_only"] = True
                    self._models[key] = self._model_factory(source, **kwargs)
                failed_cuda = any(k[0] == model_name and k[1] == "cuda" for k in self._failed_backends)
                self.fallback = cand_device == "cpu" and (
                    device == "cuda" or (device == "auto" and failed_cuda)
                )
                preferred = "int8_float32" if compute_type == "auto" else compute_type
                self.compatibility_mode = cand_device == "cuda" and cand_compute != preferred
                self.active_model = model_name
                actual = getattr(getattr(self._models[key], "model", None), "compute_type", cand_compute)
                self.active_backend_label = f"{cand_device}/{actual}"
                if cand_device == "cuda":
                    self._backend_runtime.mark_verified(cand_compute)
                log_info(
                    "Whisper backend selected", model=model_name, device=cand_device, compute_type=cand_compute
                )
                return self._models[key]
            except Exception as exc:
                self._failed_backends.add(key)
                err_text = "".join(traceback.format_exception_only(type(exc), exc)).strip()
                errors.append(f"{cand_device}/{cand_compute}: {err_text}")
                log_exception(
                    "Whisper backend load failed",
                    exc,
                    model=model_name,
                    device=cand_device,
                    compute_type=cand_compute,
                )
                continue
        self._failed_backends.clear()
        raise RuntimeError(
            "Не удалось загрузить Whisper-модель ни на одном backend. "
            "Если хочешь GPU, проверь CUDA/cuDNN. Подробности: " + " | ".join(errors[-3:])
        )

    def transcribe(
        self,
        wav_path: Path | BytesIO,
        language: str = "auto",
        model_name: str = LOCAL_WHISPER_MODEL,
        quality: str = "Максимальная точность",
        custom_terms: str = "",
        use_vad_filter: bool = True,
        context_text: str = "",
        device: str = "auto",
        compute_type: str = "auto",
        streaming: bool = False,
    ) -> str:
        """Transcribe one complete phrase or one live fragment."""
        started_at = time.perf_counter()
        model = self._load_model(model_name, device=device, compute_type=compute_type)
        if model_name in GIGAAM_MODELS:
            from .gigaam import recognize

            with self._transcribe_lock:
                result = recognize(model, wav_path, use_vad_filter)
            self.elapsed_seconds = time.perf_counter() - started_at
            return result
        lang = None if language == "auto" else language
        beam_size, best_of, patience = self._quality_params(quality, streaming=streaming)
        initial_prompt = self._build_initial_prompt(language, custom_terms, context_text)

        vad_parameters = {
            # Realtime chunks from a distant microphone with PC/air-purifier noise
            # need a softer VAD than final full-recording mode. A high threshold
            # can cut quiet Russian consonants and make chunks look like silence,
            # while no VAD lets Whisper hallucinate "Продолжение следует" / subtitles.
            "threshold": 0.35 if streaming else 0.45,
            "min_speech_duration_ms": 80 if streaming else 160,
            "min_silence_duration_ms": 260 if streaming else 650,
            "speech_pad_ms": 360 if streaming else 420,
        }

        kwargs = dict(
            language=lang,
            vad_filter=use_vad_filter,
            vad_parameters=vad_parameters if use_vad_filter else None,
            beam_size=beam_size,
            best_of=best_of,
            patience=patience,
            temperature=0.0,
            condition_on_previous_text=False if streaming else True,
            initial_prompt=initial_prompt,
            no_speech_threshold=0.64 if streaming else 0.58,
            compression_ratio_threshold=2.45 if streaming else 2.6,
            log_prob_threshold=-1.0,
        )
        if streaming:
            # Supported by current faster-whisper; removed below if user has an older build.
            kwargs["without_timestamps"] = True

        source = str(wav_path) if isinstance(wav_path, Path) else wav_path
        with self._transcribe_lock:
            try:
                if hasattr(source, "seek"):
                    source.seek(0)
                segments, _info = model.transcribe(source, **kwargs)
            except TypeError:
                kwargs.pop("without_timestamps", None)
                if hasattr(source, "seek"):
                    source.seek(0)
                segments, _info = model.transcribe(source, **kwargs)
            text = " ".join(segment.text.strip() for segment in segments).strip()
        result = re.sub(r"\s+", " ", text).strip()
        self.elapsed_seconds = time.perf_counter() - started_at
        log_info(
            "Transcription completed",
            wav_path=wav_path,
            streaming=streaming,
            language=language,
            model=model_name,
            quality=quality,
            backend=self.active_backend_label,
            elapsed_seconds=round(time.perf_counter() - started_at, 3),
            result_chars=len(result),
        )
        return result

    def _quality_params(self, quality: str, streaming: bool = False) -> tuple[int, int, float]:
        if streaming:
            if quality == "Быстро":
                return 1, 1, 1.0
            if quality == "Точно":
                return 3, 3, 1.0
            # In the "Качество" realtime profile the user prefers fewer missed
            # words over maximum speed. Beam 5 is noticeably more stable for
            # noisy/distant microphones than beam 3, while still staying usable
            # on CUDA.
            return 5, 5, 1.10
        if quality == "Быстро":
            return 3, 3, 1.0
        if quality == "Точно":
            return 5, 5, 1.05
        return 8, 8, 1.15

    def _build_initial_prompt(self, language: str, custom_terms: str, context_text: str = "") -> str:
        base_ru = (
            "Это качественная диктовка на русском языке, иногда с английскими терминами. "
            "Нужно точно распознать естественную речь, имена, названия сервисов и технические термины. "
            "Не придумывай слова, которых нет в аудио. Не добавляй фразы вроде 'спасибо за просмотр'. "
            "Сохраняй смысл без добавления фактов. "
        )
        base_en = (
            "This is a high-quality voice dictation. Recognize natural speech, names, "
            "product names and technical terms accurately. Do not add new facts or filler outro phrases. "
        )
        base = base_en if language == "en" else base_ru
        terms = ", ".join(t.strip() for t in custom_terms.split(",") if t.strip())
        if terms:
            base += f"Особенно важно сохранить написание терминов: {terms}. "
        context = re.sub(r"\s+", " ", context_text or "").strip()
        if context:
            base += f"Предыдущий контекст диктовки: {context[-360:]}. "
        return base[:1000]
