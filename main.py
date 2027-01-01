# -*- coding: utf-8 -*-
"""Terminator POV AI.

  (no arguments)            open the app
  VIDEO                     open the app with this video
  --analyze VIDEO ...       no window: analyze a video from scripts or an AI agent
"""
import argparse, os, sys


def parser():
    p = argparse.ArgumentParser(prog="Terminator POV AI", description="AI glasses for video: finds and names what is in a clip.")
    p.add_argument("video", nargs="?", help="open the app with this video")
    p.add_argument("--analyze", metavar="VIDEO", help="analyze without opening a window")
    p.add_argument("--out", metavar="MP4", help="write the annotated video here")
    p.add_argument("--report", metavar="BASE", help="write BASE.html, BASE.txt and BASE.json")
    p.add_argument("--style", choices=["hud", "neon"], default="hud")
    p.add_argument("--colors", choices=["type", "white", "red", "gender"], default="type")
    p.add_argument("--detail", choices=["main", "smart", "all"], default="smart")
    p.add_argument("--vision", choices=["normal", "terminator", "nightvision", "thermal", "xray"], default="normal")
    p.add_argument("--find", default="", help='only label these, e.g. "car, watch, rolex"')
    p.add_argument("--targeting", action="store_true", help="add the targeting frame")
    p.add_argument("--no-header", action="store_true")
    p.add_argument("--cpu", action="store_true", help="do not use the graphics card")
    p.add_argument("--no-intro", action="store_true")
    return p


def analyze(a):
    from tpov import render, report
    from tpov.engine import Engine, parse_find
    src = os.path.abspath(a.analyze)
    if not os.path.isfile(src):
        raise FileNotFoundError(src)
    if not a.out and not a.report:
        a.report = os.path.splitext(src)[0] + "_report"
    e = Engine()
    e.want_gpu = not a.cpu
    e.load()
    style = dict(theme=a.style, colors=a.colors, density=a.detail, chrome=a.targeting, show_header=not a.no_header,
                 find=parse_find(a.find, set(e.names)) if a.find.strip() else None, grade=dict(mode=a.vision.upper()))
    data = render.process(e, src, os.path.abspath(a.out) if a.out else None, style)
    done = [os.path.abspath(a.out)] if a.out else []
    if a.report:
        done += report.save(data, os.path.abspath(a.report))
    return done


def main():
    if os.name == "nt":
        import ctypes
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("TerminatorPOV.AI")
        except Exception:
            pass
    frozen_window = getattr(sys, "frozen", False) and sys.stdout is None
    if frozen_window:
        sys.stdout = sys.stderr = open(os.devnull, "w", encoding="utf-8")
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    a = parser().parse_args()
    from tpov.paths import log
    if a.analyze:
        try:
            print("\n".join(analyze(a)))
            return 0
        except Exception as e:
            log(f"analyze: {e!r}")
            print(f"error: {e}", file=sys.stderr)
            return 1
    from tpov import app
    app.run(a.video, intro=not a.no_intro)
    return 0


if __name__ == "__main__":
    sys.exit(main())
