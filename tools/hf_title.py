"""HyperFrames port of the Remotion 'title' graphic (story/graphics.tsx: Title, GraphicBackdrop, Canvas)
and of studio/layout.ts graphicFit. Marker: step-hf-title. Off unless STUDIO_HF_TITLE=on.
Only the title type, and only when the graphic draws its own backdrop (no shared backdrop)."""
import html, math, os, re

G_TOP, G_BOT, G_W = 300, 1090, 1080
_F = {"tall": (0.156, 0.568), "portrait": (0.12, 0.64), "square": (0.1, 0.66), "wide": (0.04, 0.7)}
SFX_STAMP = "library/sfx/clips/stamp-hit.mp3"
SHADOW = "0 4px 18px rgba(0,0,0,0.55)"


def enabled():
    return os.getenv("STUDIO_HF_TITLE", "off").strip().lower() in ("on", "1", "true")


def _shape(w, h):
    a = w / h
    return "tall" if a < 0.7 else "portrait" if a < 0.9 else "square" if a < 1.25 else "wide"


def graphic_fit(w, h):
    top, bot = _F[_shape(w, h)]
    gy, gh = h * top, h * (bot - top)
    zh = G_BOT - G_TOP
    s = min(w / G_W, gh / zh)
    return {"scale": s, "left": (w - G_W * s) / 2, "top": gy + (gh - zh * s) / 2 - G_TOP * s}


def spring(frame, fps, damping=10.0, stiffness=100.0, mass=1.0):
    """Remotion's spring from 0 to 1 (closed form of its per-frame stepping)."""
    if frame <= 0:
        return 0.0
    t = frame / fps
    z = damping / (2 * math.sqrt(stiffness * mass))
    w0 = math.sqrt(stiffness / mass)
    if z < 1:
        w1 = w0 * math.sqrt(1 - z * z)
        return 1 - math.exp(-z * w0 * t) * (math.cos(w1 * t) + (z * w0 / w1) * math.sin(w1 * t))
    if z == 1:
        return 1 - math.exp(-w0 * t) * (1 + w0 * t)
    w2 = w0 * math.sqrt(z * z - 1)
    return 1 - math.exp(-z * w0 * t) * (math.cosh(w2 * t) + (z * w0 / w2) * math.sinh(w2 * t))


def supports(c, st):
    if not enabled():
        return False
    g = c.get("graphic")
    if c.get("kind") != "graphic" or not isinstance(g, dict) or g.get("type") != "title":
        return False
    if not str(g.get("text") or "").split():
        return False
    bd = (st or {}).get("backdrop")
    return not (bd and bd != "none")


def _r3(x):
    return round(float(x), 3)


