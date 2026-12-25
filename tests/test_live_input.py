"""Pure live input safeguards. Never sends a key or opens a real device."""

import queue
import time
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from voiceflow_app.app.hotkeys import Chord, HotkeyMixin
from voiceflow_app.app.recording import RecordingMixin
from voiceflow_app.app.worker_dispatch import WorkerDispatchMixin
from voiceflow_app.app.realtime_text_pipeline import RealtimeTextPipeline
from voiceflow_app.audio_devices import resolve_input_label
from voiceflow_app.core.realtime import dedupe_stream_chunk
from voiceflow_app.core.realtime_policy import build_realtime_timing, decide_chunk_commit
from voiceflow_app.cuda_runtime import CUDA_BAD_TRANSCRIPT, CUDA_VALIDATED, CudaRuntimeProbe
from voiceflow_app.focus_guard import Field, Guard
from voiceflow_app.hotkey_config import hotkey_to_windows_vk_options
from voiceflow_app.services.audio_analysis import build_audio_stats
from voiceflow_app.services.text_cleaner import LocalTextCleaner
from voiceflow_app.settings import AppSettings, SettingsStore
from voiceflow_app.windows_insertion import send_unicode
from voiceflow_app.worker_messages import StreamResultPayload, HotkeyPressedPayload


class HardwarePolicy(unittest.TestCase):
    def test_microphone_identity_and_ambiguity(self):
        old = "3: USB микрофон — MME — 1 ch — по умолчанию"
        changed = "1: USB микрофон — MME — 2 ch"
        other = "6: USB микрофон — WASAPI — 2 ch"
        self.assertEqual(resolve_input_label(old, [(6, other), (1, changed)]), changed)
        self.assertIsNone(resolve_input_label(old, [(6, other)]))
        self.assertIsNone(resolve_input_label(old, [(1, changed), (2, changed.replace("1:", "2:"))]))
        self.assertEqual(resolve_input_label("", []), "")
        self.assertIsNone(resolve_input_label("invalid", [(1, changed)]))

    def test_fp16_rejection_does_not_block_safe_gpu_path(self):
        calls = []

        def run(cmd, **kwargs):
            calls.append(cmd[-1])
            return SimpleNamespace(
                returncode=CUDA_VALIDATED if cmd[-1] == "int8_float32" else CUDA_BAD_TRANSCRIPT
            )

        probe = CudaRuntimeProbe(is_windows=True, dll_finder=lambda _name: "ok", process_runner=run)
        self.assertEqual(
            probe.plan_candidates("cuda", "int8_float16").candidates,
            (("cuda", "int8_float16"), ("cuda", "int8_float32"), ("cpu", "int8")),
        )
        self.assertFalse(probe.preflight("large-v3-turbo", "int8_float16").ok)
        self.assertTrue(probe.preflight("large-v3-turbo", "int8_float32").ok)
        self.assertFalse(probe.preflight("large-v3-turbo", "int8_float16").ok)
        self.assertTrue(probe.preflight("large-v3-turbo", "int8_float32").cached)
        self.assertEqual(calls, ["int8_float16", "int8_float32"])

    def test_modifiers_must_match(self):
        for hotkey, keys in (("f9", {0x78}), ("ctrl+shift+space", {0x11, 0x10, 0x20})):
            chord = Chord(hotkey_to_windows_vk_options(hotkey))
            pressed = set(keys) | {0x12}

            def read(key):
                return 0x8000 if key in pressed else 0

            self.assertFalse(chord.pressed(read, False))
            pressed.remove(0x12)
            self.assertFalse(chord.pressed(read, False))
            pressed.clear()
            self.assertFalse(chord.pressed(read, False))
            pressed.update(keys)
            self.assertTrue(chord.pressed(read, False))

    def test_release_uses_event_target(self):
        h = HotkeyMixin()
        h.settings = AppSettings(trigger="hold")
        h.held_session = h.recording_session_id = 3
        h.capturing_key = False
        h.hotkey_poll_generation = 1
        h.stop_recording = Mock()
        h._handle_global_hotkey(HotkeyPressedPayload(h.settings.hotkey, "B", 1), False)
        h.stop_recording.assert_called_once_with(released_at="B")

    def test_uniform_sound_is_not_a_long_pause(self):
        stats = build_audio_stats(
            sample_count=32000,
            sample_rate=16000,
            peak=0.08,
            rms=0.04,
            active_count=24000,
            last_active_sample=31999,
            activity_threshold=0.02,
            window_count=33,
            window_size=960,
            last_speech_window=None,
        )
        self.assertEqual(stats["pause_seconds"], 0)
        timing = build_realtime_timing("Быстрее", 1, use_vad_filter=True, cpu_path_expected=True)
        self.assertFalse(decide_chunk_commit(stats, timing).commit)
        self.assertTrue(decide_chunk_commit({**stats, "pause_seconds": 0.36}, timing).commit)

    def test_repeated_substrings_and_old_phrases_survive(self):
        self.assertEqual(dedupe_stream_chunk("задача выполнена", "да"), "да")
        self.assertEqual(
            dedupe_stream_chunk("прошлый вопрос " + "слово " * 15, "прошлый вопрос"), "прошлый вопрос"
        )
        self.assertEqual(dedupe_stream_chunk("запомни фразу", "фразу ещё раз"), "ещё раз")

    def test_no_unicode_control_characters_or_partial_target(self):
        with (
            patch("voiceflow_app.windows_insertion.IS_WINDOWS", True),
            patch("voiceflow_app.windows_insertion.modifiers_pressed", return_value=False),
            patch("voiceflow_app.windows_insertion.get_paste_target", return_value="other"),
        ):
            for value in ["\t", "\n", "abc\r\n", "\0", "x" * 1025, "привет"]:
                self.assertFalse(send_unicode(value, "here"))

    def test_frame_identity_and_preferences(self):
        settings = SettingsStore._settings_from_data({"delivery": "phrase", "input_method": "type"})
        self.assertEqual((settings.delivery, settings.input_method), ("phrase", "type"))
        self.assertEqual(AppSettings().delivery, "live")
        self.assertEqual(AppSettings().focus_policy, "pause")


