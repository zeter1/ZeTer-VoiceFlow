"""PunctuationRules for LocalTextCleaner."""

from __future__ import annotations

import re


class PunctuationRules:
    def _normalize_spacing(self, text: str) -> str:
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\s+([,.!?;:])", r"\1", text)
        # A decimal, version number or time may have punctuation between digits.
        text = re.sub(r"(?!(?<=\d)[.,:]\d)([,.!?;:])([^\s»\)])", r"\1 \2", text)
        text = re.sub(r"\s+—\s+", " — ", text)
        text = re.sub(r"\n\s+", "\n", text)
        return text.strip()

    def _insert_sentence_boundaries(self, text: str) -> str:
        text = re.sub(r"(?i)\s+(?:и|а)\s+потом\s+", ". Потом ", text)
        text = re.sub(r"(?i)\s+(?:и|а)\s+дальше\s+", ". Дальше ", text)
        text = re.sub(r"(?i)\s+(?:и|а)\s+после\s+этого\s+", ". После этого ", text)
        text = re.sub(r"(?i)\s+и\s+в\s+итоге\s+", ". В итоге ", text)
        for cue in sorted(self.HARD_SENTENCE_CUES, key=len, reverse=True):
            pattern = rf"(?i)(?<=[а-яёa-z0-9\)])\s+({re.escape(cue)})\s+"

            def hard_sentence_repl(match: re.Match[str], cue: str = cue) -> str:
                clause = re.split(r"[.!?\n]", match.string[:match.start()])[-1].strip()
                clause_lower = clause.lower()
                # Do not split short phrases like "А теперь", "давай теперь"
                # or "давайте дальше". Logs showed these becoming
                # "А. Теперь" / "Давай. Теперь" in realtime text.
                if cue in {"теперь", "дальше", "потом"}:
                    if len(clause) < 18 or re.match(r"^(?:а|и\s+)?давай(?:те)?(?:\s+\S+){0,6}$", clause_lower):
                        return f" {match.group(1).lower()} "
                return f". {match.group(1).capitalize()} "

            text = re.sub(pattern, hard_sentence_repl, text)
        text = re.sub(r"(?i)\b(?:и|а)\.\s+(Потом|Дальше|После этого|В итоге)\b", r". \1", text)
        return text

    def _improve_dictation_sentence_flow(self, text: str) -> str:
        # Realtime chunks are cleaned separately, so we add a small layer of
        # dictation-specific sentence cues that Whisper often leaves as commas.
        def sentence_cue_repl(match: re.Match[str]) -> str:
            cue = match.group(1)
            prefix = match.string[:match.start()]
            clause = re.split(r"[.!?\n]", prefix)[-1].strip()
            cue_lower = cue.lower()
            question_like = cue_lower in {
                "почему", "зачем", "как вообще", "не будет ли", "может быть",
                "а почему", "а как", "а что", "сколько", "куда именно",
            }
            last_word_match = re.search(r"(?i)([а-яёa-z]+)\s*$", clause)
            last_word = last_word_match.group(1).lower() if last_word_match else ""
            if last_word in {"и", "а", "но"} and not cue_lower.startswith(last_word + " "):
                return match.group(0)

            short_cue = cue_lower in {
                "давайте", "давай", "давайте теперь", "надо", "иногда", "он не всегда",
                "он видел", "у меня", "и меня это", "я не могу", "поэтому", "из-за этого",
                "в этом случае", "в любом случае", "получается", "получается что",
                "главное", "самое главное", "смотри", "сейчас", "сначала", "посмотрим",
                "вот почему", "по факту", "на самом деле", "это значит", "это означает",
                "и еще", "и ещё", "еще", "ещё", "так вот", "в целом", "с одной стороны",
                "с другой стороны", "отдельный момент", "следующая проблема", "следующая штука",
            }
            # Do not split indirect questions. Logs showed bad output like
            # "Но я не понимаю. Почему..." instead of "не понимаю, почему...".
            clause_lower = clause.lower().strip(" ,;:")
            if cue_lower in {"почему", "зачем", "как вообще", "а почему", "а как", "а что"}:
                if re.search(r"\b(?:не\s+понимаю|не\s+знаю|непонятно|не\s+понял|не\s+поняла|не\s+ясно)$", clause_lower):
                    return match.group(0)
            if cue_lower == "это" and clause.lower().startswith("давайте"):
                short_cue = True
            if cue_lower == "это" and not clause.lower().startswith("давайте") and len(clause) < 35:
                return match.group(0)
            if len(clause) < (12 if short_cue else 28) and not question_like:
                return match.group(0)
            return f". {cue[0].upper() + cue[1:]} "

        for cue in sorted(self.DICTATION_SENTENCE_CUES, key=len, reverse=True):
            pattern = rf"(?i)(?<![.!?\n])\s+({re.escape(cue)})\s+"
            text = re.sub(pattern, sentence_cue_repl, text)

        text = re.sub(r"(?i)\b(да уж|может быть|скорее всего|наверное|вероятно|кстати|если честно|честно говоря|по факту|на самом деле)\s+", lambda m: f"{m.group(1).capitalize()}, ", text)
        # "по сути дела" is a single colloquial phrase. Do not rewrite it
        # into the unnatural "По сути, дела" during realtime cleanup.
        text = re.sub(r"(?i)\bпо сути\s+(?!дела\b)", lambda m: f"{m.group(0).strip().capitalize()}, ", text)
        text = re.sub(r"(?i)\bсразу\s+то\s+что\b", "сразу то, что", text)
        text = re.sub(r"(?i)\bдело\s+в\s+том\s+что\b", "дело в том, что", text)
        text = re.sub(r"(?i)\bпотому\s+что\s+это\b", "потому что это", text)
        text = re.sub(r"(?i)\bэто\s+значит\s+что\b", "это значит, что", text)
        text = re.sub(r"(?i)\bэто\s+означает\s+что\b", "это означает, что", text)
        text = re.sub(r"(?i)\bполучается\s+что\b", "получается, что", text)
        text = re.sub(r"(?i)\bя\s+думаю\s+что\b", "я думаю, что", text)
        text = re.sub(r"(?i)\bмне\s+кажется\s+что\b", "мне кажется, что", text)
        text = re.sub(r"(?i)\bя\s+понимаю\s+что\b", "я понимаю, что", text)
        text = re.sub(r"(?i)\bя\s+вижу\s+что\b", "я вижу, что", text)
        text = re.sub(r"(?i)\bпроблема\s+в\s+том\s+что\b", "проблема в том, что", text)
        text = re.sub(r"(?i)\bвопрос\s+в\s+том\s+что\b", "вопрос в том, что", text)
        text = re.sub(r"(?i)\bситуация\s+в\s+том\s+что\b", "ситуация в том, что", text)
        text = re.sub(r"(?i)\bс\s+одной\s+стороны\s+", "с одной стороны, ", text)
        text = re.sub(r"(?i)\bс\s+другой\s+стороны\s+", "с другой стороны, ", text)
        text = re.sub(r"(?i)\bв\s+целом\s+", "в целом, ", text)
        text = re.sub(r"(?i)\bтак\s+вот\s+", "так вот, ", text)
        return text

    def _question_punctuation(self, text: str) -> str:
        parts = re.split(r"(?<=[.!?])\s+", text)
        result: list[str] = []
        for part in parts:
            sentence = part.strip()
            if not sentence:
                continue
            lower = sentence.lower()
            trailing_ellipsis = bool(re.search(r"(?:\.{2,}|…)[\s.!?…]*$", sentence))
            is_question = any(
                lower.startswith(cue + " ") or lower.startswith(cue + ",") or lower == cue
                for cue in self.QUESTION_START_CUES
            )
            # A bare "ли" is too broad for realtime dictation: phrases like
            # "то ли правила срезались" were incorrectly converted into
            # "срезались,?". Keep only clear question patterns.
            is_question = is_question or bool(re.search(
                r"(?i)\b(?:разве|неужели)\b|\b(?:можно|нужно|надо|стоит|будет|есть|получится|сможет|могу|можем)\s+ли\b",
                sentence[:120],
            ))
            if is_question and not trailing_ellipsis and len(sentence) <= 180 and not lower.startswith("как только"):
                # Do not leave broken combinations like ",?" or ";?" when a
                # streaming chunk ended with a comma.
                sentence = re.sub(r"[,:;]\s*$", "", sentence).rstrip()
                if sentence.endswith("."):
                    sentence = sentence[:-1].rstrip() + "?"
                elif not re.search(r"[!?…]$", sentence):
                    sentence = sentence.rstrip() + "?"
            result.append(sentence)
        return " ".join(result)

    def _split_overlong_sentences(self, text: str) -> str:
        parts = re.split(r"(?<=[.!?])\s+", text)
        result: list[str] = []
        for sentence in parts:
            if len(sentence) <= 170:
                result.append(sentence)
                continue
            sentence = re.sub(r"(?i)\s+(но|зато|при этом|поэтому|из-за этого|после этого|дальше|потом|в итоге|в этом случае|в любом случае|у меня|давайте|давай|иногда|надо|получается|главное|самое главное|смотри|сначала|сейчас|на самом деле)\s+", r". \1 ", sentence)
            sentence = re.sub(r"(?i)\s+(и еще|и ещё)\s+", r". Ещё ", sentence)
            result.extend(re.split(r"(?<=[.!?])\s+", sentence))
        return " ".join(part.strip() for part in result if part.strip())

    def _insert_commas(self, text: str) -> str:
        intro_words = [
            "пожалуйста", "кажется", "возможно", "наверное", "вероятно", "конечно",
            "к сожалению", "к счастью", "во-первых", "во-вторых", "с одной стороны", "с другой стороны",
            "честно говоря", "если честно", "на мой взгляд", "по-моему", "как минимум", "как правило",
            "кстати", "например", "скорее всего", "может быть", "по сути", "по факту", "на самом деле",
        ]
        for word in sorted(intro_words, key=len, reverse=True):
            if word == "по сути":
                pattern = rf"(?i)(^|[.!?]\s+)({re.escape(word)})(\s+)(?!дела\b)"
            else:
                pattern = rf"(?i)(^|[.!?]\s+)({re.escape(word)})(\s+)"
            text = re.sub(pattern, lambda m: f"{m.group(1)}{m.group(2).capitalize()}, ", text)

        middle_intro_words = [
            "кажется", "возможно", "наверное", "вероятно", "конечно", "к сожалению", "к счастью",
            "кстати", "например", "скорее всего", "может быть", "честно говоря", "если честно",
            "на мой взгляд", "по-моему", "как правило", "по сути", "по факту",
        ]
        for word in sorted(middle_intro_words, key=len, reverse=True):
            if word == "по сути":
                pattern = rf"(?i)(?<=[а-яёa-z0-9])\s+({re.escape(word)})\s+(?!дела\b)(?=[а-яёa-z0-9])"
            else:
                pattern = rf"(?i)(?<=[а-яёa-z0-9])\s+({re.escape(word)})\s+(?=[а-яёa-z0-9])"
            text = re.sub(pattern, r", \1, ", text)

        after_intro_words = ["например", "кстати", "во-первых", "во-вторых", "главное", "самое главное", "смотри", "слушай"]
        for word in sorted(after_intro_words, key=len, reverse=True):
            text = re.sub(rf"(?i)\b({re.escape(word)})\s+(?=[а-яёa-z0-9])", r"\1, ", text)

        text = re.sub(r"(?i)(?<![,.!?;:])\s+(то есть|то бишь|а именно)\s+", r", \1 ", text)
        text = re.sub(r"(?i)\b(дело|проблема|суть)\s+в\s+том\s+что\b", r"\1 в том, что", text)
        text = re.sub(r"(?i)\b(важно|главное)\s+то\s+что\b", r"\1 то, что", text)
        text = re.sub(r"(?i)\b(если|когда|пока|хотя)\s+([^.!?]{8,90}?)\s+(то|тогда)\s+", r"\1 \2, \3 ", text)
        for conj in sorted(self.COMMA_BEFORE, key=len, reverse=True):
            pattern = rf"(?i)(?<![,.!?;:])\s+({re.escape(conj)})\s+"
            text = re.sub(pattern, r", \1 ", text)
        text = re.sub(r"(?i)не только\s+(.+?)\s+но и\s+", r"не только \1, но и ", text)
        text = re.sub(r"(?i)как\s+(.{3,70}?)\s+так и\s+", r"как \1, так и ", text)
        text = re.sub(r"(?i)как\s+только\s+", "как только ", text)
        text = re.sub(r"(?i)\bпотому,\s+что\b", "потому что", text)
        text = re.sub(r"(?i)\bтак,\s+как\b", "так как", text)
        text = re.sub(r"(?i)\bкак,\s+будто\b", "как будто", text)
        text = re.sub(r"(?i)\bчто,\s+если\b", "что если", text)
        text = re.sub(r"(?i)\bи,\s+что\s+(делать|нужно|надо|можно|будет|получится|лучше)\b", r"и что \1", text)
        text = re.sub(r"(?i)\bчто\s+делать\s+если\b", "что делать, если", text)
        # Remove common false commas caused by the broad conjunction heuristic.
        text = re.sub(r"(?i)^А,\s+", "А ", text)
        text = re.sub(r"(?i)\bа,\s+(если|когда|как|почему|зачем|что|куда|где)\b", r"а \1", text)
        text = re.sub(r"(?i)\bи,\s+что\b", "и что", text)
        text = re.sub(r"(?i)\bну,\s+что\b", "ну что", text)
        text = re.sub(r"(?i)\bпо сути,\s+дела\b", lambda m: "По сути дела" if m.group(0)[0].isupper() else "по сути дела", text)
        text = re.sub(r"(?<=[а-яёa-z0-9])\s+По сути дела\b", " по сути дела", text)
        return text

    def _fix_punctuation_collisions(self, text: str) -> str:
        text = re.sub(r"\s+([,.!?;:])", r"\1", text)
        text = re.sub(r",\s*,+", ",", text)
        # Whisper often emits ellipsis for unfinished realtime chunks. For
        # dictation this usually becomes noisy ".." / "..." in the inserted
        # text, so collapse repeated dots to a single normal sentence dot.
        text = re.sub(r"(?:\.\s*){2,}", ".", text)
        text = re.sub(r"([.!?])\s*,", r"\1", text)
        text = re.sub(r",\s*([.!?])", r"\1", text)
        text = re.sub(r"\.\s*\?", "?", text)
        text = re.sub(r"\?\s*\.", "?", text)
        text = re.sub(r"!\s*\.", "!", text)
        text = re.sub(r"(?i)\bа,\s+(если|когда|как|почему|зачем|что|куда|где)\b", r"а \1", text)
        text = re.sub(r"(?i)\bи,\s+что\b", "и что", text)
        text = re.sub(r"(?i)\bну,\s+что\b", "ну что", text)
        text = re.sub(r"(?i)\bпо сути,\s+дела\b", lambda m: "По сути дела" if m.group(0)[0].isupper() else "по сути дела", text)
        text = re.sub(r"(?<=[а-яёa-z0-9])\s+По сути дела\b", " по сути дела", text)
        text = re.sub(r"[ \t\r\f\v]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = re.sub(r"\s+\n", "\n", text)
        return text.strip()

    def _basic_punctuation(self, text: str) -> str:
        if not re.search(r"[.!?…]$", text):
            text += "."
        return text

    def _capitalize_sentences(self, text: str) -> str:
        def cap_match(match: re.Match[str]) -> str:
            return match.group(1) + match.group(2).upper()
        text = text.strip()
        if text:
            text = text[0].upper() + text[1:]
        text = re.sub(r"(^|[.!?]\s+)([а-яёa-z])", cap_match, text)
        text = re.sub(r"(\n\s*)([а-яёa-z])", cap_match, text)
        return text
