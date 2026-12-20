"""Sketch-style explainer scenes (full-res, dark canvas, hand-drawn arrows, motion background)."""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FONTS = Path(__file__).parent / 'fonts'
ARCH = str(FONTS / 'ArchivoBlack-Regular.ttf')
MONO = str(FONTS / 'DejaVuSansMono-Bold.ttf')
HAND = str(FONTS / 'DejaVuSans-Oblique.ttf')
from . import backgrounds as bgs
W, H, S = 1280, 720, 2
BG, INK, DIM = (5, 5, 5), (242, 242, 242), (156, 156, 156)
GREEN, RED, YEL = (35, 224, 78), (255, 59, 48), (251, 188, 5)
PANEL, HL, ACC = (16, 20, 18), (10, 70, 28), (251, 188, 5)   # card fill, highlight-box fill, theme accent
THEME = 'classic'

def set_theme(name):
    """Switch the colour theme used by every scene (call once per video)."""
    global BG, INK, DIM, GREEN, RED, YEL, PANEL, HL, ACC, THEME, _COL
    th = bgs.theme(name); THEME = th['name']
    BG, INK, DIM, GREEN, RED, YEL, ACC = th['bg'], th['ink'], th['dim'], th['good'], th['bad'], th['warn'], th['accent']
    if THEME == 'classic': PANEL, HL = (16, 20, 18), (10, 70, 28)
    else: PANEL = tuple(int(v) for v in bgs.mix(th['bg'], th['bg2'], .55)); HL = tuple(int(v) for v in bgs.mix(th['bg'], th['good'], .22))
    _COL = {'yellow': YEL, 'green': GREEN, 'white': INK, 'red': RED}

_f = {}
def F(path, size):
    k = (path, int(size*S))
    if k not in _f: _f[k] = ImageFont.truetype(path, int(size*S))
    return _f[k]
def clamp(x, a=0, b=1): return max(a, min(b, x))
def lerp(c, a): return tuple(int(BG[i] + (c[i]-BG[i])*clamp(a)) for i in range(3))
def ease_out_back(p):
    c1 = 1.70158; c3 = c1 + 1
    return 1 + c3*(p-1)**3 + c1*(p-1)**2
def ease_io(p): return 4*p**3 if p < .5 else 1 - (-2*p+2)**3/2
def text(d, x, y, s, font, col, a=1, anchor='la'):
    d.text((x*S, y*S), s, font=font, fill=lerp(col, a), anchor=anchor)

def _wobble(x0, y0, x1, y1, p, seed):
    n = max(2, int(math.hypot(x1-x0, y1-y0)/10)); dx, dy = x1-x0, y1-y0
    L = math.hypot(dx, dy); nx, ny = -dy/L, dx/L; pts = []
    for i in range(n+1):
        t = i/n
        if t > p: break
        o = 1.6*math.sin(t*9+seed) + .8*math.sin(t*23+seed*2)
        pts.append(((x0+dx*t+nx*o)*S, (y0+dy*t+ny*o)*S))
    o = 1.6*math.sin(p*9+seed) + .8*math.sin(p*23+seed*2)
    pts.append(((x0+dx*p+nx*o)*S, (y0+dy*p+ny*o)*S))
    return pts

def arrow(d, x0, y0, x1, y1, t, start, dur, col, seed=1, width=2.5):
    p = ease_io(clamp((t-start)/dur))
    if p <= 0: return
    pts = _wobble(x0, y0, x1, y1, p, seed)
    d.line(pts, fill=col, width=int(width*S), joint='curve')
    if p > .05:
        ex, ey = pts[-1]; ang = math.atan2(y1-y0, x1-x0)
        if p >= 1:
            a = 11*S
            d.polygon([(ex, ey), (ex-a*math.cos(ang-.45), ey-a*math.sin(ang-.45)), (ex-a*math.cos(ang+.45), ey-a*math.sin(ang+.45))], fill=col)
        else:
            r = 3*S; d.ellipse([ex-r, ey-r, ex+r, ey+r], fill=GREEN)

def _noise(i): return (math.sin(i*127.1)*43758.5453) % 1.0

def base(tg, bg=None):
    """Background for a scene: a named animated background in the current theme, or (classic) the dark candlestick canvas."""
    if bg and bg != 'classic' and THEME != 'classic':
        return bgs.render(bg, tg, THEME).resize((W*S, H*S), Image.BICUBIC)
    return _classic_base(tg)

