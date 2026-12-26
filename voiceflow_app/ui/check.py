"""Opt-in integration smoke test. Synthetic input, transient settings, no desktop delivery."""

from dataclasses import replace
import json
import sys
import threading
import tkinter as tk
import time

from ..config import APP_DIR, APP_NAME, UI_CHECK
from ..composition import build_default_application_services
from ..app.main_window import VoiceFlowOfflineApp
from ..services.audio import AudioRecorder
from ..dependencies import np
from ..worker_messages import HotkeyPressedPayload, WorkerMessageKind, put_worker_message


class TestRecorder(AudioRecorder):
    def start(self):
        self._is_recording = True
        rng = np.random.default_rng(42)
        self._frames = [rng.integers(-9000, 9000, (16000, 1), dtype=np.int16)]
        self.peak = 22000

    def stop_stream_keep_frames(self):
        self._is_recording = False

    def take_peak(self):
        return abs(0.7 * np.sin(10 * time.monotonic())) if self.is_recording else 0.0


class NoDelivery:
    def paste_current(self, _):
        raise AssertionError("Desktop delivery forbidden")

    execute = paste_current


def verify_native_edit(root):
    # Invisible child control owned by this test, never a global key or a user's field.
    import ctypes
    from ctypes import wintypes
    from ..focus_guard import load_automation, replace_native

    automation = load_automation()
    assert int(automation.IsPasswordProperty.Id) == 30019
    user = ctypes.windll.user32
    create = user.CreateWindowExW
    create.restype = wintypes.HWND
    for extra in (0x4, 0x20, 0x800):
        child = wintypes.HWND(
            create(
                0,
                "EDIT",
                "",
                0x40000000 | extra,
                0,
                0,
                200,
                30,
                wintypes.HWND(root.winfo_id()),
                None,
                None,
                None,
            )
        )
        assert child.value
        try:
            phrase = "Проверка 42. VoiceFlow"
            ok = replace_native(child.value, phrase)
            buf = ctypes.create_unicode_buffer(128)
            user.GetWindowTextW(child, buf, len(buf))
            assert ok == (extra == 4)
            assert buf.value == (phrase if extra == 4 else "")
        finally:
            user.DestroyWindow(child)


def verify_recording_panel(panel):
    import ctypes
    from ctypes import wintypes

    assert panel.visible and panel.user.IsWindowVisible(panel.hwnd)
    style = panel.user.GetWindowLongW(panel.hwnd, -20)
    assert style & 0x08000000, "Recording panel must not activate"
    assert bool(style & 0x00000008) == panel.pin, "Unexpected panel stacking order"
    rect = wintypes.RECT()
    assert panel.user.GetWindowRect(panel.hwnd, ctypes.byref(rect))
    assert (rect.left, rect.top) == (panel.x, panel.y), "Panel did not reach its requested position"
    assert (rect.right - rect.left, rect.bottom - rect.top) == (panel.width, panel.height)


