# -*- coding: utf-8 -*-
"""Optional online scan with the user's own Google Gemini key. Nothing here runs unless asked."""
import base64, json, os, sys, urllib.request
import cv2
from .paths import DATA, KEY_FILE

MODELS = ("gemini-flash-lite-latest", "gemini-flash-latest")


def load_key():
    k = os.environ.get("GEMINI_API_KEY", "").strip()
    home = os.environ.get("TPOV_HOME") or os.path.dirname(os.path.abspath(sys.argv[0]))
    beside = os.path.join(home, "gemini_key.txt")
    for p in (KEY_FILE, beside):
        if not k and os.path.isfile(p):
            with open(p, encoding="utf-8") as f:
                k = f.read().strip()
    return k


def save_key(k):
    os.makedirs(DATA, exist_ok=True)
    with open(KEY_FILE, "w", encoding="utf-8") as f:
        f.write(k.strip())


def _ask(parts, key, temp=0.2):
    body = json.dumps({"contents": [{"parts": parts}],
                       "generationConfig": {"temperature": temp, "response_mime_type": "application/json"}}).encode()
    last = None
    for m in MODELS:
        try:
            q = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent",
                                       data=body, headers={"Content-Type": "application/json", "x-goog-api-key": key})
            with urllib.request.urlopen(q, timeout=45) as r:
                return json.loads(json.loads(r.read())["candidates"][0]["content"]["parts"][0]["text"])
        except Exception as e:
            last = e
    raise RuntimeError(str(last)[:160])


def scan(src, key):
    cap = cv2.VideoCapture(src)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    parts = [{"text": "Frames from ONE short video. Name (1) the most prominent CAR (make, model, approx year), "
                      "(2) the LOCATION (city, country or landmark), (3) a 4-7 word scene summary. Use \"unknown\" when "
                      "you cannot tell. Do not identify people. Reply ONLY as JSON {\"car\":\"\",\"location\":\"\",\"scene\":\"\"}."}]
    for f in (.15, .4, .65, .9):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(n * f))
        ok, fr = cap.read()
        if ok:
            s = min(1.0, 768 / max(fr.shape[:2]))
            jpg = cv2.imencode(".jpg", cv2.resize(fr, None, fx=s, fy=s), [cv2.IMWRITE_JPEG_QUALITY, 82])[1]
            parts.append({"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(jpg).decode()}})
    cap.release()
    if len(parts) < 2:
        raise RuntimeError("no frames to scan")
    r = _ask(parts, key)
    return r[0] if isinstance(r, list) else r


def map_words(text, labels, key):
    r = _ask([{"text": f"Map this request to matching labels from the list. Request: {text!r}. List: {', '.join(labels)}. "
                       'Reply ONLY as JSON {"labels":[...]} with exact spelling, empty when nothing fits.'}], key, 0.0)
    return {x for x in r.get("labels", []) if x in set(labels)}
