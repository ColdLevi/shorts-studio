#!/usr/bin/env python3
"""Build a HyperFrames composition from a project timeline (phase 1: image and video scenes).

  python3 tools/hf_build.py <project_id> [--captions auto|subtitle|bold|off]

Output: job/hf/index.html + job/hf/assets/ + job/hf/report.txt. The Remotion renderer is not touched.
Not ported yet: 'graphic' and 'scene' clips (the build stops), most motion layers (listed in the report),
music ducking, grain and light leaks."""
import argparse, html, json, math, os, re, shutil, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GSAP = "https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"
VIDEO_EXT = (".mp4", ".mov", ".webm", ".m4v")


# weights each Google font really has (asking for a missing one makes the stylesheet fail)
WEIGHTS = {"Inter": "400;500;600;700;800;900", "Montserrat": "600;800;900", "Playfair Display": "400;700;800", "Poppins": "600;800;900",
           "Space Grotesk": "500;700", "Oswald": "500;700", "Lora": "600;700", "Roboto": "500;700;900"}


def r3(x):
    return round(float(x), 3)


# ---------- camera (same maths as remotion/src/studio/camera-math.ts, sampled into tweens) ----------
def clamp(v, a, b):
    return max(a, min(b, v))


def ease_out(q):
    return 1 - (1 - q) ** 4


def ease_in_out(q):
    return 4 * q ** 3 if q < 0.5 else 1 - (-2 * q + 2) ** 3 / 2


def pose(cam, q):
    k = 0.5 + clamp(cam.get("amp", 0.6), 0, 1)
    d = cam.get("dir", 1)
    o, e = ease_out(q), ease_in_out(q)
    x = y = 0.0
    z = 1.0
    m = cam.get("move")
    if m == "push-in":
        z, y = 1 + 0.07 * k * o, -0.004 * k * o
    elif m == "pull-out":
        z = 1 + 0.07 * k * (1 - o)
    elif m == "drift":
        x, y, z = -d * 0.025 * k * e, -0.012 * k * e, 1 + 0.03 * k * e
    elif m == "truck":
        x, z = d * (0.03 - 0.06 * e) * k, 1.02
    elif m == "orbit":
        x, z = d * (0.02 - 0.04 * e) * k, 1.03
    return clamp(x, -0.08, 0.08), clamp(y, -0.08, 0.08), clamp(z, 1, 1.15)


def cam_for(clip, index, style_motion):
    if clip.get("cam"):
        return clip["cam"]
    if (clip.get("motion") or style_motion) == "static":
        return {"move": "hold"}
    return {"move": ("push-in", "drift", "pull-out", "truck")[index % 4], "dir": 1 if index % 2 else -1}


# ---------- assets ----------
class Assets:
    def __init__(self, pid, out):
        self.pid, self.dir, self.seen = pid, os.path.join(out, "assets"), {}
        os.makedirs(self.dir, exist_ok=True)

    def path(self, src):
        if re.match(r"^https?:", src):
            return src
        clean = src.lstrip("/")
        if re.match(r"^(library|projects)/", clean):
            return os.path.join(ROOT, "media", clean)
        return os.path.join(ROOT, "media", "projects", self.pid, clean)

    def add(self, src):
        """Copy (or download) an asset into the composition. Returns its relative path, or None if missing."""
        if src in self.seen:
            return self.seen[src]
        p = self.path(src)
        ext = os.path.splitext(p.split("?")[0])[1][:6] or ".bin"
        name = "a%03d%s" % (len(self.seen) + 1, ext)
        dst = os.path.join(self.dir, name)
        try:
            if re.match(r"^https?:", p):
                with urllib.request.urlopen(p, timeout=90) as r, open(dst, "wb") as f:
                    shutil.copyfileobj(r, f)
            else:
                shutil.copyfile(p, dst)
        except Exception as e:
            print("missing asset:", src, e)
            return None
        self.seen[src] = "assets/" + name
        return self.seen[src]


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


