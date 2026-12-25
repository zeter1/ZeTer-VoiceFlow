"""Windows-independent regression cases. All persistence uses temporary paths."""

from dataclasses import replace
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
import ctypes
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from voiceflow_app.app.hotkeys import HotkeyMixin
from voiceflow_app.app.realtime_text_pipeline import RealtimeTextConfig, RealtimeTextPipeline
from voiceflow_app.app.session_controller import HeadlessSessionController, SessionTranscriptionRequest
from voiceflow_app.app.worker_dispatch import WorkerDispatchMixin
from voiceflow_app.app.recording import RecordingMixin
from voiceflow_app.core.preferences import PROFILES, checked
from voiceflow_app.core.writing import expand, parse_speech, render, revise_times
from voiceflow_app.cuda_runtime import CUDA_BAD_TRANSCRIPT, CUDA_VALIDATED, CudaRuntimeProbe, recognized_probe
from voiceflow_app.desktop_delivery import CurrentTargetTextInsertionAdapter, CurrentTargetVoiceActionAdapter
from voiceflow_app.history import History
from voiceflow_app.services.local_ai import preview
from voiceflow_app.services.text_cleaner import LocalTextCleaner
from voiceflow_app.settings import AppSettings, SettingsStore
from voiceflow_app.worker_messages import HotkeyPressedPayload, StreamResultPayload

HERE = Path(__file__).resolve().parents[1]


class Rules(unittest.TestCase):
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

    def test_only_local_models(self):
        tags = {"models": [{"name": "demo:latest", "size": 1000}]}
        with patch(
            "voiceflow_app.services.local_ai._request",
            side_effect=[tags, {"model_info": {"x": 1}, "remote_host": "outside"}],
        ) as req:
            with self.assertRaises(ValueError):
                preview("demo", "Текст", "Сценарий")
            self.assertEqual(req.call_count, 2)
        with patch(
            "voiceflow_app.services.local_ai._request",
            side_effect=[tags, {"model_info": {"x": 1}}, {"done": True, "response": "Ответ"}],
        ) as req:
            self.assertEqual(preview("demo", "Текст", "Сценарий"), "Ответ")
            self.assertEqual(req.call_args.args[0], "generate")
            self.assertFalse(req.call_args.args[1]["stream"])


