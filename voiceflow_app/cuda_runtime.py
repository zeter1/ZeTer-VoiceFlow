"""CUDA/environment adapter for transcription backend selection."""

from __future__ import annotations

from dataclasses import dataclass
import subprocess
import threading
from pathlib import Path
import sys
from typing import Callable, Optional, Protocol

from .config import (
    COMPUTE_TYPE_OPTIONS,
    WHISPER_MODEL_OPTIONS,
    CUDA_REQUIRED_WINDOWS_DLLS,
    INFERENCE_DEVICE_OPTIONS,
    IS_WINDOWS,
)


DllFinder = Callable[[str], Optional[str]]
ProcessRunner = Callable[..., object]


@dataclass(frozen=True)
class BackendCandidatePlan:
    candidates: tuple[tuple[str, str], ...]
    missing_runtime_dlls: tuple[str, ...] = ()


@dataclass(frozen=True)
class BackendPreflightResult:
    ok: bool
    details: str = ""
    cached: bool = False
    returncode: Optional[int] = None


class BackendRuntime(Protocol):
    def plan_candidates(self, device_option: str, compute_type_option: str) -> BackendCandidatePlan: ...

    def preflight(self, model_name: str, compute_type: str) -> BackendPreflightResult: ...

    def mark_verified(self, compute_type: str) -> None: ...


def select_backend_candidates(
    device_option: str,
    compute_type_option: str,
    *,
    cuda_available: bool,
) -> tuple[tuple[str, str], ...]:
    device = device_option if device_option in INFERENCE_DEVICE_OPTIONS else "auto"
    compute = compute_type_option if compute_type_option in COMPUTE_TYPE_OPTIONS else "auto"
    cpu_compute = compute if compute in {"int8", "float32"} else "int8"

    if device == "cpu":
        return (("cpu", cpu_compute),)

    if not cuda_available:
        return (("cpu", cpu_compute),)

    # "int8" alone may resolve to int8_float16 on a Turing GPU. Verify the
    # FP32 activation path explicitly before giving up on acceleration.
    primary = "int8_float32" if compute == "auto" else compute
    alternatives = ("int8_float16",) if compute == "auto" else ("int8_float32",)
    variants = dict.fromkeys((primary, *alternatives))
    return tuple(("cuda", variant) for variant in variants) + (("cpu", cpu_compute),)


def _default_dll_finder(name: str) -> Optional[str]:
    from .diagnostics import find_windows_dll

    path = find_windows_dll(name)
    return str(path) if path is not None else None


# A windowed Windows executable has no usable stdout. An explicit exit status
# distinguishes actual inference from an ordinary app/bootloader exit (0).
CUDA_VALIDATED = 41
CUDA_BAD_TRANSCRIPT = 42
TEST_CLIP = Path(__file__).with_name("ui") / "web" / "diagnostic.wav"


def recognized_probe(text):
    return (
        sum(
            word in text.lower()
            for word in ("testing", "microphone", "meeting", "studio", "tomorrow", "morning")
        )
        >= 3
    )


def run_cuda_check(args):
    if len(args) != 2 or args[0] not in WHISPER_MODEL_OPTIONS or args[1] not in COMPUTE_TYPE_OPTIONS:
        return 2
    try:
        from faster_whisper import WhisperModel

        from .services.models import snapshot

        model = WhisperModel(snapshot(args[0]), device="cuda", compute_type=args[1], local_files_only=True)
        segments, _ = model.transcribe(
            str(TEST_CLIP),
            language="en",
            beam_size=3,
            best_of=3,
            vad_filter=False,
            without_timestamps=True,
            temperature=0.0,
        )
        text = " ".join(segment.text for segment in segments)
        return CUDA_VALIDATED if recognized_probe(text) else CUDA_BAD_TRANSCRIPT
    except Exception:
        return 3


