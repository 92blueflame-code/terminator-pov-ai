# -*- coding: utf-8 -*-
"""Launch animation: sunglasses fly in over the desktop, go on, and the HUD boots up."""
import ctypes, glob, os, threading, time
from ctypes import wintypes
import tkinter as tk
import cv2
import numpy as np
from PIL import Image, ImageGrab
from .hud import _paste, card_sprite
from .paths import asset, log

FPS = 30.0


class _BMI(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("w", wintypes.LONG), ("h", wintypes.LONG), ("planes", wintypes.WORD), ("bits", wintypes.WORD),
                ("comp", wintypes.DWORD), ("img", wintypes.DWORD), ("xp", wintypes.LONG), ("yp", wintypes.LONG),
                ("used", wintypes.DWORD), ("imp", wintypes.DWORD), ("colors", wintypes.DWORD * 3)]


class Screen:
    """Paints frames straight onto the window (many times faster than Tk images)."""

    def __init__(self, hwnd, sw, sh):
        self.u, self.g = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
        self.u.GetDC.restype = wintypes.HDC
        self.u.GetDC.argtypes = [wintypes.HWND]
        self.u.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
        self.g.SetStretchBltMode.argtypes = [wintypes.HDC, ctypes.c_int]
        self.g.StretchDIBits.argtypes = [wintypes.HDC] + [ctypes.c_int] * 8 + [ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT, wintypes.DWORD]
        self.hwnd, self.sw, self.sh = hwnd, sw, sh
        self.buf = None

    def paint(self, bgr):
        h, w = bgr.shape[:2]
        if self.buf is None:
            self.buf = np.empty((h, w, 4), np.uint8)
        cv2.cvtColor(bgr, cv2.COLOR_BGR2BGRA, dst=self.buf)
        bi = _BMI(size=40, w=w, h=-h, planes=1, bits=32)
        dc = self.u.GetDC(self.hwnd)
        self.g.SetStretchBltMode(dc, 3)
        self.g.StretchDIBits(dc, 0, 0, self.sw, self.sh, 0, 0, w, h, self.buf.ctypes.data, ctypes.byref(bi), 0, 0x00CC0020)
        self.u.ReleaseDC(self.hwnd, dc)


def close_splash():
    """Tell the launcher we are up, so its splash is gone before the desktop is captured."""
    name = os.environ.pop("TPOV_READY", "")
    if name:
        k = ctypes.WinDLL("kernel32")
        k.OpenEventW.restype = wintypes.HANDLE
        k.OpenEventW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
        k.SetEvent.argtypes = k.CloseHandle.argtypes = [wintypes.HANDLE]
        h = k.OpenEventW(2, False, name)
        if h:
            k.SetEvent(h)
            k.CloseHandle(h)
            time.sleep(0.12)


