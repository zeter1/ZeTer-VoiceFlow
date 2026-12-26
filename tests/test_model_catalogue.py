"""Model discovery and installation without network access."""

from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from voiceflow_app.services import models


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