# ---------- captions ----------
def group_words(words, per, max_chars):
    groups, cur, chars = [], [], 0
    for w in words:
        if cur and chars + len(w["word"]) > max_chars:
            groups.append(cur); cur, chars = [], 0
        cur.append(w)
        chars += len(w["word"]) + 1
        if len(cur) >= per or re.search(r"[.,!?;:]$", w["word"]):
            groups.append(cur); cur, chars = [], 0
    if cur:
        groups.append(cur)
    return groups


class Comp:
    def __init__(self):
        self.body, self.tw, self.track = [], [], 0

    def lane(self):
        self.track += 1
        return self.track

    def clip(self, cid, start, dur, inner, z, cls=""):
        self.body.append('<div id="%s" class="clip %s" data-start="%s" data-duration="%s" data-track-index="%d" style="z-index:%d">%s</div>'
                         % (cid, cls, r3(start), r3(dur), self.lane(), z, inner))

    def fromTo(self, sel, a, b, at):
        b = dict({"immediateRender": False}, **b)
        self.tw.append("tl.fromTo(%s,%s,%s,%s);" % (json.dumps(sel), json.dumps(a), json.dumps(b), r3(at)))

    def set(self, sel, v, at):
        self.tw.append("tl.set(%s,%s,%s);" % (json.dumps(sel), json.dumps(v), r3(at)))


def enter(comp, sel, kind, at, d, W):
    a, b = {"opacity": 0}, {"opacity": 1}
    if kind in ("slide-left", "slide-right", "page-turn"):
        a, b = {"x": -W if kind == "slide-right" else W}, {"x": 0}
    elif kind in ("slide-up", "slide-down"):
        a, b = {"yPercent": -100 if kind == "slide-down" else 100}, {"yPercent": 0}
    elif kind in ("zoom-in", "settle", "push-through"):
        a, b = {"opacity": 0, "scale": 1.1}, {"opacity": 1, "scale": 1}
    elif kind == "zoom-out":
        a, b = {"opacity": 0, "scale": 0.9}, {"opacity": 1, "scale": 1}
    elif kind in ("focus", "blur"):
        a, b = {"opacity": 0, "filter": "blur(22px)"}, {"opacity": 1, "filter": "blur(0px)"}
    elif kind == "wipe":
        a, b = {"clipPath": "inset(0% 100% 0% 0%)"}, {"clipPath": "inset(0% 0% 0% 0%)"}
    elif kind in ("carry-left", "carry-right", "whip-left", "whip-right"):
        s = 1 if kind.endswith("left") else -1
        a, b = {"opacity": 0, "x": s * W * 0.18}, {"opacity": 1, "x": 0}
    b.update({"duration": r3(d), "ease": "power3.out"})
    comp.fromTo(sel, a, b, at)


def layer_script(layers, A, out, data, total):
    """Draw tracks.layers with the real Remotion components. Returns the HTML to add to the page."""
    wanted = set()

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in ("src", "cutout") and isinstance(v, str) and v:
                    wanted.add(v)
                else:
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    walk(layers)
    assets = {}
    for src in sorted(wanted):
        rel = A.add(src)
        if not rel:
            sys.exit("Missing layer picture: %s" % src)
        assets[src] = rel
    subprocess.run(["node", os.path.join(ROOT, "tools", "hf_layers", "build.js"), os.path.join(out, "layers.js")], check=True)
    data = dict(data, assets=assets, total=total)
    return "<script>window.__layerData=%s;</script>\n<script src=\"layers.js\"></script>" % json.dumps(data).replace("</", "<\\/")


