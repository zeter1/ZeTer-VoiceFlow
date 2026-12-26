"""NormalizationRules for LocalTextCleaner."""

from __future__ import annotations

import re
from typing import Optional


class NormalizationRules:
    def _parse_custom_terms(self, custom_terms: str) -> dict[str, str]:
        result: dict[str, str] = {}
        for term in re.split(r"[,;\n]", custom_terms or ""):
            term = term.strip()
            if len(term) >= 2:
                result[term.lower()] = term
        return result

    def _remove_repeated_spaces(self, text: str) -> str:
        text = re.sub(r"[ \t\r\f\v]+", " ", text)
        text = re.sub(r" *\n+ *", lambda m: "\n" * m.group(0).count("\n"), text)
        return text.strip()

    def _normalize_quotes_and_symbols(self, text: str) -> str:
        text = text.replace("…", "...")
        text = text.replace("—", " — ").replace("–", " — ")
        text = text.replace("« ", "«").replace(" »", "»")
        return text

    def _apply_spoken_punctuation(self, text: str) -> str:
        # Spoken punctuation is common in dictation and should not remain as words.
        replacements = [
            (r"(?i)\s+опусти\s+строку\s+", "\n"),
            (r"(?i)\s+строка\s+ниже\s+", "\n"),
            (r"(?i)\s+следующая\s+строка\s+", "\n"),
            (r"(?i)\s+перейди\s+на\s+новую\s+строку\s+", "\n"),
            (r"(?i)\s+новая\s+строка\s+", "\n"),
            (r"(?i)\s+опусти\s+абзац\s+", "\n\n"),
            (r"(?i)\s+новый\s+абзац\s+", "\n\n"),
            (r"(?i)\s+точка\s+", ". "),
            (r"(?i)\s+запятая\s+", ", "),
            (r"(?i)\s+(?:знак\s+вопроса|вопросительный\s+знак)\s+", "? "),
            (r"(?i)\s+(?:знак\s+восклицания|восклицательный\s+знак|знак\s+внимания)\s+", "! "),
            (r"(?i)\s+двоеточие\s+", ": "),
            (r"(?i)\s+точка\s+с\s+запятой\s+", "; "),
            (r"(?i)\s+вопросительный\s+знак\s+", "? "),
            (r"(?i)\s+восклицательный\s+знак\s+", "! "),
            (r"(?i)\s+тире\s+", " — "),
            (r"(?i)\s+открой\s+кавычки\s+", " «"),
            (r"(?i)\s+закрой\s+кавычки\s+", "» "),
        ]
        text = " " + text + " "
        for pattern, repl in replacements:
            text = re.sub(pattern, repl, text)
        return text.strip()

    def _fix_common_transcription_words(self, text: str) -> str:
        for wrong, right in sorted(self.RU_REPLACEMENTS.items(), key=lambda x: len(x[0]), reverse=True):
            pattern = rf"(?i)(?<![\w-]){re.escape(wrong)}(?![\w-])"
            text = re.sub(pattern, right, text)
        return text

    def _restore_preserved_terms(self, text: str, user_terms: Optional[dict[str, str]] = None) -> str:
        terms = dict(self.PRESERVE_TERMS)
        if user_terms:
            terms.update(user_terms)
        for raw, proper in sorted(terms.items(), key=lambda x: len(x[0]), reverse=True):
            pattern = rf"(?i)(?<![\w-]){re.escape(raw)}(?![\w-])"
            text = re.sub(pattern, proper, text)
        return text

    def _remove_repeated_words(self, text: str) -> str:
        # Repeat pass handles "я я", "это это" and short accidental stutters.
        previous = None
        while previous != text:
            previous = text
            text = re.sub(r"(?i)\b([а-яёa-z0-9_-]{2,})\s+\1\b", r"\1", text)
        return text.strip()

    def _remove_fillers(self, text: str) -> str:
        fillers = sorted(self.RU_FILLERS + self.EN_FILLERS, key=len, reverse=True)
        for filler in fillers:
            text = re.sub(rf"(?i)(^|[\s,.;:!?]){re.escape(filler)}(?=\s|,|\.|;|:|!|\?|$)", r"\1", text)
        text = re.sub(r"[ \t\r\f\v]+", " ", text)
        text = re.sub(r"\s+([,.!?;:])", r"\1", text)
        return text.strip(" ,")

    def _remove_command_phrases(self, text: str) -> str:
        replacements = [
            r"(?i)^напиши\s+(?:пожалуйста\s+)?(?:клиенту|ей|ему|им|мне)?\s*(?:что|такой текст|сообщение)?\s*",
            r"(?i)^скажи\s+(?:пожалуйста\s+)?(?:клиенту|ей|ему|им|мне)?\s*(?:что)?\s*",
            r"(?i)^сделай\s+(?:мне\s+)?(?:текст|сообщение|письмо|пост|заметку)\s*(?:что|про|о том что)?\s*",
            r"(?i)^напечатай\s+(?:пожалуйста\s+)?(?:что)?\s*",
            r"(?i)^вставь\s+(?:пожалуйста\s+)?(?:что)?\s*",
            r"(?i)^запиши\s+(?:пожалуйста\s+)?(?:что)?\s*",
            r"(?i)^write\s+(?:a\s+)?(?:message|email|post|note)\s*(?:that)?\s*",
        ]
        for pattern in replacements:
            text = re.sub(pattern, "", text).strip()
        return text
