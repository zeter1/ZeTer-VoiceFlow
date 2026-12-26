"""Check the self-contained WebView2 document without a running browser."""

from pathlib import Path
import unittest

from voiceflow_app.ui.webview_host import SCRIPTS, document


class WebAssetsTests(unittest.TestCase):
    def test_all_scripts_are_embedded_once_in_order(self):
        web = Path(__file__).resolve().parents[1] / "voiceflow_app" / "ui" / "web"
        self.assertCountEqual(SCRIPTS, [p.name for p in web.glob("*.js")])
        expected = (
            "bridge.js", "components.js", "editor.js", "recording.js", "dictionary.js",
            "commands.js", "history.js", "fields.js", "models.js", "settings.js", "app.js",
        )
        self.assertEqual(SCRIPTS, expected)
        html = document()
        self.assertEqual(html.count("<script>"), 1)
        self.assertEqual(html.count("</script>"), 1)
        script = html.split("<script>", 1)[1].split("</script>", 1)[0]
        self.assertEqual(script, "".join((web / name).read_text(encoding="utf-8") for name in expected))
        self.assertTrue(script.startswith('"use strict";'))
        self.assertTrue(script.rstrip().endswith('send("ready");'))
        self.assertLess(script.index('bridge.addEventListener("message"'), script.index('send("ready")'))
