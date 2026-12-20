"""Animated backgrounds (1280x720 RGB) and colour themes for the finance scenes.

Every background is a function  fn(t, th) -> PIL.Image  registered with @background("name").
To add a new style: write the function, decorate it, and (optionally) add the name to AUTO_ORDER. Nothing else to change.
"""
import math, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1280, 720
MONO = str(Path(__file__).parent / 'fonts' / 'DejaVuSansMono-Bold.ttf')

# ink/dim = text colours, good/warn/bad = highlight colours the scenes use, bg/bg2 = background colours, accent = the theme's signature colour
THEMES = {
    'classic': dict(bg=(5, 5, 5), bg2=(5, 5, 5), ink=(242, 242, 242), dim=(156, 156, 156), good=(35, 224, 78), warn=(251, 188, 5), bad=(255, 59, 48), accent=(251, 188, 5)),
    'navy':    dict(bg=(7, 14, 30), bg2=(18, 48, 98), ink=(238, 243, 251), dim=(150, 166, 192), good=(64, 222, 140), warn=(255, 201, 60), bad=(255, 96, 96), accent=(255, 201, 60)),
    'teal':    dict(bg=(4, 22, 26), bg2=(10, 74, 82), ink=(236, 248, 248), dim=(140, 176, 180), good=(94, 234, 160), warn=(255, 196, 66), bad=(255, 100, 90), accent=(94, 234, 212)),
    'plum':    dict(bg=(18, 9, 32), bg2=(66, 26, 98), ink=(247, 240, 252), dim=(176, 154, 196), good=(120, 232, 170), warn=(255, 190, 90), bad=(255, 110, 130), accent=(255, 148, 206)),
    'ember':   dict(bg=(26, 11, 7), bg2=(92, 36, 14), ink=(252, 244, 236), dim=(194, 160, 140), good=(150, 230, 120), warn=(255, 176, 60), bad=(255, 92, 80), accent=(255, 150, 60)),
    'forest':  dict(bg=(5, 22, 13), bg2=(16, 74, 42), ink=(238, 250, 242), dim=(146, 184, 160), good=(190, 238, 90), warn=(255, 205, 80), bad=(255, 104, 92), accent=(190, 238, 90)),
    'slate':   dict(bg=(14, 17, 22), bg2=(48, 58, 74), ink=(240, 244, 249), dim=(150, 162, 180), good=(96, 214, 160), warn=(255, 200, 80), bad=(255, 100, 100), accent=(120, 190, 255)),
}
BACKGROUNDS = {}
AUTO_ORDER = ['gradient', 'grid', 'bokeh', 'skyline', 'waves', 'halftone', 'coins', 'ticker', 'blueprint', 'rays']

def background(name):
    def deco(fn): BACKGROUNDS[name] = fn; return fn
    return deco

def mix(a, b, k): return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))
_cache = {}
def cached(key, make):
    if key not in _cache: _cache[key] = make()
    return _cache[key]

_YY, _XX = np.mgrid[0:H, 0:W].astype(np.float32)
def _radial(th):
    """Static base: bg2 glow in the upper middle fading to bg at the edges."""
    def make():
        r = np.sqrt(((_XX - W * .5) / (W * .75)) ** 2 + ((_YY - H * .35) / (H * .95)) ** 2)
        k = np.clip(1 - r, 0, 1)[..., None] ** 1.6
        a = np.array(th['bg'], np.float32); b = np.array(th['bg2'], np.float32)
        return np.clip(a + (b - a) * k * .8, 0, 255).astype(np.uint8)
    return cached(('radial', th['name']), make)
def _vignette():
    def make():
        r = np.sqrt(((_XX - W / 2) / (W * .62)) ** 2 + ((_YY - H / 2) / (H * .62)) ** 2)
        return np.clip(1.25 - r * .55, .45, 1)[..., None].astype(np.float32)
    return cached('vig', make)
def _base(th): return Image.fromarray(_radial(th))
def _scrim():
    return cached('scrim', lambda: np.clip(1 - .38 * np.clip((_YY - H * .70) / (H * .30), 0, 1), .62, 1)[..., None].astype(np.float32))
