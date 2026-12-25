"""Pure formatting rules. Interpret only the original speech as commands."""

import re
from ..voice_commands import split_trailing_voice_control_command, voice_control_command_from_text
from .preferences import LEGACY


def parse_speech(raw, *, enabled=True, guard=True):
    if not enabled:
        return raw, None
    explicit = re.search(r"(?i)(?<!\w)команда[,:.!\s—-]+(.{1,100})$", raw)
    if explicit:
        cmd = voice_control_command_from_text(explicit[1])
        if cmd:
            return raw[: explicit.start()].rstrip(" ,:"), cmd
    prefix, cmd = split_trailing_voice_control_command(raw)
    if not cmd:
        # Whisper often omits the punctuation before layout instructions.
        # Only unambiguous layout phrases qualify. Never infer a key action.
        suffix = re.search(r"(?i)\s+(новая\s+строка|новый\s+абзац)[\s.!?,]*$", raw)
        if suffix and raw[:suffix.start()].strip():
            layout = voice_control_command_from_text(suffix[1])
            if layout and layout["kind"] == "text":
                return raw[:suffix.start()].rstrip(" ,:"), layout
    if cmd and guard and cmd["kind"] != "text":
        return raw, None
    return prefix, cmd


def expand(text, aliases, snippets):
    replacements = {**aliases, **snippets}
    if not replacements:
        return text
    # Longest first. A replacement is always literal and cannot trigger another.
    keys = sorted(replacements, key=len, reverse=True)
    pattern = "|".join(re.escape(k).replace(r"\ ", r"\s+") for k in keys)

    def replace(match):
        key = " ".join(match[0].casefold().split())
        return replacements.get(key, match[0])

    exact = " ".join(text.rstrip(" .!?").casefold().split())
    if exact in snippets:
        return snippets[exact]
    return re.sub(r"(?<!\w)(?:" + pattern + r")(?!\w)", replace, text, flags=re.I)


def revise_times(text):
    number = (
        r"(?:\d{1,2}(?::\d\d)?|час|два|три|четыре|пять|шесть|семь|восемь|девять|десять|одиннадцать|двенадцать)"
    )
    return re.sub(rf"(?i)\bв\s+{number}\s*[,.-]?\s+(?:нет|точнее)[,.]?\s+(?=в\s+{number}\b)", "", text)


def style_text(text, mode):
    if mode == "Общение":
        return re.sub(r"(?<!\.)\.$", "", text)
    if mode == "Деловой стиль":
        text = re.sub(r"(?i)^привет\b[!,.]?\s*", "Здравствуйте!\n\n", text)
        return re.sub(r"(?i)\bскинь(?:те)?\b", "пришлите", text)
    if mode == "Для нейросетей":
        return re.sub(
            r"(?i)(?:^|[.]\s+)(задача|контекст|формат ответа|ограничения)\s*[:,]?\s+",
            lambda m: (".\n\n" if m.start() else "") + m[1].capitalize() + ": ",
            text,
        )
    if mode == "Сценарий":
        return re.sub(
            r"(?i)\b(кадр|сцена|за кадром|диктор|пауза)\b[:,]?\s*",
            lambda m: "\n\n" + m[1].upper() + " · ",
            text,
        ).strip()
    if mode == "Программирование":
        for phrase, symbol in (
            ("нижнее подчеркивание", "_"),
            ("нижнее подчёркивание", "_"),
            ("точка", "."),
            ("слеш", "/"),
            ("двойное равно", " == "),
            ("равно", " = "),
            ("открыть скобку", "("),
            ("закрыть скобку", ")"),
        ):
            text = re.sub(r"(?i)\s*\b" + phrase + r"\b\s*", symbol, text)
        return text.strip()
    return text


def render(cleaner, raw, settings, *, cleaned=None, draft=False, grammar=False):
    mode = settings.mode
    if mode == "Дословно":
        return raw
    exact = " ".join(raw.rstrip(" .!?").casefold().split())
    if exact in settings.snippets:
        return settings.snippets[exact]
    if exact in settings.aliases:
        return settings.aliases[exact]
    corrected = revise_times(raw) if draft and settings.self_correct else raw
    if mode == "Программирование":
        text = corrected
    elif cleaned is None or corrected != raw or mode in LEGACY or grammar:
        text = cleaner.clean(
            corrected,
            mode if mode in LEGACY else "Чистый текст",
            settings.language,
            custom_terms=settings.custom_terms,
            deep_grammar=grammar,
        )
    else:
        text = cleaned
    if draft and mode not in ("Программирование", "Дословно"):
        items = list(
            re.finditer(
                r"(?i)\bпункт\s+(один|два|три|четыре|пять|шесть|семь|восемь|девять|десять|[1-9]|10)\b[.,:]?\s*",
                text,
            )
        )
        numbers = "один два три четыре пять шесть семь восемь девять десять".split()

        def index(m):
            return int(m[1]) if m[1].isdigit() else numbers.index(m[1].lower()) + 1

        if len(items) >= 2 and [index(m) for m in items] == list(range(1, len(items) + 1)):
            parts = [text[: items[0].start()].strip()]
            for idx, m in enumerate(items):
                end = items[idx + 1].start() if idx + 1 < len(items) else len(text)
                parts.append(f"{idx + 1}. " + text[m.end() : end].strip())
            text = "\n".join(parts).strip()
    return expand(style_text(text, mode), settings.aliases, settings.snippets)
