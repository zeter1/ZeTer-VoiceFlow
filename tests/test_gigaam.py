"""GigaAM tests requiring neither installed weights nor third-party modules."""

from io import BytesIO
import hashlib
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from voiceflow_app.config import GIGAAM_MODELS, WHISPER_MODEL_OPTIONS
from voiceflow_app.services import gigaam, models
from voiceflow_app.app.recording import RecordingMixin
from voiceflow_app.core.preferences import checked
from voiceflow_app.settings import SettingsStore


class GigaTests(unittest.TestCase):
    def test_preferences_do_not_overwrite_whisper_options(self):
        for model, language in zip(GIGAAM_MODELS, ("auto", "ru")):
            self.assertNotIn(model, WHISPER_MODEL_OPTIONS)
            self.assertEqual(checked("whisper_model", model), model)
            app = RecordingMixin()
            app.recording = False
            app.settings = SettingsStore._settings_from_data(
                dict(whisper_model=model, language="fr", inference_device="cuda", compute_type="float16")
            )
            rt = app._runtime_settings_snapshot()
            self.assertEqual((rt.language, rt.inference_device, rt.compute_type), (language, "cpu", "int8"))
            self.assertTrue(app._cpu_realtime_path_expected(rt))
            self.assertEqual((app.settings.language, app.settings.inference_device), ("fr", "cuda"))
            app.settings.whisper_model = "small"
            self.assertEqual(app._runtime_settings_snapshot().compute_type, "float16")

    def test_bundles_match_fixed_catalog(self):
        self.assertEqual(tuple(gigaam.BUNDLES), GIGAAM_MODELS)
        for repo, revision, files in gigaam.BUNDLES.values():
            self.assertRegex(repo, r"^istupakov/gigaam-v[34]-onnx$")
            self.assertRegex(revision, r"^[0-9a-f]{40}$")
            self.assertEqual(len([s for s in files if s.endswith(".onnx")]), 3)
            for filename, (size, digest) in files.items():
                self.assertEqual(Path(filename).name, filename)
                self.assertTrue(filename.endswith((".txt", ".json", ".int8.onnx")))
                self.assertGreater(size, 0)
                self.assertRegex(digest, r"^[0-9a-f]{64}$")
        self.assertEqual(models.install_entry(["gigaam-v4-e2e-rnnt/../fake"]), 2)

    def test_incomplete_or_corrupt_snapshot_rejected_before_inference(self):
        name = GIGAAM_MODELS[0]
        manifest = {name: ("fixed/repo", "4" * 40, {"model.onnx": (3, hashlib.sha256(b"abc").hexdigest())})}
        fake = SimpleNamespace(try_to_load_from_cache=Mock(return_value=None), hf_hub_download=Mock())
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.dict(gigaam.BUNDLES, manifest, clear=True),
            patch.dict(sys.modules, {"huggingface_hub": fake}),
        ):
            with self.assertRaises(ValueError):
                models.snapshot(name)
            f = Path(tmp) / "model.onnx"
            f.write_bytes(b"bad")
            fake.try_to_load_from_cache.return_value = str(f)
            with self.assertRaises(ValueError):
                gigaam.bundle(name, verify=True)
            fake.hf_hub_download.assert_not_called()
            fake.hf_hub_download.return_value = str(f)
            self.assertEqual(models.install_entry([name]), 3)
            kw = fake.hf_hub_download.call_args.kwargs
            self.assertEqual(kw["revision"], "4" * 40)
            self.assertFalse(kw["token"])
            self.assertTrue(kw["force_download"])
            f.write_bytes(b"abc")
            self.assertEqual(models.install_entry([name]), models.INSTALLED)
            self.assertEqual(models.snapshot(name), tmp)
            self.assertEqual(fake.hf_hub_download.call_count, 1)

    def test_routing_never_loads_whisper_or_probes_cuda_for_giga(self):
        with patch.dict(sys.modules, {"voiceflow_app.dependencies": SimpleNamespace(WhisperModel=None)}):
            from voiceflow_app.services.transcription import LocalTranscriber

        runtime, whisper = Mock(), Mock()
        transcriber = LocalTranscriber(backend_runtime=runtime, model_factory=whisper)
        try:
            with (
                patch.object(gigaam, "load") as load,
                patch.object(gigaam, "recognize", return_value="Привет.") as speech,
            ):
                for name in GIGAAM_MODELS:
                    transcriber.prepare(name, "cuda", "float16")
                    text = transcriber.transcribe(BytesIO(), model_name=name, streaming=True)
                    self.assertEqual(text, "Привет.")
                    self.assertEqual(transcriber.active_backend_label, "cpu/int8")
                    self.assertEqual(transcriber.active_model, name)
                    self.assertFalse(transcriber.fallback)
                self.assertEqual(load.call_count, 2)
                self.assertEqual(speech.call_count, 2)
                self.assertEqual(len(transcriber._models), 1)
            runtime.plan_candidates.assert_not_called()
            whisper.assert_not_called()
        finally:
            transcriber.close()

    def test_full_audio_reaches_engine_with_short_tail_after_thirty_seconds(self):
        for extra in (1, 1500, 1599, 1600):
            audio = range(480000 + extra)
            decoder = SimpleNamespace(decode_audio=lambda *a, **k: audio)
            model = Mock()
            model.recognize.return_value = "Слово"
            with patch.dict(sys.modules, {"faster_whisper.audio": decoder}):
                gigaam.recognize(model, BytesIO(), False)
            first, second = [call.args[0] for call in model.recognize.call_args_list]
            self.assertEqual((first.start, first.stop, second.stop), (0, second.start, len(audio)))
            self.assertTrue(all(1600 <= len(part) <= 480000 for part in (first, second)))

    def test_long_phrases_and_silence(self):
        audio = SimpleNamespace(decode_audio=lambda *a, **k: bytes(16000 * 61))
        vad = SimpleNamespace(VadOptions=Mock(), get_speech_timestamps=Mock(return_value=[]))
        engine = Mock()
        engine.recognize.return_value = "Слово"
        with patch.dict(sys.modules, {"faster_whisper.audio": audio, "faster_whisper.vad": vad}):
            self.assertEqual(gigaam.recognize(engine, BytesIO(), True), "")
            engine.recognize.assert_not_called()
            self.assertEqual(gigaam.recognize(engine, BytesIO(), False), "Слово Слово Слово")
            self.assertEqual(sum(len(c.args[0]) for c in engine.recognize.call_args_list), 16000 * 61)
