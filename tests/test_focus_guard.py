"""Focus changes and native key delivery."""

import ctypes
import sys
import unittest
from unittest.mock import Mock, patch

from voiceflow_app.app.recording import RecordingMixin
from voiceflow_app.desktop_delivery import CurrentTargetTextInsertionAdapter
from voiceflow_app.settings import AppSettings


class FocusGuardTests(unittest.TestCase):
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
