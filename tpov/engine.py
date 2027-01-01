# -*- coding: utf-8 -*-
"""
Vision engine - three models working together, all offline:

  1. detector    open-vocabulary YOLOE, finds 273 kinds of objects
  2. identifier  SigLIP 2, looks at each object up close: double-checks the kind and
                 names it (car model, watch, brand, place, age / sex estimate)
  3. reader      PP-OCR, reads text -> company names and license plates
"""
import difflib, re, threading, time
import cv2
import numpy as np
from . import vocab
from .knowledge import BRANDS, LABEL_CATALOG
from .paths import model, log

GROUP = vocab.GROUP
BATCH = 4
NOISE = {"window", "door", "building", "house", "smoke", "moon", "fence", "barrier", "street light",
         "tree", "shelf", "cabinet", "drawer", "side mirror", "headlight", "taillight", "wheel",
         "car seat", "curtain", "carpet", "billboard", "banner", "picture frame", "desk", "fire",
         "speedometer", "table", "face", "mirror", "poster", "charger", "tape", "barrier"}
PEOPLE_BITS = vocab.CLOTHES | {"person", "face", "hat", "cap", "beanie", "scarf"}


# ------------------------------------------------------------------ colour
_COLOR_LUT = None


def _build_color_lut():
    """16x16x16 BGR cube -> colour name index (fast majority vote per object)."""
    g = np.arange(16) * 16 + 8
    b, gr, r = np.meshgrid(g, g, g, indexing="ij")
    px = np.stack([b, gr, r], -1).astype(np.uint8).reshape(1, -1, 3)
    hsv = cv2.cvtColor(px, cv2.COLOR_BGR2HSV)[0].astype(int)
    out = np.empty(len(hsv), np.uint8)
    for i, (h, s, v) in enumerate(hsv):
        if v < 52:
            n = "black"
        elif s < 48:
            n = "white" if v > 190 else ("gray" if v > 75 else "black")
        elif v < 85 and s < 100:
            n = "black"
        elif (h < 22 or h > 165) and v < 135 and s < 170:
            n = "brown"
        elif 8 <= h < 24 and s < 110:
            n = "beige"
        elif h < 8 or h >= 170:
            n = "red"
        elif h < 21:
            n = "orange"
        elif h < 34:
            n = "yellow"
        elif h < 84:
            n = "green"
        elif h < 98:
            n = "cyan"
        elif h < 130:
            n = "blue"
        elif h < 150:
            n = "purple"
        else:
            n = "pink"
        out[i] = COLORS.index(n)
    return out.reshape(16, 16, 16)


COLORS = ["black", "white", "gray", "brown", "beige", "red", "orange", "yellow", "green", "cyan",
          "blue", "purple", "pink"]


def color_votes(crop):
    global _COLOR_LUT
    if _COLOR_LUT is None:
        _COLOR_LUT = _build_color_lut()
    if crop.size == 0:
        return np.zeros(len(COLORS))
    c = cv2.resize(crop, (28, 28), interpolation=cv2.INTER_AREA) >> 4
    v = np.bincount(_COLOR_LUT[c[..., 0], c[..., 1], c[..., 2]].ravel(), minlength=len(COLORS))
    return v / v.sum()


# ------------------------------------------------------------------ brand text
def _norm(s):
    return re.sub(r"[^A-Z0-9]", "", s.upper().replace("É", "E").replace("Ë", "E").replace("&", ""))


# everyday words that are also brands: only trusted when they stand alone on a sign
_COMMON = {_norm(x) for x in ("Target Total Apple Seat Smart Shell Champion Visa Chase Genesis Corona Meta Subway "
           "Saturn Penny Spar Marvel Continental Steam Puma Oracle Converse Columbia Celsius Omega Lotus "
           "Supreme Jordan Discord Uber Mini Dove Coach Patagonia Netto Douglas Essentials Ford Jaguar "
           "Mobil Corvette Lego Vans DM HP BP LG UPS O2 KFC MSI AMD IBM BBS Chevron Amazon Beats Hermes").split()}
_BRAND_KEYS = {_norm(b): b for b in BRANDS}


def match_brand(text):
    """'STARBUCKS COFFEE' -> 'Starbucks'; None when nothing is convincing."""
    whole = _norm(text)
    if len(whole) < 2:
        return None
    if whole in _BRAND_KEYS:
        return _BRAND_KEYS[whole]
    words = [w for w in (_norm(x) for x in text.split()) if w]
    for n in (3, 2, 1):
        for i in range(len(words) - n + 1):
            k = "".join(words[i:i + n])
            if k in _BRAND_KEYS and k not in _COMMON and len(k) >= 4 and len(words) <= 5:
                return _BRAND_KEYS[k]
    if len(whole) >= 6:
        hit = difflib.get_close_matches(whole, [k for k in _BRAND_KEYS if len(k) >= 6], 1, 0.87)
        if hit:
            return _BRAND_KEYS[hit[0]]
    return None


