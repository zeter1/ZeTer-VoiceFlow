"""Manual actions with synthetic data. No model, registry or UI access."""

from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from voiceflow_app.app.controls import ControlsMixin


class ControlsTests(unittest.TestCase):
    def setUp(self):
        self.app = app = ControlsMixin()
        app.web = Mock()
        app.notice = Mock()
        app.publish_settings = Mock()
        app.publish_state = Mock()
        app.replace_document = Mock()
        app.recording = app.finalizing_recording = False
        app.busy = ""
        app.settings = SimpleNamespace(history_days=7)

    def test_history_page_and_invalid_offset(self):
        app = self.app
        app.history = Mock()
        app.history.records.return_value = list(range(51))
        app.send_history("пример", 50)
        app.history.records.assert_called_once_with(7, "пример", 50)
        app.web.send.assert_called_once_with({"records": list(range(50)), "more": True, "offset": 50})
        with self.assertRaises(ValueError):
            app.send_history("", True)
        app.history.records.assert_called_once()

    def test_old_result_cannot_replace_newer_document(self):
        app = self.app
        app.raw, app.revision = "новый", 4
        app.task_done("rewrite", 3, "старый")
        app.replace_document.assert_not_called()
        app.task_done("rewrite", 4, "готово")
        app.replace_document.assert_called_once_with("новый", "готово")

    def test_prepare_completion_must_match_pending_model(self):
        app = self.app
        app.planned_model = "base"
        key = app.warming = ("base", "cpu", "auto")
        app.task_done("prepare", ("small", "cpu", "auto"), True)
        self.assertEqual(app.warming, key)
        app.publish_settings.assert_not_called()
        app.task_done("prepare", key, True)
        self.assertIsNone(app.warming)
        self.assertEqual(app.prepared_key, key)
        app.publish_settings.assert_called_once()

    def test_installer_refreshes_only_on_completion(self):
        app = self.app
        app.installer = Mock()
        app.installer.poll.side_effect = [None, "ok"]
        with patch("voiceflow_app.services.models.available", return_value=["base"]) as available:
            app.poll_install()
            available.assert_not_called()
            app.poll_install()
        self.assertEqual(app.installed, ["base"])
        self.assertIsNone(app.prepared_key)
        app.publish_settings.assert_called_once()