class CudaRuntimeProbe:
    def __init__(
        self,
        *,
        is_windows: bool = IS_WINDOWS,
        dll_finder: Optional[DllFinder] = None,
        process_runner: Optional[ProcessRunner] = None,
        executable: Optional[str] = None,
    ):
        self.is_windows = is_windows
        self._dll_finder = dll_finder or _default_dll_finder
        self._process_runner = process_runner
        self._closed = threading.Event()
        self._child_lock = threading.Lock()
        self._child = None
        self._executable = executable or sys.executable
        self._verified_compute_types: set[str] = set()
        self._validated_models = set()
        self._rejected_pairs: set[tuple[str, str]] = set()

    def missing_runtime_dlls(self) -> tuple[str, ...]:
        if not self.is_windows:
            return ()
        return tuple(dll_name for dll_name in CUDA_REQUIRED_WINDOWS_DLLS if self._dll_finder(dll_name) is None)

    def plan_candidates(self, device_option: str, compute_type_option: str) -> BackendCandidatePlan:
        normalized_device = device_option if device_option in INFERENCE_DEVICE_OPTIONS else "auto"
        if normalized_device == "cpu":
            return BackendCandidatePlan(
                select_backend_candidates(device_option, compute_type_option, cuda_available=False)
            )

        missing = self.missing_runtime_dlls()
        return BackendCandidatePlan(
            select_backend_candidates(
                device_option,
                compute_type_option,
                cuda_available=not missing,
            ),
            missing_runtime_dlls=missing,
        )

    def mark_verified(self, compute_type: str) -> None:
        self._verified_compute_types.add(compute_type)

    def preflight(self, model_name: str, compute_type: str) -> BackendPreflightResult:
        if (model_name, compute_type) in self._rejected_pairs:
            return BackendPreflightResult(False, "GPU failed speech check", returncode=CUDA_BAD_TRANSCRIPT)
        if (model_name, compute_type) in self._validated_models:
            return BackendPreflightResult(True, cached=True)

        missing = self.missing_runtime_dlls()
        if missing:
            return BackendPreflightResult(
                False,
                "Missing CUDA 12 runtime DLLs in PATH: "
                + ", ".join(missing)
                + "; skipping slow CUDA preflight",
            )

        if model_name not in WHISPER_MODEL_OPTIONS or compute_type not in COMPUTE_TYPE_OPTIONS:
            return BackendPreflightResult(False, "Invalid CUDA parameters")
        command = [self._executable]
        if not getattr(sys, "frozen", False):
            command.extend(["-B", str(Path(__file__).resolve().parents[1] / "voiceflow.py")])
        command.extend(["--cuda-check", model_name, compute_type])
        try:
            if self._process_runner is not None:
                result = self._process_runner(command, stdin=subprocess.DEVNULL, timeout=180)
                code = result.returncode
                verified = code == CUDA_VALIDATED or (
                    code == 0 and result.stdout.strip() == "VOICEFLOW_CUDA_OK"
                )
            else:
                code = self._probe_child(command)
                verified = code == CUDA_VALIDATED
            if verified and not self._closed.is_set():
                self.mark_verified(compute_type)
                self._validated_models.add((model_name, compute_type))
                return BackendPreflightResult(True, returncode=code)
            if code == CUDA_BAD_TRANSCRIPT:
                self._rejected_pairs.add((model_name, compute_type))
            reason = "Cancelled" if self._closed.is_set() else "CUDA validation failed"
            return BackendPreflightResult(False, reason, returncode=code)
        except subprocess.TimeoutExpired:
            return BackendPreflightResult(False, "CUDA validation timeout")
        except OSError as exc:
            return BackendPreflightResult(False, type(exc).__name__)

    def _probe_child(self, command):
        with self._child_lock:
            if self._closed.is_set() or self._child is not None:
                return -1
            child = self._child = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        try:
            return child.wait(180)
        finally:
            with self._child_lock:
                if child.poll() is None:
                    child.kill()
                    child.wait(3)
                self._child = None

    def close(self):
        self._closed.set()
        with self._child_lock:
            if self._child is not None and self._child.poll() is None:
                self._child.kill()
                self._child.wait(3)
