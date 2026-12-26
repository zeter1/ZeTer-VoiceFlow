"""History retention and lookup with a temporary database."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from voiceflow_app.history import History


class HistoryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.hist = History(Path(tmp.name) / "Тест с пробелами" / "history.sqlite3")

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
