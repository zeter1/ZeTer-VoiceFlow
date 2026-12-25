"""Persisted application settings and immutable processing snapshots."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import tempfile
import threading
from .core.preferences import checked, MIGRATE, PUBLIC
import json
import os
from pathlib import Path
import shutil
import time
from typing import Optional

from .config import (
    DEFAULT_HOTKEY,
    LEGACY_SETTINGS_PATH,
    LOCAL_WHISPER_MODEL,
    SETTINGS_DIR,
    SETTINGS_PATH,
)
from .diagnostics import log_exception, log_info, log_warning
from .hotkey_config import repair_unreliable_modifier_only_hotkey


@dataclass
class AppSettings:
    mode: str = "Чистый текст"
    language: str = "auto"
    privacy_mode: bool = True
    microphone_label: str = ""
    hotkey: str = DEFAULT_HOTKEY
    auto_paste_after_hotkey: bool = True
    insert_edited_text: bool = True
    show_notifications: bool = True
    whisper_model: str = LOCAL_WHISPER_MODEL
    recognition_quality: str = "Точно"
    inference_device: str = "auto"
    compute_type: str = "auto"
    use_vad_filter: bool = True
    custom_terms: str = "ChatGPT, OpenAI, Telegram, WhatsApp, Gmail, Python, JavaScript, TypeScript, Make, n8n, Tilda, Reels, Instagram, PowerShell, Whisper"
    deep_grammar: bool = False
    realtime_streaming_mode: str = "Вставлять фрагментами"
    realtime_chunk_seconds: int = 2
    realtime_fast_quality: bool = False
    realtime_speed_profile: str = "Баланс"
    launch_at_startup: bool = False
    window_geometry: str = "1040x760"
    theme: str = "auto"
    font_size: int = 20
    trigger: str = "toggle"
    delivery: str = "live"
    input_method: str = "paste"
    focus_policy: str = "pause"
    panel_size: str = "compact"
    panel_opacity: int = 96
    pinned: bool = True
    commands_enabled: bool = True
    guard_commands: bool = True
    self_correct: bool = True
    history_days: int = 0
    onboarded: bool = False
    local_ai: bool = False
    ai_model: str = ""
    aliases: dict[str, str] = field(default_factory=dict)
    snippets: dict[str, str] = field(default_factory=dict)
    app_modes: dict[str, str] = field(default_factory=dict)
    notification_x: Optional[int] = None
    notification_y: Optional[int] = None


@dataclass(frozen=True)
class RuntimeSettings:
    mode: str
    language: str
    whisper_model: str
    recognition_quality: str
    inference_device: str
    compute_type: str
    use_vad_filter: bool
    custom_terms: str
    deep_grammar: bool
    realtime_chunk_seconds: int
    realtime_fast_quality: bool
    realtime_speed_profile: str


class SettingsStore:
    """Persistent settings stored next to the program in voiceflow_settings/settings.json."""

    @staticmethod
    def _ensure_settings_dir() -> None:
        SETTINGS_DIR.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _read_json_file(path: Path) -> dict[str, object]:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("settings file must contain a JSON object")
        return data

    @staticmethod
    def _settings_from_data(data: dict[str, object]) -> AppSettings:
        defaults = asdict(AppSettings())
        for name, value in data.items():
            if name in PUBLIC:
                if name == "mode" and isinstance(value, str):
                    value = MIGRATE.get(value, value)
                if name == "hotkey" and isinstance(value, str):
                    value = repair_unreliable_modifier_only_hotkey(value)[0]
                try:
                    defaults[name] = checked(name, value)
                except ValueError:
                    log_warning("Invalid setting ignored")
            elif name in defaults and (
                type(value) is type(defaults[name])
                or (name in ("notification_x", "notification_y") and type(value) is int and abs(value) < 100000)
            ):
                defaults[name] = value
        if data and "delivery" not in data:
            defaults["delivery"] = "live"
            if "focus_policy" not in data:
                defaults["focus_policy"] = "follow"
        if data and "onboarded" not in data:
            defaults["onboarded"] = True
        repaired_hotkey, was_repaired = repair_unreliable_modifier_only_hotkey(
            str(defaults.get("hotkey", DEFAULT_HOTKEY))
        )
        if was_repaired:
            log_warning(
                "Saved modifier-only hotkey repaired to reliable default",
                saved_hotkey=defaults.get("hotkey"),
                repaired_hotkey=repaired_hotkey,
                reason="Modifier-only hotkeys like Ctrl+Win can stop firing repeatedly on Windows",
            )
        defaults["hotkey"] = repaired_hotkey
        return AppSettings(**defaults)

    @staticmethod
    def _backup_broken_settings(path: Path) -> Optional[Path]:
        try:
            if not path.exists():
                return None
            SettingsStore._ensure_settings_dir()
            stamp = time.strftime("%Y%m%d_%H%M%S")
            backup_path = SETTINGS_DIR / f"{path.stem}.broken_{stamp}_{time.time_ns()}{path.suffix or '.json'}"
            shutil.copy2(path, backup_path)
            if backup_path.read_bytes() != path.read_bytes():
                raise OSError("Backup validation failed")
            return backup_path
        except Exception as exc:
            log_exception("Could not backup broken settings file", exc, settings_path=path)
            return None

    @staticmethod
    def load() -> AppSettings:
        SettingsStore._ensure_settings_dir()

        if SETTINGS_PATH.exists():
            try:
                data = SettingsStore._read_json_file(SETTINGS_PATH)
                log_info("Settings loaded", settings_path=SETTINGS_PATH, settings_dir=SETTINGS_DIR)
                return SettingsStore._settings_from_data(data)
            except Exception as exc:
                backup_path = SettingsStore._backup_broken_settings(SETTINGS_PATH)
                SettingsStore.protect_primary = backup_path is None
                SettingsStore.recovery_notice = "Настройки повреждены. Загружены стандартные значения."
                log_exception(
                    "Could not load settings; using defaults",
                    exc,
                    settings_path=SETTINGS_PATH,
                    backup_path=backup_path,
                )
                return AppSettings()

        if LEGACY_SETTINGS_PATH.exists():
            try:
                data = SettingsStore._read_json_file(LEGACY_SETTINGS_PATH)
                settings = SettingsStore._settings_from_data(data)
                SettingsStore.save(settings)
                log_info(
                    "Legacy settings migrated to app settings folder",
                    legacy_settings_path=LEGACY_SETTINGS_PATH,
                    settings_path=SETTINGS_PATH,
                    settings_dir=SETTINGS_DIR,
                )
                return settings
            except Exception as exc:
                log_exception(
                    "Could not migrate legacy settings; using defaults",
                    exc,
                    legacy_settings_path=LEGACY_SETTINGS_PATH,
                    settings_path=SETTINGS_PATH,
                )
                return AppSettings()

        log_info(
            "Settings file not found; using defaults", settings_path=SETTINGS_PATH, settings_dir=SETTINGS_DIR
        )
        return AppSettings()

    _write_lock = threading.Lock()
    recovery_notice = ""
    error = ""
    protect_primary = False

    @staticmethod
    def save(settings: AppSettings) -> bool:
        with SettingsStore._write_lock:
            tmp = None
            try:
                if SettingsStore.protect_primary:
                    raise OSError("Unrecoverable settings")
                data = asdict(settings)
                payload = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)
                SettingsStore._ensure_settings_dir()
                with tempfile.NamedTemporaryFile(
                    mode="w",
                    dir=SETTINGS_DIR,
                    delete=False,
                    prefix=".settings-",
                    suffix=".tmp",
                    encoding="utf-8",
                    newline="\n",
                ) as f:
                    tmp = Path(f.name)
                    f.write(payload)
                    f.flush()
                    os.fsync(f.fileno())
                if SettingsStore._read_json_file(tmp) != data:
                    raise ValueError("Invalid settings serialization")
                os.replace(tmp, SETTINGS_PATH)
                SettingsStore.error = ""
                return True
            except (OSError, ValueError, TypeError) as exc:
                SettingsStore.error = "Не удалось сохранить настройки. Проверьте права на папку программы."
                log_exception("Settings write failed", exc)
                return False
            finally:
                if tmp:
                    try:
                        tmp.unlink(missing_ok=True)
                    except OSError as exc:
                        log_exception("Settings temp cleanup failed", exc)