def _finish(im, th):
    a = np.asarray(im, np.float32) * _vignette() * _scrim()
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
def _blur_sprite(r, col, alpha, blur):
    def make():
        s = int(r * 2 + blur * 4); im = Image.new('RGBA', (s, s), col + (0,)); d = ImageDraw.Draw(im)
        d.ellipse([blur * 2, blur * 2, s - blur * 2, s - blur * 2], fill=col + (int(255 * alpha),))
        return im.filter(ImageFilter.GaussianBlur(blur))
    return cached(('spr', int(r), col, round(alpha, 2), int(blur)), make)

@background('gradient')
def _gradient(t, th):
    """Soft colour blobs drifting slowly: a calm, premium base."""
    w, h = 160, 90; ys, xs = np.mgrid[0:h, 0:w].astype(np.float32); xs /= w; ys /= h; f = np.zeros((h, w), np.float32)
    for k in range(3):
        cx = .5 + .38 * math.sin(t * .23 + k * 2.1); cy = .5 + .3 * math.cos(t * .19 + k * 1.7)
        f += np.exp(-(((xs - cx) * 1.5) ** 2 + (ys - cy) ** 2) / (.06 + .02 * k))
    f = np.clip(f, 0, 1)[..., None]; a = np.array(th['bg'], np.float32); b = np.array(th['bg2'], np.float32); c = np.array(th['accent'], np.float32)
    arr = a + (b - a) * f + (c - a) * .06 * np.clip(f - .6, 0, 1) * 2.5
    return _finish(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), th)

@background('grid')
def _grid(t, th):
    """Slowly scrolling grid on a soft glow."""
    im = _base(th); d = ImageDraw.Draw(im); gc = tuple(int(v) for v in mix(th['bg2'], th['ink'], .10)); off = (t * 16) % 64
    for gx in range(-64, W + 64, 64): d.line([(gx - off * .5, 0), (gx - off * .5, H)], fill=gc, width=1)
    for gy in range(-64, H + 64, 64): d.line([(0, gy + off), (W, gy + off)], fill=gc, width=1)
    return _finish(im, th)

@background('bokeh')
def _bokeh(t, th):
    """Out-of-focus lights floating upward."""
    im = _base(th).convert('RGBA'); rng = random.Random(7)
    for k in range(16):
        r = rng.uniform(26, 90); x0 = rng.uniform(0, W); y0 = rng.uniform(0, H + 200); sp = rng.uniform(6, 22); ph = rng.uniform(0, 6.28)
        col = tuple(int(v) for v in (th['accent'] if k % 3 == 0 else mix(th['bg2'], th['ink'], .35)))
        spr = _blur_sprite(r, col, .22 if k % 3 == 0 else .16, r * .28); x = x0 + 30 * math.sin(t * .35 + ph); y = (y0 - t * sp) % (H + 2 * r + 100) - r
        im.alpha_composite(spr, (int(x - spr.width / 2) if -spr.width < x < W else 0, int(y - spr.height / 2))) if 0 <= int(y - spr.height / 2) < H - 2 and 0 <= int(x - spr.width / 2) < W - spr.width else None
    return _finish(im.convert('RGB'), th)