# ------------------------------------------------------------------ geometry
def iou(a, b):
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    if w <= 0 or h <= 0:
        return 0.0
    i = w * h
    return i / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i)


def inside(a, b):
    """Share of box a that lies inside box b."""
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return 0.0 if w <= 0 or h <= 0 else w * h / max(1e-6, (a[2] - a[0]) * (a[3] - a[1]))


def area(b):
    return max(0, b[2] - b[0]) * max(0, b[3] - b[1])


def family(label):
    g = GROUP.get(label, label)
    if g == "people":
        return label
    return g


def softmax(x):
    p = np.exp(x - x.max())
    return p / p.sum()


def _look(frame):
    """Color fingerprint of a frame, to tell a cut from a moving camera."""
    hsv = cv2.cvtColor(cv2.resize(frame, (120, 160), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2HSV)
    h = cv2.calcHist([hsv], [0, 1, 2], None, [8, 4, 4], [0, 180, 0, 256, 0, 256])
    return (h / h.sum()).astype(np.float32)


class Track:
    _next = 1

    def __init__(self, box, label, conf, t):
        self.id = 0
        self.box = np.array(box, np.float32)
        self.vel = np.zeros(4, np.float32)
        self.b0, self.t0, self.tb = self.box, t, t      # previous position, its time, time of .box
        self.label0 = label
        self.votes = {label: conf}
        self.conf = conf
        self.hits = 1
        self.t = self.first = t
        self.emb = None             # running mean of the close-up embeddings
        self.samples = 0
        self.next_look = 1
        self.best_area = 0.0
        self.color = np.zeros(len(COLORS))
        self.label = label
        self.ok = self.moved = False
        self.name = None
        self.name_conf = 0.0
        self.name_cat = None
        self.age = self.sex = None
        self.face_emb, self.face_n = None, 0
        self.text = None
        self.wears = []

    def move(self, box, label, conf, t):
        box = np.array(box, np.float32)
        pred = self.at(t, 9)
        if self.tb < t:                                 # not already carried here by shift()
            self.b0, self.t0 = self.box, self.tb
        k = 0.72
        new = pred * (1 - k) + box * k
        self.vel = self.vel * 0.5 + (new - self.b0) / max(1e-3, t - self.t0) * 0.5
        self.box, self.tb = new, t
        self.votes[label] = self.votes.get(label, 0) + conf
        self.conf = max(conf, self.conf * 0.97)
        self.hits += 1
        self.t = t

    def shift(self, dx, dy, t):
        """The picture under this box moved."""
        self.b0, self.t0 = self.box, self.tb
        d = np.array((dx, dy, dx, dy), np.float32)
        self.box, self.tb = self.box + d, t
        self.vel = self.vel * 0.4 + d / max(1e-3, t - self.t0) * 0.6

    def at(self, t, ahead=0.15):
        return self.box + self.vel * min(ahead, max(0.0, t - self.tb))


class Engine:
    def __init__(self, status=None):
        self.status = status or (lambda s: None)
        self.ready = False
        self.gpu = False
        self.names = list(vocab.LABELS)
        self.lock = threading.Lock()
        self.reset()

    # ---------------------------------------------------------------- setup
    def load(self):
        import onnxruntime as ort
        ort.set_default_logger_severity(3)

        def make(path, dims=None):
            last = None
            for prov in (["DmlExecutionProvider", "CPUExecutionProvider"], ["CPUExecutionProvider"]):
                if prov[0] not in ort.get_available_providers():
                    continue
                if not self.want_gpu and prov[0] != "CPUExecutionProvider":
                    continue
                so = ort.SessionOptions()
                so.log_severity_level = 3
                gpu = prov[0] != "CPUExecutionProvider"
                if gpu:
                    so.enable_mem_pattern = False
                for k, v in (dims(gpu) if dims else {}).items():
                    so.add_free_dimension_override_by_name(k, v)
                try:
                    s = ort.InferenceSession(path, so, providers=prov)
                    s.run(None, {s.get_inputs()[0].name: np.zeros(
                        [x if isinstance(x, int) else (dims(gpu) if dims else {}).get(x, 1) for x in s.get_inputs()[0].shape], np.float32)})
                    return s, gpu and s.get_providers()[0] == prov[0]
                except Exception as e:
                    last = e
                    log(f"{path}: {prov[0]} failed: {e}")
            raise last or RuntimeError("no onnxruntime provider")

        self.status("LOADING DETECTOR")
        size = lambda gpu: {"batch": 1, "height": 960 if gpu else 640, "width": 960 if gpu else 640}
        self.det, self.gpu = make(model("detector.onnx"), size)
        self.size = 960 if self.gpu else 640
        self.status("LOADING IDENTIFIER")
        self.idn, _ = make(model("identifier.onnx"), lambda gpu: {"n": BATCH})
        k = np.load(model("knowledge.npz"))
        self.scale = float(k["scale"])
        self.know = {n: (k[n].astype(np.float32), [str(x) for x in k[n + "_names"]])
                     for n in k.files if n + "_names" in k.files}
        self.lab_idx = {n: i for i, n in enumerate(self.know["label"][1])}
        self.faces = cv2.FaceDetectorYN.create(model("yunet_face.onnx"), "", (320, 320), 0.7, 0.3, 500)
        self.status("LOADING TEXT READER")
        self.ocr = None
        try:
            import logging
            from rapidocr import RapidOCR
            self.ocr = RapidOCR(params={"Global.log_level": "critical"})
            logging.getLogger("RapidOCR").setLevel(logging.CRITICAL)
        except Exception as e:
            log(f"text reader unavailable: {e}")
        self.ready = True
        self.status("ONLINE  /  " + ("GPU" if self.gpu else "CPU"))

    want_gpu = True

    def reset(self):
        self.tracks, self.texts = [], []
        self.count = 0
        self.n = 0
        self.thumb = self.look = self.flow_img = None
        self.last_ocr = -9.0
        self.last_scene = -9.0
        self.scene_emb, self.scene_n = None, 0
        self.place_emb = None
        self.scene = ""
        self.place = ""
        self.ocr_busy = False
        self.all_text = {}
        self.epoch = getattr(self, "epoch", 0) + 1

    # ---------------------------------------------------------------- models
    def detect(self, img, conf=0.14):
        h, w = img.shape[:2]
        s = self.size / max(h, w)
        nw, nh = max(1, round(w * s)), max(1, round(h * s))
        r = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
        pad = np.full((self.size, self.size, 3), 114, np.uint8)
        pad[:nh, :nw] = r
        x = pad[..., ::-1].transpose(2, 0, 1)[None].astype(np.float32) / 255
        o = self.det.run(["output0"], {"images": x})[0][0]
        n = len(vocab.LABELS)
        cls = o[4:4 + n]
        best = cls.max(0)
        m = best > conf
        if not m.any():
            return []
        lab, best, b = cls[:, m].argmax(0), best[m], o[:4, m].T
        xy = np.c_[b[:, 0] - b[:, 2] / 2, b[:, 1] - b[:, 3] / 2, b[:, 2], b[:, 3]] / s
        keep = cv2.dnn.NMSBoxesBatched(xy.tolist(), best.tolist(), lab.tolist(), conf, 0.5)
        out = []
        for i in np.array(keep).ravel():
            x1, y1, bw, bh = xy[i]
            box = (max(0, x1), max(0, y1), min(w, x1 + bw), min(h, y1 + bh))
            if box[2] - box[0] > 6 and box[3] - box[1] > 6:
                out.append((box, float(best[i]), vocab.LABELS[lab[i]]))
        return out

    def embed(self, crops):
        # always the same batch size: the GPU re-plans the whole model whenever the shape changes
        x = np.zeros((-(-len(crops) // BATCH) * BATCH, 3, 256, 256), np.float32)
        for i, c in enumerate(crops):
            c = cv2.resize(c, (256, 256), interpolation=cv2.INTER_AREA if min(c.shape[:2]) > 256 else cv2.INTER_CUBIC)
            x[i] = c[..., ::-1].transpose(2, 0, 1).astype(np.float32) / 127.5 - 1
        out = []
        for i in range(0, len(x), BATCH):
            out.append(self.idn.run(None, {"image": x[i:i + BATCH]})[0])
        return np.concatenate(out)[:len(crops)]

    def ask(self, emb, cat):
        """-> (probabilities, cosine similarities, names)"""
        mat, names = self.know[cat]
        cos = mat @ (emb / max(1e-6, np.linalg.norm(emb)))
        return softmax(cos * self.scale), cos, names

    # ---------------------------------------------------------------- per frame
    def analyze(self, frame, t, live=False):
        """Run on one frame, returns the visible targets as plain dicts."""
        with self.lock:
            return self._analyze(frame, t, live)

    def _analyze(self, frame, t, live):
        h, w = frame.shape[:2]
        thumb = cv2.cvtColor(cv2.resize(frame, (32, 32), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32)
        jump = 0.0 if self.thumb is None else np.abs(thumb - self.thumb).mean()
        kept, look, old = self._follow(frame, t), _look(frame), self.look
        change = 0.0 if old is None else cv2.compareHist(look, old, cv2.HISTCMP_BHATTACHARYYA)
        # a shaky camera moves the picture but mostly keeps its colors (up to 0.36 measured), a cut changes them
        if (change > 0.40 and jump > 34) or (change > 0.36 and kept < 0.2 and jump > 12):
            self.tracks, self.texts = [], []            # hard cut: nothing carries over
            self.scene_emb, self.scene_n, self.last_scene, self.last_ocr = None, 0, -9, -9
            self.epoch += 1
        self.thumb, self.look = thumb, look
        dets = self.detect(frame)
        for (x1, y1, x2, y2) in self._zooms(w, h, live):
            big = self.detect(frame[y1:y2, x1:x2])
            e = 0.03 * max(x2 - x1, y2 - y1)
            for b, c, l in big:
                # things cut by the tile edge are seen better in the full frame
                if (b[0] < e and x1) or (b[1] < e and y1) or (b[2] > x2 - x1 - e and x2 < w) or (b[3] > y2 - y1 - e and y2 < h):
                    continue
                dets.append(((b[0] + x1, b[1] + y1, b[2] + x1, b[3] + y1), c, l))
        self._track(self._merge(dets), t)
        self._identify(frame, t, live)
        self._people(frame, live)
        self._read(frame, t, live)
        if t - self.last_scene > 0.9:
            self.last_scene = t
            self._scene(frame)
        self.n += 1
        return self.visible(t)

    def _follow(self, frame, t):
        """Carry every box along with the picture under it, so small boxes stay on when the camera moves.
        Returns how much of the old picture was found again (near 0: a new shot)."""
        s = 480 / max(frame.shape[:2])
        g = cv2.cvtColor(cv2.resize(frame, None, fx=s, fy=s, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        old, self.flow_img = self.flow_img, g
        if old is None or old.shape != g.shape or not (self.tracks or self.texts):
            return 1.0
        H, W = g.shape
        boxes = [k.box for k in self.tracks] + [np.asarray(x["box"], np.float32) for x in self.texts]
        pts = []
        for b in boxes:
            x1, y1, x2, y2 = b * s
            m = 0.1 if x2 - x1 > 40 else -0.25
            mx, my = (x2 - x1) * m, (y2 - y1) * m
            gx, gy = np.meshgrid(np.linspace(x1 + mx, x2 - mx, 6), np.linspace(y1 + my, y2 - my, 6))
            pts.append(np.stack([gx.ravel(), gy.ravel()], -1))
        p = np.concatenate(pts).astype(np.float32)[:, None]
        opt = dict(winSize=(17, 17), maxLevel=4)
        q, ok, _ = cv2.calcOpticalFlowPyrLK(old, g, p, None, **opt)
        r, ok2, _ = cv2.calcOpticalFlowPyrLK(g, old, q, None, **opt)
        p, q, r = p[:, 0], q[:, 0], r[:, 0]
        on = (p[:, 0] >= 0) & (p[:, 1] >= 0) & (p[:, 0] < W) & (p[:, 1] < H)
        good = (ok.ravel() > 0) & (ok2.ravel() > 0) & on & (np.abs(p - r).max(1) < 1.0)
        move = (q - p) / s
        for n, k in enumerate(self.tracks + self.texts):
            m = good[n * 36:n * 36 + 36]
            if m.sum() < 6:
                continue
            dx, dy = np.median(move[n * 36:n * 36 + 36][m], 0)
            if isinstance(k, Track):
                k.shift(dx, dy, t)
            else:
                k["box"] = np.asarray(k["box"], np.float32) + np.array((dx, dy, dx, dy), np.float32)
        return good.sum() / max(1, on.sum()) if on.sum() > 30 else 1.0

    def _zooms(self, w, h, live):
        """One magnified look per frame (people first), so small things like watches show up."""
        if live and self.n % 2:
            return []
        s = min(w, h)
        spots = []
        for tr in sorted((k for k in self.tracks if k.label == "person" and k.ok), key=lambda k: -area(k.box))[:2]:
            b = tr.box
            if area(b) < 0.5 * w * h:
                m = 0.12 * max(b[2] - b[0], b[3] - b[1])
                spots.append((b[0] - m, b[1] - m, b[2] + m, b[3] + m))
        long, step = max(w, h), int(s * 0.62)
        for o in sorted({min(max(0, long - s), k) for k in range(0, max(1, long - s + step), step)}):
            spots.append((o, 0, o + s, s) if w > h else (0, o, s, o + s))
        z = s * 0.6
        spots += [((w - z) / 2, (h - z) / 2, (w + z) / 2, (h + z) / 2), (0, h - z, z, h), (w - z, h - z, w, h)]
        x1, y1, x2, y2 = spots[self.n // (2 if live else 1) % len(spots)]
        x1, y1, x2, y2 = int(max(0, x1)), int(max(0, y1)), int(min(w, x2)), int(min(h, y2))
        return [(x1, y1, x2, y2)] if x2 - x1 > 48 and y2 - y1 > 48 else []

    @staticmethod
    def _merge(dets):
        out = []
        for d in sorted(dets, key=lambda d: -d[1]):
            for k in out:
                same = family(d[2]) == family(k[2])
                v = iou(d[0], k[0])
                if (same and (v > 0.5 or (d[2] == k[2] and inside(d[0], k[0]) > 0.85 and area(d[0]) > 0.35 * area(k[0])))) \
                        or (v > 0.8 and d[2] not in PEOPLE_BITS and k[2] not in PEOPLE_BITS):
                    break
            else:
                out.append(d)
        return out

    def _track(self, dets, t):
        pairs = []
        for i, d in enumerate(dets):
            for j, tr in enumerate(self.tracks):
                if family(d[2]) != family(tr.label0) and family(d[2]) != family(tr.label):
                    continue
                p = tr.at(t)
                v = iou(d[0], p)
                size = max(8.0, np.sqrt(max(1, area(p))))
                dist = np.hypot((d[0][0] + d[0][2] - p[0] - p[2]) / 2, (d[0][1] + d[0][3] - p[1] - p[3]) / 2) / size
                ratio = (area(d[0]) + 1) / (area(p) + 1)
                if v > 0.2 or (dist < 0.6 and 0.4 < ratio < 2.5):
                    pairs.append((v + 0.3 * (1 - min(1, dist)) + (0.1 if d[2] in tr.votes else 0), i, j))
        ui, uj = set(), set()
        for s, i, j in sorted(pairs, reverse=True):
            if i in ui or j in uj:
                continue
            ui.add(i)
            uj.add(j)
            b, c, l = dets[i]
            self.tracks[j].move(b, l, c, t)
        for i, (b, c, l) in enumerate(dets):
            if i not in ui:
                self.tracks.append(Track(b, l, c, t))
        # a target survives short gaps; the more often it was seen the longer
        self.tracks = [k for k in self.tracks if t - k.t <= (0.12 if k.hits < 3 else 0.35 if k.hits < 10 else 0.5)]

    @staticmethod
    def _crop(frame, b, m=0.08):
        h, w = frame.shape[:2]
        mx, my = (b[2] - b[0]) * m, (b[3] - b[1]) * m
        return frame[int(max(0, b[1] - my)):int(min(h, b[3] + my)), int(max(0, b[0] - mx)):int(min(w, b[2] + mx))]

    def _identify(self, frame, t, live):
        todo = [k for k in self.tracks if k.t == t and
                (k.hits >= k.next_look or (k.samples and area(k.box) > 2.2 * k.best_area and k.samples < 14))]
        todo.sort(key=lambda k: (k.samples, -k.conf))
        todo = todo[:(4 if live else 16) if self.gpu else (2 if live else 8)]
        crops, who = [], []
        for k in todo:
            c = self._crop(frame, k.box)
            if min(c.shape[:2]) >= 12:
                crops.append(c)
                who.append(k)
        if crops:
            for k, e in zip(who, self.embed(crops)):
                a = float(area(k.box))
                wt = np.sqrt(a)
                k.emb = e * wt if k.emb is None else k.emb + e * wt
                k.samples += 1
                k.best_area = max(k.best_area, a)
                k.next_look = k.hits + (2, 4, 8, 15, 25, 40)[min(5, k.samples - 1)]
                b = k.box
                mx, my = (b[2] - b[0]) * .25, (b[3] - b[1]) * .25
                if k.label in vocab.ROAD_VEHICLES:      # paint, not windows / road
                    core = frame[int(b[1] + my * 1.4):int(b[3] - my), int(b[0] + mx * .6):int(b[2] - mx * .6)]
                else:
                    core = frame[int(b[1] + my):int(b[3] - my), int(b[0] + mx):int(b[2] - mx)]
                k.color += color_votes(core)
                self._decide(k)
        self._relations()

    def _decide(self, k):
        """Combine detector + close-up look into a final kind, visibility and name."""
        det = max(k.votes, key=k.votes.get)
        p, cos, names = self.ask(k.emb, "label")
        top = names[int(p.argmax())]
        tp = float(p.max())
        pl = lambda n: float(p[self.lab_idx[n]])
        c, label, ok = k.conf, det, False
        g = GROUP[det]
        size = min(k.box[2] - k.box[0], k.box[3] - k.box[1])
        if det == "person":
            people = sum(pl(n) for n in PEOPLE_BITS)
            ok = c >= 0.5 or (c >= 0.32 and people > 0.25)
        elif g == "vehicle":
            road = sum(pl(n) for n in vocab.ROAD_VEHICLES)
            if det not in vocab.ROAD_VEHICLES and road > 0.6:
                label = "car"
            carish = sum(float(p[i]) for n, i in self.lab_idx.items() if GROUP[n] in ("vehicle", "carpart"))
            ok = (c >= 0.62 and carish > 0.3) or (c >= 0.36 and carish > 0.5)
            if label == det and det not in vocab.ROAD_VEHICLES:
                ok = ok and (pl(det) > 0.25 or c > 0.8)
            if size < 20:
                ok = ok and c >= 0.5
        elif det == "face":
            ok = pl("face") + pl("person") > 0.3
        else:
            sib = vocab.CONFUSE.get(det, {det})
            v = sum(pl(n) for n in sib)
            if tp >= 0.45 and top not in sib:
                tg = GROUP[top]
                if tg in ("people", "vehicle") or top in vocab.CLOTHES:
                    ok = False
                else:
                    label, ok = top, tp >= 0.72 and float(cos[int(p.argmax())]) >= 0.118
            elif (v >= 0.4 and c >= 0.2) or (v >= 0.15 and c >= 0.38) or (v >= 0.06 and c >= 0.68):
                label = max(sib, key=lambda n: pl(n) + (0.15 if n == det else 0))
                ok = pl(label) >= 0.05 and (c >= 0.2 or pl(label) > 0.5)
            if size < 14:
                ok = False
        k.label, k.ok, k.moved = label, ok, label not in vocab.CONFUSE.get(det, {det}) and g != "vehicle"
        k.kind_conf = max(c, tp if top == label else 0)
        old, oc, ocat = k.name, k.name_conf, k.name_cat
        self._name(k)
        k.name_cat = LABEL_CATALOG.get(label)
        if old and ok and ocat == k.name_cat and k.name != old:
            # names must not flicker: switch only for something clearly better
            if k.name and k.name.startswith(old) or (k.name and k.name_conf > oc + 0.12):
                return
            k.name, k.name_conf = old, max(0.5, oc * 0.97)

    def _name(self, k):
        cat = LABEL_CATALOG.get(k.label)
        k.name, k.name_conf = None, 0.0
        if not cat or not k.ok:
            return
        size = np.sqrt(k.best_area)
        p, cos, names = self.ask(k.emb, cat)
        i = int(p.argmax())
        if cat == "car":
            if size < 62 or cos[i] < 0.122:
                return
            lift = 0.14 if size < 150 else 0.0          # small crop: ask for more certainty
            make = {}
            fam = {}
            for q, n in zip(p, names):
                mk, md = n.split("|")
                make[mk] = make.get(mk, 0) + float(q)
                f = (mk, md.split()[0])
                fam[f] = fam.get(f, 0) + float(q)
            mk, md = names[i].split("|")
            (fm, ff), fp = max(fam.items(), key=lambda x: x[1])
            bm, bp = max(make.items(), key=lambda x: x[1])
            if p[i] >= 0.58 + lift and fp - p[i] < 0.22:
                k.name, k.name_conf = f"{mk} {md}", float(p[i])
            elif fp >= 0.58 + lift and not ff.isdigit():
                k.name, k.name_conf = f"{fm} {ff}", fp
            elif bp >= 0.62 + lift:
                k.name, k.name_conf = bm, bp
            return
        if cat == "watch":
            if size < 30 or cos[i] < 0.118:
                return
            first = {}
            for q, n in zip(p, names):
                b = n.split()[0]
                first[b] = first.get(b, 0) + float(q)
            b, bp = max(first.items(), key=lambda x: x[1])
            if p[i] >= 0.38 and p[i] > 1.3 * np.partition(p, -2)[-2]:
                k.name, k.name_conf = names[i], float(p[i])
            elif bp >= 0.6:
                full = {"Patek": "Patek Philippe", "Audemars": "Audemars Piguet", "TAG": "TAG Heuer",
                        "Richard": "Richard Mille", "Apple": "Apple Watch", "Vacheron": "Vacheron Constantin"}
                k.name, k.name_conf = full.get(b, b), bp
            return
        need_p, need_c = {"emblem": (0.75, 0.125), "brand": (0.7, 0.135), "drink": (0.6, 0.125),
                          "shoe": (0.5, 0.125), "bag": (0.65, 0.125)}.get(cat, (0.6, 0.12))
        if size >= 18 and p[i] >= need_p and cos[i] >= need_c:
            k.name, k.name_conf = names[i], float(p[i])

    def _relations(self):
        """Clothes belong to people, badges belong to cars."""
        good = [k for k in self.tracks if k.ok]
        people = [k for k in good if k.label == "person"]
        cars = [k for k in good if k.label in vocab.ROAD_VEHICLES]
        for q in people:
            q.wears = []
        for k in good:
            if k.label in vocab.CLOTHES and people:
                own = max(people, key=lambda q: inside(k.box, q.box) - 0.1 * area(q.box) / (area(k.box) + 1))
                if inside(k.box, own.box) > 0.7 and k.label not in [x.label for x in own.wears]:
                    own.wears.append(k)
            elif k.label == "car logo" and k.name and k.name_conf > 0.85 and cars:
                own = min((q for q in cars if inside(k.box, q.box) > 0.8), key=lambda q: area(q.box), default=None)
                if own is not None and not own.name:
                    own.name, own.name_conf = k.name, k.name_conf

    def _people(self, frame, live):
        if self.n % (6 if live else 3):
            return
        people = [k for k in self.tracks if k.label == "person" and k.ok and k.face_n < 12]
        if not people:
            return
        h, w = frame.shape[:2]
        s = min(1.0, 1100 / max(h, w))
        img = cv2.resize(frame, None, fx=s, fy=s) if s < 1 else frame
        self.faces.setInputSize((img.shape[1], img.shape[0]))
        _, found = self.faces.detect(img)
        crops, who = [], []
        for f in (found if found is not None else []):
            x, y, fw, fh = f[:4] / s
            if min(fw, fh) < 26:
                continue
            own = [k for k in people if inside((x, y, x + fw, y + fh), k.box) > 0.7]
            if not own:
                continue
            k = min(own, key=lambda k: abs((y + fh / 2) - (k.box[1] + (k.box[3] - k.box[1]) * .15)) + 0.2 * np.sqrt(area(k.box)))
            crops.append(frame[int(max(0, y - fh * .35)):int(y + fh * 1.3), int(max(0, x - fw * .35)):int(x + fw * 1.35)])
            who.append(k)
        if not crops:
            return
        for k, e in zip(who, self.embed(crops)):
            k.face_emb = e if k.face_emb is None else k.face_emb + e
            k.face_n += 1
            p, _, names = self.ask(k.face_emb, "sex")
            k.sex = names[int(p.argmax())] if p.max() > 0.85 else None
            p, _, names = self.ask(k.face_emb, "age")
            a = float((p * np.array(names, float)).sum())
            r = 2 if a < 12 else 4 if a < 40 else 6
            k.age = f"{max(0, int(round(a - r)))}-{int(round(a + r))}"

    # ---------------------------------------------------------------- text
    def _read(self, frame, t, live):
        self.texts = [x for x in self.texts if t - x["t"] < 1.3]
        gap = 1.2 if live else 0.5
        if self.ocr is None or t - self.last_ocr < gap or self.ocr_busy:
            return
        self.last_ocr = t
        if live:
            self.ocr_busy = True
            f, ep = frame.copy(), self.epoch
            threading.Thread(target=self._read_job, args=(f, t, ep), daemon=True).start()
        else:
            self._read_job(frame, t, self.epoch)

    def _read_job(self, frame, t, epoch):
        try:
            h, w = frame.shape[:2]
            s = min(1.0, 1280 / max(h, w))
            r = self.ocr(cv2.resize(frame, None, fx=s, fy=s) if s < 1 else frame)
            if epoch != self.epoch or r.txts is None:
                return
            for poly, txt, sc in zip(r.boxes, r.txts, r.scores):
                txt = txt.strip()
                if sc < 0.8 or len(_norm(txt)) < 2:
                    continue
                poly = np.array(poly) / s
                box = np.array([poly[:, 0].min(), poly[:, 1].min(), poly[:, 0].max(), poly[:, 1].max()], np.float32)
                plate = False
                for k in self.tracks:
                    if k.label == "license plate" and inside(box, k.box) > 0.6 and len(_norm(txt)) >= 4:
                        cut = k.box[0] < w * 0.03 or k.box[1] < h * 0.01 or k.box[2] > w * 0.97 or k.box[3] > h * 0.99
                        if not cut and (k.text is None or sc >= k.text[1]):
                            k.text = (re.sub(r"[^0-9A-Z\u00c4\u00d6\u00dc]+", " ", txt.upper()).strip(), float(sc))
                        plate = True
                seen = self.all_text.setdefault(txt, dict(first=t, last=t, n=0, brand=None, plate=plate))
                seen["last"], seen["n"] = t, seen["n"] + 1
                brand = None if plate else match_brand(txt)
                if brand:
                    seen["brand"] = brand
                    for x in self.texts:
                        if x["name"] == brand and iou(x["box"], box) > 0.15:
                            x["box"], x["t"] = x["box"] * 0.4 + box * 0.6, t
                            break
                    else:
                        self.count += 1
                        self.texts.append(dict(id=self.count, box=box, name=brand, conf=float(sc), t=t, first=t))
        except Exception as e:
            log(f"reader: {e}")
        finally:
            self.ocr_busy = False

    # ---------------------------------------------------------------- scene
    def _scene(self, frame):
        h, w = frame.shape[:2]
        e = self.embed([frame])[0]
        self.scene_emb = e if self.scene_emb is None else self.scene_emb * 0.7 + e
        self.place_emb = e if self.place_emb is None else self.place_emb + e
        p, cos, names = self.ask(self.scene_emb, "scene")
        i = int(p.argmax())
        small = cv2.resize(frame, (64, 64), interpolation=cv2.INTER_AREA)
        v = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)[..., 2]
        light = "NIGHT" if v.mean() < 62 else "DAY"
        inside_ = names[i] in {"LIVING ROOM", "BEDROOM", "KITCHEN", "BATHROOM", "COMMERCIAL KITCHEN", "RESTAURANT",
                               "GYM", "OFFICE", "CLASSROOM", "LIBRARY", "SHOP", "SHOPPING MALL", "SUPERMARKET",
                               "HOTEL LOBBY", "HOSPITAL", "STUDIO", "SCREEN RECORDING", "DESK SETUP", "CAR SHOWROOM",
                               "PARKING GARAGE", "GARAGE", "TUNNEL", "CONCERT", "BAR", "CAFE", "CAR INTERIOR"}
        if p[i] > 0.4 and cos[i] > 0.055:
            self.scene = names[i] if inside_ or "NIGHT" in names[i] else f"{names[i]} / {light}"
        else:
            self.scene = light
        p, cos, names = self.ask(self.place_emb, "place")
        i = int(p.argmax())
        self.place = names[i].upper() if p[i] > 0.7 and cos[i] > 0.092 else ""

    # ---------------------------------------------------------------- output
    def visible(self, t):
        out = []
        for k in self.tracks:
            need = 2 if k.conf > 0.5 else 3
            if not k.ok or k.hits < need:
                continue
            if not k.id:
                self.count += 1
                k.id = self.count
            col = COLORS[int(k.color.argmax())] if k.color.sum() else None
            owner = None
            if k.label in vocab.CLOTHES:
                owner = next((q.id for q in self.tracks if k in q.wears), None)
            d = dict(id=k.id, box=tuple(float(v) for v in k.at(t)), cls=k.label, conf=float(min(0.99, k.kind_conf)),
                     color=col, name=k.name, name_conf=float(k.name_conf), age=k.age, gender=k.sex,
                     moved=k.moved, text=k.text[0] if k.text else None, group=GROUP[k.label], owner=owner,
                     vel=tuple(float(v) for v in k.vel),
                     noise=k.label in NOISE or (not k.name and k.label in ("logo", "sign", "car logo")), first=k.first,
                     wears=[(COLORS[int(x.color.argmax())], x.label) for x in sorted(k.wears, key=lambda x: x.box[1])][:2])
            out.append(d)
        for x in self.texts:
            # a sign the detector also boxed: keep one
            dup = next((d for d in out if d["cls"] in ("logo", "sign", "billboard", "car logo") and iou(d["box"], x["box"]) > 0.3), None)
            if dup:
                dup["name"], dup["name_conf"], dup["noise"] = x["name"], x["conf"], False
                continue
            out.append(dict(id=x["id"], box=tuple(float(v) for v in x["box"]), cls="logo", conf=x["conf"], color=None,
                            name=x["name"], name_conf=x["conf"], age=None, gender=None, text=None, group="sign",
                            vel=(0, 0, 0, 0), moved=False, owner=None, noise=False, first=x["first"], wears=[]))
        out = self._untangle(out)
        # same thing boxed twice under different kinds: keep the surer one
        final = []
        for d in sorted(out, key=lambda d: (-(d["name"] is not None), -d["conf"])):
            if d["cls"] not in PEOPLE_BITS and any(
                    iou(d["box"], q["box"]) > 0.6 and q["cls"] not in PEOPLE_BITS for q in final):
                continue
            final.append(d)
        return final


def _untangle(out):
    """Drop boxes that only exist because something else is inside / around them."""
    drop = set()
    cars = [d for d in out if d["group"] == "vehicle"]
    for a in out:
        for b in out:
            if a is b or b["id"] in drop or a["id"] in drop:
                continue
            if a["cls"] == b["cls"] and a["group"] != "vehicle" and a["cls"] != "person" and area(a["box"]) < area(b["box"]) \
                    and inside(a["box"], b["box"]) > 0.55:
                drop.add(b["id"] if a["conf"] > 0.55 * b["conf"] or b["moved"] else a["id"])
            elif b["moved"] and a["cls"] == b["cls"] and iou(a["box"], b["box"]) > 0.1:
                drop.add(b["id"])
    for b in cars:          # a huge vague "car" around several real ones is the road
        kids = [a for a in cars if a is not b and inside(a["box"], b["box"]) > 0.8]
        if b["conf"] < 0.6 and len(kids) >= 2:
            drop.add(b["id"])
        elif b["id"] not in drop:
            same = lambda a: a["name"] and b["name"] and a["name"].split()[0] == b["name"].split()[0]
            drop |= {a["id"] for a in kids if same(a) or (area(a["box"]) < 0.3 * area(b["box"])
                     and a["conf"] < b["conf"] + 0.05 and not a["name"])}
    return [d for d in out if d["id"] not in drop]


Engine._untangle = staticmethod(_untangle)


def parse_find(text, names):
    """'cars, rolex' -> (set of labels, leftover words). Leftovers also match identified names."""
    known, other = set(), []
    for word in (w.strip().lower() for w in text.split(",")):
        if not word:
            continue
        for c in (word, word[:-1] if word.endswith("s") else word, word[:-2] if word.endswith("es") else word):
            c = vocab.SYNONYMS.get(c, c)
            if c in ("vehicle", "animal"):
                known |= {n for n in names if GROUP.get(n) == c}
                break
            if c == "car":
                known |= vocab.ROAD_VEHICLES
                break
            if c in names:
                known.add(c)
                break
        else:
            other.append(word)
    return known, other


def found(d, find):
    """Does target d match a (labels, words) filter?"""
    if not find:
        return True
    labels, words = find
    name = (d.get("name") or "").lower()
    return d["cls"] in labels or any(w in name for w in words)