def run_check():
    if not UI_CHECK:
        raise RuntimeError("UI check mode required")
    root = tk.Tk()
    result = {"ok": False, "steps": []}
    print(str(APP_DIR), flush=True)
    services = replace(
        build_default_application_services(),
        recorder=TestRecorder(),
        text_inserter=NoDelivery(),
        voice_action_executor=NoDelivery(),
    )

    def fake_transcribe(source, *args, **kwargs):
        assert source.read(4) == b"RIFF"
        result["audio"] = True
        return "Проверка микрофона и текста."

    services.transcriber.transcribe = fake_transcribe
    app = VoiceFlowOfflineApp(root, services=services)
    host = app.web
    root.title(APP_NAME + " · Проверка")
    root.geometry("1000x700")

    def fail(exc):
        result["error"] = type(exc).__name__ + " " + str(exc).splitlines()[0][:200]
        root.after_idle(root.quit)

    def wait(task):
        while not task.IsCompleted:
            yield
        return task.GetAwaiter().GetResult()

    def js(code):
        value = yield from wait(host.core.ExecuteScriptAsync(code))
        return json.loads(value)

    def expect(name, test):
        deadline = time.monotonic() + 5
        while not (yield from js("Boolean(" + test + ")")):
            if time.monotonic() > deadline:
                raise RuntimeError(name)
            yield
        result["steps"].append(name)

    def shot(name):
        from System.IO import MemoryStream

        stream = MemoryStream()
        yield from wait(
            host.core.CapturePreviewAsync(host.sdk.CoreWebView2CapturePreviewImageFormat.Png, stream)
        )
        data = bytes(stream.ToArray())
        stream.Dispose()
        assert len(data) > 4000
        (APP_DIR / (name + ".png")).write_bytes(data)

    def verify():
        while not host.ready:
            yield
        yield from expect("welcome", "dialog.open && live.clock")
        verify_native_edit(root)
        result["steps"].append("Windows Edit / password / read-only")
        yield from shot("welcome")
        yield from js("dialog.querySelector('.main-action').click()")
        yield from expect("preferences", "prefs.onboarded && !dialog.open")
        yield from js("set('history_days',7)")
        yield from expect("opt-in", "prefs.history_days===7")
        yield from js("send('test')")
        yield from expect("test meter", "live.testing")
        yield from js("send('test')")
        yield from expect("test close", "!live.testing")
        yield from js("openModels()")
        yield from expect("catalog", "$('catalog').querySelectorAll('.vf-setting').length===8 && $('catalog').textContent.includes('GigaAM v4')")
        yield from js("set('whisper_model',giga4)")
        yield from expect("GigaAM v4", "info.planned===giga4 && $('lang').disabled && !$('inference_device') && info.cpu")
        yield from js("drawState()")
        yield from expect("fixed language after refresh", "$('lang').disabled")
        yield from js("set('whisper_model',giga3)")
        yield from expect("GigaAM v3", "info.planned===giga3 && $('lang').selectedOptions[0].textContent==='Русский'")
        yield from js("set('whisper_model','small')")
        yield from expect("Whisper restored", "info.planned==='small' && !$('lang').disabled && !!$('inference_device')")
        yield from shot("models")
        yield from js("view('dict')")
        yield from shot("view")
        yield from js("$('control').click()")
        yield from expect("record", "live.recording && live.level>0")
        yield from expect("meter", "samples.filter(x=>x>0).length>=19")
        verify_recording_panel(app.notifications)
        yield from expect("readonly", "editor.readOnly")
        yield from shot("recording")
        yield from js("$('control').click()")
        yield from expect("drain", "!live.recording && !live.finalizing && editor.value.includes('микрофона')")
        assert result.get("audio") and not app.recorder._frames
        yield from js("edit('Тест замены');$('copy-btn').click();styleView('diff')")
        yield from expect("diff", "!!$('diff').querySelector('del') && !!$('diff').querySelector('ins')")
        assert app.qa_clipboard == "Тест замены"
        yield from shot("diff")
        yield from js("view('history')")
        yield from expect("history", "!!$('records').querySelector('article')")
        yield from js("view('settings');$('theme-btn').click()")
        yield from expect("theme", "prefs.theme!=='auto'")
        assert (yield from js("""(() => {
            const fields = all('#vf-options .vf-setting select');
            return fields.length > 0 && fields.every(field => {
                let activated = false;
                const detect = () => { activated = true; };
                field.addEventListener('click', detect);
                const row = field.closest('.vf-setting');
                row.click();
                row.querySelector('.vf-help').click();
                field.removeEventListener('click', detect);
                return !activated && field.hasAttribute('aria-label');
            });
        })()""")), "A click outside a setting activated its select"
        result["steps"].append("settings click area")
        yield from shot("settings")
        yield from js("view('cmd');send('simulate','Команда отправь сообщение')")
        yield from expect("guard", "$('cmd-test').textContent.includes('отправить сообщение')")
        yield from js("view('dict');set('hotkey','f10')")
        yield from expect("toggle key", "prefs.hotkey==='f10' && prefs.trigger==='toggle'")
        key = HotkeyPressedPayload(app.settings.hotkey, None, app.hotkey_poll_generation)
        root.withdraw()
        put_worker_message(app.worker_queue, WorkerMessageKind.GLOBAL_HOTKEY_PRESSED, key)
        yield from expect("F10 with hidden window", "live.recording")
        verify_recording_panel(app.notifications)
        put_worker_message(app.worker_queue, WorkerMessageKind.GLOBAL_HOTKEY_PRESSED, key)
        yield from expect("F10 stop", "!live.recording && !live.finalizing")
        assert not app.notifications.user.IsWindowVisible(app.notifications.hwnd)
        app.show_main_window()
        yield from js("set('trigger','hold')")
        yield from expect("hold enabled", "prefs.trigger==='hold'")
        put_worker_message(app.worker_queue, WorkerMessageKind.GLOBAL_HOTKEY_PRESSED, key)
        yield from expect("hold press", "live.recording")
        verify_recording_panel(app.notifications)
        assert app.held_session == app.recording_session_id
        put_worker_message(app.worker_queue, WorkerMessageKind.GLOBAL_HOTKEY_RELEASED, key)
        yield from expect(
            "hold release", "!live.recording && !live.finalizing && editor.value.includes('микрофона')"
        )
        app.keep_phrase("Фраза один")
        app.keep_phrase("Фраза два")
        yield from expect("failed queue", "failed.length===2")
        yield from js("send('recover',1);send('recover',1)")
        yield from expect("no double copy", "failed.length===1 && failed[0][1]==='Фраза два'")
        assert app.qa_clipboard == "Фраза один"
        yield from js("send('recover',2)")
        yield from expect("recovery", "!failed.length")
        yield from js("$('collapse').click()")
        while not app.panel_only:
            yield
        assert app.notifications.visible and root.state() == "withdrawn"
        for size in ("wide", "mini", "compact"):
            app.apply_settings({"panel_size": size, "pinned": size != "mini"})
            app.publish_state()
            assert app.notifications.size == size
            verify_recording_panel(app.notifications)
        result["steps"].append("three panel sizes")
        app.show_main_window()
        root.geometry("480x610")
        yield from expect("narrow", "innerWidth<=480 && document.documentElement.scrollWidth<=innerWidth")
        yield from shot("compact")
        if "--probe-speech" in sys.argv:
            from ..cuda_runtime import TEST_CLIP, recognized_probe
            from ..services.transcription import LocalTranscriber

            def check_engine():
                transcriber = LocalTranscriber()
                try:
                    words = transcriber.transcribe(
                        TEST_CLIP,
                        "en",
                        model_name="base",
                        device="auto",
                        quality="Точно",
                        streaming=True,
                        use_vad_filter=True,
                    )
                    result["speech"] = recognized_probe(words)
                    result["backend"] = transcriber.active_backend_label
                    if "--probe-gigaam" in sys.argv:
                        from ..config import GIGAAM_MODELS
                        from ..services.gigaam import RUSSIAN_PROBE, recognized_russian

                        result["gigaam"] = {}
                        for name in GIGAAM_MODELS:
                            if name not in app.installed:
                                continue
                            text = transcriber.transcribe(
                                RUSSIAN_PROBE, "ru", model_name=name, device="cuda",
                                streaming=True, use_vad_filter=True,
                            )
                            if not recognized_russian(text) or transcriber.active_backend_label != "cpu/int8":
                                raise RuntimeError("Bad GigaAM response")
                            result["gigaam"][name] = transcriber.active_backend_label
                        if not result["gigaam"]:
                            raise RuntimeError("No GigaAM models for offline test")
                except Exception as exc:
                    result["speech"] = False
                    result["speech_error"] = type(exc).__name__
                finally:
                    transcriber.close()

            thread = threading.Thread(target=check_engine, daemon=True)
            thread.start()
            while thread.is_alive():
                yield
            if not result.get("speech"):
                raise RuntimeError("speech check failed")
        result["ok"] = True

    steps = verify()

    def pump():
        try:
            next(steps)
            root.after(30, pump)
        except StopIteration:
            root.quit()
        except Exception as exc:
            fail(exc)

    host.failed = fail
    root.report_callback_exception = lambda t, e, b: fail(e)
    root.after(150000 if "--probe-speech" in sys.argv else 45000, fail, TimeoutError("WebView2 check"))
    root.after_idle(pump)
    try:
        root.mainloop()
    finally:
        app.exit_application()
    report = json.dumps(result, ensure_ascii=False)
    (APP_DIR / "ui-check.json").write_text(report, encoding="utf-8")
    print(report, flush=True)
    return 0 if result["ok"] else 1
