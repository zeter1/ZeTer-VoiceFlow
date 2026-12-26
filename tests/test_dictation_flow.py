"""Recording and delivery through the real application mixins without external devices."""

import queue
import sys
import threading
import time
import unittest
from functools import partial
from io import BytesIO
from unittest.mock import Mock, patch

from voiceflow_app.app.controls import ControlsMixin
from voiceflow_app.app.ports import DeliveryResult
from voiceflow_app.app.realtime_delivery import RealtimeDeliveryController
from voiceflow_app.app.realtime_text_pipeline import RealtimeTextConfig, RealtimeTextPipeline
from voiceflow_app.app.realtime_worker import RealtimeWorkerEngine
from voiceflow_app.app.recording import RecordingMixin
from voiceflow_app.app.session_controller import HeadlessSessionController
from voiceflow_app.app.streaming import StreamingMixin
from voiceflow_app.app.ui import UiMixin
from voiceflow_app.app.worker_dispatch import WorkerDispatchMixin
from voiceflow_app.services.text_cleaner import LocalTextCleaner
from voiceflow_app.settings import AppSettings
from voiceflow_app.worker_messages import StreamResultPayload


class TestApp(UiMixin, ControlsMixin, RecordingMixin, StreamingMixin, WorkerDispatchMixin):
    @property
    def recording(self):
        return self.record_started_at is not None

    @property
    def recording_session_id(self):
        return self.session_controller.session_id

    @property
    def stream_inserted_text(self):
        return self.session_controller.committed_text

    def __init__(self):
        self.settings = self.session_settings = AppSettings()
        self.recorder = Mock(is_recording=False)
        self.transcriber = Mock(fallback=False)
        self.transcriber.backend_candidates.return_value = [("cpu", "int8")]
        self.cleaner = LocalTextCleaner()
        self.session_controller = HeadlessSessionController(self.recorder, self.transcriber, self.cleaner)
        self.realtime_text_pipeline = RealtimeTextPipeline(self.cleaner)
        self.text_inserter, self.voice_action_executor = Mock(), Mock()
        self.text_inserter.paste_current.return_value = DeliveryResult(ok=True)
        self.voice_action_executor.execute.return_value = DeliveryResult(ok=True)
        self.realtime_delivery = RealtimeDeliveryController(self.text_inserter, self.voice_action_executor)
        self.web, self.notifications, self.history = Mock(), Mock(), Mock()
        self.publish_state, self.publish_settings = Mock(), Mock()
        self.worker_queue = queue.Queue()
        self.streaming_stop_event = threading.Event()
        self.stream_context_reset_event = threading.Event()
        self.planned_model = "small"
        self.origin = "hotkey"
        self.current_app = self.started_app = "test.exe"
        self.update_target = Mock(return_value="test")
        self.raw = self.text = self.problem = self.busy = ""
        self.block_commands = self.draft_latched = self.finalizing_recording = self.panel_only = False
        self.guard = self.record_started_at = self.mic_test = None
        self.failure_id = self.revision = 0
        self.last = None
        self.failed_phrases = {}

    def speak(self, speech, *, end=False):
        raw, cleaned = self.realtime_text_pipeline.clean_for_commit(
            speech, RealtimeTextConfig(self.settings.mode, "ru"), keep_sentence_end=end
        )
        self._accept_fragment(StreamResultPayload(
            self.recording_session_id, raw, cleaned, "hotkey", "Вставлять фрагментами", end,
            {"sentence_pause": end},
        ))

    def pasted(self):
        return "".join(call.args[0] for call in self.text_inserter.paste_current.call_args_list)


