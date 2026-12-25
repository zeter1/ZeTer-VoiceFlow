"""Isolated Windows field, catalogue and delivery contracts. No real downloads or input."""

from pathlib import Path
import queue
import sys
import time
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from voiceflow_app.app.recording import RecordingMixin
from voiceflow_app.app.worker_dispatch import WorkerDispatchMixin
from voiceflow_app.app.realtime_text_pipeline import RealtimeTextPipeline
from voiceflow_app.services.text_cleaner import LocalTextCleaner
from voiceflow_app.worker_messages import StreamResultPayload
from voiceflow_app.core.preferences import checked
from voiceflow_app.focus_guard import Field, Guard
from voiceflow_app.services import models
from voiceflow_app.settings import AppSettings, SettingsStore


class CatalogueTests(unittest.TestCase):
    def test_only_local_complete_models_are_detected(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            for name in ("config.json", "model.bin", "vocabulary.txt"):
                (folder / name).write_bytes(b"test")
            download = Mock(return_value=d)
            with (
                patch.dict(sys.modules, {"faster_whisper.utils": SimpleNamespace(download_model=download)}),
                patch.dict(models.MIN_MB, {"tiny": 0}),
            ):
                with self.assertRaises(ValueError):
                    models.snapshot("tiny")
                (folder / "tokenizer.json").write_bytes(b"test")
                self.assertEqual(models.snapshot("tiny"), str(folder.resolve()))
                download.assert_called_with("tiny", local_files_only=True, use_auth_token=False)
                (folder / "vocabulary.txt").unlink()
                self.assertFalse(models.valid_snapshot(folder, "tiny"))
                self.assertEqual(models.install_entry(["tiny"]), 3)
                download.assert_any_call("tiny", local_files_only=False, use_auth_token=False)
                (folder / "vocabulary.json").write_bytes(b"test")
                self.assertEqual(models.install_entry(["tiny"]), models.INSTALLED)
            self.assertFalse(models.valid_snapshot(folder, "tiny"))

    def test_invalid_or_parallel_install_does_not_spawn(self):
        with patch.object(models.subprocess, "Popen") as start:
            job = models.ModelInstall()
            for name in ("../local", "other/model", "base --flag"):
                self.assertEqual(models.install_entry([name]), 2)
                with self.assertRaises(ValueError):
                    job.start(name)
            start.assert_not_called()
            job.start("large-v3-turbo")
            with self.assertRaises(ValueError):
                job.start("tiny")
            start.assert_called_once()
            self.assertEqual(start.call_args.args[0][-2:], ["--install-model", "large-v3-turbo"])
            self.assertEqual(start.call_args.kwargs["env"]["HF_HUB_DISABLE_IMPLICIT_TOKEN"], "1")
            start.return_value.poll.return_value = None
            self.assertIsNone(job.poll())
            job.cancel()
            job.cancel()
            start.return_value.kill.assert_called_once()
            start.return_value.wait.assert_called_once_with(timeout=3)
            self.assertIsNone(job.child)

    def test_exit_must_match_cached_files(self):
        for status, cached, expected in (
            (models.INSTALLED, [], "failed"),
            (3, ["base"], "failed"),
            (models.INSTALLED, ["base"], "ok"),
        ):
            with (
                patch.object(models.subprocess, "Popen") as start,
                patch.object(models, "available", return_value=cached),
            ):
                job = models.ModelInstall()
                job.start("base")
                start.return_value.poll.return_value = status
                self.assertEqual(job.poll(), expected)
                self.assertIsNone(job.poll())

    def test_stalled_install_is_cancelled(self):
        with patch.object(models.subprocess, "Popen") as start:
            start.return_value.poll.return_value = None
            job = models.ModelInstall()
            job.start("small")
            job.started -= 3601
            self.assertEqual(job.poll(), "timeout")
            start.return_value.kill.assert_called_once()
            start.return_value.wait.assert_called_once()
            self.assertIsNone(job.child)


class DeliveryTests(unittest.TestCase):
    def test_migration_and_new_defaults(self):
        old = SettingsStore._settings_from_data({"hotkey": "f9"})
        new = SettingsStore._settings_from_data({})
        self.assertEqual((old.delivery, old.focus_policy), ("live", "follow"))
        self.assertEqual((new.delivery, new.focus_policy), ("live", "pause"))
        self.assertEqual(checked("hotkey", "ctrl+ё"), "ctrl+backquote")

    def test_changed_protected_and_unavailable_fields_block_insertion(self):
        def answer(field):
            result = queue.Queue()
            result.put(field)
            return result

        safe = Field((1, 21))
        other = Field((1, 22))
        protected = Field(safe.identity, True)
        for initial, current, window, allowed in (
            (safe, safe, "first", True),
            (safe, safe, "other", False),
            (protected, safe, "first", False),
            (safe, protected, "first", False),
            (safe, other, "first", False),
            (safe, None, "first", False),
            (None, safe, "first", False),
        ):
            inspector = Mock()
            inspector.request.side_effect = [answer(initial), answer(current)]
            with patch("voiceflow_app.focus_guard.get_paste_target", return_value=window):
                self.assertEqual(Guard(inspector, "first").accepts(), allowed)

    def test_never_follow_after_stop(self):
        app = RecordingMixin()
        app.origin = "hotkey"
        app.finalizing_recording = True
        app.draft_latched = False
        app.session_settings = AppSettings(focus_policy="follow")
        app.paste_target = "first"
        with (
            patch("voiceflow_app.app.recording.get_paste_target", return_value="second"),
            patch("voiceflow_app.app.recording.application_name", return_value="second.exe"),
        ):
            self.assertIsNone(app.update_target())
        self.assertTrue(app.paused)
        self.assertEqual(app.paste_target, "first")

    def test_return_after_stopping_while_paused_never_delivers(self):
        class App(RecordingMixin, WorkerDispatchMixin):
            pass

        app = App()
        app.settings = app.session_settings = AppSettings()
        app.origin = "hotkey"
        app.current_app = "editor.exe"
        app.paste_target = "first"
        app.record_started_at = time.monotonic()
        app.recording = True
        app.finalizing_recording = app.paused = app.draft_latched = app.block_commands = False
        app.guard = None
        app.stream_inserted_text = ""
        app.session_controller = Mock()
        app.streaming_stop_event = Mock()
        app.stream_context_reset_event = Mock()
        app.publish_state = app.append_fragment = Mock()
        app.text_inserter = app.voice_action_executor = Mock()
        app.realtime_text_pipeline = RealtimeTextPipeline(LocalTextCleaner())
        app.realtime_delivery = Mock()
        app.realtime_delivery.deliver_insertion.return_value.ok = True
        app.keep_phrase = Mock()
        payload = StreamResultPayload(
            1, "Тест. Команда отправить сообщение", "Тест.", "hotkey", "Вставлять фрагментами", True
        )
        with (
            patch("voiceflow_app.app.recording.get_paste_target", side_effect=["second", "first"]),
            patch("voiceflow_app.app.recording.application_name", return_value="editor.exe"),
            patch("voiceflow_app.app.worker_dispatch.log_category"),
        ):
            app.stop_recording()
            self.assertTrue(app.paused)
            app._accept_fragment(payload)
        app.realtime_delivery.deliver_insertion.assert_not_called()
        app.realtime_delivery.execute_voice_command.assert_not_called()
        app.keep_phrase.assert_called_once()

    def test_same_window_different_field_at_stop_is_not_accepted_later(self):
        a, b = Field((1, 21)), Field((1, 22))
        for stopped, permitted in [(a, True), (b, False), (None, False)]:
            responses = []
            for state in [a, stopped, a, a]:
                result = queue.Queue()
                result.put(state)
                responses.append(result)
            inspector = Mock()
            inspector.request.side_effect = responses
            with patch("voiceflow_app.focus_guard.get_paste_target", return_value="same"):
                guard = Guard(inspector, "same")
                guard.seal()
                self.assertEqual(guard.accepts(), permitted)
                self.assertEqual(guard.accepts(), permitted)
