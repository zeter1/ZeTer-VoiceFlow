"""Settings shared by the Windows application and its local interface."""

import re
from ..config import (
    COMPUTE_TYPE_OPTIONS,
    INFERENCE_DEVICE_OPTIONS,
    QUALITY_OPTIONS,
    STREAMING_INTERVAL_OPTIONS,
    STREAMING_SPEED_OPTIONS,
    SPEECH_MODELS,
)
from ..hotkey_config import hotkey_to_windows_vk_options, normalize_hotkey

PROFILES = (
    "Чистый текст",
    "Общение",
    "Деловой стиль",
    "Для нейросетей",
    "Программирование",
    "Сценарий",
    "Дословно",
)
LEGACY = ("Коротко", "Развернуто", "Продающий стиль")
MIGRATE = {
    "Для ChatGPT / AI-промпт": "Для нейросетей",
    "Для кода": "Программирование",
    "Точно как сказано": "Дословно",
}
CHOICES = {
    "mode": PROFILES + LEGACY,
    "language": ("auto", "ru", "en", "es", "de", "fr"),
    "theme": ("auto", "light", "dark"),
    "trigger": ("toggle", "hold"),
    "delivery": ("phrase", "live"),
    "input_method": ("paste", "type"),
    "focus_policy": ("follow", "draft", "pause"),
    "history_days": (0, 1, 7, 30, -1),
    "panel_size": ("mini", "compact", "wide"),
    "whisper_model": SPEECH_MODELS,
    "recognition_quality": QUALITY_OPTIONS,
    "inference_device": INFERENCE_DEVICE_OPTIONS,
    "compute_type": COMPUTE_TYPE_OPTIONS,
    "realtime_speed_profile": STREAMING_SPEED_OPTIONS,
    "realtime_chunk_seconds": tuple(map(int, STREAMING_INTERVAL_OPTIONS)),
}
FLAGS = (
    "show_notifications",
    "use_vad_filter",
    "insert_edited_text",
    "deep_grammar",
    "realtime_fast_quality",
    "guard_commands",
    "commands_enabled",
    "pinned",
    "onboarded",
    "self_correct",
    "local_ai",
)
BOUNDS = {"panel_opacity": (40, 100), "font_size": (14, 32)}
TEXT = {"custom_terms": 8192, "microphone_label": 512, "hotkey": 65, "ai_model": 96}
MAPS = ("aliases", "snippets", "app_modes")
PUBLIC = (*CHOICES, *FLAGS, *BOUNDS, *TEXT, *MAPS)


def checked(name, value):
    if name in CHOICES:
        if type(value) is not type(CHOICES[name][0]) or value not in CHOICES[name]:
            raise ValueError(name)
    elif name in FLAGS:
        if type(value) is not bool:
            raise ValueError(name)
    elif name in BOUNDS:
        low, high = BOUNDS[name]
        if type(value) is not int or not low <= value <= high:
            raise ValueError(name)
    elif name in TEXT:
        if type(value) is not str or len(value) > TEXT[name] or "\0" in value:
            raise ValueError(name)
        if name == "hotkey":
            original = value.lower().split("+")
            if not all(token.strip() for token in original):
                raise ValueError(name)
            value = normalize_hotkey(value)
            if len(original) != len(value.split("+")):
                raise ValueError(name)
            parts = value.split("+")
            if (
                not hotkey_to_windows_vk_options(value)
                or len(set(parts)) != len(parts)
                or sum(k not in ("ctrl", "shift", "alt", "windows", "cmd", "command") for k in parts) != 1
                or len(parts) == 1
                and (len(value) == 1 or value in ("enter", "tab", "backspace", "delete", "space", "esc"))
            ):
                raise ValueError(name)
        if name == "ai_model" and value and not re.fullmatch(r"[\w./:-]+", value):
            raise ValueError(name)
    elif name in MAPS:
        if type(value) is not dict or len(value) > 500:
            raise ValueError(name)
        result = {}
        for k, v in value.items():
            size = 4000 if name == "snippets" else 160
            if (
                type(k) is not str
                or type(v) is not str
                or not k.strip()
                or not v.strip()
                or len(k) > 120
                or len(v) > size
                or "\0" in k + v
            ):
                raise ValueError(name)
            key = " ".join(k.casefold().split())
            if key in result or (name == "app_modes" and v not in PROFILES):
                raise ValueError(name)
            result[key] = v.strip()
        value = result
    else:
        raise ValueError(name)
    return value
