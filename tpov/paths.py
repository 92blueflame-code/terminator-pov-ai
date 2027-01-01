# -*- coding: utf-8 -*-
import os, sys, tempfile

ROOT = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DOWNLOADS = os.path.join(os.path.expanduser("~"), "Downloads")
DATA = os.path.join(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir(), "TerminatorPOV")
KEY_FILE = os.path.join(DATA, "gemini_key.txt")
LOG_FILE = os.path.join(DATA, "log.txt")


def asset(*p):
    return os.path.join(ROOT, "assets", *p)


def model(*p):
    return os.path.join(ROOT, "models", *p)


def log(msg):
    try:
        os.makedirs(DATA, exist_ok=True)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(str(msg).rstrip() + "\n")
    except OSError:
        pass