class Persistence(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name) / "Тест с пробелами"
        self.path = self.directory / "settings.json"
        files = patch.multiple(
            "voiceflow_app.settings",
            SETTINGS_DIR=self.directory,
            SETTINGS_PATH=self.path,
            LEGACY_SETTINGS_PATH=self.directory / "legacy.json",
            log_info=Mock(),
            log_exception=Mock(),
            log_warning=Mock(),
        )
        files.start()
        self.addCleanup(files.stop)
        self.addCleanup(setattr, SettingsStore, "recovery_notice", "")
        self.addCleanup(setattr, SettingsStore, "protect_primary", False)
        self.hist = History(self.directory / "history.sqlite3")

    def test_validation_migration(self):
        self.assertEqual(SettingsStore._settings_from_data({"mode": "Для кода"}).mode, "Программирование")
        self.assertEqual(SettingsStore._settings_from_data({"mode": "Точно как сказано"}).mode, "Дословно")
        for key, value in (
            ("font_size", False),
            ("history_days", True),
            ("hotkey", "ctrl+shift"),
            ("onboarded", 1),
            ("aliases", {" ": "a"}),
            ("app_modes", {"abc": "unexpected"}),
            ("bad", 1),
        ):
            with self.assertRaises(ValueError):
                checked(key, value)
        self.assertEqual(checked("hotkey", "f9"), "f9")
        self.assertEqual(checked("hotkey", "ctrl+shift+space"), "ctrl+shift+space")

    def test_rollback_on_write_error(self):
        settings = AppSettings(aliases={"войс": "Voice"}, onboarded=True)
        self.assertTrue(SettingsStore.save(settings))
        data = self.path.read_bytes()
        with patch("voiceflow_app.settings.os.replace", side_effect=PermissionError()):
            self.assertFalse(SettingsStore.save(replace(settings, history_days=30)))
        self.assertEqual(data, self.path.read_bytes())
        self.assertEqual(SettingsStore.load(), settings)
        self.assertFalse(list(self.directory.glob("*.tmp")))

    def test_corrupt_primary_has_recovery_copy(self):
        self.directory.mkdir()
        self.path.write_bytes(b"{broken")
        self.assertFalse(SettingsStore.load().history_days)
        self.assertEqual(next(self.directory.glob("*.broken*")).read_bytes(), b"{broken")

    def test_history_off_expiration_and_unicode(self):
        h = self.hist

        def add(days):
            h.store(days, "Фраза", "ТЕКСТ", 7, "test.exe", "Дословно")

        add(0)
        self.assertFalse(h.path.exists())
        with patch("voiceflow_app.history.time.time", return_value=1000):
            add(1)
            rows = h.records(1, "текст")
            self.assertEqual(len(rows), 1)
            self.assertEqual(h.read(rows[0]["id"]), ("Фраза", "ТЕКСТ"))
            self.assertEqual(rows[0]["duration"], 7)
        with patch("voiceflow_app.history.time.time", return_value=1000 + 86400):
            self.assertEqual(h.records(0), [])
            add(-1)
            item = h.records(-1, "EXE")[0]
            h.delete(item["id"])
            self.assertEqual(h.records(-1), [])

    def test_no_private_text_in_new_logs(self):
        # A separate process prevents altering an existing logging configuration.
        src = """
import sys
sys.argv.append('--ui-check')
from voiceflow_app import diagnostics as d
key='SECRET_PRIVATE_CANARY_92074'
d.log_dictation_text('stream_chunk',raw_text=key,cleaned_text=key)
d.log_info('Started',settings={'custom_terms':key},argv=[key],model=key)
d.log_category('insertion','failure',payload=key,text=key)
d.log_exception('Speech error',ValueError(key),error=key)
d.write_diagnostics_snapshot({'raw_text':key,'secret':key})
paths=[p for p in d.LOG_DIR.rglob('*') if p.is_file()]
assert paths and not any(key.encode() in p.read_bytes() or p.name=='dictation_text.txt' for p in paths)
"""
        result = subprocess.run(
            [sys.executable, "-B", "-c", src],
            cwd=HERE,
            timeout=30,
            capture_output=True,
            env={**os.environ, "TEMP": str(self.directory.parent), "TMP": str(self.directory.parent)},
        )
        self.assertEqual(result.returncode, 0)