def build(pid, captions="auto", strict=False):
    tpath = os.path.join(ROOT, "media", "projects", pid, "timeline.json")
    t = json.load(open(tpath, encoding="utf-8"))
    tr, st = t["tracks"], t.get("style") or {}
    cv = t.get("canvas") or {}
    W, H, fps = int(cv.get("width", 1080)), int(cv.get("height", 1920)), int(cv.get("fps", 30))
    u = min(W, H) / 1080
    vis = sorted(tr.get("visuals") or [], key=lambda c: c["start"])
    bad = ["%s (%s)" % (c.get("id"), c.get("kind")) for c in vis if c.get("kind") in ("graphic", "scene")]
    if bad:
        sys.exit("HyperFrames phase 1 cannot draw these clips yet: %s. Use the Remotion renderer for this project." % ", ".join(bad))
    if not vis:
        sys.exit("This project has no visual clips.")
    total = max([t.get("duration") or 0] + [c["end"] for c in vis])
    out = os.path.join(ROOT, "job", "hf")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    A, comp, notes = Assets(pid, out), Comp(), []

    cycle = [x for x in st.get("transitions") or [] if x]
    default_tr = st.get("transition") or {"type": "fade", "duration": 0.35}

    def transition(i):
        c = vis[i]
        if c.get("transition"):
            tt = c["transition"]
        elif i and cycle:
            tt = {"type": cycle[i % len(cycle)], "duration": default_tr.get("duration", 0.35)}
        else:
            tt = default_tr if i else {"type": "fade", "duration": 0.35}
        kind = tt.get("type", "fade")
        return kind, 0 if kind == "cut" else max(0.05, tt.get("duration", 0.35))

    for i, c in enumerate(vis):
        kind, d = transition(i)
        lead = d if i else 0
        start = max(0, c["start"] - lead)
        end = min(total, vis[i + 1]["start"] + 2 / fps) if i + 1 < len(vis) else total
        dur = max(1 / fps, end - start)
        wrap = "v%d" % i
        src = c.get("src")
        is_video = c.get("kind") in ("ai_video", "stock") or (c.get("kind") == "upload" and str(src).lower().endswith(VIDEO_EXT))
        if c.get("kind") == "color" or not src:
            comp.clip(wrap + "c", start, dur, '<div id="%s" class="full" style="background:%s"></div>' % (wrap, html.escape(c.get("color") or "#15151d")), i + 1)
        elif is_video:
            rel = A.add(src)
            if not rel:
                sys.exit("Missing video for %s: %s" % (c.get("id"), src))
            fitted = "assets/v%d_fit.mp4" % i
            clip_len = float(c.get("duration") or 0) - float(c.get("trim") or 0)
            slow = min(1 / 0.6, max(1.0, dur / clip_len)) if c.get("kind") == "ai_video" and clip_len > 0.2 else 1.0
            pre = [] if c.get("kind") == "ai_video" else ["-stream_loop", "-1"]
            ffmpeg(*pre, "-ss", str(c.get("trim") or 0), "-i", os.path.join(out, rel),
                   "-vf", "setpts=%.4f*PTS,fps=%d,tpad=stop_mode=clone:stop_duration=%.2f" % (slow, fps, dur),
                   "-t", "%.3f" % dur, "-an", "-c:v", "libx264", "-crf", "17", "-g", str(fps), "-pix_fmt", "yuv420p", os.path.join(out, fitted))
            comp.body.append('<div id="%s" class="full" style="z-index:%d"><video id="%sm" class="clip fill" src="%s" muted playsinline data-start="%s" data-duration="%s" data-track-index="%d"></video></div>'
                             % (wrap, i + 1, wrap, fitted, r3(start), r3(dur), comp.lane()))
        else:
            rel = A.add(src)
            if not rel:
                sys.exit("Missing picture for %s: %s (was 'project.py pull' run?)" % (c.get("id"), src))
            w, h = c.get("w"), c.get("h")
            fit = c.get("fit") or "auto"
            if fit == "auto":
                fit = "blur-fill" if w and h and abs(math.log((w / h) / (W / H))) > 0.28 else "cover"
            pos = ""
            if c.get("focus"):
                pos = ' style="object-position:%d%% %d%%"' % (c["focus"]["x"] * 100, c["focus"]["y"] * 100)
            cut = A.add(c["cutout"]) if c.get("cutout") and fit == "cover" and not c.get("focus") else None
            layers = ""
            if fit != "cover":
                layers += '<img class="fill blurbg" src="%s" alt="">' % rel
                notes.append("%s: picture shape does not match the video, shown with a blurred fill" % c.get("id"))
            layers += '<img id="%sbg" class="fill" src="%s" alt=""%s%s>' % (wrap, rel, pos, ' data-contain="1"' if fit != "cover" else "")
            if cut:
                layers += '<img id="%sfg" class="fill" src="%s" alt="">' % (wrap, cut)
            comp.clip(wrap + "c", start, dur, '<div id="%s" class="full">%s</div>' % (wrap, layers), i + 1)
            cam = cam_for(c, i, st.get("motion"))
            base = 1.07 if fit == "cover" else 1.0
            steps = 12
            for ident, k in (("bg", 0.55 if cut else 1.0), ("fg", 1.15)):
                if ident == "fg" and not cut:
                    continue
                frames = []
                for n in range(steps + 1):
                    x, y, z = pose(cam, n / steps)
                    if fit != "cover":
                        x = y = 0
                    frames.append({"xPercent": r3(x * k * 100), "yPercent": r3(y * k * 100), "scale": round(base * (1 + (z - 1) * k), 4)})
                for n in range(steps):
                    comp.fromTo("#%s%s" % (wrap, ident), frames[n], dict(frames[n + 1], duration=r3(dur / steps), ease="none"), start + dur * n / steps)
                comp.set("#%s%s" % (wrap, ident), frames[0], 0)
        if kind != "cut" and d:
            comp.set("#" + wrap, {"opacity": 1}, 0)
            enter(comp, "#" + wrap, kind, start, d, W)

    z = len(vis) + 10

    # ---------- captions ----------
    cap = tr.get("captions") or {}
    cst = dict(st.get("caption") or {}, **(cap.get("style") or {}))
    preset = cst.get("preset") or "bold-pop"
    mode = captions
    if mode == "auto":
        mode = "subtitle" if preset in ("none", "subtitle", "clean") else "bold"
        if preset == "none":
            mode = "off"
    words = cap.get("words") or []
    if mode != "off" and cap.get("enabled") is not False and words:
        wide = W / H >= 1.25
        size = (cst.get("size") or ((44 if wide else 50) if mode == "subtitle" else (76 if wide else 92))) * u
        per = cst.get("words_per_group") or (9 if mode == "subtitle" else 3)
        max_chars = max(8, int(W * 0.88 / (size * 0.62) * (2 if per > 4 else 1.6)))
        groups = group_words(words, per, max_chars)
        place = "bottom:%dpx" % (W * 0.1 if W < H else H * 0.09) if mode == "subtitle" else "top:%d%%" % (74 if wide else 62)
        if cst.get("position") == "top":
            place = "top:%d%%" % (8 if wide else 16)
        accent = st.get("accent") or "#FFD43B"
        for n, g in enumerate(groups):
            s = max(0, g[0]["start"] - 0.05)
            e = groups[n + 1][0]["start"] - 0.05 if n + 1 < len(groups) else g[-1]["end"] + 0.6
            e = min(total, e, g[-1]["end"] + 0.6)
            if e - s <= 0.02:
                continue
            spans = " ".join('<span id="w%d_%d">%s</span>' % (n, j, html.escape(w["word"] if mode == "subtitle" else w["word"].rstrip(".,;:"))) for j, w in enumerate(g))
            comp.clip("cap%d" % n, s, e - s, '<div class="cap" style="%s"><div id="cap%din" class="%s" style="font-size:%dpx">%s</div></div>' % (place, n, mode, size, spans), z)
            comp.fromTo("#cap%din" % n, {"opacity": 0, "y": 18 * u}, {"opacity": 1, "y": 0, "duration": r3(min(0.18, e - s)), "ease": "power2.out"}, s)
            if mode == "bold":
                for j, w in enumerate(g):
                    comp.set("#w%d_%d" % (n, j), {"color": accent}, max(s, w["start"]))
                    comp.set("#w%d_%d" % (n, j), {"color": "#ffffff"}, max(s, w["end"]))

    # ---------- titles and text layers ----------
    texts = []
    overlays = tr.get("overlays")
    if overlays is None and (st.get("title") or {}).get("show") is not False and t.get("title"):
        overlays = [{"kind": "title", "start": 0, "end": (st.get("title") or {}).get("duration", 3), "text": t["title"]}]
    for o in overlays or []:
        if o.get("kind") in ("title", "text", "lower-third", "chapter") and o.get("text"):
            y = {"top": 0.11, "middle": 0.45, "bottom": 0.72}.get(o.get("position") if isinstance(o.get("position"), str) else "", 0.11)
            texts.append((o["start"], o["end"], o["text"], y, "center", 76))
        else:
            notes.append("overlay not ported: %s" % o.get("kind"))
    layers = tr.get("layers") or []
    for ly in layers:
        if ly.get("kind") == "keyed-clip":
            notes.append("motion layer not ported: keyed-clip")
    layer_html = ""
    if layers:
        props = {k: v for k, v in {"layers": layers, "accent": st.get("accent") or "#FFD43B", "pid": pid, "palette": st.get("palette"),
                                   "font": st.get("font"), "grade": st.get("grade"), "theme": st.get("theme")}.items() if v is not None}
        layer_html = layer_script(layers, A, out, {"width": W, "height": H, "fps": fps, "props": props}, total)
        comp.tw.append('tl.to({p:0},{p:1,duration:%s,ease:"none",onUpdate:()=>window.__hfLayers(tl.time())},0);' % r3(total))
    font = (st.get("title") or {}).get("font") or st.get("font") or "Inter"
    for n, (s, e, text, y, align, size) in enumerate(texts):
        e = min(e, total)
        if e - s <= 0.1:
            continue
        comp.clip("tx%d" % n, s, e - s, '<div class="txt" style="top:%.1f%%;text-align:%s"><div id="tx%din" style="font-size:%dpx">%s</div></div>'
                  % (y * 100, align, n, size * u, html.escape(str(text))), z + 1)
        fade = min(0.45, (e - s) / 3)
        comp.fromTo("#tx%din" % n, {"opacity": 0, "scale": 0.92}, {"opacity": 1, "scale": 1, "duration": r3(fade), "ease": "power4.out"}, s)
        comp.fromTo("#tx%din" % n, {"opacity": 1}, {"opacity": 0, "duration": r3(fade), "ease": "power2.in"}, e - fade)

    # ---------- audio ----------
    by_id = {c.get("id"): c for c in vis}
    n_audio = 0

    def audio(rel, start, dur, vol, fin=0, fout=0):
        nonlocal n_audio
        n_audio += 1
        extra = (' data-fade-in="%s"' % r3(fin) if fin else "") + (' data-fade-out="%s"' % r3(fout) if fout else "")
        length = ' data-duration="%s"' % r3(dur) if dur else ""
        comp.body.append('<audio id="au%d" src="%s" data-start="%s"%s data-track-index="%d" data-volume="%s"%s></audio>'
                         % (n_audio, rel, r3(start), length, comp.lane(), r3(vol), extra))

    for group in ("voice", "music"):
        for a in tr.get(group) or []:
            rel = A.add(a["src"]) if a.get("src") else None
            s = a.get("start") or 0
            e = min(total, a.get("end") or total)
            if not rel:
                if group == "voice":
                    sys.exit("Missing voice file: %s" % a.get("src"))
                notes.append("music file missing: %s" % a.get("src"))
                continue
            if e <= s:
                continue
            fitted = "assets/%s%d.wav" % (group, n_audio)
            pre = ["-stream_loop", "-1"] if a.get("loop") else []
            ffmpeg(*pre, "-ss", str(a.get("trim") or 0), "-i", os.path.join(out, rel), "-t", "%.3f" % (e - s), "-ar", "48000", "-ac", "2", os.path.join(out, fitted))
            real = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", os.path.join(out, fitted)]).strip())
            audio(fitted, s, min(real, e - s), a.get("volume", 1), a.get("fade_in", 0), a.get("fade_out", 1 if group == "music" else 0))
    for x in tr.get("sfx") or []:
        anchor = by_id.get(x.get("anchor"))
        at = anchor["start"] + x.get("offset", 0) if anchor else x.get("at", -1)
        if not 0 <= at < total:
            continue
        rel = A.add(x["src"])
        if not rel:
            notes.append("sound effect missing: %s" % x["src"])
            continue
        real = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", os.path.join(out, rel)]).strip())
        audio(rel, at, min(real, total - at), x.get("volume", 0.3))

    if strict:
        lost = [n for n in notes if n.startswith(("overlay not ported", "motion layer not ported"))]
        gfx = st.get("gfx") or {}
        if gfx and not gfx.get("off"):
            lost.append("style.gfx effects not ported")
        if lost:
            sys.exit("HyperFrames would drop features, handing over to Remotion: " + "; ".join(lost))

    families = sorted({font, st.get("font") or "Inter", cst.get("font") or "Inter", "Inter", "Montserrat"})
    css_font = lambda f: re.sub(r"[^A-Za-z0-9 ]", "", str(f))
    links = "".join('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=%s%s&display=block">'
                    % (css_font(f).replace(" ", "+"), ":wght@" + WEIGHTS[css_font(f)] if css_font(f) in WEIGHTS else "") for f in families)
    cap_font = css_font(cst.get("font") or "Inter") if (cst.get("preset") not in (None, "none")) else "Inter"
    doc = """<!doctype html>
<html><head><meta charset="utf-8">%(links)s
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{width:%(W)dpx;height:%(H)dpx;overflow:hidden;background:#0b0b0f}
#stage{position:relative;width:%(W)dpx;height:%(H)dpx;overflow:hidden;background:#0b0b0f}
.clip.full,.full,div.clip{position:absolute;inset:0;overflow:hidden}
.fill{position:absolute;inset:0;width:100%%;height:100%%;object-fit:cover;filter:contrast(1.03) saturate(0.97)}
.fill[data-contain]{object-fit:contain}
.blurbg{filter:blur(%(blur)dpx) brightness(0.65);transform:scale(1.2)}
#shade{position:absolute;inset:0;pointer-events:none;background:radial-gradient(ellipse 100%% 85%% at 50%% 48%%,transparent 70%%,rgba(0,0,0,0.22) 100%%)}
.cap{position:absolute;left:6%%;right:6%%;display:flex;justify-content:center;text-align:center;font-family:'%(capfont)s',sans-serif;color:#fff}
.cap span{display:inline-block;margin:0 .13em}
.subtitle{font-weight:600;line-height:1.3;background:rgba(0,0,0,0.58);padding:.25em .45em;border-radius:.25em}
.bold{font-family:'Montserrat',sans-serif;font-weight:900;line-height:1.12;text-transform:uppercase;-webkit-text-stroke:.04em #000;paint-order:stroke fill;text-shadow:0 .06em .2em rgba(0,0,0,.8)}
.txt{position:absolute;left:6%%;right:6%%;font-family:'%(font)s',serif;font-weight:800;color:#fff;text-shadow:0 .05em .25em rgba(0,0,0,.75)}
</style></head>
<body>
<div id="stage" data-composition-id="studio" data-start="0" data-width="%(W)d" data-height="%(H)d" data-duration="%(total)s" data-fps="%(fps)d">
%(body)s
<div id="layers" style="position:absolute;inset:0;pointer-events:none;z-index:%(layerz)d"></div>
<div id="shade" style="z-index:%(shade)d"></div>
</div>
<script src="%(gsap)s"></script>
%(layerjs)s
<script>
const tl = gsap.timeline({ paused: true });
%(tweens)s
window.__timelines = window.__timelines || {};
window.__timelines["studio"] = tl;
</script>
</body></html>
""" % {"links": links, "W": W, "H": H, "blur": 40 * u, "capfont": cap_font, "font": css_font(font), "total": r3(total), "fps": fps,
       "body": "\n".join(comp.body), "shade": z - 1, "layerz": z - 5, "layerjs": layer_html, "gsap": GSAP, "tweens": "\n".join(comp.tw)}
    open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(doc)
    open(os.path.join(out, "report.txt"), "w").write("\n".join(notes))
    print("built %s: %dx%d, %.1fs, %d scenes, %d audio tracks" % (out, W, H, total, len(vis), n_audio))
    for n in notes:
        print(" note:", n)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("project_id")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--captions", default="auto", choices=["auto", "subtitle", "bold", "off"])
    a = ap.parse_args()
    if not re.match(r"^[A-Za-z0-9_-]+$", a.project_id):
        sys.exit("Bad project id.")
    build(a.project_id, a.captions, a.strict)
