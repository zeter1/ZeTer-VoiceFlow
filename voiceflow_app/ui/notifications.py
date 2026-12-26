"""Floating meter. A native tool window keeps the external caret active."""

import ctypes
from ctypes import wintypes
import tkinter as tk

from PIL import Image, ImageDraw, ImageFont, ImageTk

from ..diagnostics import log_warning


class NotificationManager:
    def __init__(self, root):
        self.root = root
        self.window = self.drag = self.photo = None
        self.on_position_changed = self.on_open = self.on_stop = None
        self.wave = [0.0] * 26
        self.visible = False
        self.fonts = {}
        self.last_state = None

    def _create(self):
        window = self.window = tk.Toplevel(self.root, takefocus=False)
        window.withdraw()
        window.overrideredirect(True)
        window.configure(bg="#010203")
        window.attributes("-transparentcolor", "#010203")
        self.canvas = tk.Label(
            window, bg="#010203", bd=0, highlightthickness=0, cursor="hand2", takefocus=False
        )
        self.canvas.pack()
        self.canvas.bind("<ButtonPress-1>", self.press)
        self.canvas.bind("<B1-Motion>", self.move)
        self.canvas.bind("<ButtonRelease-1>", self.release)
        self.canvas.bind("<Button-3>", lambda e: self.on_open())
        window.update_idletasks()
        self.user = ctypes.windll.user32
        self.user.GetAncestor.restype = wintypes.HWND
        self.hwnd = wintypes.HWND(self.user.GetAncestor(wintypes.HWND(window.winfo_id()), 2))
        style = self.user.GetWindowLongW(self.hwnd, -20)
        self.user.SetWindowLongW(self.hwnd, -20, style | 0x08000000 | 0x80)
        self.scale = max(1.0, window.winfo_fpixels("1i") / 96)

    def position(self, x, y):
        metric = self.user.GetSystemMetrics
        left, top = metric(76), metric(77)
        right, bottom = left + metric(78), top + metric(79)
        if x is None or y is None or not self.user.MonitorFromPoint(wintypes.POINT(x + 25, y + 25), 0):
            x = (self.root.winfo_screenwidth() - self.width) // 2
            y = self.root.winfo_screenheight() - self.height - 100
        x = max(left, min(x, right - self.width))
        y = max(top, min(y, bottom - self.height))
        if x - left < 20:
            x = left
        if right - x - self.width < 20:
            x = right - self.width
        if y - top < 20:
            y = top
        if bottom - y - self.height < 20:
            y = bottom - self.height
        # HWND_TOPMOST and HWND_NOTOPMOST are pointer-sized, including on 64-bit Windows.
        insert_after = wintypes.HWND(-1 if self.pin else -2)
        if not self.user.SetWindowPos(self.hwnd, insert_after, x, y, self.width, self.height, 0x10 | 0x40):
            log_warning(f"SetWindowPos failed for recording panel (WinError {ctypes.GetLastError()})")
            self.window.attributes("-topmost", self.pin)
            self.window.geometry(f"+{x}+{y}")
        self.x, self.y = x, y

    def press(self, e):
        self.drag = (e.x_root, e.y_root, self.x, self.y, e.x / self.scale)
        self.moved = False

    def move(self, e):
        if not self.drag:
            return
        x, y, left, top, _ = self.drag
        if abs(e.x_root - x) + abs(e.y_root - y) > 4:
            self.moved = True
            self.position(left + e.x_root - x, top + e.y_root - y)

    def release(self, e):
        if not self.drag:
            return
        x = self.drag[-1]
        self.drag = None
        if self.moved:
            self.on_position_changed(self.x, self.y)
        elif self.last_state["recording"] and self.size != "mini" and 304 <= x <= 353:
            self.on_stop()
        else:
            self.on_open()

    def render(self, state, text, settings):
        if not self.window:
            self._create()
        warning = state["problem"] or state.get("pending")
        new_size = "wide" if warning else settings.panel_size
        signature = (new_size, settings.panel_opacity, settings.pinned)
        if signature != getattr(self, "signature", None):
            self.hide()
            self.signature = signature
        self.size = new_size
        self.last_state = state
        w, h = (186, 46) if self.size == "mini" else (410, 94 if self.size == "wide" else 58)
        self.width, self.height = round(w * self.scale), round(h * self.scale)
        scale = 2
        image = Image.new("RGB", (w * scale, h * scale), "#010203")
        art = ImageDraw.Draw(image)

        def rect(x, y, r, b, rad, color):
            art.rounded_rectangle((x * 2, y * 2, r * 2, b * 2), radius=rad * 2, fill=color)

        def label(x, y, value, size=14, color="#effaff"):
            if size not in self.fonts:
                try:
                    self.fonts[size] = ImageFont.truetype("seguisb.ttf", size * 2)
                except OSError:
                    self.fonts[size] = ImageFont.load_default(size=size * 2)
            art.text((x * 2, y * 2), value, font=self.fonts[size], fill=color, anchor="lm")

        rect(0, 0, w - 1, h - 1, 22, "#263f54")
        rect(1, 1, w - 2, h - 2, 21, "#12293a")
        mini = self.size == "mini"
        cy = 23 if mini else 29
        color = "#ffbc60" if warning or state["paused"] else "#ff756e" if state["recording"] else "#4ce9c6"
        rect(18, cy - 8, 34, cy + 8, 8, "#3d4953")
        rect(21, cy - 5, 31, cy + 5, 5, color)
        if not state["recording"]:
            self.wave = [0.0] * 26
        self.wave = self.wave[1:] + [state["level"]]
        for i, v in enumerate(self.wave):
            x = (45 if mini else 98) + 5 * i
            a = 1 + int(min(13, 20 * v**0.5))
            rect(x, cy - a, x + 3, cy + a, 1.5, (75 + i, 232 - 2 * i, 198 + 2 * i))
        if not mini:
            label(43, cy, state["clock"], 15)
            name = "Проверьте" if warning else state["target"].split(" · ")[-1].removesuffix(".exe")
            label(236, cy, name[:8] + ("…" if len(name) > 8 else ""), 13)
            rect(309, 12, 343, 46, 11, "#f8ffff")
            if state["recording"]:
                rect(319, 22, 333, 36, 3, "#f34d48")
            else:
                label(320, 29, "✓", 15, "#007466")
            label(366, cy, "↗", 19)
            if h > 60:
                caption = " ".join(text.split())[-41:] or "Последняя фраза появится здесь"
                if warning:
                    caption = state["problem"][:41] or "Откройте окно, чтобы скопировать фразу"
                label(20, 69, caption, 14, "#ffca82" if warning else "#c0dfea")
        img = image.resize((self.width, self.height), Image.Resampling.LANCZOS)
        self.photo = ImageTk.PhotoImage(img, master=self.window)
        self.canvas.configure(image=self.photo)
        if not self.visible:
            self.pin = settings.pinned
            self.window.attributes("-alpha", settings.panel_opacity / 100)
            self.window.geometry(f"{self.width}x{self.height}")
            self.window.update_idletasks()
            self.window.deiconify()
            self.window.update_idletasks()
            self.position(settings.notification_x, settings.notification_y)
            self.visible = True

    def hide(self):
        if self.visible:
            self.window.withdraw()
            self.visible = False
            self.drag = None

    def destroy(self):
        if self.window:
            self.window.destroy()
            self.window = None
