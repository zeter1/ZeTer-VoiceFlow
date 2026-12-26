"""GrammarRules for LocalTextCleaner."""

from __future__ import annotations

import re


class GrammarUnavailable(RuntimeError):
    """The requested LanguageTool pass could not return a usable correction."""


class GrammarRules:
    def _fix_ru_microgrammar(self, text: str) -> str:
        # Conservative local grammar normalizations for dictated Russian.
        text = re.sub(r"(?i)\bболее\s+точнее\b", "точнее", text)
        text = re.sub(r"(?i)\bболее\s+лучше\b", "лучше", text)
        text = re.sub(r"(?i)\bболее\s+хуже\b", "хуже", text)
        text = re.sub(r"(?i)\bболее\s+плохо\b", "хуже", text)
        text = re.sub(r"(?i)\bдовольно\s+таки\b", "довольно-таки", text)
        text = re.sub(r"(?i)\bвсе\s+таки\b", "всё-таки", text)
        text = re.sub(r"(?i)\bвсё\s+таки\b", "всё-таки", text)
        text = re.sub(r"(?i)\bшел\b", "шёл", text)
        text = re.sub(r"(?i)\bшла\b", "шла", text)
        text = re.sub(r"(?i)\bя\s+буду\s+смогу\b", "я смогу", text)
        text = re.sub(r"(?i)\bмы\s+будем\s+сможем\b", "мы сможем", text)
        text = re.sub(r"(?i)\bне\s+успеваю\s+сделать\b", "не успеваю сделать", text)
        text = re.sub(r"(?i)\bв\s+течении\b", "в течение", text)
        text = re.sub(r"(?i)\bпо\s+приезду\b", "по приезде", text)
        text = re.sub(r"(?i)\bсогласно\s+([а-яё]+ого)\b", r"согласно \1", text)
        return text

    def _apply_language_tool_if_available(self, text: str, language: str) -> str:
        lang = self._map_language_tool_code(language, text)
        try:
            import language_tool_python  # type: ignore

            tool = self._language_tool_cache.get(lang)
            if tool is None:
                tool = language_tool_python.LanguageTool(lang)
                self._language_tool_cache[lang] = tool
            corrected = tool.correct(text)
            if not isinstance(corrected, str) or not corrected.strip():
                raise ValueError("Empty LanguageTool result")
            return corrected.strip()
        except Exception as exc:
            # A stopped Java server must not poison later manual attempts.
            failed = self._language_tool_cache.pop(lang, None)
            if failed is not None:
                try:
                    failed.close()
                except Exception as close_error:
                    exc.add_note(f"LanguageTool cleanup: {type(close_error).__name__}")
            raise GrammarUnavailable from exc

    def _map_language_tool_code(self, language: str, text: str) -> str:
        if language == "en":
            return "en-US"
        if language == "es":
            return "es"
        if language == "fr":
            return "fr"
        if language == "de":
            return "de-DE"
        if language == "ru":
            return "ru-RU"
        return "ru-RU" if re.search(r"[а-яёА-ЯЁ]", text) else "en-US"
