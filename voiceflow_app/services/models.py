"""Fixed model catalogue. Only an explicit installation may use the network."""

import os
from pathlib import Path
import subprocess
import sys
import time
from ..config import GIGAAM_MODELS, SPEECH_MODELS, WHISPER_MODEL_OPTIONS
from .gigaam import bundle

INSTALLED = 43
MIN_MB = {"tiny": 70, "base": 140, "small": 470, "medium": 1500, "large-v3": 3000, "large-v3-turbo": 1450}


def valid_snapshot(folder, model):
    if model not in WHISPER_MODEL_OPTIONS:
        return False
    try:
        p = Path(folder)
        return (
            all((p / f).is_file() and (p / f).stat().st_size > 0 for f in ("config.json", "tokenizer.json"))
            and (p / "model.bin").stat().st_size >= MIN_MB[model] * 1_000_000
            and any(
                (p / f).is_file() and (p / f).stat().st_size > 0 for f in ("vocabulary.txt", "vocabulary.json")
            )
        )
    except OSError:
        return False


def snapshot(model):
    if model in GIGAAM_MODELS:
        return str(bundle(model))
    if model not in WHISPER_MODEL_OPTIONS:
        raise ValueError("Invalid model")
    from faster_whisper.utils import download_model

    folder = download_model(model, local_files_only=True, use_auth_token=False)
    if not valid_snapshot(folder, model):
        raise ValueError("Incomplete model")
    return str(Path(folder).resolve())


def available():
    result = []
    for name in SPEECH_MODELS:
        try:
            snapshot(name)
        except (ValueError, OSError, ImportError, RuntimeError):
            continue
        result.append(name)
    return result


def install_entry(args):
    if len(args) != 1 or args[0] not in SPEECH_MODELS:
        return 2
    try:
        name = args[0]
        if name in GIGAAM_MODELS:
            bundle(name, install=True)
        else:
            from faster_whisper.utils import download_model

            download_model(name, local_files_only=False, use_auth_token=False)
        return INSTALLED if snapshot(name) else 3
    except Exception:
        return 3


class ModelInstall:
    """One owned helper. Cancellation leaves only the hub's resumable cache."""

    def __init__(self):
        self.child = None
        self.name = ""
        self.started = 0

    def start(self, name):
        if self.child is not None or name not in SPEECH_MODELS:
            raise ValueError("Invalid download")
        command = [sys.executable]
        if not getattr(sys, "frozen", False):
            command.extend(["-B", str(Path(__file__).resolve().parents[2] / "voiceflow.py")])
        env = dict(
            os.environ,
            HF_HUB_DISABLE_TELEMETRY="1",
            HF_HUB_DISABLE_IMPLICIT_TOKEN="1",
            HF_ENDPOINT="https://huggingface.co",
        )
        if name in GIGAAM_MODELS:
            env.update(HF_HUB_DISABLE_XET="1", HF_HUB_DOWNLOAD_TIMEOUT="60")
        self.child = subprocess.Popen(
            [*command, "--install-model", name],
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        self.name, self.started = name, time.monotonic()

    def cancel(self):
        if self.child is not None:
            if self.child.poll() is None:
                self.child.kill()
            self.child.wait(timeout=3)
            self.child = None
            self.name = ""

    def poll(self):
        if self.child is None:
            return None
        if time.monotonic() - self.started > 3600:
            self.cancel()
            return "timeout"
        result = self.child.poll()
        if result is None:
            return None
        self.child = None
        name, self.name = self.name, ""
        return "ok" if result == INSTALLED and name in available() else "failed"
