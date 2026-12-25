"""Microphone capture service.

Extracted from the historical monolithic voiceflow.py without intentional
runtime behavior changes. Dependencies are imported from their focused owners.
"""

from __future__ import annotations

import tempfile
import threading
import io
import time
import wave
from pathlib import Path
from typing import Optional

from ..config import DEFAULT_CHANNELS, DEFAULT_SAMPLE_RATE
from ..dependencies import np, sd
from ..diagnostics import log_info


class AudioRecorder:
    def __init__(
        self,
        sample_rate: int = DEFAULT_SAMPLE_RATE,
        channels: int = DEFAULT_CHANNELS,
        device: Optional[int] = None,
    ):
        self.sample_rate = sample_rate
        self.channels = channels
        self.device = device
        self._stream: Optional[sd.InputStream] = None
        self._frames: list[np.ndarray] = []
        self._base_index = 0
        self._target_cut = 0
        self.overflows = 0
        self.peak = 0
        self._is_recording = False
        self._lock = threading.Lock()

    @property
    def is_recording(self) -> bool:
        return self._is_recording

    def start(self) -> None:
        if self._is_recording:
            return
        self.discard_frames()
        self.overflows = 0
        self.peak = 0

        def callback(indata, frames, time_info, status):  # noqa: ANN001
            peak = max(abs(int(indata.min())), abs(int(indata.max()))) if frames else 0
            block = indata.copy()
            block.flags.writeable = False
            with self._lock:
                if status and status.input_overflow:
                    self.overflows += 1
                self.peak = max(peak, self.peak)
                self._frames.append(block)

        self.sample_rate = self._choose_sample_rate()
        log_info(
            "Starting audio recorder", device=self.device, sample_rate=self.sample_rate, channels=self.channels
        )
        self._stream = sd.InputStream(
            device=self.device,
            samplerate=self.sample_rate,
            channels=self.channels,
            dtype="int16",
            callback=callback,
        )
        try:
            self._stream.start()
        except Exception:
            self._stream.close()
            self._stream = None
            raise
        self._is_recording = True
        log_info("Audio recorder started", device=self.device, sample_rate=self.sample_rate)

    def _choose_sample_rate(self) -> int:
        info = sd.query_devices(self.device, "input")
        native = int(info.get("default_samplerate") or DEFAULT_SAMPLE_RATE)
        for rate in dict.fromkeys((DEFAULT_SAMPLE_RATE, native)):
            try:
                sd.check_input_settings(
                    device=self.device, samplerate=rate, channels=self.channels, dtype="int16"
                )
                return rate
            except (ValueError, sd.PortAudioError):
                if rate == native:
                    raise
        raise RuntimeError("No compatible microphone format")

    @property
    def disconnected(self):
        return self._is_recording and self._stream is not None and not self._stream.active

    def stop_discard(self) -> None:
        """Stop recording and discard buffered audio without creating a final WAV."""
        self.stop_stream_keep_frames()
        self.discard_frames()

    def stop_stream_keep_frames(self) -> None:
        """Stop the microphone stream but keep buffered frames for final processing."""
        if not self._is_recording:
            return
        stream, self._stream = self._stream, None
        try:
            if stream is not None:
                try:
                    stream.stop()
                finally:
                    stream.close()
        finally:
            self._is_recording = False
        log_info(
            "Audio stream stopped; buffered frames kept",
            frames=self.frames_count(),
            sample_rate=self.sample_rate,
        )

    def discard_frames(self) -> None:
        with self._lock:
            discarded = len(self._frames)
            self._frames.clear()
            self._base_index = 0
            self._target_cut = 0
        log_info("Audio frames discarded", frames=discarded)

    def stop_to_wav(self) -> Path:
        if not self._is_recording:
            raise RuntimeError("Recording is not active")
        assert self._stream is not None
        self._stream.stop()
        self._stream.close()
        self._stream = None
        self._is_recording = False

        with self._lock:
            if not self._frames:
                raise RuntimeError("Пустая запись: звук не был записан")
            audio = np.concatenate(self._frames, axis=0)

        if audio.size == 0:
            raise RuntimeError("Пустая запись: звук не был записан")

        audio = self._prepare_audio_for_whisper(audio)
        audio, wav_sample_rate = self._resample_for_whisper(audio, self.sample_rate)

        tmp_dir = Path(tempfile.gettempdir()) / "voiceflow_offline"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        wav_path = tmp_dir / f"recording_{int(time.time())}.wav"

        with wave.open(str(wav_path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(wav_sample_rate)
            wf.writeframes(audio.tobytes())

        log_info(
            "Recording saved to wav",
            wav_path=wav_path,
            source_sample_rate=self.sample_rate,
            wav_sample_rate=wav_sample_rate,
            samples=int(audio.size),
        )
        return wav_path

    def take_peak(self):
        with self._lock:
            peak, self.peak = self.peak, 0
        return peak / 32768.0

    def frames_count(self) -> int:
        with self._lock:
            return len(self._frames)

    def get_frames_since(self, frame_index: int) -> tuple[list[np.ndarray], int, int]:
        """The callback owns a read-only copy. Cursor positions remain absolute."""
        with self._lock:
            start = max(0, frame_index - self._base_index)
            return self._frames[start:], self._base_index + len(self._frames), self.sample_rate

    def mark_input_change(self):
        # Both the UI thread and the worker use absolute capture positions.
        with self._lock:
            self._target_cut = self._base_index + len(self._frames)
            return self._target_cut

    def split_at_change(self, start: int, end: int) -> int | None:
        with self._lock:
            return self._target_cut if start < self._target_cut <= end else None

    def release_before(self, frame_index: int) -> None:
        with self._lock:
            count = min(max(0, frame_index - self._base_index), len(self._frames))
            if count:
                del self._frames[:count]
                self._base_index += count

    def frames_to_wav(self, frames: list[np.ndarray], prefix: str = "stream_chunk") -> Optional[io.BytesIO]:
        """Encode selected frames in memory for chunk transcription."""
        if not frames:
            return None
        audio = np.concatenate(frames, axis=0)
        if audio.size == 0:
            return None

        try:
            prepared = self._prepare_audio_for_whisper(audio)
        except Exception:
            # A streaming chunk can be only silence or too short; skip it quietly.
            return None
        prepared, wav_sample_rate = self._resample_for_whisper(prepared, self.sample_rate)

        wav_path = io.BytesIO()
        with wave.open(wav_path, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(wav_sample_rate)
            wf.writeframes(prepared.tobytes())
        wav_path.seek(0)
        return wav_path

    def _resample_for_whisper(self, audio: np.ndarray, source_rate: int) -> tuple[np.ndarray, int]:
        """Convert normalized int16 audio to Whisper's native 16 kHz mono."""
        target_rate = DEFAULT_SAMPLE_RATE
        if source_rate <= 0 or source_rate == target_rate or audio.size == 0:
            return audio.astype(np.int16, copy=False), source_rate or target_rate

        source = audio.astype(np.float32)
        new_size = max(1, int(round(source.size * target_rate / float(source_rate))))
        old_positions = np.arange(source.size, dtype=np.float32)
        new_positions = np.linspace(0, source.size - 1, new_size, dtype=np.float32)
        resampled = np.interp(new_positions, old_positions, source)
        resampled = np.clip(resampled, -32768.0, 32767.0).astype(np.int16)
        return resampled, target_rate

    def _prepare_audio_for_whisper(self, audio: np.ndarray) -> np.ndarray:
        """Normalize microphone audio before transcription.

        This keeps the app dependency-light but improves accuracy noticeably:
        mono conversion, DC offset removal, conservative silence trimming and
        peak normalization. It does not apply aggressive noise gates, because
        those can destroy quiet consonants in Russian speech.
        """
        if audio.ndim > 1:
            audio = audio.astype(np.float32).mean(axis=1)
        else:
            audio = audio.astype(np.float32).reshape(-1)

        if audio.size == 0:
            raise RuntimeError("Пустая запись: звук не был записан")

        # Convert int16-like samples to -1..1.
        if np.nanmax(np.abs(audio)) > 2.0:
            audio = audio / 32768.0

        # Remove DC offset and trim long leading/trailing silence.
        audio = audio - float(np.mean(audio))
        abs_audio = np.abs(audio)
        peak = float(np.max(abs_audio)) if abs_audio.size else 0.0
        if peak < 0.002:
            raise RuntimeError("Запись слишком тихая: микрофон почти ничего не записал")

        # Trim only clear silence, with padding, so Whisper receives less noise.
        rms = float(np.sqrt(np.mean(audio * audio))) if audio.size else 0.0
        threshold = max(0.003, min(0.025, rms * 0.45))
        active = np.where(abs_audio > threshold)[0]
        if active.size:
            pad = int(self.sample_rate * 0.20)
            start = max(0, int(active[0]) - pad)
            end = min(audio.size, int(active[-1]) + pad)
            if end > start:
                audio = audio[start:end]

        # Normalize to a safe peak.
        peak = float(np.max(np.abs(audio))) if audio.size else 0.0
        if peak > 0:
            audio = audio / peak * 0.92

        audio = np.clip(audio, -1.0, 1.0)
        return (audio * 32767.0).astype(np.int16)
