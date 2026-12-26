"""Order of cleanup passes and legacy formatting. Profile selection lives in core.writing."""

from __future__ import annotations

import re

from .text_processing.dictionaries import CleanupDictionaries
from .text_processing.grammar import GrammarRules
from .text_processing.normalization import NormalizationRules
from .text_processing.punctuation import PunctuationRules


class LocalTextCleaner(CleanupDictionaries, NormalizationRules, PunctuationRules, GrammarRules):
    """Preserve the public cleaner API and per-instance LanguageTool state."""

    def __init__(self):
        self._language_tool_cache: dict[str, object] = {}

    def clean(self, raw_text: str, mode: str, language: str, custom_terms: str = "", deep_grammar: bool = True) -> str:
        text = raw_text.strip()
        if not text:
            return ""

        user_terms = self._parse_custom_terms(custom_terms)

        # Stage 1. Normalize speech/transcription artifacts.
        text = self._normalize_quotes_and_symbols(text)
        text = self._apply_spoken_punctuation(text)
        text = self._remove_repeated_spaces(text)
        text = self._fix_common_transcription_words(text)
        text = self._restore_preserved_terms(text, user_terms)
        text = self._remove_repeated_words(text)

        if mode != "Точно как сказано":
            text = self._remove_fillers(text)
            text = self._remove_command_phrases(text)
            text = self._remove_repeated_words(text)

        # Stage 2. Punctuation and sentence structure.
        text = self._normalize_spacing(text)
        text = self._insert_sentence_boundaries(text)
        text = self._improve_dictation_sentence_flow(text)
        text = self._split_overlong_sentences(text)
        text = self._insert_commas(text)
        text = self._fix_ru_microgrammar(text)
        text = self._fix_punctuation_collisions(text)
        text = self._question_punctuation(text)
        text = self._fix_punctuation_collisions(text)
        text = self._basic_punctuation(text)
        text = self._capitalize_sentences(text)
        text = self._restore_preserved_terms(text, user_terms)

        # Stage 3. Optional grammar engine.
        if deep_grammar:
            text = self._apply_language_tool_if_available(text, language)
            text = self._normalize_spacing(text)
            text = self._fix_punctuation_collisions(text)
            text = self._capitalize_sentences(text)
            text = self._restore_preserved_terms(text, user_terms)

        # Stage 4. Mode-specific formatting.
        if mode == "Коротко":
            text = self._make_short(text)
        elif mode == "Деловой стиль":
            text = self._business_style(text)
        elif mode == "Развернуто":
            text = self._expanded_style(text)
        elif mode == "Продающий стиль":
            text = self._sales_style(text)
        elif mode == "Для ChatGPT / AI-промпт":
            text = self._prompt_style(text)
        elif mode == "Для кода":
            text = self._coding_style(text)

        return text.strip()

    def _make_short(self, text: str) -> str:
        sentences = re.split(r"(?<=[.!?])\s+", text)
        short = " ".join(sentences[:2]).strip()
        if len(short) > 280:
            short = short[:277].rstrip() + "..."
        return short

    def _business_style(self, text: str) -> str:
        lower = text.lower()
        if len(text) > 55 and any(word in lower for word in ["клиент", "материал", "задач", "стоим", "отправ", "договор", "счет", "счёт"]):
            return f"Здравствуйте!\n\n{text}\n\nС уважением."
        return text

    def _expanded_style(self, text: str) -> str:
        return f"{text}\n\nДополнительно можно уточнить детали, сроки и ожидаемый результат."

    def _sales_style(self, text: str) -> str:
        return f"{text}\n\nЕсли вам актуально — напишите, и я подскажу лучший вариант под вашу задачу."

    def _prompt_style(self, text: str) -> str:
        return (
            "Создай результат по следующему запросу. "
            "Сохрани смысл, сделай ответ структурированным, понятным и полезным.\n\n"
            f"Запрос: {text}"
        )

    def _coding_style(self, text: str) -> str:
        return (
            "Сформируй техническое решение по задаче ниже. "
            "Опиши архитектуру, шаги реализации, возможные ошибки и пример кода.\n\n"
            f"Задача: {text}"
        )
