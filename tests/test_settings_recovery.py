"""Settings migration, validation and recovery."""

from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from voiceflow_app.core.preferences import checked
from voiceflow_app.settings import AppSettings, SettingsStore


class SettingsRecoveryTests(unittest.TestCase):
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