class Intro:
    def __init__(self, root, done, status=lambda: ""):
        self.root, self.done, self.status = root, done, status
        self.closed = False
        self.sw, self.sh = root.winfo_screenwidth(), root.winfo_screenheight()
        self.k = min(1.0, 1920 / self.sw)                       # composite size, stretched to the screen
        self.w, self.h = int(self.sw * self.k), int(self.sh * self.k)
        close_splash()
        try:
            shot = np.array(ImageGrab.grab(bbox=(0, 0, self.sw, self.sh)).convert("RGB"))[..., ::-1]
            self.bg = cv2.resize(shot, (self.w, self.h), interpolation=cv2.INTER_AREA)
        except Exception as e:
            log(f"intro: {e}")
            self.bg = np.full((self.h, self.w, 3), 18, np.uint8)
        self.files = sorted(glob.glob(asset("intro", "*.webp")))
        self.frames = {}
        threading.Thread(target=self._load, daemon=True).start()
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.geometry(f"{self.sw}x{self.sh}+0+0")
        self.win.attributes("-topmost", True)
        self.win.configure(bg="black", cursor="none")
        for e in ("<Button>", "<Key>"):
            self.win.bind(e, lambda _: self.close())
        self.win.update()
        self.win.focus_force()
        self.screen = Screen(self.win.winfo_id(), self.sw, self.sh)
        self.screen.paint(self.bg)
        self.t0 = None
        self.dur = len(self.files) / FPS
        g = cv2.cvtColor(self.bg, cv2.COLOR_BGR2GRAY)           # the desktop as seen through the lenses
        x = np.arange(256) / 255.0
        lut = np.stack([x ** 2 * 34, x ** 2 * 38, 26 + x ** 1.1 * 170], -1).astype(np.uint8)
        self.red = (lut[g] * self._vignette()).astype(np.uint8)
        self.red[::3] = (self.red[::3] * 0.72).astype(np.uint8)
        self.win.after(1, self.tick)

    def _load(self):
        for i, p in enumerate(self.files):
            im = np.array(Image.open(p).convert("RGBA"))
            s = max(self.w / im.shape[1], self.h / im.shape[0])
            im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_LINEAR)
            y, x = (im.shape[0] - self.h) // 2, (im.shape[1] - self.w) // 2
            im = im[y:y + self.h, x:x + self.w]
            ys, xs = np.where(im[::4, ::4, 3] > 0)
            if len(ys) == 0:
                self.frames[i] = None
                continue
            b = (max(0, ys.min() * 4 - 4), ys.max() * 4 + 8, max(0, xs.min() * 4 - 4), xs.max() * 4 + 8)
            im = im[b[0]:b[1], b[2]:b[3]]
            a = cv2.merge([im[..., 3]] * 3)
            pre = cv2.multiply(im[..., 2::-1].copy(), a, scale=1 / 255)     # premultiplied BGR
            self.frames[i] = (pre, 255 - a, b[2], b[0])

    def _vignette(self):
        y, x = np.mgrid[-1:1:self.h * 1j, -1:1:self.w * 1j].astype(np.float32)
        return np.clip(1.12 - 0.5 * (x * x + y * y), 0.2, 1)[..., None]

    def compose(self, t):
        """Picture at time t (seconds)."""
        D = self.dur
        ease = lambda a, b: (lambda q: q * q * (3 - 2 * q))(min(1.0, max(0.0, (t - a) / (b - a))))
        dim = 1 - 0.45 * ease(0, 0.35)
        img = cv2.convertScaleAbs(self.bg, alpha=dim)
        on = ease(D - 0.28, D + 0.10)                            # lenses close over the eyes
        i = min(len(self.files) - 1, int(t * FPS))
        if on < 1 and self.frames.get(i):
            pre, inv, x, y = self.frames[i]
            roi = img[y:y + pre.shape[0], x:x + pre.shape[1]]
            roi[:] = cv2.add(cv2.multiply(roi, inv, scale=1 / 255), pre)
        if on > 0:
            hud = self.red.copy()
            self._boot_hud(hud, t - D)
            img = cv2.addWeighted(img, 1 - on, hud, on, 0)
        return img

    def _boot_hud(self, img, t):
        h, w = img.shape[:2]
        u = h / 34
        red = (60, 70, 255)
        q = min(1.0, max(0.0, (t + 0.1) / 0.45))
        q = 1 - (1 - q) ** 3
        r = int(u * (9 - 5.5 * q))
        cx, cy = w // 2, h // 2
        for k in range(0, 360, 90):
            cv2.ellipse(img, (cx, cy), (r, r), int(140 * (1 - q)) + k, 8, 82, red, 2, cv2.LINE_AA)
        bw, bh = int(w * (0.47 - 0.05 * q)), int(h * (0.46 - 0.05 * q))
        for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            x, y = cx + sx * bw, cy + sy * bh
            cv2.line(img, (x, y), (x - sx * int(u * 3), y), red, 3, cv2.LINE_AA)
            cv2.line(img, (x, y), (x, y - sy * int(u * 3)), red, 3, cv2.LINE_AA)
        if t > 0:
            sp = card_sprite("TERMINATOR POV AI", [self.status() or "STARTING"], (255, 48, 36), u * 1.25, w * 0.8)
            _paste(img, sp, cx - sp.shape[1] // 2, cy + int(u * 6), min(1.0, t / 0.2))

    def tick(self):
        if self.closed:
            return
        if self.t0 is None:
            if len(self.frames) < min(10, len(self.files)):
                self.win.after(8, self.tick)
                return
            self.t0 = time.perf_counter()
        t = time.perf_counter() - self.t0
        if t > self.dur + 0.95 or not self.files:
            self.close()
            return
        try:
            self.screen.paint(self.compose(t))
        except Exception as e:
            log(f"intro: {e!r}")
            self.close()
            return
        self.win.after(1, self.tick)

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.done()                                             # main window comes up underneath
        self._fade(1.0)

    def _fade(self, a):
        if a <= 0:
            self.win.destroy()
            return
        self.win.attributes("-alpha", a)
        self.win.after(14, lambda: self._fade(a - 0.09))