class Interaction(unittest.TestCase):
    def test_press_and_release_once(self):
        app = HotkeyMixin()
        app.settings = AppSettings()
        app.held_session = None
        app.recording_session_id = 10
        app.capturing_key = False
        app.hotkey_poll_generation = 9
        app.stop_recording = Mock()
        app.toggle_recording = Mock()
        for generation in (8, 9):
            payload = HotkeyPressedPayload(app.settings.hotkey, None, generation)
            for down in (True, False):
                app._handle_global_hotkey(payload, down)
        app.toggle_recording.assert_called_once_with("hotkey", None, held=False)
        app.stop_recording.assert_not_called()
        app.settings.trigger = "hold"
        app._handle_global_hotkey(payload, True)
        app.held_session = 10
        app._handle_global_hotkey(payload, False)
        app.stop_recording.assert_called_once()

    def test_focus_swap_prevents_paste(self):
        send = Mock()
        adapter = CurrentTargetTextInsertionAdapter(
            clipboard=Mock(),
            sleep=lambda _: None,
            target_getter=Mock(side_effect=["first", "second"]),
            paste_sender=send,
        )
        self.assertFalse(adapter.paste_current("text").ok)
        send.assert_not_called()

    def test_focus_swap_prevents_rest_of_sequence(self):
        keys = Mock()
        adapter = CurrentTargetVoiceActionAdapter(
            Mock(),
            automation=keys,
            sleep=lambda _: None,
            target_getter=Mock(side_effect=["first", "first", "second"]),
        )
        self.assertFalse(
            adapter.execute({"kind": "sequence", "value": [("key", "home"), ("key", "delete")]}).ok
        )
        keys.press.assert_called_once_with("home")

    def test_switch_policies(self):
        app = RecordingMixin()
        app.origin = "hotkey"
        app.paste_target = "first"
        app.session_controller = Mock()
        app.stream_context_reset_event = Mock()
        app.draft_latched = False
        app.session_settings = AppSettings(focus_policy="pause")
        with (
            patch(
                "voiceflow_app.app.recording.get_paste_target",
                side_effect=["second", "first", "second", "first", "second"],
            ),
            patch("voiceflow_app.app.recording.application_name", return_value="test.exe"),
        ):
            self.assertIsNone(app.update_target())
            self.assertEqual(app.update_target(), "first")
            app.session_settings.focus_policy = "draft"
            self.assertIsNone(app.update_target())
            self.assertIsNone(app.update_target())
            app.draft_latched = False
            app.session_settings.focus_policy = "follow"
            self.assertEqual(app.update_target(), "first")
            self.assertEqual(app.update_target(), "second")

    def test_failed_insertion_blocks_trailing_command(self):
        app = WorkerDispatchMixin()
        app.settings = app.session_settings = AppSettings()
        app.origin = "hotkey"
        app.current_app = "Editor.exe"
        app.stream_inserted_text = ""
        app.update_target = lambda: "editor"
        app.realtime_text_pipeline = RealtimeTextPipeline(LocalTextCleaner())
        app.realtime_delivery = Mock()
        app.text_inserter = app.voice_action_executor = Mock()
        app.realtime_delivery.deliver_insertion.return_value.ok = False
        app.append_fragment = Mock()
        app.keep_phrase = Mock()
        payload = StreamResultPayload(
            1, "Готовый текст. Команда отправить сообщение", "текст", "hotkey", "Вставлять фрагментами", False
        )
        with patch("voiceflow_app.app.worker_dispatch.log_category"):
            app._accept_fragment(payload)
        app.keep_phrase.assert_called_once()
        app.realtime_delivery.execute_voice_command.assert_not_called()

    def test_memory_wav_closed_even_if_transcription_fails(self):
        recorder = Mock()
        stream = BytesIO(b"speech")
        recorder.frames_to_wav.return_value = stream
        transcriber = Mock()
        transcriber.transcribe.side_effect = RuntimeError()
        session = HeadlessSessionController(recorder, transcriber, Mock())
        with self.assertRaises(RuntimeError):
            session.transcribe_frames([], SessionTranscriptionRequest())
        self.assertTrue(stream.closed)

    @unittest.skipUnless(sys.platform == "win32", "native ABI")
    def test_windows_input_layout_and_partial_chord(self):
        from voiceflow_app.windows_insertion import _send_chord

        api = Mock()
        api.GetAsyncKeyState.return_value = 0
        api.SendInput.side_effect = [2, 2]
        self.assertFalse(_send_chord(api))
        first, release = api.SendInput.call_args_list
        self.assertEqual(first.args[2], 40 if ctypes.sizeof(ctypes.c_void_p) == 8 else 28)
        self.assertEqual(release.args[0], 2)
        api.GetAsyncKeyState.return_value = 0x8000
        self.assertFalse(_send_chord(api))
        self.assertEqual(api.SendInput.call_count, 2)

    def test_cuda_check_is_semantic_and_cannot_relaunch_window(self):
        self.assertFalse(recognized_probe("!" * 100))
        self.assertTrue(recognized_probe("Testing the microphone at the studio"))
        for code in (CUDA_BAD_TRANSCRIPT, CUDA_VALIDATED, 0):
            run = Mock(return_value=SimpleNamespace(returncode=code, stdout=""))
            probe = CudaRuntimeProbe(is_windows=True, dll_finder=lambda _: "ok", process_runner=run)
            with patch.object(sys, "frozen", True, create=True):
                result = probe.preflight("base", "float16")
            self.assertEqual(result.ok, code == CUDA_VALIDATED)
            self.assertEqual(run.call_args.args[0][1:], ["--cuda-check", "base", "float16"])
            if code == CUDA_BAD_TRANSCRIPT:
                self.assertFalse(probe.preflight("base", "float16").ok)
                self.assertEqual(run.call_count, 1)
