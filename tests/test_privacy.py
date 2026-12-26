"""Private text in diagnostics and local-only rewriting."""

from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from voiceflow_app.services.local_ai import preview


HERE = Path(__file__).resolve().parents[1]


class PrivacyTests(unittest.TestCase):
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


class DiagnosticPrivacyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name) / "Тест с пробелами"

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
