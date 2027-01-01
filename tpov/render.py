# -*- coding: utf-8 -*-
"""Turn a clip into an annotated clip (original audio and timing kept) and / or a report."""
import datetime, os, re, subprocess
import cv2
import numpy as np
from .hud import Hud, chrome, grade, header_info
from .report import Log
from .paths import log

NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return ""


def probe(src):
    """-> (exact frame count, duration in s, has audio). Phone clips lie about their fps."""
    n, dur, aud = 0, 0.0, False
    c = cv2.VideoCapture(src)
    while c.grab():
        n += 1
    c.release()
    ff = ffmpeg()
    if ff:
        r = subprocess.run([ff, "-i", src], capture_output=True, text=True, errors="ignore", creationflags=NOWIN)
        m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
        if m:
            dur = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
        aud = "Audio:" in r.stderr
    return n, dur, aud


def free_name(folder, suffix):
    n = 1
    while os.path.exists(os.path.join(folder, f"{n}{suffix}")):
        n += 1
    return os.path.join(folder, f"{n}{suffix}")


def _between(a, b, k):
    """Targets half-way between two analyzed frames."""
    nxt = {d["id"]: d for d in b}
    out = []
    for d in a:
        q = nxt.get(d["id"])
        if q is None:
            if k < 0.5:
                out.append(d)
            continue
        out.append(dict(d, box=tuple(x + (y - x) * k for x, y in zip(d["box"], q["box"]))))
    if k >= 0.5:
        have = {d["id"] for d in a}
        out += [d for d in b if d["id"] not in have]
    return out


class Cancelled(Exception):
    pass


def process(engine, src, out=None, style=None, smart=None, progress=None, cancel=lambda: False, on_proc=None):
    """Analyze src. With out: also write the annotated video. Returns the report data."""
    style = dict(style or {})
    progress = progress or (lambda f: None)
    n, dur, aud = probe(src)
    cap = cv2.VideoCapture(src)
    if not cap.isOpened():
        raise RuntimeError("cannot open this video")
    fps = n / dur if n and dur else (cap.get(cv2.CAP_PROP_FPS) or 30.0)
    w, h = int(cap.get(3)) // 2 * 2, int(cap.get(4)) // 2 * 2
    step = max(1, round(fps / 15)) if engine.gpu else max(2, round(fps / 7))
    if not out:
        step = max(step, round(fps / 8))
    engine.reset()
    hud, rec, proc, err = Hud(), Log(), None, None
    if out:
        ff = ffmpeg()
        if not ff:
            raise RuntimeError("ffmpeg is missing")
        cmd = [ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", f"{fps}", "-i", "-"]
        if aud:
            cmd += ["-i", src]
        cmd += ["-map", "0:v:0"]
        if aud:
            cmd += ["-map", "1:a:0", "-af", "aresample=async=1:first_pts=0", "-c:a", "aac", "-b:a", "192k", "-shortest"]
        cmd += ["-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                "-c:v", "libx264", "-crf", "15", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                "-fps_mode", "cfr", "-r", f"{fps}", out]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, creationflags=NOWIN)
        if on_proc:
            on_proc(proc)

    look = style.get("grade") or {}
    began = datetime.datetime.now()         # the clock runs with the video, not with the export

    def write(frame, dets, i):
        t = i / fps
        img = grade(frame, look)
        if style.get("detect", True):
            st = dict(style)
            if st.get("show_header", True):
                st["header"] = header_info(engine, smart, t, when=began + datetime.timedelta(seconds=t))
            hud.draw(img, dets, t, st)
            if style.get("chrome"):
                chrome(img, len(hud.select(dets, style.get("density", "smart"), style.get("find"), style.get("color"), w, h)), t)
        proc.stdin.write(img.tobytes())

    try:
        i, prev, hold, last_epoch = 0, None, [], None
        while True:
            if cancel():
                raise Cancelled()
            ok, frame = cap.read()
            if not ok:
                break
            frame = np.ascontiguousarray(frame[:h, :w])
            hold.append((i, frame))
            if i % step == 0:
                dets = engine.analyze(frame, i / fps) if style.get("detect", True) or not out else []
                rec.add(dets, i / fps)
                if out:
                    # frames since the last analysis slide smoothly towards this one
                    cut = last_epoch is not None and engine.epoch != last_epoch
                    for j, f in hold:
                        if j == i or prev is None:
                            write(f, dets, j)
                        elif cut:
                            write(f, dets if _same_shot(f, frame) else prev, j)
                        else:
                            write(f, _between(prev, dets, 1 - (i - j) / step), j)
                last_epoch, prev, hold = engine.epoch, dets, []
                progress(min(0.99, i / max(1, n)))
            i += 1
        if out:
            for j, f in hold:
                write(f, prev or [], j)
            proc.stdin.close()
            err = proc.stderr.read().decode("utf-8", "ignore")
            if proc.wait() != 0:
                raise RuntimeError("video encoder: " + err[-200:])
    except BaseException as ex:
        if proc:
            try:
                proc.kill()
                proc.wait()
            except OSError:
                pass
            if os.path.exists(out):
                try:
                    os.remove(out)
                except OSError:
                    pass
        if isinstance(ex, (BrokenPipeError, OSError)) and cancel():
            raise Cancelled() from None
        if not isinstance(ex, Cancelled):
            log(f"render failed: {ex!r}")
        raise
    finally:
        cap.release()
    progress(1.0)
    meta = dict(file=os.path.basename(src), w=w, h=h, fps=fps, dur=i / fps, frames=i)
    return rec.data(meta, engine, smart)


def _same_shot(a, b):
    f = lambda x: cv2.cvtColor(cv2.resize(x, (32, 32), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32)
    return np.abs(f(a) - f(b)).mean() < 30