def _classic_base(tg):
    """Dark canvas with a drifting grid, scrolling candlesticks, a flowing line and a vignette."""
    im = Image.new('RGB', (W*S, H*S), BG); d = ImageDraw.Draw(im)
    gc = (16, 22, 20); off = (tg*14) % 80
    for gx in range(-80, W+80, 80): d.line([((gx-off)*S, 0), ((gx-off)*S, H*S)], fill=gc, width=S)
    for gy in range(0, H, 80): d.line([(0, gy*S), (W*S, gy*S)], fill=gc, width=S)
    cw, gap = 14, 26; shift = tg*30; first = int(shift//gap) - 1
    for k in range(first, first + int(W/gap) + 3):
        o = 430 + 70*math.sin(k*.21) + 40*math.sin(k*.53+1); c = o + (_noise(k)-.5)*46
        hi = max(o, c) + _noise(k+9)*18; lo = min(o, c) - _noise(k+4)*18; x = k*gap - shift + 40
        col = (14, 48, 28) if c < o else (52, 16, 14); mid = x + cw/2
        d.line([(mid*S, lo*S), (mid*S, hi*S)], fill=col, width=S)
        d.rectangle([x*S, min(o, c)*S, (x+cw)*S, max(o, c)*S + S], fill=col)
    pts = [(x*S, (520 + 40*math.sin((x+tg*60)*.011) + 22*math.sin((x+tg*95)*.027+2))*S) for x in range(0, W+10, 8)]
    d.line(pts, fill=(22, 90, 84), width=int(2*S), joint='curve')
    ov = Image.new('L', (W*S//8, H*S//8), 0); od = ImageDraw.Draw(ov)
    for r in range(40): od.rectangle([r*2, r*2, W*S//8-r*2, H*S//8-r*2], outline=int(150*(1 - r/40)**2))
    ov = ov.resize((W*S, H*S)).point(lambda v: 255-min(255, v))
    return Image.composite(im, Image.new('RGB', im.size, BG), ov)

def _vault(d, x, y, w, h, a, label):
    d.rounded_rectangle([x*S, y*S, (x+w)*S, (y+h)*S], radius=18*S, fill=lerp(PANEL, a), outline=lerp(INK, a), width=3*S)
    cx, cy = x+w/2, y+h/2
    d.ellipse([(cx-48)*S, (cy-48)*S, (cx+48)*S, (cy+48)*S], outline=lerp(GREEN, a), width=4*S)
    d.ellipse([(cx-10)*S, (cy-10)*S, (cx+10)*S, (cy+10)*S], fill=lerp(GREEN, a))
    for k in range(8):
        ang = k*math.pi/4
        d.line([((cx+30*math.cos(ang))*S, (cy+30*math.sin(ang))*S), ((cx+44*math.cos(ang))*S, (cy+44*math.sin(ang))*S)], fill=lerp(GREEN, a), width=3*S)
    text(d, cx, y+h+14, label, F(MONO, 18), DIM, a, anchor='ma')

def hook(t, tg, p):
    im = base(tg, p.get('bg')); d = ImageDraw.Draw(im)
    pp = clamp(t/.5)
    if pp > 0:
        s = ease_out_back(pp); text(d, 84, 140+(1-s)*20, p['big_text'], F(ARCH, 140*max(.3, s)), GREEN, clamp(s*2.5))
    text(d, 90, 320, p['sub_text'], F(MONO, 24), DIM, clamp((t-.8)/.4))
    arrow(d, 560, 250, 760, 270, t, 1.4, .8, INK, seed=3)
    a = clamp((t-1.8)/.4)
    if a > 0: _vault(d, 800, 150, 300, 220, a, p['node_label'])
    if t > 2.4:
        text(d, 1040, 105+math.sin(t*3)*5, 'Z z z', F(HAND, 44), DIM, clamp((t-2.4)/.4), anchor='ma')
        text(d, 950, 430, p['doubt'], F(MONO, 20), DIM, clamp((t-2.8)/.4), anchor='ma')
    if t > 4.2:
        q = clamp((t-4.2)/.25); sh = int(6*(1-q)*(1 if int(t*30) % 2 else -1))
        d.rounded_rectangle([(190+sh)*S, 440*S, (1090+sh)*S, 540*S], radius=12*S, outline=lerp(RED, q), width=6*S, fill=lerp((60, 8, 6), q))
        text(d, 640+sh, 455, p['stamp'], F(ARCH, 66), RED, q, anchor='ma')
    return im.resize((W, H), Image.LANCZOS)

def _node(d, x, y, w, h, title, sub, t, st):
    pp = clamp((t-st)/.5)
    if pp <= 0: return
    s = ease_out_back(pp); cx, cy = x+w/2, y+h/2; ww, hh = w*s, h*s
    d.rounded_rectangle([(cx-ww/2)*S, (cy-hh/2)*S, (cx+ww/2)*S, (cy+hh/2)*S], radius=int(14*S*s), fill=lerp(PANEL, clamp(s*2.5)), outline=lerp(INK, clamp(s*2.5)), width=3*S)
    la = clamp((t-st-.3)/.25)
    if la > 0:
        text(d, cx, y+26, title, F(ARCH, 34), INK, la, anchor='ma'); text(d, cx, y+86, sub, F(MONO, 16), DIM, la, anchor='ma')

_COL = {'yellow': YEL, 'green': GREEN, 'white': INK, 'red': RED}
def flow(t, tg, p):
    im = base(tg, p.get('bg')); d = ImageDraw.Draw(im)
    pp = clamp(t/.45)
    if pp > 0: text(d, 84, 40, p['title'], F(ARCH, 54), INK, clamp(ease_out_back(pp)*2.5))
    text(d, 86, 112, p['subtitle'], F(MONO, 18), DIM, clamp((t-.4)/.3))
    NY, NH, NW = 190, 130, 240; xs = (100, 520, 940)
    for i, n in enumerate(p['nodes']): _node(d, xs[i], NY, NW, NH, n['title'], n['sub'], t, .6+.4*i)
    arrow(d, 346, 235, 514, 235, t, 2.0, .6, INK, seed=2); text(d, 430, 195, p['top_labels'][0], F(HAND, 20), INK, clamp((t-2.5)/.25), anchor='ma')
    arrow(d, 766, 235, 934, 235, t, 2.6, .6, INK, seed=3); text(d, 850, 195, p['top_labels'][1], F(HAND, 20), INK, clamp((t-3.1)/.25), anchor='ma')
    b0, b1 = p['bottom_labels']; c0, c1 = _COL[b0['color']], _COL[b1['color']]
    arrow(d, 514, 290, 346, 290, t, 3.2, .6, c0, seed=4); text(d, 430, 300, b0['text'], F(HAND, 22), c0, clamp((t-3.7)/.25), anchor='ma')
    arrow(d, 934, 290, 766, 290, t, 3.8, .6, c1, seed=5); text(d, 850, 300, b1['text'], F(HAND, 22), c1, clamp((t-4.3)/.25), anchor='ma')
    if t > 5.0:
        a = clamp((t-5.0)/.4)
        d.rounded_rectangle([300*S, 388*S, 980*S, 466*S], radius=10*S, fill=lerp(HL, a))
        text(d, 640, 392, p['highlight'], F(ARCH, 64), GREEN, a, anchor='ma')
    if t > 6.5: text(d, 640, 492, p['aphorism'], F(ARCH, 34), INK, clamp((t-6.5)/.4), anchor='ma')
    if t > 7.2: text(d, 640, 548, p['footnote'], F(MONO, 15), DIM, clamp((t-7.2)/.4), anchor='ma')
    return im.resize((W, H), Image.LANCZOS)

def endcard(t, tg, p):
    im = base(tg, p.get('bg')); d = ImageDraw.Draw(im)
    s = ease_out_back(clamp(t/.5))
    text(d, 640, 150, p['big'], F(ARCH, min(120, 1100/(.8*max(1, len(p['big']))))*max(.3, s)), YEL, clamp(s*2.5), anchor='ma')
    text(d, 640, 300, p['line'], F(ARCH, 46), INK, clamp((t-.5)/.4), anchor='ma')
    if int(t*3) % 2 == 0 and t > 1.0: text(d, 640, 420, p['cta'], F(MONO, 28), GREEN, 1, anchor='ma')
    return im.resize((W, H), Image.LANCZOS)