def add(comp, c, i, start, dur, W, H, fps, accent, near_rel, sfx_on=True):
    """Adds the clip and its tweens to comp. Returns [(time, sound file, volume)] for the stamp sounds."""
    g = c["graphic"]
    words = str(g["text"]).split()[:6]
    n = len(words)
    L = max(0.2, float(c["end"]) - float(c["start"]))
    step = min(0.28, (L * 0.5) / n) * fps
    size = min(190, int(1180 // max(5, max(len(w) for w in words))))
    fit = graphic_fit(W, H)
    f0 = int(round(float(c["start"]) * fps))
    t0 = f0 / fps
    acc = accent if re.match(r"^#[0-9a-fA-F]{6}$", accent or "") else (accent or "#FFD43B")
    glow = acc + "33" if re.match(r"^#[0-9a-fA-F]{6}$", acc) else acc
    wstyle = ("font-family:'Montserrat',sans-serif;font-weight:900;font-size:%dpx;letter-spacing:-0.5px;line-height:0.98;"
              "text-transform:uppercase;text-shadow:%s;opacity:0;color:" % (size, SHADOW))
    wd = "".join('<div id="gw%d_%d" style="%s%s">%s</div>' % (i, k, wstyle, acc if k == n - 1 else "#ffffff", html.escape(w))
                 for k, w in enumerate(words))
    sub = ""
    if g.get("sub"):
        sub = ('<div id="gs%d" style="font-family:\'Montserrat\',sans-serif;font-weight:700;font-size:46px;letter-spacing:-0.5px;'
               'line-height:1.1;color:rgba(255,255,255,0.85);text-shadow:%s;margin-top:30px;text-align:center;padding:0 100px;'
               'opacity:0">%s</div>' % (i, SHADOW, html.escape(str(g["sub"]))))
    img = ""
    if near_rel:
        img = ('<img id="gi%d" src="%s" alt="" style="position:absolute;inset:0;width:100%%;height:100%%;object-fit:cover;'
               'opacity:0.32;filter:blur(38px) saturate(1.2);display:block">' % (i, near_rel))
    grid = ("linear-gradient(rgba(255,255,255,0.04) 1px,transparent 1px),"
            "linear-gradient(90deg,rgba(255,255,255,0.04) 1px,transparent 1px)")
    bd = ('<div id="gb%d" style="position:absolute;inset:0;background:#07080c;opacity:0;overflow:hidden">%s'
          '<div id="gg%d" style="position:absolute;inset:0;background:radial-gradient(ellipse 80%% 45%% at 50%% 38%%,%s 0%%,transparent 70%%)"></div>'
          '<div id="gr%d" style="position:absolute;inset:0;background-image:%s;background-size:90px 90px;background-position:0 0;opacity:0.6"></div>'
          '<div style="position:absolute;inset:0;background:radial-gradient(ellipse 110%% 85%% at 50%% 45%%,transparent 45%%,rgba(0,0,0,0.75) 100%%)"></div></div>'
          % (i, img, i, glow, i, grid))
    cv = ('<div style="position:absolute;left:%.2fpx;top:%.2fpx;width:1080px;height:1920px;transform:scale(%.5f);transform-origin:0 0">'
          '<div style="position:absolute;left:0;top:300px;width:1080px;height:790px;display:flex;flex-direction:column;'
          'align-items:center;justify-content:center">%s%s</div></div>' % (fit["left"], fit["top"], fit["scale"], wd, sub))
    comp.clip("v%dc" % i, start, dur, '<div id="v%d" class="full">%s%s</div>' % (i, bd, cv), i + 1)

    comp.fromTo("#gb%d" % i, {"opacity": 0}, {"opacity": 1, "duration": 0.35, "ease": "none"}, t0)
    if near_rel:
        comp.set("#gi%d" % i, {"scale": 1.25}, 0)
        comp.fromTo("#gi%d" % i, {"scale": 1.25}, {"scale": 1.31, "duration": _r3(L), "ease": "none"}, t0)
    comp.fromTo("#gg%d" % i, {"y": 0}, {"y": _r3(0.06 * H), "duration": _r3(L), "ease": "none"}, t0)
    comp.fromTo("#gr%d" % i, {"backgroundPosition": "0px 0px"}, {"backgroundPosition": "0px -90px", "duration": _r3(L), "ease": "none"}, t0)

    win = int(1.3 * fps)
    for k in range(n):
        sel = "#gw%d_%d" % (i, k)
        comp.set(sel, {"opacity": 0, "scale": 1.6, "y": -20}, 0)
        first = f0 + int(math.floor(k * step))
        prev = None
        for nfr in range(first, first + win + 2):
            s = spring(nfr - f0 - k * step, fps, 11, 200)
            vals = {"opacity": round(min(1.0, s * 1.5), 4), "scale": round(1.6 - 0.6 * s, 4), "y": round(-20 * (1 - s), 3)}
            if prev is not None:
                comp.fromTo(sel, prev[1], dict(vals, duration=_r3(1 / fps), ease="none"), prev[0] / fps)
            prev = (nfr, vals)
    if sub:
        sel = "#gs%d" % i
        comp.set(sel, {"opacity": 0, "y": 20}, 0)
        base = n * step + 4
        first = f0 + int(math.floor(base))
        prev = None
        for nfr in range(first, first + int(1.0 * fps) + 2):
            s = spring(nfr - f0 - base, fps, 16)
            vals = {"opacity": round(min(1.0, s), 4), "y": round(20 * (1 - s), 3)}
            if prev is not None:
                comp.fromTo(sel, prev[1], dict(vals, duration=_r3(1 / fps), ease="none"), prev[0] / fps)
            prev = (nfr, vals)
    if not sfx_on:
        return []
    return [((f0 + int(round(k * step))) / fps, SFX_STAMP, 0.16) for k in range(n)]
