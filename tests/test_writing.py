"""Formatting, profiles, substitutions and dictation plans."""

import unittest

from voiceflow_app.app.realtime_text_pipeline import RealtimeTextConfig, RealtimeTextPipeline
from voiceflow_app.core.preferences import PROFILES
from voiceflow_app.core.writing import expand, parse_speech, render, revise_times
from voiceflow_app.services.text_cleaner import LocalTextCleaner
from voiceflow_app.settings import AppSettings


class WritingTests(unittest.TestCase):
    def setUp(self):
        self.cleaner = LocalTextCleaner()
        self.pipeline = RealtimeTextPipeline(self.cleaner)

    def plan(self, phrase, settings=None, origin="hotkey"):
        raw, clean = self.pipeline.clean_for_commit(phrase, RealtimeTextConfig("Чистый текст", "ru"))
        return self.pipeline.plan_stream_result(
            raw,
            clean,
            previous_inserted_text="",
            origin=origin,
            stream_mode="Вставлять фрагментами",
            insert_edited_text=True,
            settings=settings or AppSettings(),
        )

    def test_speech_only_guard(self):
        for phrase in ("Отправь сообщение", "Очисти поле", "Удали слово", "Отмена"):
            self.assertFalse(self.plan(phrase).execute_command)
            self.assertTrue(self.plan("Команда, " + phrase).execute_command)
            self.assertFalse(self.plan("Команда, " + phrase, origin="main").execute_command)
            self.assertFalse(
                self.plan("Команда, " + phrase, AppSettings(commands_enabled=False)).execute_command
            )
        self.assertTrue(self.plan("Новая строка").execute_command)
        self.assertFalse(self.plan("Новая строка").insertion)
        self.assertFalse(parse_speech("Мы обсуждаем команду отправки")[1])

    def test_no_execution_from_substitutions(self):
        for field in ("aliases", "snippets"):
            settings = AppSettings(**{field: {"громко": "Команда очисти поле"}})
            result = self.plan("Громко.", settings)
            self.assertFalse(result.execute_command)
            self.assertEqual(result.insertion.text, "Команда очисти поле")

    def test_multiline_original_template(self):
        snippet = "Мои работы\nhttps://dkoles.com/\nС уважением."
        plan = self.plan("Вставь портфолио.", AppSettings(snippets={"вставь портфолио": snippet}))
        self.assertEqual(plan.cleaned, snippet)
        self.assertEqual(plan.insertion.paste_text, snippet)
        self.assertIsNone(plan.command)

    def test_adjacent_literal_pastes(self):
        for prefs, first, last, result in [
            (AppSettings(mode="Дословно"), "Добрый день", "Коллеги и друзья", "Добрый день Коллеги и друзья"),
            (AppSettings(aliases={"войс": "Voice", "флоу": "Flow"}), "войс", "флоу", "Voice Flow"),
        ]:
            a = self.plan(first, prefs).insertion
            b = self.pipeline.plan_stream_result(
                last,
                last,
                previous_inserted_text=a.text,
                origin="hotkey",
                stream_mode="Вставлять фрагментами",
                insert_edited_text=True,
                settings=prefs,
            ).insertion
            self.assertEqual((a.paste_text + b.paste_text).strip(), result)

    def test_longest_literal_single_pass(self):
        self.assertEqual(
            expand("войс флоу и войс", {"войс": "флоу", "войс флоу": "VoiceFlow", "флоу": "X"}, {}),
            "VoiceFlow и флоу",
        )
        self.assertEqual(expand("Код 42", {"код": r"\1"}, {}), r"\1 42")

    def test_seven_profiles(self):
        examples = [
            ("Чистый текст", "текст", "Текст"),
            ("Деловой стиль", "Привет, Иван", "Здравствуйте"),
            ("Общение", "Привет.", "Привет"),
            ("Программирование", "api точка py", "api.py"),
            ("Для нейросетей", "Задача проверить данные", "Задача:"),
            ("Сценарий", "Кадр город", "КАДР"),
            ("Дословно", "э, ну это...", "э, ну это..."),
        ]
        self.assertEqual(set(PROFILES), {mode for mode, _, _ in examples})
        for mode, source, expected in examples:
            with self.subTest(mode=mode):
                output = render(self.cleaner, source, AppSettings(mode=mode))
                self.assertIn(expected, output)
                if mode == "Общение":
                    self.assertFalse(output.endswith("."))

    def test_correction_is_narrow(self):
        text = "Встречаемся завтра в пять, нет, в шесть вечера"
        self.assertEqual(revise_times(text), "Встречаемся завтра в шесть вечера")
        self.assertIn("в пять", self.plan(text).raw)
        self.assertNotIn("в пять", self.plan(text, origin="main").cleaned)
        self.assertEqual(revise_times("Сказал нет, в другой раз"), "Сказал нет, в другой раз")

    def test_whole_phrase_formats_corrections_and_numbered_items(self):
        phrase = "Встречаемся завтра в пять, нет, в шесть вечера"
        whole = AppSettings(delivery="phrase")
        self.assertNotIn("в пять", self.plan(phrase, whole).cleaned)
        self.assertIn("в пять", self.plan(phrase, AppSettings(delivery="live")).cleaned)
        raw = "Пункт один купить хлеб пункт два забрать заказ"
        formatted = self.plan(raw, whole).cleaned
        self.assertIn("1. купить хлеб", formatted)
        self.assertIn("\n2. забрать заказ", formatted)
        self.assertNotIn("2.", self.plan("Пункт один и пункт три", whole).cleaned)
