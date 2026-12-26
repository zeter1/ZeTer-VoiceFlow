"""Guard commands against delivery failures and focus changes."""

import unittest
from unittest.mock import Mock, patch

from voiceflow_app.app.realtime_text_pipeline import RealtimeTextPipeline
from voiceflow_app.app.worker_dispatch import WorkerDispatchMixin
from voiceflow_app.desktop_delivery import CurrentTargetVoiceActionAdapter
from voiceflow_app.services.text_cleaner import LocalTextCleaner
from voiceflow_app.settings import AppSettings
from voiceflow_app.worker_messages import StreamResultPayload


class VoiceCommandTests(unittest.TestCase):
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
