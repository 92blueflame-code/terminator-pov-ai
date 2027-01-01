# -*- coding: utf-8 -*-
"""Everything that gets drawn on the video."""
import datetime
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from . import vocab
from .engine import NOISE, area, found, inside
from .paths import asset

WHITE = (245, 245, 245)
# accent colours, RGB
TYPE_COLORS = {"people": (255, 255, 255), "vehicle": (255, 184, 48), "carpart": (255, 184, 48),
               "worn": (70, 224, 255), "sign": (255, 78, 66), "tech": (150, 170, 255),
               "kitchen": (120, 240, 170), "home": (200, 205, 215), "object": (200, 205, 215),
               "sport": (120, 240, 170), "animal": (140, 255, 120), "nature": (140, 255, 120)}
NEON = {"vehicle": (210, 60, 255), "carpart": (210, 60, 255), "people": (255, 150, 30), "animal": (255, 150, 30),
        "worn": (40, 230, 255), "kitchen": (40, 230, 255), "sign": (120, 255, 50), "nature": (120, 255, 50)}
MINOR = {"hat", "cap", "beanie", "helmet", "glasses", "ring", "necklace", "bracelet", "earrings", "belt",
         "gloves", "scarf", "tie", "mask", "wheel", "headlight", "taillight", "side mirror", "car seat",
         "steering wheel", "speedometer", "face"}

_fonts = {}


def font(px, weight="SemiBold"):
    k = (int(px), weight)
    if k not in _fonts:
        try:
            _fonts[k] = ImageFont.truetype(asset("fonts", f"ChakraPetch-{weight}.ttf"), k[0])
        except OSError:
            _fonts[k] = ImageFont.load_default(k[0])
    return _fonts[k]


def unit(w, h):
    """Base text size: scales with the short side, never below what is readable."""
    return max(13, min(w, h) / 36.0)


# ------------------------------------------------------------------ text sprites
_sprites = {}


def _paste(img, sprite, x, y, alpha=1.0):
    """Blend an RGBA uint8 (RGB order) sprite onto a BGR frame, clipped to the frame."""
    h, w = img.shape[:2]
    sh, sw = sprite.shape[:2]
    x1, y1, x2, y2 = max(0, x), max(0, y), min(w, x + sw), min(h, y + sh)
    if x1 >= x2 or y1 >= y2:
        return
    s = sprite[y1 - y:y2 - y, x1 - x:x2 - x]
    a = s[..., 3:4].astype(np.float32) * (alpha / 255.0)
    roi = img[y1:y2, x1:x2]
    roi[:] = (roi * (1 - a) + s[..., 2::-1] * a + 0.5).astype(np.uint8)


def _fit(text, px, weight, max_w):
    """Largest font <= px at which text fits (never cuts the text off)."""
    while px > 9 and font(px, weight).getlength(text) > max_w:
        px -= 1
    return font(px, weight)


def wrap(text, f, max_w):
    lines, cur = [], ""
    for word in text.split():
        t = (cur + " " + word).strip()
        if cur and f.getlength(t) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = t
    return lines + [cur] if cur else lines


