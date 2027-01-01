# -*- coding: utf-8 -*-
"""Desktop window."""
import json, os, queue, subprocess, tempfile, threading, time, uuid
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
import cv2
from PIL import Image, ImageTk
from . import __version__, online, render, report
from .engine import COLORS, Engine, parse_find
from .hud import Hud, chrome, grade, header_info
from .intro import Intro, close_splash
from .paths import DATA, DOWNLOADS, asset, log

try:
    import windnd
except Exception:
    windnd = None
try:
    from just_playback import Playback
except Exception:
    Playback = None

BG, PANEL, FIELD, LINE = "#0a0b0e", "#12141a", "#1b1e26", "#272b35"
TXT, DIM, RED, RED2 = "#eef0f4", "#9097a5", "#ff3b2e", "#d92a1e"
VIDEO = "*.mp4 *.mov *.mkv *.webm *.avi *.m4v *.wmv"
VISIONS = ["NORMAL", "TERMINATOR", "NIGHTVISION", "THERMAL", "XRAY"]
SETTINGS = os.path.join(DATA, "settings.json")


def clock(s):
    return f"{int(s) // 60}:{int(s) % 60:02d}"


class App:
    def __init__(self, video=None, intro=True):
        ctk.set_appearance_mode("dark")
        for w in ("Bold", "SemiBold", "Medium"):
            ctk.FontManager.load_font(asset("fonts", f"ChakraPetch-{w}.ttf"))
        self.root = r = ctk.CTk(fg_color=BG)
        r.withdraw()
        r.title("Terminator POV AI")
        r.iconbitmap(asset("app.ico"))
        r.after(250, lambda: r.iconbitmap(asset("app.ico")))      # customtkinter sets its own late
        sw, sh = r.winfo_screenwidth(), r.winfo_screenheight()
        k = ctk.ScalingTracker.get_window_scaling(r)
        w, h = min(1360, int(sw / k * .94)), min(860, int(sh / k * .88))
        r.geometry(f"{w}x{h}+{int((sw - w * k) / 2)}+{int((sh - h * k) / 2.4)}")
        r.minsize(min(980, w), min(600, h))

        self.ui = queue.Queue()
        self.frame_q = queue.Queue(maxsize=1)
        self.status_text = "STARTING"
        self.engine = Engine(self.status)
        self.hud = Hud()
        self.cap = self.src = self.result = self.viewing = None
        self.playing = self.busy = False
        self.alive = True
        self.fps, self.total, self.idx = 30.0, 0, 0
        self.seek_to, self.dirty = None, False
        self.frame = self.still = None
        self.still_key = None
        self.eye, self.seen = threading.Thread(), ([], -9)
        self.size = (0, 0)
        self.t0 = 0.0
        self.find = None
        self.find_seq = 0
        self.smart = None
        self.data = None
        self.cancel = threading.Event()
        self.audio = Playback() if Playback else None
        self.has_audio, self.wav = False, None
        self.key = online.load_key()
        self.opts = dict(theme="hud", colors="type", density="smart", labels=True, show_header=True, chrome=False, color=None,
                         grade=dict(brightness=0.0, contrast=1.0, sat=1.0, hue=0, mode="NORMAL"))
        self.conf = self._settings()
        self.opts["show_header"] = bool(self.conf.get("rec", True))
        self._build()
        r.protocol("WM_DELETE_WINDOW", self.quit)
        threading.Thread(target=self._boot, args=(video,), daemon=True).start()
        threading.Thread(target=self._worker, daemon=True).start()
        if intro and self.conf.get("intro", True):
            r.update_idletasks()
            Intro(r, self._reveal, lambda: self.status_text)
        else:
            self._reveal()
        self._pump()

    def _reveal(self):
        close_splash()
        self.root.deiconify()
        self.root.lift()
        if windnd:
            try:
                windnd.hook_dropfiles(self.root, func=lambda f: self.ui.put(lambda: self._dropped(f)))
            except Exception as e:
                log(f"drag and drop: {e}")

    # ------------------------------------------------------------ settings
    def _settings(self):
        try:
            with open(SETTINGS, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}

    def _remember(self, **kw):
        self.conf.update(kw)
        try:
            os.makedirs(DATA, exist_ok=True)
            with open(SETTINGS, "w", encoding="utf-8") as f:
                json.dump(self.conf, f)
        except OSError as e:
            log(e)

    # ------------------------------------------------------------ layout
    def font(self, px, w="SemiBold"):
        return ctk.CTkFont("Chakra Petch" + {"SemiBold": " SemiBold", "Medium": " Medium", "Bold": ""}[w], px, "bold" if w == "Bold" else "normal")

    def _build(self):
        r = self.root
        r.grid_columnconfigure(0, weight=1)
        r.grid_rowconfigure(1, weight=1)
        # top bar
        top = ctk.CTkFrame(r, fg_color="transparent")
        top.grid(row=0, column=0, columnspan=2, sticky="ew", padx=20, pady=(14, 10))
        logo = Image.open(asset("glasses.png"))
        self.logo = ctk.CTkImage(logo, size=(74, int(74 * logo.height / logo.width)))
        ctk.CTkLabel(top, image=self.logo, text="").pack(side="left", padx=(0, 14))
        ctk.CTkLabel(top, text="TERMINATOR POV AI", font=self.font(24, "Bold"), text_color=TXT).pack(side="left")
        self.chip = ctk.CTkLabel(top, text="STARTING", font=self.font(13), text_color=DIM, fg_color=PANEL, corner_radius=8, height=32, padx=14)
        self.chip.pack(side="right")
        # viewer
        left = ctk.CTkFrame(r, fg_color=PANEL, corner_radius=14)
        left.grid(row=1, column=0, sticky="nsew", padx=(20, 10), pady=(0, 20))
        left.grid_rowconfigure(0, weight=1)
        left.grid_columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(left, bg="#050608", highlightthickness=0, cursor="hand2")
        self.canvas.grid(row=0, column=0, sticky="nsew", padx=10, pady=(10, 0))
        self.canvas.bind("<Configure>", self._resized)
        self.canvas.bind("<Button-1>", lambda e: self.toggle() if self.cap else self.pick())
        big = Image.open(asset("glasses.png"))
        big.thumbnail((420, 420))
        self.big = ImageTk.PhotoImage(big)
        bar = ctk.CTkFrame(left, fg_color="transparent")
        bar.grid(row=1, column=0, sticky="ew", padx=10, pady=10)
        bar.grid_columnconfigure(1, weight=1)
        self.play_b = ctk.CTkButton(bar, text="Play", width=84, height=36, font=self.font(15), fg_color=FIELD, hover_color=LINE, text_color=TXT, command=self.toggle)
        self.play_b.grid(row=0, column=0, padx=(0, 10))
        self.slider = ctk.CTkSlider(bar, from_=0, to=1, height=18, progress_color=RED, button_color=TXT, button_hover_color="#ffffff", fg_color=LINE, command=self._seek)
        self.slider.set(0)
        self.slider.grid(row=0, column=1, sticky="ew")
        self.time_l = ctk.CTkLabel(bar, text="0:00 / 0:00", font=self.font(13), text_color=DIM, width=92)
        self.time_l.grid(row=0, column=2, padx=(10, 6))
        self.live = ctk.CTkSwitch(bar, text="Live AI", font=self.font(13), text_color=TXT, progress_color=RED, command=self._live_changed)
        self.live.grid(row=0, column=3, padx=(6, 4))
        self.rec = ctk.CTkSwitch(bar, text="REC box", font=self.font(13), text_color=TXT, progress_color=RED, command=self._rec_changed)
        (self.rec.select if self.opts["show_header"] else self.rec.deselect)()
        self.rec.grid(row=0, column=4, padx=(6, 4))
        # controls
        side = ctk.CTkFrame(r, fg_color=PANEL, corner_radius=14, width=350)
        side.grid(row=1, column=1, sticky="ns", padx=(10, 20), pady=(0, 20))
        side.grid_propagate(False)
        side.grid_rowconfigure(1, weight=1)
        side.grid_columnconfigure(0, weight=1)
        ctk.CTkButton(side, text="Open video", height=42, font=self.font(16), fg_color=FIELD, hover_color=LINE, text_color=TXT,
                      command=self.pick).grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 6))
        s = ctk.CTkScrollableFrame(side, fg_color="transparent", scrollbar_button_color=LINE, scrollbar_button_hover_color="#3a4050")
        s.grid(row=1, column=0, sticky="nsew", padx=(8, 4))
        self._choice(s, "Style", ["Surveillance", "Neon"], lambda v: self._set(theme="neon" if v == "Neon" else "hud"))
        self._choice(s, "How much to label", ["Main", "Smart", "Everything"],
                     lambda v: self._set(density={"Main": "main", "Smart": "smart", "Everything": "all"}[v]), "Smart")
        self._menu(s, "Box colors", ["By type", "White", "Red", "Blue male / red female"],
                   lambda v: self._set(colors={"By type": "type", "White": "white", "Red": "red"}.get(v, "gender")))
        self._menu(s, "Vision", [v.capitalize() for v in VISIONS], lambda v: self._grade(mode=v.upper()))
        self._head(s, "Only show")
        self.find_e = ctk.CTkEntry(s, placeholder_text="car, watch, rolex, nike ...", height=36, font=self.font(14, "Medium"), fg_color=FIELD, border_width=0, text_color=TXT)
        self.find_e.pack(fill="x", padx=8)
        self.find_e.bind("<KeyRelease>", lambda e: self._find())
        self._menu(s, "Only this color", ["Any"] + [c.capitalize() for c in COLORS], lambda v: self._set(color=None if v == "Any" else v.lower()))
        self._head(s, "Overlay")
        self._switch(s, "Labels", True, lambda v: self._set(labels=v))
        self._switch(s, "Targeting frame", False, lambda v: self._set(chrome=v))
        self._switch(s, "Sunglasses intro on launch", self.conf.get("intro", True), lambda v: self._remember(intro=v))
        self._head(s, "Picture")
        self._slide(s, "Brightness", -100, 100, 0, lambda v: self._grade(brightness=v))
        self._slide(s, "Contrast", .5, 2.5, 1, lambda v: self._grade(contrast=v))
        self._slide(s, "Saturation", 0, 3, 1, lambda v: self._grade(sat=v))
        self._slide(s, "Hue", 0, 179, 0, lambda v: self._grade(hue=int(v)))
        self._head(s, "Online second opinion (optional)")
        ctk.CTkButton(s, text="Ask Gemini for car and place", height=36, font=self.font(14), fg_color=FIELD, hover_color=LINE, text_color=TXT,
                      command=self.scan).pack(fill="x", padx=8)
        ctk.CTkLabel(s, text="Sends 4 frames to Google with your own key.", font=self.font(12, "Medium"), text_color=DIM, anchor="w").pack(fill="x", padx=8, pady=(2, 10))
        foot = ctk.CTkFrame(side, fg_color="transparent")
        foot.grid(row=2, column=0, sticky="ew", padx=16, pady=(8, 16))
        foot.grid_columnconfigure((0, 1), weight=1)
        self.export_b = ctk.CTkButton(foot, text="Analyze and export video", height=50, font=self.font(17, "Bold"), fg_color=RED, hover_color=RED2, text_color="#180301", command=self.export)
        self.export_b.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.report_b = ctk.CTkButton(foot, text="Save report", height=36, font=self.font(14), fg_color=FIELD, hover_color=LINE, text_color=TXT, command=self.save_report)
        self.report_b.grid(row=1, column=0, sticky="ew", pady=(8, 0), padx=(0, 4))
        self.folder_b = ctk.CTkButton(foot, text="Show in folder", height=36, font=self.font(14), fg_color=FIELD, hover_color=LINE, text_color=TXT, command=self.folder)
        self.folder_b.grid(row=1, column=1, sticky="ew", pady=(8, 0), padx=(4, 0))
        self.prog = ctk.CTkProgressBar(foot, height=8, progress_color=RED, fg_color=LINE)
        self.prog.set(0)

    def _head(self, p, t):
        ctk.CTkLabel(p, text=t, font=self.font(13), text_color=DIM, anchor="w").pack(fill="x", padx=8, pady=(12, 3))

    def _choice(self, p, t, vals, cb, cur=None):
        self._head(p, t)
        b = ctk.CTkSegmentedButton(p, values=vals, command=cb, font=self.font(14), height=36, fg_color=FIELD, unselected_color=FIELD, unselected_hover_color=LINE,
                                   selected_color="#3a1512", selected_hover_color="#4a1b17", text_color=TXT)
        b.set(cur or vals[0])
        b.pack(fill="x", padx=8)

    def _menu(self, p, t, vals, cb):
        self._head(p, t)
        m = ctk.CTkOptionMenu(p, values=vals, command=cb, font=self.font(14), dropdown_font=self.font(14, "Medium"), height=36, fg_color=FIELD, button_color=FIELD,
                              button_hover_color=LINE, dropdown_fg_color=FIELD, dropdown_hover_color=LINE, text_color=TXT)
        m.pack(fill="x", padx=8)

    def _switch(self, p, t, on, cb):
        s = ctk.CTkSwitch(p, text=t, font=self.font(14, "Medium"), text_color=TXT, progress_color=RED, command=lambda: cb(bool(s.get())))
        (s.select if on else s.deselect)()
        s.pack(fill="x", padx=8, pady=3)

    def _slide(self, p, t, lo, hi, v, cb):
        f = ctk.CTkFrame(p, fg_color="transparent")
        f.pack(fill="x", padx=8, pady=2)
        ctk.CTkLabel(f, text=t, font=self.font(13, "Medium"), text_color=TXT, width=84, anchor="w").pack(side="left")
        s = ctk.CTkSlider(f, from_=lo, to=hi, height=16, command=cb, progress_color=LINE, button_color=TXT, button_hover_color="#fff", fg_color=LINE)
        s.set(v)
        s.pack(side="left", fill="x", expand=True)
        s.bind("<Double-Button-1>", lambda e: (s.set(v), cb(v)))

    # ------------------------------------------------------------ small things
    def status(self, s):
        self.status_text = s
        self.ui.put(lambda: self.chip.configure(text=s if len(s) < 92 else s[:90] + "..."))

    def _set(self, **kw):
        self.opts.update(kw)
        self.dirty = True

    def _grade(self, **kw):
        self.opts["grade"].update(kw)
        self.dirty = True

    def _style(self):
        return dict(self.opts, grade=dict(self.opts["grade"]), find=self.find)

    def _find(self):
        text = self.find_e.get()
        labels, words = parse_find(text, set(self.engine.names))
        self.find = (labels, words) if text.strip(" ,") else None
        self.dirty = True
        self.find_seq += 1
        if words and self.key:
            self.root.after(900, lambda n=self.find_seq: n == self.find_seq and threading.Thread(target=self._find_online, args=(text, n), daemon=True).start())

    def _find_online(self, text, seq):
        try:
            extra = online.map_words(text, self.engine.names, self.key)
            if seq == self.find_seq and self.find and extra:
                self.find = (self.find[0] | extra, self.find[1])
                self.dirty = True
        except Exception as e:
            log(f"find: {e}")

    def _resized(self, e):
        self.size = (e.width, e.height)
        self.dirty = True
        if not self.cap:
            self.canvas.delete("all")
            cx, cy = e.width // 2, e.height // 2
            self.canvas.create_image(cx, cy - 50, image=self.big)
            self.canvas.create_text(cx, cy + 70, text="Drop a video here", fill=TXT, font=("Chakra Petch SemiBold", 24))
            self.canvas.create_text(cx, cy + 108, text="or click to choose one", fill=DIM, font=("Chakra Petch Medium", 14))

    # ------------------------------------------------------------ open / play
    def _boot(self, video):
        try:
            self.engine.load()
            self.dirty = True
        except Exception as e:
            log(f"engine: {e!r}")
            self.status("AI could not start: " + str(e)[:70])
        if video:
            self.ui.put(lambda: self.open(video))

    def _dropped(self, files):
        p = files[0]
        self.open(p.decode("mbcs", "ignore") if isinstance(p, bytes) else p)

    def pick(self):
        p = filedialog.askopenfilename(filetypes=[("Video", VIDEO), ("All files", "*.*")])
        if p:
            self.open(p)

    def open(self, path):
        if self.busy:
            self.status("Export running. Cancel it first.")
            return
        if self._show_file(path):
            self.src, self.result, self.data, self.smart = path, None, None, None
            self.status(os.path.basename(path))

    def _show_file(self, path):
        cap = cv2.VideoCapture(path)
        if not cap.isOpened():
            messagebox.showerror("Terminator POV AI", "This file cannot be opened as a video.")
            return False
        self.playing = False
        old, self.cap = self.cap, None
        time.sleep(0.03)
        if old:
            old.release()
        self.fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        self.total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.slider.configure(to=max(1, self.total - 1))
        self.slider.set(0)
        self.canvas.delete("all")
        self.viewing, self.still_key, self.frame = path, None, None
        self.seek_to, self.cap = 0, cap
        self.play_b.configure(text="Play")
        self._load_audio(path)
        return True

    def toggle(self):
        if not self.cap:
            return
        self.playing = not self.playing
        if self.playing:
            if self.seek_to is not None:
                self.idx = self.seek_to
            elif self.idx >= self.total - 1:
                self.seek_to, self.idx = 0, 0
            self.t0 = time.perf_counter() - self.idx / self.fps
            self.hud = Hud()
            self.seen = ([], -9)
            self.still_key = None
            if self.live.get() and not self.busy:
                self.engine.tracks = []
        self.play_b.configure(text="Pause" if self.playing else "Play")
        self.dirty = True
        self._sync()

    def _seek(self, v):
        if self.cap:
            self.seek_to = self.idx = int(v)
            self.t0 = time.perf_counter() - self.seek_to / self.fps
            if self.playing and self.has_audio and not self.live.get():
                self.audio.seek(self.seek_to / self.fps)

    def _rec_changed(self):
        on = bool(self.rec.get())
        self._set(show_header=on)
        self._remember(rec=on)

    def _live_changed(self):
        self.t0 = time.perf_counter() - self.idx / self.fps
        self.dirty = True
        self._sync()

    def _annotate(self, img, dets, t):
        st = self._style()
        if st["show_header"]:
            st["header"] = header_info(self.engine, self.smart, 0 if not self.playing else t)
        out = grade(img, st["grade"])
        self.hud.draw(out, dets, t, st)
        if st["chrome"]:
            chrome(out, len(dets), t)
        return out

    def _preview(self):
        """Paused on the original clip: show exactly what an export would look like."""
        if self.viewing != self.src or not self.engine.ready or self.busy:
            return self.frame
        key = (self.viewing, self.idx)
        if self.still_key != key:
            self.engine.reset()
            for k in range(7):
                self.still = self.engine.analyze(self.frame, k * 0.04)
            self.still_key = key
        self.hud = Hud()
        for d in self.still:
            self.hud.born[d["id"]] = -9
        return self._annotate(self.frame, self.still, 0.0)

    def _worker(self):
        while self.alive:
            cap = self.cap
            try:
                if cap is None:
                    time.sleep(0.02)
                elif self.seek_to is not None:
                    k, self.seek_to = self.seek_to, None
                    cap.set(cv2.CAP_PROP_POS_FRAMES, k)
                    ok, f = cap.read()
                    if ok:
                        self.frame, self.idx = f, k
                        self._emit(f)
                        self.dirty = not self.playing
                elif self.playing:
                    self._step(cap)
                elif self.dirty and self.frame is not None:
                    self.dirty = False
                    time.sleep(0.05)                    # let a slider drag settle
                    if self.seek_to is None:
                        self._emit(self._preview())
                else:
                    time.sleep(0.012)
            except Exception as e:
                log(f"player: {e!r}")
                time.sleep(0.05)

    def _look(self, frame, t):
        try:
            self.seen = (self.engine.analyze(frame, t, live=True), t)
        except Exception as e:
            log(f"live: {e!r}")

    def _step(self, cap):
        live = self.live.get() and self.viewing == self.src and self.engine.ready and not self.busy
        now = self.audio.curr_pos if (self.has_audio and not live and self.audio.playing) else time.perf_counter() - self.t0
        want = int(now * self.fps)
        n = 0
        while self.idx + 1 < want and n < 15 and cap.grab():
            self.idx += 1
            n += 1
        ok, f = cap.read()
        if not ok:
            self.playing = False
            self.ui.put(lambda: (self.play_b.configure(text="Play"), self._sync()))
            return
        self.idx += 1
        self.frame = f
        if live:
            t = self.idx / self.fps
            if not self.eye.is_alive():
                self.eye = threading.Thread(target=self._look, args=(f.copy(), t), daemon=True)
                self.eye.start()
            dets, at = self.seen
            gap = t - at
            if 0 <= gap < 0.8:          # the AI looks as fast as it can, boxes ride along in between
                m = min(gap, 0.25)
                dets = [dict(d, box=tuple(b + v * m for b, v in zip(d["box"], d["vel"]))) for d in dets]
            else:
                dets = []
            self._emit(self._annotate(f, dets, t))
        else:
            self._emit(f)
        ahead = self.idx / self.fps - (self.audio.curr_pos if (self.has_audio and not live and self.audio.playing) else time.perf_counter() - self.t0)
        if ahead > 0:
            time.sleep(min(ahead, 0.2))

    def _emit(self, bgr):
        cw, ch = self.size
        if cw < 20 or ch < 20:
            return
        h, w = bgr.shape[:2]
        s = min(cw / w, ch / h)
        im = cv2.resize(bgr, (max(1, int(w * s)), max(1, int(h * s))), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
        try:
            self.frame_q.get_nowait()
        except queue.Empty:
            pass
        self.frame_q.put((im[..., ::-1].copy(), self.idx))

    def _pump(self):
        while True:
            try:
                fn = self.ui.get_nowait()
            except queue.Empty:
                break
            try:
                fn()
            except Exception as e:
                log(f"ui: {e!r}")
        try:
            rgb, i = self.frame_q.get_nowait()
            self.photo = ImageTk.PhotoImage(Image.fromarray(rgb))
            self.canvas.delete("vid")
            self.canvas.create_image(self.size[0] // 2, self.size[1] // 2, image=self.photo, tags="vid")
            if self.playing:
                self.slider.set(i)
            self.time_l.configure(text=f"{clock(i / self.fps)} / {clock(self.total / self.fps)}")
        except queue.Empty:
            pass
        if self.alive:
            self.root.after(12, self._pump)

    # ------------------------------------------------------------ sound
    def _load_audio(self, path):
        self.has_audio = False
        if not self.audio:
            return
        try:
            self.audio.stop()
        except Exception:
            pass

        def work():
            wav = os.path.join(tempfile.gettempdir(), f"tpov_{uuid.uuid4().hex[:8]}.wav")
            r = subprocess.run([render.ffmpeg(), "-y", "-i", path, "-vn", "-ac", "2", "-ar", "44100", wav], stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, creationflags=render.NOWIN)
            if r.returncode or self.viewing != path or not os.path.exists(wav) or os.path.getsize(wav) < 1000:
                self._drop(wav)
                return
            self.audio.load_file(wav)
            old, self.wav = self.wav, wav
            self._drop(old)
            self.has_audio = True
            self.ui.put(self._sync)

        def safe():
            try:
                work()
            except Exception as e:
                log(f"audio: {e!r}")
        threading.Thread(target=safe, daemon=True).start()

    @staticmethod
    def _drop(p):
        try:
            if p and os.path.exists(p):
                os.remove(p)
        except OSError:
            pass

    def _sync(self):
        a = self.audio
        if not a or not self.has_audio:
            return
        try:
            live = self.live.get() and self.viewing == self.src
            if self.playing and not live:
                if not a.playing:
                    (a.resume if a.active else a.play)()
                a.seek(self.idx / self.fps)
            elif a.playing:
                a.pause()
        except Exception as e:
            log(f"audio: {e!r}")

    # ------------------------------------------------------------ export
    def _ready(self):
        if not self.src:
            self.pick()
            return False
        if not self.engine.ready:
            self.status("The AI is still loading, one moment.")
            return False
        return not self.busy

    def _begin(self):
        self.busy = True
        self.playing = False
        self._sync()
        self.cancel.clear()
        self.prog.set(0)
        self.prog.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        self.export_b.configure(text="Cancel", command=self.cancel.set)

    def _end(self):
        self.busy = False
        self.prog.grid_forget()
        self.export_b.configure(text="Analyze and export video", command=self.export)

    def export(self):
        if self._ready():
            os.makedirs(DOWNLOADS, exist_ok=True)
            self._begin()
            threading.Thread(target=self._job, args=(render.free_name(DOWNLOADS, "analyzed.mp4"),), daemon=True).start()

    def save_report(self):
        if self.data and not self.busy:
            self._write_report()
        elif self._ready():
            self._begin()
            threading.Thread(target=self._job, args=(None,), daemon=True).start()

    def _job(self, out):
        start = time.time()

        def progress(f):
            left = (time.time() - start) / max(f, .01) * (1 - f)
            self.ui.put(lambda: self.prog.set(f))
            self.status(f"{'Exporting' if out else 'Analyzing'}  {int(f * 100)}%" + (f"   {clock(left)} left" if f > .05 else ""))
        try:
            data = render.process(self.engine, self.src, out, self._style(), self.smart, progress, self.cancel.is_set)
            self.data = data
            self.still_key = None
            names = ", ".join(b["name"] for b in data["identified"][:3])
            self.ui.put(self._end)
            if out:
                self.result = out
                self.status(f"Saved {os.path.basename(out)}" + (f"  /  {names}" if names else ""))
                self.ui.put(lambda: self._show_file(out) and self.toggle())
            else:
                self.ui.put(self._write_report)
        except render.Cancelled:
            self.ui.put(self._end)
            self.status("Cancelled. Nothing was saved.")
        except Exception as e:
            self.ui.put(self._end)
            self.status("Export failed: " + str(e)[:80])

    def _write_report(self):
        os.makedirs(DOWNLOADS, exist_ok=True)
        base = render.free_name(DOWNLOADS, "report.html")[:-5]
        files = report.save(self.data, base)
        self.status("Saved " + os.path.basename(files[0]))
        os.startfile(files[0])

    def folder(self):
        p = self.result or self.src
        if p:
            subprocess.Popen(["explorer", "/select,", os.path.normpath(p)])

    def scan(self):
        if not self.src:
            self.pick()
            return
        if not self.key:
            k = ctk.CTkInputDialog(title="Gemini API key", text="Paste your own Google Gemini API key.\nFree at aistudio.google.com/apikey").get_input()
            if not k:
                return
            self.key = k.strip()
            online.save_key(self.key)
        self.status("Asking Gemini")

        def work():
            try:
                self.smart = online.scan(self.src, self.key)
                self.dirty = True
                self.status(f"{self.smart.get('car', '?')}  /  {self.smart.get('location', '?')}")
            except Exception as e:
                self.status("Online scan failed: " + str(e)[:70])
        threading.Thread(target=work, daemon=True).start()

    def quit(self):
        if self.busy and not messagebox.askyesno("Terminator POV AI", "An export is running. Stop it and quit?"):
            return
        self.cancel.set()
        self.alive = self.playing = False
        t = time.time()
        while self.busy and time.time() - t < 4:            # let the export remove its partial file
            self.root.update()
            time.sleep(0.02)
        if self.audio:
            try:
                self.audio.stop()
            except Exception:
                pass
        self._drop(self.wav)
        self.root.destroy()


def run(video=None, intro=True):
    App(video, intro).root.mainloop()