class FocusTests(unittest.TestCase):
    def test_async_observation_of_changed_and_protected_field(self):
        def answer(field):
            result = queue.Queue()
            result.put(field)
            return result

        inspector = Mock()
        initial = Field((12, 2))
        inspector.request.side_effect = [
            answer(initial),
            answer(initial),
            answer(Field((12, 3))),
            answer(Field((12, 4), True)),
            answer(initial),
        ]
        g = Guard(inspector, "window")
        self.assertIsNone(g.observe())
        self.assertEqual(g.observe(), "same")
        self.assertEqual(g.observe(), "changed")
        self.assertEqual(g.observe(), "blocked")

    def make_app(self, policy):
        class App(RecordingMixin, WorkerDispatchMixin):
            pass

        app = App()
        app.settings = app.session_settings = AppSettings(focus_policy=policy)
        app.origin = "hotkey"
        app.finalizing_recording = app.draft_latched = app.paused = app.block_commands = False
        app.recording = True
        app.record_started_at = time.monotonic()
        app.current_app = "first.exe"
        app.paste_target = "A"
        app.guard = None
        app.target_since_frame = 0
        app.session_controller = Mock()
        app.recorder = Mock()
        app.recorder.mark_input_change.return_value = 7
        app.streaming_stop_event = Mock()
        app.stream_context_reset_event = Mock()
        app.publish_state = Mock()
        app.realtime_delivery = Mock()
        app.text_inserter = app.voice_action_executor = Mock()
        app.realtime_text_pipeline = RealtimeTextPipeline(LocalTextCleaner())
        app.stream_inserted_text = ""
        app.append_fragment = Mock()
        app.keep_phrase = Mock()
        return app

    def test_switch_while_decoding_retains_first_phrase_and_reroutes_only_new_audio(self):
        app = self.make_app("follow")
        with (
            patch("voiceflow_app.app.recording.get_paste_target", return_value="B"),
            patch("voiceflow_app.app.recording.application_name", return_value="second.exe"),
            patch("voiceflow_app.app.worker_dispatch.log_category"),
        ):
            self.assertEqual(app.update_target(), "B")
            for idx, raw in ((4, "Не в это окно. Команда отправить сообщение"), (7, "Только в новое окно")):
                app._accept_fragment(
                    StreamResultPayload(
                        1, raw, raw, "hotkey", "Вставлять фрагментами", False, {"first_frame": idx}
                    )
                )
        app.keep_phrase.assert_called_once()
        app.realtime_delivery.execute_voice_command.assert_not_called()
        app.realtime_delivery.deliver_insertion.assert_called_once()
        self.assertIn("новое окно", app.realtime_delivery.deliver_insertion.call_args.args[0].text)
        self.assertEqual(app.text_inserter.expected_target, "B")

    def test_release_elsewhere_then_focus_returns_during_queue_delay(self):
        app = self.make_app("pause")
        with (
            patch("voiceflow_app.app.recording.get_paste_target", return_value="A"),
            patch("voiceflow_app.app.recording.application_name", return_value="first.exe"),
        ):
            app.stop_recording(released_at="B")
            self.assertTrue(app.paused)
            self.assertIsNone(app.update_target())

    def test_same_hwnd_follow_starts_at_a_new_audio_boundary(self):
        app = self.make_app("follow")
        app.guard = Mock()
        app.guard.observe.return_value = "changed"
        with (
            patch("voiceflow_app.app.recording.get_paste_target", return_value="A"),
            patch("voiceflow_app.app.recording.application_name", return_value="first.exe"),
        ):
            self.assertEqual(app.update_target(sample_field=True), "A")
            self.assertEqual(app.target_since_frame, 7)
            app.stream_context_reset_event.set.assert_called_once()

    def test_text_command_is_a_single_delivery(self):
        app = self.make_app("pause")
        plan = app.realtime_text_pipeline.plan_stream_result(
            "Текст новая строка",
            "Текст новая строка",
            previous_inserted_text="",
            origin="hotkey",
            stream_mode="Вставлять фрагментами",
            insert_edited_text=True,
            settings=app.settings,
        )
        self.assertFalse(plan.execute_command)
        self.assertTrue(plan.insertion.paste_text.endswith("\n"))

    def test_return_after_pending_observation_recovers_original_field(self):
        def answer(field):
            result = queue.Queue()
            result.put(field)
            return result
        inspector = Mock()
        a, b = Field((1, 2)), Field((1, 3))
        inspector.request.side_effect = [answer(a), answer(b), answer(a), answer(a)]
        guard = Guard(inspector, "same")
        self.assertIsNone(guard.observe())
        with patch("voiceflow_app.focus_guard.get_paste_target", return_value="same"):
            self.assertFalse(guard.accepts())
            self.assertTrue(guard.accepts())

    def test_only_layout_suffixes_bypass_sentence_delimiter(self):
        from voiceflow_app.core.writing import parse_speech
        for text, expected in [("Номер, новая строка.", "\n"), ("Привет новый абзац!", "\n\n")]:
            body, command = parse_speech(text)
            self.assertIn(body, ("Привет", "Номер"))
            self.assertEqual(command["value"], expected)
            self.assertEqual(parse_speech(text, enabled=False), (text, None))
        for text in ("Это новая строка текста", "Текст удали слово", "Текст отправить сообщение"):
            self.assertIsNone(parse_speech(text)[1])