class DictationTests(unittest.TestCase):
    def setUp(self):
        for path in ("worker_dispatch.log_category", "recording.log_category", "recording.log_exception",
                     "controls.log_exception", "background_tasks.log_exception"):
            self.enterContext(patch("voiceflow_app.app." + path))

    def test_stop_failure_keeps_audio_and_accepts_only_own_tail_once(self):
        app = TestApp()
        app.origin = "main"
        session = app.session_controller.start_capture()
        app.record_started_at = time.monotonic()
        app.recorder.is_recording = True

        def fail_stop():
            app.recorder.is_recording = False
            raise OSError("stop failed")

        app.recorder.stop_stream_keep_frames.side_effect = fail_stop
        app.stop_recording()
        self.assertTrue(app.streaming_stop_event.is_set())
        app._handle_worker_message("drained", session - 1)
        app.recorder.discard_frames.assert_not_called()
        app.history.store.assert_not_called()
        self.assertTrue(app.finalizing_recording)
        app.toggle_recording()
        self.assertEqual(app.recorder.start.call_count, 1)
        tail = StreamResultPayload(session, "Конец записи", "Конец записи.", "main", "Только превью", True)
        app._handle_worker_message("stream_result", tail)
        app._handle_worker_message("drained", session)
        app._handle_worker_message("drained", session)
        self.assertEqual(app.text, "Конец записи.")
        app.recorder.discard_frames.assert_called_once()
        app.history.store.assert_called_once()
        self.assertEqual(app.history.store.call_args.args[2], app.text)
        self.assertFalse(app.finalizing_recording)
        self.assertEqual(app.session_controller.start_capture(), session + 1)
        app.record_started_at = time.monotonic()
        app._handle_worker_message("stream_result", tail)
        self.assertEqual(app.text, "Конец записи.")

    def test_hotkey_stop_failure_keeps_commands_in_recovery(self):
        for phrase in ("Привет новая строка", "Привет команда отправить сообщение"):
            with self.subTest(phrase=phrase):
                app = TestApp()
                del app.update_target
                app.paste_target = "test"
                app.paused = False
                app.session_controller.start_capture()
                app.record_started_at = time.monotonic()
                app.recorder.is_recording = True
                app.recorder.stop_stream_keep_frames.side_effect = OSError("stop failed")
                with (
                    patch("voiceflow_app.app.recording.get_paste_target", return_value="test"),
                    patch("voiceflow_app.app.recording.application_name", return_value="test.exe"),
                ):
                    app.stop_recording()
                    app.recorder.is_recording = False
                    app.speak(phrase, end=True)
                self.assertIn(phrase, app.raw)
                self.assertEqual(len(app.failed_phrases), 1)
                app.text_inserter.paste_current.assert_not_called()
                app.voice_action_executor.execute.assert_not_called()

    def test_follow_uses_the_new_profile_for_final_audio(self):
        for initial, current, words, expected in (
            ("Чистый текст", "Дословно", "Спасибо за внимание!", "Спасибо за внимание!"),
            ("Чистый текст", "Дословно", "…", ""),
            ("Чистый текст", "Дословно", "Я", "Я"),
            ("Дословно", "Общение", "напиши пожалуйста готовый текст", "Готовый текст"),
            ("Дословно", "Чистый текст", "Спасибо за просмотр!", ""),
        ):
            with self.subTest(initial=initial, current=current):
                app = TestApp()
                del app.update_target
                app.settings = AppSettings(mode=initial, focus_policy="follow", app_modes={"other.exe": current})
                app.ensure_model = Mock(return_value=True)
                app.microphone_options = []
                app.recorder.mark_input_change.return_value = 0
                app.recorder.get_frames_since.return_value = ([object()], 1, 16000)
                app.recorder.split_at_change.return_value = None
                app.recorder.frames_to_wav.return_value = BytesIO(b"fixture")
                app.transcriber.transcribe.return_value = words
                stats = dict(duration=1.0, peak=0.1, rms=0.04, trailing_silence=0.2)
                engine = partial(RealtimeWorkerEngine, audio_stats=lambda frames, rate: stats)
                with (
                    patch("voiceflow_app.app.recording.get_paste_target", return_value="other"),
                    patch("voiceflow_app.app.recording.application_name", side_effect=lambda t: t + ".exe"),
                    patch("voiceflow_app.app.streaming.RealtimeWorkerEngine", engine),
                    patch("voiceflow_app.app.realtime_worker.log_info"),
                    patch("voiceflow_app.app.realtime_worker.log_dictation_text"),
                ):
                    app.toggle_recording("hotkey", "first", held=True)
                    self.assertTrue(app.recording)
                    app.update_target(sample_field=True)
                    app.stop_recording()
                    while app.finalizing_recording:
                        msg = app.worker_queue.get(timeout=5)
                        self.assertNotEqual(msg.kind.value, "stream_warning")
                        app._handle_worker_message(msg.kind.value, msg.payload)
                self.assertEqual(app.pasted(), expected)
                self.assertEqual(app.text, expected)

    def test_preflight_refreshes_explicit_device_for_both_start_paths(self):
        old = "3: USB микрофон — MME — 1 ch"
        new = "1: USB микрофон — MME — 2 ch"
        for action in ("test_microphone", "toggle_recording"):
            for devices, expected in (
                ([(1, new), (3, "3: Другой — MME — 1 ch")], 1),
                ([], None),
                ([(1, new), (2, new.replace("1:", "2:"))], None),
                (OSError("cannot list"), None),
            ):
                with self.subTest(action=action, devices=devices):
                    app = TestApp()
                    app.settings.microphone_label = old
                    app.microphone_options = [(3, old)]
                    app.ensure_model, app._start_worker = Mock(return_value=True), Mock()
                    with patch("voiceflow_app.app.controls.get_input_devices", side_effect=[devices]):
                        getattr(app, action)()
                    if expected is None:
                        app.recorder.start.assert_not_called()
                        self.assertEqual(app.settings.microphone_label, old)
                        self.assertTrue(app.problem)
                    else:
                        app.recorder.start.assert_called_once()
                        self.assertEqual(app.recorder.device, expected)
                        self.assertEqual(app.settings.microphone_label, new)

    def test_default_input_stays_system_selected(self):
        app = TestApp()
        app.microphone_options = [(1, "1: USB — MME — 1 ch")]
        with patch("voiceflow_app.app.controls.get_input_devices", return_value=[]):
            app.test_microphone()
        app.recorder.start.assert_called_once()
        self.assertIsNone(app.recorder.device)

    def test_legitimate_sentences_survive_including_literal_mode(self):
        for mode in ("Чистый текст", "Дословно"):
            app = TestApp()
            app.settings.mode = mode
            speech = "В конце скажите спасибо за внимание и назовите дату встречи"
            app.speak(speech, end=True)
            self.assertEqual(app.raw, speech)
            self.assertIn("назовите дату встречи", app.pasted())
        literal = TestApp()
        literal.settings.mode = "Дословно"
        literal.speak("Спасибо за внимание!", end=True)
        self.assertEqual(literal.pasted(), "Спасибо за внимание!")

    def test_explicit_marks_replace_automatic_punctuation_in_one_paste(self):
        for word, mark in (("точка", "."), ("запятая", ","), ("вопросительный знак", "?"),
                           ("восклицательный знак", "!")):
            for mode in ("Чистый текст", "Общение", "Дословно"):
                with self.subTest(word=word, mode=mode):
                    app = TestApp()
                    app.settings.mode = mode
                    app.speak("Привет. Команда " + word, end=True)
                    app.text_inserter.paste_current.assert_called_once()
                    app.voice_action_executor.execute.assert_not_called()
                    self.assertEqual(app.pasted().rstrip(), "Привет" + mark)
                    self.assertEqual(app.text, "Привет" + mark)
                    self.assertEqual(app.raw, app.text)

    def test_join_after_snippet_and_combined_or_separate_commands(self):
        for inputs, expected in (
            (["Привет команда запятая", "Иван"], "Привет, Иван"),
            (["Мой шаблон", "Иван"], "Добрый день, Иван"),
            (["Привет", "Запятая", "Иван"], "Привет, Иван"),
            (["Привет новая строка", "Иван"], "Привет\nИван"),
            (["Привет", "Новый абзац", "Иван"], "Привет\n\nИван"),
            (["Привет", "Пробел", "Иван"], "Привет Иван"),
        ):
            with self.subTest(inputs=inputs):
                app = TestApp()
                app.settings.mode = "Общение"
                app.settings.snippets = {"мой шаблон": "Добрый день,"}
                app.voice_action_executor.execute.side_effect = lambda cmd: app.text_inserter.paste_current(cmd["value"])
                for phrase in inputs:
                    app.speak(phrase)
                self.assertEqual(app.pasted().rstrip(), expected)
                self.assertEqual(app.text, expected)

    def test_numbers_keep_their_separators_in_clean_text(self):
        app = TestApp()
        app.speak("Версия 2.5.1 выйдет в 12:30,размер 2,5 МБ", end=True)
        self.assertIn("2.5.1", app.text)
        self.assertIn("12:30, размер 2,5", app.text)
        self.assertEqual(app.text, app.pasted().rstrip())

    def test_separator_uses_only_successful_commits_in_the_same_field(self):
        app = TestApp()
        app.settings.mode = "Общение"
        app.text_inserter.paste_current.side_effect = [
            DeliveryResult(ok=False), DeliveryResult(ok=True), DeliveryResult(ok=True)
        ]
        app.speak("Привет команда запятая")
        self.assertEqual(app.stream_inserted_text, "")
        self.assertEqual(app.failed_phrases, {1: "Привет,"})
        app.speak("Проверка")
        self.assertEqual(app.text_inserter.paste_current.call_args.args[0], "Проверка")
        self.assertEqual(app.stream_inserted_text, "Проверка")
        app.recorder.mark_input_change.return_value = 0
        app._mark_target_boundary()
        app.speak("Заново")
        self.assertEqual(app.text_inserter.paste_current.call_args.args[0], "Заново")

    def test_chat_style_is_applied_after_pause_detection(self):
        for text, expected in (("Привет.", "Привет"), ("Привет", "Привет"), ("Как дела?", "Как дела?"),
                               ("Готово!", "Готово!"), ("Привет команда точка", "Привет.")):
            with self.subTest(text=text):
                app = TestApp()
                app.settings.mode = "Общение"
                app.speak(text, end=True)
                self.assertEqual(app.text, expected)
                self.assertEqual(app.pasted().rstrip(), expected)

    def test_stale_grammar_warning_cannot_overwrite_a_newer_document(self):
        app = TestApp()
        app.text = "Обновлённый документ"
        app.revision = 15
        app.task_done("rewrite", 14, None, grammar_failed=True)
        self.assertEqual(app.text, "Обновлённый документ")
        self.assertFalse(app.problem)

    def test_grammar_failure_is_visible_and_retry_uses_fresh_tool(self):
        for fail_at in ("init", "correct", "empty"):
            with self.subTest(fail_at=fail_at):
                app = TestApp()
                app.settings.deep_grammar = True
                app.text = "Исходная фраза"
                bad, good = Mock(), Mock()
                if fail_at == "empty":
                    bad.correct.return_value = " "
                else:
                    bad.correct.side_effect = RuntimeError("private contents")
                good.correct.return_value = "Исправленная фраза."
                module = Mock()
                module.LanguageTool.side_effect = [OSError("no Java") if fail_at == "init" else bad, good]
                with patch.dict(sys.modules, {"language_tool_python": module}):
                    for attempt in range(2):
                        app.start_task("rewrite")
                        msg = app.worker_queue.get(timeout=5)
                        self.assertEqual(app.busy, "Обработка")
                        app._handle_worker_message(msg.kind.value, msg.payload)
                        self.assertFalse(app.busy)
                        if attempt == 0:
                            self.assertIn("LanguageTool", app.problem)
                            self.assertNotIn("private contents", app.problem)
                            self.assertIn("Исходная фраза", app.text)
                self.assertEqual(module.LanguageTool.call_count, 2)
                self.assertEqual(app.text, "Исправленная фраза.")
                self.assertFalse(app.problem)
                if fail_at != "init":
                    bad.close.assert_called_once()
