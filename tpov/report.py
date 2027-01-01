# -*- coding: utf-8 -*-
"""Second-by-second report (TXT, HTML, JSON)."""
import datetime, html, json


def clock(sec):
    return f"{int(sec) // 60:02d}:{int(sec) % 60:02d}"


class Log:
    def __init__(self):
        self.targets, self.seconds = {}, {}

    def add(self, dets, t):
        sec = self.seconds.setdefault(int(t), {})
        now = {}
        for d in dets:
            if d["noise"] and not d["name"]:
                continue
            what = d["name"] or d["cls"]
            now[what] = now.get(what, 0) + 1
            k = self.targets.setdefault(d["id"], dict(id=d["id"], first=t, last=t, n=0, conf=0))
            k["n"] += 1
            k.update(last=t, conf=max(k["conf"], d["conf"]), kind=d["cls"])
            for f in ("name", "name_conf", "color", "age", "gender", "text"):
                if d.get(f):
                    k[f] = d[f]
            if d.get("wears"):
                k["wears"] = [f"{c} {n}" for c, n in d["wears"]]
        for w, n in now.items():
            sec[w] = max(sec.get(w, 0), n)

    def data(self, meta, engine, smart=None):
        keep = [t for t in self.targets.values() if t["n"] >= 3]
        brands = {}
        for t in keep:
            if t.get("name"):
                b = brands.setdefault(t["name"], dict(name=t["name"], kind=t["kind"], first=t["first"], last=t["last"], conf=0))
                b["first"], b["last"] = min(b["first"], t["first"]), max(b["last"], t["last"])
                b["conf"] = round(max(b["conf"], t.get("name_conf", 0)), 3)
        return dict(meta=meta, smart=smart, scene=engine.scene, place=engine.place or None,
                    identified=sorted(brands.values(), key=lambda b: -b["conf"]),
                    targets=sorted(keep, key=lambda t: t["first"]),
                    text=[dict(text=k, **v) for k, v in engine.all_text.items() if v["n"] >= 2 or v["brand"] or v["plate"]],
                    seconds={str(k): v for k, v in sorted(self.seconds.items())})


def _detail(t):
    bits = [t["name"]] if t.get("name") else []
    if t["kind"] == "person":
        bits += [x for x in (t.get("gender"), f"age ~{t['age']}" if t.get("age") else None) if x]
        bits += t.get("wears", [])
    else:
        bits += [x for x in (t.get("color"), t.get("text")) if x]
    return ", ".join(bits)


def to_txt(r):
    m = r["meta"]
    L = ["TERMINATOR POV AI - VIDEO REPORT", "=" * 60,
         f"Source      {m['file']}", f"Video       {m['w']}x{m['h']} @ {m['fps']:.2f} fps, {clock(m['dur'])}",
         f"Generated   {datetime.datetime.now():%Y-%m-%d %H:%M:%S}", f"Scene       {r['scene'] or '-'}", f"Place       {r['place'] or '-'} (visual guess)"]
    if r["smart"]:
        L += [f"Online scan car: {r['smart'].get('car', '?')} | place: {r['smart'].get('location', '?')} | {r['smart'].get('scene', '')}"]
    L += ["", "IDENTIFIED", "-" * 60]
    L += [f"{b['name']:<34}{b['kind']:<14}{b['conf'] * 100:3.0f}%  {clock(b['first'])}-{clock(b['last'])}" for b in r["identified"]] or ["nothing by name"]
    L += ["", "TARGETS", "-" * 60]
    L += [f"#{t['id']:<4}{t['kind']:<16}{clock(t['first'])}-{clock(t['last'])}  {_detail(t)}" for t in r["targets"]]
    L += ["", "TEXT READ IN THE VIDEO", "-" * 60]
    L += [f"{clock(x['first'])}  {x['text']}" + (f"   -> {x['brand']}" if x["brand"] else "  (plate)" if x["plate"] else "") for x in r["text"]] or ["none"]
    L += ["", "SECOND BY SECOND", "-" * 60]
    L += [f"{clock(int(s))}  " + ", ".join(f"{n}x {k}" for k, n in sorted(v.items(), key=lambda x: -x[1])) for s, v in r["seconds"].items()]
    L += ["", "Names, ages and places are visual estimates and can be wrong."]
    return "\n".join(L)


def to_html(r):
    e, m = lambda x: html.escape(str(x)), r["meta"]
    chips = "".join(f"<li><b>{e(b['name'])}</b><span>{e(b['kind'])} &middot; {b['conf'] * 100:.0f}% &middot; {clock(b['first'])}</span></li>"
                    for b in r["identified"]) or "<li><b>Nothing by name</b></li>"
    rows = "".join(f"<tr><td>{t['id']:02d}</td><td>{e(t['kind'])}</td><td>{e(_detail(t))}</td><td>{clock(t['first'])} &ndash; {clock(t['last'])}</td></tr>"
                   for t in r["targets"])
    txt = "".join(f"<tr><td>{clock(x['first'])}</td><td>{e(x['text'])}</td><td>{e(x['brand'] or ('license plate' if x['plate'] else ''))}</td></tr>" for x in r["text"])
    sec = "".join(f"<tr><td>{clock(int(s))}</td><td>" + ", ".join(f"{n}&times; {e(k)}" for k, n in sorted(v.items(), key=lambda x: -x[1])) + "</td></tr>"
                  for s, v in r["seconds"].items())
    place = f" &middot; {e(r['place'])} (visual guess)" if r["place"] else ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Terminator POV AI report</title><style>
body{{margin:0 auto;max-width:980px;padding:40px 24px 80px;background:#0b0d11;color:#dfe3ea;font:15px/1.5 "Segoe UI",system-ui,sans-serif}}
h1{{font-size:30px;margin:0 0 6px;color:#fff}}h2{{font-size:17px;margin:40px 0 10px;color:#ff5a4d}}p{{color:#97a0ae;margin:0}}
ul{{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:10px}}
li{{background:#151922;border-radius:8px;padding:12px 14px}}li b{{display:block;color:#fff;font-size:16px}}li span{{color:#97a0ae;font-size:13px}}
.t{{overflow-x:auto}}table{{border-collapse:collapse;width:100%}}td{{padding:8px 12px 8px 0;border-bottom:1px solid #1d222d;vertical-align:top;font-variant-numeric:tabular-nums}}
</style></head><body><h1>{e(m['file'])}</h1>
<p>{m['w']}&times;{m['h']} &middot; {m['fps']:.2f} fps &middot; {clock(m['dur'])} &middot; {e(r['scene'] or 'scene unknown')}{place}</p>
<h2>Identified</h2><ul>{chips}</ul><h2>Targets</h2><div class="t"><table>{rows}</table></div>
<h2>Text in the video</h2><div class="t"><table>{txt or '<tr><td>None</td></tr>'}</table></div>
<h2>Second by second</h2><div class="t"><table>{sec}</table></div>
<p style="margin-top:40px">Names, ages and places are visual estimates and can be wrong.</p></body></html>"""


def save(r, base):
    """Write base.html / base.txt / base.json, return the paths."""
    out = []
    for ext, data in (("html", to_html(r)), ("txt", to_txt(r)), ("json", json.dumps(r, indent=1, ensure_ascii=False))):
        with open(f"{base}.{ext}", "w", encoding="utf-8") as f:
            f.write(data)
        out.append(f"{base}.{ext}")
    return out
