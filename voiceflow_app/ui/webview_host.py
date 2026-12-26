"""Single local WebView2 controller attached to the existing Tk HWND."""

from __future__ import annotations

import ctypes
import importlib.util
import json
from pathlib import Path
import platform
import sys
import time
from collections import deque

from ..config import SETTINGS_DIR

WEB = Path(__file__).with_name("web")
# One strict-mode script. Keep declarations and event registration in source order.
SCRIPTS = (
    "bridge.js",
    "components.js",
    "editor.js",
    "recording.js",
    "dictionary.js",
    "commands.js",
    "history.js",
    "fields.js",
    "models.js",
    "settings.js",
    "app.js",
)


def document():
    css = (WEB / "style.css").read_text(encoding="utf-8")
    body = (WEB / "index.html").read_text(encoding="utf-8")
    js = "".join((WEB / name).read_text(encoding="utf-8") for name in SCRIPTS)
    return (
        '<!doctype html><html lang="ru"><head><meta charset="UTF-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
        "style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; "
        "base-uri 'none'; form-action 'none'\">"
        "<title>ZeTer VoiceFlow</title><style>"
        + css
        + "</style></head><body>"
        + body
        + "<script>"
        + js
        + "</script></body></html>"
    )


def sdk_path():
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "webview" / "lib"
    return Path(importlib.util.find_spec("webview").origin).parent / "lib"


def load_sdk():
    import clr

    lib = sdk_path()
    arch = "arm64" if platform.machine().lower() == "arm64" else ("x64" if sys.maxsize > 2**32 else "x86")
    loader = lib / "runtimes" / ("win-" + arch) / "native" / "WebView2Loader.dll"
    ctypes.WinDLL(str(loader))
    clr.AddReference("System.Drawing")
    clr.AddReference("System.Windows.Forms")
    clr.AddReference(str(lib / "Microsoft.Web.WebView2.Core.dll"))
    import Microsoft.Web.WebView2.Core as core

    return core


class WebViewHost:
    def __init__(self, root, receive, failed):
        self.root, self.receive, self.failed = root, receive, failed
        self.controller = self.core = self.job = None
        self.ready = self.closed = False
        self.pending = deque()
        self.poll_job = None
        self.deadline = time.monotonic() + 35
        self.job = root.after_idle(self._begin)

    def _begin(self):
        self.job = None
        try:
            from ctypes import windll

            code = windll.ole32.CoInitializeEx(None, 2)
            if code < 0:
                raise RuntimeError("WebView2 requires STA")
            self.com = True
            self.sdk = load_sdk()
            from System.Windows.Forms import WindowsFormsSynchronizationContext
            from System.Threading import SynchronizationContext

            self.sync = WindowsFormsSynchronizationContext()
            SynchronizationContext.SetSynchronizationContext(self.sync)
            self.task = self.sdk.CoreWebView2Environment.CreateAsync(None, str(SETTINGS_DIR / "WebView2"), None)
            self._wait()
        except Exception as exc:
            self.failed(exc)

    def _wait(self):
        self.job = None
        try:
            if time.monotonic() > self.deadline:
                raise TimeoutError("WebView2")
            if not self.task.IsCompleted:
                self.job = self.root.after(20, self._wait)
                return
            result = self.task.GetAwaiter().GetResult()
            if not hasattr(self, "env"):
                from System import IntPtr

                self.env = result
                options = self.env.CreateCoreWebView2ControllerOptions()
                options.IsInPrivateModeEnabled = True
                self.task = self.env.CreateCoreWebView2ControllerAsync(IntPtr(self.root.winfo_id()), options)
                self.job = self.root.after(10, self._wait)
                return
            self.controller = result
            core = self.core = result.CoreWebView2
            core.Settings.AreDevToolsEnabled = False
            core.Settings.AreDefaultContextMenusEnabled = False
            core.Settings.AreHostObjectsAllowed = False
            core.Settings.AreBrowserAcceleratorKeysEnabled = False
            core.Settings.IsStatusBarEnabled = False
            core.Settings.IsBuiltInErrorPageEnabled = False
            core.Settings.IsPasswordAutosaveEnabled = False
            core.Settings.IsGeneralAutofillEnabled = False
            core.NavigationStarting += self._navigation
            core.NewWindowRequested += self._popup
            core.PermissionRequested += self._permission
            core.WebMessageReceived += self._message
            core.ProcessFailed += self._crash
            result.IsVisible = True
            result.AllowExternalDrop = False
            self.root.bind("<Configure>", self._size, add="+")
            self._size()
            self.initial = True
            core.NavigateToString(document())
            self.job = self.root.after(15000, self._timeout)
            self.poll_job = self.root.after(20, self._pump)
        except Exception as exc:
            self.failed(exc)

    def _size(self, event=None):
        if self.closed or not self.controller or event and event.widget != self.root:
            return
        from System.Drawing import Rectangle

        self.controller.Bounds = Rectangle(0, 0, self.root.winfo_width(), self.root.winfo_height())
        self.controller.NotifyParentWindowPositionChanged()

    def _navigation(self, sender, event):
        if not self.initial or not (event.Uri == "about:blank" or event.Uri.startswith("data:text/html")):
            event.Cancel = True
        self.initial = False

    def _pump(self):
        # A COM callback can arrive inside Tcl's Windows message dispatch.
        # Only enter Tcl again from a Tk-owned timer.
        self.poll_job = None
        try:
            for _ in range(32):
                if self.closed or not self.pending:
                    break
                msg = self.pending.popleft()
                if isinstance(msg, Exception):
                    self.failed(msg)
                    return
                if msg["action"] == "ready" and not self.ready:
                    self.ready = True
                    if self.job:
                        self.root.after_cancel(self.job)
                        self.job = None
                if self.ready:
                    self.receive(msg)
        finally:
            if not self.closed:
                self.poll_job = self.root.after(30, self._pump)

    def _popup(self, sender, event):
        event.Handled = True

    def _permission(self, sender, event):
        event.State = self.sdk.CoreWebView2PermissionState.Deny

    def _crash(self, sender, event):
        if not self.closed and str(event.ProcessFailedKind) in ("BrowserProcessExited", "RenderProcessExited"):
            self.pending.append(RuntimeError("WebView2 process stopped"))

    def _timeout(self):
        self.job = None
        if not self.closed and not self.ready:
            self.failed(TimeoutError("WebView2 page"))

    def _message(self, sender, event):
        if self.closed or event.Source != "about:blank":
            return
        raw = event.WebMessageAsJson
        if len(raw) > 4_000_000:
            return
        try:
            message = json.loads(raw)
        except (ValueError, RecursionError):
            return
        if not isinstance(message, dict) or type(message.get("action")) is not str:
            return
        self.pending.append(message)

    def send(self, data):
        if self.ready and not self.closed:
            self.core.PostWebMessageAsJson(json.dumps(data, ensure_ascii=False, allow_nan=False))

    def close(self):
        if self.closed:
            return
        self.closed = True
        if self.poll_job:
            self.root.after_cancel(self.poll_job)
        if self.job:
            self.root.after_cancel(self.job)
        if self.controller:
            self.controller.Close()
        self.core = self.controller = self.task = None
        if getattr(self, "com", False):
            ctypes.windll.ole32.CoUninitialize()