@background('skyline')
def _skyline(t, th):
    """Three layers of city silhouettes drifting at different speeds under a glowing horizon."""
    def layer(seed, hmin, hmax, col, win):
        im = Image.new('RGBA', (W * 2, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); rng = random.Random(seed); x = 0
        blds = []
        while x < W: w = rng.randint(70, 150); blds.append((x, w, rng.randint(hmin, hmax))); x += w + rng.randint(0, 14)
        for rep in (0, W):
            for x, w, hh in blds:
                d.rectangle([x + rep, H - hh, x + rep + w, H], fill=col + (255,))
                if win:
                    for wy in range(H - hh + 14, H - 10, 22):
                        for wx in range(x + 10, x + w - 12, 20):
                            if rng.random() < .22: d.rectangle([wx + rep, wy, wx + rep + 8, wy + 11], fill=win + (140,))
        return im
    far = cached(('sky_far', th['name']), lambda: layer(1, 110, 230, tuple(int(v) for v in mix(th['bg'], th['bg2'], .55)), None))
    mid = cached(('sky_mid', th['name']), lambda: layer(2, 90, 190, tuple(int(v) for v in mix(th['bg'], th['bg2'], .25)), tuple(int(v) for v in th['accent'])))
    near = cached(('sky_near', th['name']), lambda: layer(3, 60, 140, tuple(int(v) for v in mix(th['bg'], (0, 0, 0), .35)), tuple(int(v) for v in th['accent'])))
    arr = np.zeros((H, W, 3), np.float32); k = np.clip((_YY - H * .25) / (H * .75), 0, 1)[..., None] ** 1.5
    arr += np.array(th['bg'], np.float32) + (np.array(th['bg2'], np.float32) - np.array(th['bg'], np.float32)) * k * .9
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert('RGBA')
    for lay, sp in ((far, 5), (mid, 11), (near, 20)):
        o = int((t * sp) % W); im.alpha_composite(lay.crop((o, 0, o + W, H)))
    return _finish(im.convert('RGB'), th)

@background('waves')
def _waves(t, th):
    """Smooth translucent bands flowing like an area chart."""
    w, h = 640, 360; ov = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for k, (amp, sp, yb, al) in enumerate(((46, .5, .72, 70), (34, .8, .8, 90), (24, 1.2, .88, 120))):
        col = tuple(int(v) for v in mix(th['bg2'], th['accent'], .25 + .22 * k)) + (al,)
        pts = [(x, h * yb + amp * math.sin(x * .014 + t * sp + k * 2) + amp * .45 * math.sin(x * .031 - t * sp * .7 + k)) for x in range(0, w + 8, 8)]
        d.polygon(pts + [(w, h), (0, h)], fill=col)
    im = _base(th).convert('RGBA'); im.alpha_composite(ov.resize((W, H), Image.BICUBIC)); return _finish(im.convert('RGB'), th)

@background('halftone')
def _halftone(t, th):
    """Grid of dots that swell and shrink in a travelling wave."""
    im = _base(th); d = ImageDraw.Draw(im); col = tuple(int(v) for v in mix(th['bg2'], th['accent'], .30)); cell = 24
    for gy in range(0, H // cell + 1):
        for gx in range(0, W // cell + 1):
            k = .5 + .5 * math.sin(gx * .22 + gy * .14 - t * 1.1); r = 1 + 6.5 * k * k * (.35 + .65 * gy / (H / cell))
            x, y = gx * cell + cell / 2, gy * cell + cell / 2; d.ellipse([x - r, y - r, x + r, y + r], fill=col)
    return _finish(Image.blend(_base(th), im, .5), th)

def _coin(w, th):
    def make():
        s = 96; big = Image.new('RGBA', (s * 2, s * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(big)
        gold, dark = (255, 205, 70), (196, 140, 24)
        d.ellipse([4, 4, s * 2 - 4, s * 2 - 4], fill=dark + (255,)); d.ellipse([14, 14, s * 2 - 14, s * 2 - 14], fill=gold + (255,))
        d.ellipse([34, 34, s * 2 - 34, s * 2 - 34], outline=dark + (255,), width=6)
        d.text((s, s), '$', font=ImageFont.truetype(MONO, 96), fill=dark + (255,), anchor='mm')
        return big
    key = ('coin_full', th['name']); full = cached(key, make)
    def squeeze(): return full.resize((max(6, int(full.width * w)), full.height), Image.LANCZOS)
    return cached(('coin', th['name'], int(w * 12)), squeeze)

@background('coins')
def _coins(t, th):
    """Faint spinning coins falling at different depths."""
    im = _base(th).convert('RGBA'); rng = random.Random(11)
    for k in range(15):
        depth = rng.uniform(.25, 1.0); x0 = rng.uniform(0, W); y0 = rng.uniform(0, H); sp = 30 + 70 * depth; spin = rng.uniform(.8, 2.0); ph = rng.uniform(0, 6.28)
        size = int(34 + 64 * depth); wfac = .15 + .85 * abs(math.cos(t * spin + ph)); c = _coin(round(wfac * 12) / 12, th)
        c = c.resize((max(4, int(size * c.width / c.height)), size), Image.BILINEAR); a = c.split()[3].point(lambda v: int(v * (.10 + .24 * depth))); c.putalpha(a)
        x = (x0 + 24 * math.sin(t * .4 + ph)) % W; y = (y0 + t * sp) % (H + 2 * size) - size
        if 0 <= x - c.width / 2 < W - c.width and 0 <= y - size / 2 < H - size: im.alpha_composite(c, (int(x - c.width / 2), int(y - size / 2)))
    return _finish(im.convert('RGB'), th)

@background('ticker')
def _ticker(t, th):
    """Rows of market-style arrows and numbers sliding past, very faint (decoration only, not real data)."""
    f = cached('tickfont', lambda: ImageFont.truetype(MONO, 26)); im = _base(th).convert('RGBA'); rng = random.Random(5)
    for row in range(7):
        def make(row=row):
            r = random.Random(row); s = '   '.join(('\u25b2' if r.random() < .55 else '\u25bc') + f' {r.uniform(.05, 3.2):.2f}%' for _ in range(14)) + '   '
            tw = int(f.getlength(s)); img = Image.new('RGBA', (tw * 2, 40), (0, 0, 0, 0)); dd = ImageDraw.Draw(img)
            for rep in (0, tw): dd.text((rep, 4), s, font=f, fill=tuple(int(v) for v in th['ink']) + (34,))
            return img, tw
        img, tw = cached(('tick', th['name'], row), make); o = int((t * (24 + 9 * row) * (1 if row % 2 else -1)) % tw)
        im.alpha_composite(img.crop((o, 0, o + W, 40)), (0, 40 + row * 98))
    return _finish(im.convert('RGB'), th)

@background('blueprint')
def _blueprint(t, th):
    """Fine drafting grid with slowly turning compass circles."""
    base = tuple(int(v) for v in mix(th['bg'], th['bg2'], .55)); im = Image.new('RGB', (W, H), base); d = ImageDraw.Draw(im)
    minor, major = tuple(int(v) for v in mix(base, th['ink'], .07)), tuple(int(v) for v in mix(base, th['ink'], .16))
    for gx in range(0, W, 32): d.line([(gx, 0), (gx, H)], fill=major if gx % 160 == 0 else minor, width=1)
    for gy in range(0, H, 32): d.line([(0, gy), (W, gy)], fill=major if gy % 160 == 0 else minor, width=1)
    cx, cy = 930, 330
    for r in (90, 150, 220): d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=major, width=1)
    for k in range(36):
        a = math.radians(k * 10 + t * 6); r0, r1 = 220, 232 if k % 3 else 244; d.line([(cx + r0 * math.cos(a), cy + r0 * math.sin(a)), (cx + r1 * math.cos(a), cy + r1 * math.sin(a))], fill=major, width=1)
    return _finish(im, th)

@background('rays')
def _rays(t, th):
    """Soft light rays turning slowly behind the content."""
    w, h = 160, 90; ys, xs = np.mgrid[0:h, 0:w].astype(np.float32); dx, dy = xs - w * .5, ys - h * .35; ang = np.arctan2(dy, dx); rad = np.sqrt(dx ** 2 + dy ** 2) / (w * .6)
    k = np.clip(np.cos(7 * (ang - t * .12)), 0, 1) ** 3 * np.clip(1.15 - rad, 0, 1); a = np.array(th['bg'], np.float32); b = np.array(th['bg2'], np.float32); c = np.array(th['accent'], np.float32)
    arr = a + (b - a) * np.clip(1 - rad * .8, 0, 1)[..., None] * .7 + (c - a) * .07 * k[..., None]
    return _finish(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), th)

def theme(name):
    th = dict(THEMES.get(name) or THEMES['classic']); th['name'] = name if name in THEMES else 'classic'; return th

def render(name, t, theme_name='navy'):
    """RGB image of background `name` at time t (seconds) in the given colour theme."""
    th = theme(theme_name); return BACKGROUNDS.get(name, BACKGROUNDS['gradient'])(t, th)

def pick_auto(i, prev=None):
    """Deterministic variety: cycle through AUTO_ORDER, never the same as the previous scene."""
    name = AUTO_ORDER[(i * 3) % len(AUTO_ORDER)]
    return AUTO_ORDER[(AUTO_ORDER.index(name) + 1) % len(AUTO_ORDER)] if name == prev else name