def card_sprite(title, sub, accent, u, max_w, minor=False, solid=False):
    """Label card: bold name on top, details below, rendered at 2x and scaled down."""
    key = (title, tuple(sub), accent, round(u, 1), int(max_w), minor, solid)
    if key in _sprites:
        return _sprites[key]
    S = 2
    px = u * (0.74 if minor else 1.0)
    pad, bar = px * 0.42, max(2, px * 0.16)
    room = (max_w - bar - pad * 2) * S
    ft = _fit(title, int(px * S), "Bold", room)
    fs = [(_fit(x, int(px * 0.70 * S), "SemiBold", room), x) for x in sub]
    asc, desc = ft.getmetrics()
    hs = [(asc + desc) * 0.90] + [sum(f.getmetrics()) * 0.96 for f, _ in fs]
    tw = max([ft.getlength(title)] + [f.getlength(x) for f, x in fs])
    W = int(np.ceil(tw + (bar + pad * 2) * S))
    H = int(np.ceil(sum(hs) + pad * (0.9 if minor else 1.3) * S))
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    bg, fg, sg = ((8, 10, 14, 205), WHITE, tuple(int(c * .35 + 245 * .65) for c in accent))
    if solid:
        bg, fg, sg = accent + (235,), (8, 8, 10), (20, 20, 24)
    d.rectangle((0, 0, W, H), fill=bg)
    d.rectangle((0, 0, int(bar * S), H), fill=accent + (255,))
    x, y = (bar + pad) * S, pad * (0.4 if minor else 0.55) * S
    d.text((x, y), title, font=ft, fill=fg)
    y += hs[0]
    for (f, t), hh in zip(fs, hs[1:]):
        d.text((x, y), t, font=f, fill=sg)
        y += hh
    sp = np.array(im.resize((max(1, W // S), max(1, H // S)), Image.LANCZOS))
    if len(_sprites) > 900:
        _sprites.clear()
    _sprites[key] = sp
    return sp


def describe(d):
    """-> (title, [detail lines], minor)"""
    cls, col = d["cls"].upper(), (d.get("color") or "").upper()
    pct = f"{int(round(d['conf'] * 100))}%"
    if d["cls"] == "person":
        bits = []
        if d.get("gender"):
            bits.append(d["gender"].upper())
        if d.get("age"):
            bits.append("AGE " + d["age"])
        sub = ["  ".join(bits)] if bits else []
        sub += [f"{c} {n}".upper() for c, n in d.get("wears") or []]
        return f"PERSON {d['id']:02d}", sub, False
    if d.get("text"):
        return d["text"].upper(), [cls], False
    if d.get("name"):
        np_ = f"{int(round(min(.99, d['name_conf']) * 100))}%"
        kind = "BRAND" if d["cls"] in ("logo", "sign", "car logo", "billboard", "steering wheel") else cls
        paint = col + " " if d["group"] == "vehicle" and col else ""
        return d["name"].upper(), [f"{paint}{kind}  {np_}"], False
    if d["cls"] in MINOR or d["noise"]:
        return cls, [], True
    if d["group"] in ("vehicle", "worn", "animal") and col:
        return cls, [f"{col}  {pct}"], False
    return cls, [pct], False


def accent_of(d, mode):
    if mode == "white":
        return (245, 245, 245)
    if mode == "red":
        return (255, 48, 36)
    if mode == "gender" and d["cls"] == "person":
        return {"female": (255, 70, 90), "male": (60, 150, 255)}.get(d.get("gender"), (245, 245, 245))
    return TYPE_COLORS.get(d["group"], (245, 245, 245))


# ------------------------------------------------------------------ HUD
class Hud:
    """Keeps label positions calm between frames."""

    def __init__(self):
        self.slot, self.pos, self.born, self.last = {}, {}, {}, -1

    def select(self, dets, density, find, color, w, h):
        out = []
        for d in dets:
            if find and not found(d, find):
                continue
            if color and d.get("color") != color:
                continue
            if not find:
                if d.get("owner") and density != "all":     # clothes are listed on the person
                    continue
                if density != "all" and d["noise"] and not d.get("name"):
                    continue
                if density == "main" and not (d.get("name") or d.get("text") or d["group"] in ("people", "vehicle", "animal")):
                    continue
            out.append(d)
        return out

    def draw(self, img, dets, t, style):
        """style: theme 'hud'|'neon', colors, labels, density, find, color, header"""
        h, w = img.shape[:2]
        if t < self.last or t - self.last > 1.5:
            self.__init__()
        self.last = t
        u = unit(w, h)
        dets = self.select(dets, style.get("density", "smart"), style.get("find"), style.get("color"), w, h)
        for d in dets:
            self.born.setdefault(d["id"], t)
        neon = style.get("theme") == "neon"
        boxes = [(d, self._clip(d["box"], w, h)) for d in dets]
        boxes = [(d, b) for d, b in boxes if b[2] - b[0] > 3 and b[3] - b[1] > 3]
        boxes.sort(key=lambda x: -area(x[1]))
        if neon:
            self._neon(img, boxes, t, u)
        else:
            self._brackets(img, boxes, t, u, style.get("colors", "type"))
        head = None
        if style.get("header") is not None:
            head = self.header(img, style["header"], u)
        if style.get("labels", True):
            self._labels(img, boxes, u, head, style.get("colors", "type"), neon)
        return img

    @staticmethod
    def _clip(b, w, h):
        return int(max(0, b[0])), int(max(0, b[1])), int(min(w - 1, b[2])), int(min(h - 1, b[3]))

    # ---- boxes
    def _brackets(self, img, boxes, t, u, mode):
        lw = max(1, int(round(u / 13)))
        for d, (x1, y1, x2, y2) in boxes:
            c = accent_of(d, mode)[::-1]
            minor = describe(d)[2]
            age = t - self.born[d["id"]]
            if age < 0.18:                                  # lock-on: brackets snap in
                g = int((0.18 - age) / 0.18 * u * 1.4)
                x1, y1, x2, y2 = x1 - g, y1 - g, x2 + g, y2 + g
            # soft dark edge keeps the lines visible on bright footage
            seg = int(max(u * 0.5, min(x2 - x1, y2 - y1) * (0.22 if minor else 0.17)))
            seg = min(seg, (x2 - x1) // 2, (y2 - y1) // 2)
            if not minor:
                self._rect(img, x1, y1, x2, y2, c, 0.42, max(1, lw // 2))
            for px, py, sx, sy in ((x1, y1, 1, 1), (x2, y1, -1, 1), (x1, y2, 1, -1), (x2, y2, -1, -1)):
                for col, th in (((12, 12, 12), lw * 2 + 2), (c, lw if minor else lw * 2)):
                    cv2.line(img, (px, py), (px + sx * seg, py), col, th, cv2.LINE_AA)
                    cv2.line(img, (px, py), (px, py + sy * seg), col, th, cv2.LINE_AA)

    @staticmethod
    def _rect(img, x1, y1, x2, y2, c, a, th):
        h, w = img.shape[:2]
        for ax1, ay1, ax2, ay2 in ((x1, y1, x2, y1 + th), (x1, y2 - th, x2, y2), (x1, y1, x1 + th, y2), (x2 - th, y1, x2, y2)):
            r = img[max(0, ay1):max(0, min(h, ay2)), max(0, ax1):max(0, min(w, ax2))]
            if r.size:
                r[:] = (r * (1 - a) + np.array(c, np.float32) * a).astype(np.uint8)

    def _neon(self, img, boxes, t, u):
        gray = cv2.cvtColor(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
        src = img.copy()
        img[:] = cv2.addWeighted(img, 0.60, gray, 0.20, 0)
        bt = max(1, int(round(u / 11)))
        glow = np.zeros_like(img)
        for d, (x1, y1, x2, y2) in boxes:
            c = NEON.get(d["group"], (40, 150, 255))[::-1]
            roi = src[y1:y2, x1:x2]
            img[y1:y2, x1:x2] = cv2.addWeighted(roi, 0.80, np.full_like(roi, c), 0.18, 0)
            cv2.rectangle(glow, (x1, y1), (x2, y2), c, bt * 3)
        k = max(3, (bt * 9) | 1)
        cv2.addWeighted(img, 1, cv2.GaussianBlur(glow, (k, k), 0), 0.72 + 0.2 * float(np.sin(t * 4.2)), 0, img)
        for d, (x1, y1, x2, y2) in boxes:
            c = NEON.get(d["group"], (40, 150, 255))[::-1]
            hot = tuple(int(q + (255 - q) * 0.65) for q in c)
            if t - self.born[d["id"]] < 0.2:
                c = hot = (255, 255, 255)
            cv2.rectangle(img, (x1, y1), (x2, y2), c, bt, cv2.LINE_AA)
            seg = int(max(bt * 5, min(x2 - x1, y2 - y1) * 0.2))
            for px, py, sx, sy in ((x1, y1, 1, 1), (x2, y1, -1, 1), (x1, y2, 1, -1), (x2, y2, -1, -1)):
                cv2.line(img, (px, py), (px + sx * seg, py), hot, bt + 1, cv2.LINE_AA)
                cv2.line(img, (px, py), (px, py + sy * seg), hot, bt + 1, cv2.LINE_AA)

    # ---- labels
    def _labels(self, img, boxes, u, head, mode, neon):
        h, w = img.shape[:2]
        m = int(u * 0.5)
        taken = [head] if head else []
        # most important first: they get the best spot
        def rank(x):
            d = x[0]
            return (bool(d.get("name") or d.get("text")), d["cls"] == "person", not describe(d)[2], area(x[1]))
        small_px = (u * 0.9) ** 2
        for d, b in sorted(boxes, key=rank, reverse=True):
            title, sub, minor = describe(d)
            named = d.get("name") or d.get("text")
            if area(b) < small_px and not named:
                continue
            x1, y1, x2, y2 = b
            acc = NEON.get(d["group"], (40, 150, 255)) if neon else accent_of(d, mode)
            uu = u
            if not named and not minor and area(b) < (u * 4) ** 2:       # far away: smaller card
                sub, uu = [], u * 0.78
            sp = card_sprite(title, sub, acc, uu, w - 2 * m, minor)
            sh, sw = sp.shape[:2]
            g = max(2, int(u * 0.22))
            spots = [(x1, y1 - sh - g), (x2 - sw, y1 - sh - g), (x1, y2 + g), (x2 - sw, y2 + g),
                     (x2 + g, y1), (x1 - sw - g, y1), (x1 + g, y1 + g), (x2 - sw - g, y1 + g),
                     (x1 + g, y2 - sh - g), (x2 - sw - g, y2 - sh - g)]
            best = None
            for i, (x, y) in enumerate(spots):
                cx, cy = min(max(m, x), max(m, w - sw - m)), min(max(m, y), max(m, h - sh - m))
                r = (cx, cy, cx + sw, cy + sh)
                cost = i * 0.02 + (abs(cx - x) + abs(cy - y)) / (sw + sh) * 0.7
                cost += sum(inside(r, q) for q in taken) * 4
                cost += sum(inside(r, q[1]) * .25 for q in boxes if q[0] is not d and q[0]["cls"] in ("face", "watch", "logo"))
                if self.slot.get(d["id"]) == i:
                    cost -= 0.45                            # stay where it was
                if best is None or cost < best[0]:
                    best = (cost, i, r)
            _, i, r = best
            hit = sum(inside(r, q) for q in taken)
            if hit > (0.5 if named else 0.08 if minor else 0.2):
                continue
            jump = self.slot.get(d["id"]) != i
            self.slot[d["id"]] = i
            px, py = r[0], r[1]
            if not jump and d["id"] in self.pos:            # glide, no jitter
                ox, oy = self.pos[d["id"]]
                k = 0.45 if np.hypot(px - ox, py - oy) < u else 0.85
                px, py = ox + (px - ox) * k, oy + (py - oy) * k
            px, py = min(max(m, px), max(m, w - sw - m)), min(max(m, py), max(m, h - sh - m))
            self.pos[d["id"]] = (px, py)
            _paste(img, sp, int(round(px)), int(round(py)))
            taken.append((px, py, px + sw, py + sh))

    # ---- header
    def header(self, img, info, u):
        """Recorder header in the safe area; long lines wrap, nothing is ever cut."""
        h, w = img.shape[:2]
        mx, my = int(u * 0.9), int(u * 0.8)
        u *= 0.74
        big, small = font(int(u * 1.08), "Bold"), font(int(u * 0.78), "SemiBold")
        room = w - mx * 2
        dot = int(u * 0.34)
        rows = []
        first = wrap(info["title"], big, room - dot * 3)
        rows += [(big, x, WHITE) for x in first]
        for ln in info["lines"]:
            rows += [(small, x, (222, 226, 232)) for x in wrap(ln, small, room)]
        key = ("head", tuple((id(f), x) for f, x, _ in rows), w, round(u, 1))
        sp = _sprites.get(key)
        if sp is None:
            steps = [int(sum(f.getmetrics()) * 1.0) for f, _, _ in rows]
            tw = max(f.getlength(x) + (dot * 3 if f is big else 0) for f, x, _ in rows)
            W, H = int(tw + u), int(sum(steps) + u * 0.6)
            sh = Image.new("L", (W, H), 0)
            ds = ImageDraw.Draw(sh)
            y = 0
            pos = []
            for (f, x, c), st in zip(rows, steps):
                xx = (dot * 3 if f is big else 0) + 2
                pos.append((xx, y))
                ds.text((xx, y + 1), x, font=f, fill=255, stroke_width=max(1, int(u / 14)))
                y += st
            blur = cv2.GaussianBlur(np.array(sh), (0, 0), max(1, u / 9))
            a = np.maximum(np.clip(blur.astype(int) * 1.5, 0, 190), np.array(sh) * 0.75).astype(np.uint8)
            im = Image.fromarray(np.dstack([np.zeros((H, W, 3), np.uint8), a]), "RGBA")
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(layer)
            for (f, x, c), p in zip(rows, pos):
                d.text(p, x, font=f, fill=c + (255,))
            im = Image.alpha_composite(im, layer)
            sp = _sprites[key] = np.array(im)
        pad = int(u * 0.45)                     # dark plate, so it reads on any picture
        plate = img[max(0, my - pad // 2):my + sp.shape[0], max(0, mx - pad):min(w, mx + sp.shape[1])]
        plate[:] = (plate * 0.28 + 8).astype(np.uint8)
        _paste(img, sp, mx, my)
        cy = my + int(sum(big.getmetrics()) * 0.54)
        if info.get("blink", True):
            cv2.circle(img, (mx + dot, cy), dot, (36, 36, 255), -1, cv2.LINE_AA)
        return (mx, my, mx + sp.shape[1], my + sp.shape[0])


def header_info(engine, smart=None, t=0.0, credit="TPOVREC - made by yiza", when=None):
    lines = [f"{when or datetime.datetime.now():%Y-%m-%d  %H:%M:%S}"]
    if engine.scene:
        lines.append("ENV: " + engine.scene)
    loc = ((smart or {}).get("location") or "").strip()
    if loc and loc.lower() != "unknown":
        lines.append("LOC: " + loc)
    elif engine.place:
        lines.append("LOC: " + engine.place)
    car = ((smart or {}).get("car") or "").strip()
    if car and car.lower() != "unknown":
        lines.append("CAR: " + car)
    return dict(title="REC  " + credit, lines=lines, blink=(t % 1.2) < 0.8)


# ------------------------------------------------------------------ picture looks
def grade(frame, g):
    f = frame
    if g.get("brightness", 0) or g.get("contrast", 1.0) != 1.0:
        f = np.clip((f.astype(np.float32) - 128) * g["contrast"] + 128 + g["brightness"], 0, 255).astype(np.uint8)
    if g.get("sat", 1.0) != 1.0 or g.get("hue", 0):
        hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV).astype(np.float32)
        hsv[..., 1] = np.clip(hsv[..., 1] * g["sat"], 0, 255)
        hsv[..., 0] = (hsv[..., 0] + g["hue"]) % 180
        f = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
    mode = g.get("mode", "NORMAL")
    if mode == "TERMINATOR":
        y = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        y = cv2.createCLAHE(2.0, (8, 8)).apply(y)
        x = np.arange(256) / 255.0
        lut = np.stack([x ** 2.6 * 130, x ** 2.3 * 120, np.clip(x ** 0.85 * 275, 0, 255)], -1).astype(np.uint8)
        f = lut[y]
        f[::3] = (f[::3] * 0.78).astype(np.uint8)
    elif mode == "NIGHTVISION":
        y = cv2.createCLAHE(3.0, (8, 8)).apply(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY))
        y = cv2.add(y, np.random.randint(0, 28, y.shape, dtype=np.uint8))
        x = np.arange(256) / 255.0
        f = np.stack([x ** 1.8 * 110, np.clip(x ** 0.8 * 265, 0, 255), x ** 1.9 * 120], -1).astype(np.uint8)[y]
    elif mode == "THERMAL":
        f = cv2.applyColorMap(cv2.GaussianBlur(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (0, 0), 2), cv2.COLORMAP_INFERNO)
    elif mode == "XRAY":
        y = 255 - cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        x = np.arange(256) / 255.0
        f = np.stack([x ** .9 * 255, x ** 1.15 * 245, x ** 1.5 * 225], -1).astype(np.uint8)[y]
    return f if f is not frame else frame.copy()


def chrome(img, n, t):
    """Optional targeting chrome: corner frame, crosshair, scan line."""
    h, w = img.shape[:2]
    u = unit(w, h)
    red, m, L = (40, 48, 255), int(u * 0.5), int(u * 2.4)
    th = max(1, int(u / 12))
    for x, y, sx, sy in ((m, m, 1, 1), (w - m, m, -1, 1), (m, h - m, 1, -1), (w - m, h - m, -1, -1)):
        cv2.line(img, (x, y), (x + sx * L, y), red, th, cv2.LINE_AA)
        cv2.line(img, (x, y), (x, y + sy * L), red, th, cv2.LINE_AA)
    cx, cy, r = w // 2, h // 2, int(u * 1.5)
    a = int(t * 60) % 360
    for k in range(0, 360, 90):
        cv2.ellipse(img, (cx, cy), (r, r), a + k, 0, 50, red, th, cv2.LINE_AA)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        cv2.line(img, (cx + int(dx * r * .35), cy + int(dy * r * .35)), (cx + int(dx * r * .7), cy + int(dy * r * .7)), red, th, cv2.LINE_AA)
    y = int((t * 0.35 % 1) * h)
    band = img[max(0, y - int(u)):y]
    if band.size:
        k = np.linspace(0, 0.28, len(band))[:, None, None]
        band[:] = (band * (1 - k) + np.array(red) * k).astype(np.uint8)
    sp = card_sprite(f"TARGETS {n:02d}", [], (255, 48, 36), u, w, True)
    _paste(img, sp, w - sp.shape[1] - int(u * 1.2), h - sp.shape[0] - int(u * 1.2))
    return img
