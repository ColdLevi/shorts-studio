"""Clean, modern explainer scenes (smooth vector look, no pixel art): stat, versus, growth, steps.
They draw at 2x and downsample like the sketch scenes, on any animated background and colour theme."""
import math
from PIL import Image, ImageDraw
from . import explainer as ex
from .explainer import F, text, clamp, ease_out_back, ease_io, lerp, S, W, H, ARCH, MONO, HAND

def ease_out(p): return 1 - (1 - p) ** 3

def num(v, prefix='', suffix='', dec=None):
    a = abs(v)
    if a >= 1e9: body = f'{a / 1e9:.1f}B'
    elif a >= 1e6: body = f'{a / 1e6:.1f}M'
    else:
        if dec is None: dec = 0 if a >= 100 or abs(a - round(a)) < 1e-9 else (1 if a >= 10 else 2)
        body = f'{a:,.{dec}f}'
    return ('-' if v < 0 else '') + prefix + body + suffix

def _dimmed(a=.35): return tuple(int(v) for v in ex.bgs.mix(ex.BG, ex.INK, a))
def _rr(d, x0, y0, x1, y1, r, fill=None, outline=None, w=0):
    d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=int(r * S), fill=fill, outline=outline, width=int(w * S))
def _title(d, t, s, y=44):
    pp = clamp(t / .45)
    if pp > 0 and s: text(d, 84, y, s, F(ARCH, 46), ex.INK, clamp(ease_out_back(pp) * 2.5))
def _out(im): return im.resize((W, H), Image.LANCZOS)

# ---------------------------------------------------------------- stat: one big number counting up
def stat(t, tg, p):
    im = ex.base(tg, p.get('bg')); d = ImageDraw.Draw(im)
    text(d, 90, 74, p['label'].upper(), F(MONO, 26), ex.DIM, clamp(t / .4))
    k = ease_out(clamp((t - .3) / 2.6)); v = p['from'] + (p['to'] - p['from']) * k; pop = ease_out_back(clamp((t - .2) / .55))
    s = num(v, p['prefix'], p['suffix'], p['decimals']); final = num(p['to'], p['prefix'], p['suffix'], p['decimals'])
    size = min(200, 1020 / (.64 * max(4, len(final)))) * max(.5, pop)
    text(d, 640, 175 + (1 - pop) * 30, s, F(ARCH, size), ex.GREEN, clamp(pop * 2.5), anchor='ma')
    bx0, bx1, by = 240, 1040, 430
    _rr(d, bx0, by, bx1, by + 10, 5, fill=lerp(_dimmed(.18), clamp(t / .5)))
    if k > 0: _rr(d, bx0, by, bx0 + (bx1 - bx0) * k, by + 10, 5, fill=ex.GREEN)
    if t > 2.6: text(d, 640, 470, p['note'], F(HAND, 34), ex.INK, clamp((t - 2.6) / .5), anchor='ma')
    if p['from'] > 0 and p['to'] > p['from'] * 1.05 and t > 3.4:
        q = ease_out_back(clamp((t - 3.4) / .5)); mult = p['to'] / p['from']
        text(d, 640, 535 - (1 - q) * 20, f'\u00d7{mult:.1f}' if mult < 100 else f'\u00d7{mult:,.0f}', F(ARCH, 70 * max(.4, q)), ex.ACC, clamp(q * 2.5), anchor='ma')
    return _out(im)

# ---------------------------------------------------------------- versus: two bars and the gap between them
def versus(t, tg, p):
    im = ex.base(tg, p.get('bg')); d = ImageDraw.Draw(im); _title(d, t, p['title'])
    L, R = p['left'], p['right']; mx = max(L['value'], R['value'], 1e-9); by, maxh = 500, 270; pre, suf = p['prefix'], p['suffix']
    d.line([(150 * S, by * S), (1130 * S, by * S)], fill=lerp(ex.DIM, clamp(t / .5) * .6), width=2 * S)
    tops = []
    for item, cx, st in ((L, 420, .8), (R, 860, 1.5)):
        col = ex.GREEN if item['value'] >= mx else _dimmed(.62)      # the bigger result is the highlighted one
        g = ease_out(clamp((t - st) / 1.3)); h = maxh * item['value'] / mx * g; tops.append(by - maxh * item['value'] / mx)
        if g > 0:
            _rr(d, cx - 110, by - h, cx + 110, by, 16, fill=lerp(col, clamp(g * 3)))
            text(d, cx, by - h - 66, num(item['value'] * g, pre, suf), F(ARCH, 54), col if col == ex.GREEN else ex.INK, clamp(g * 3), anchor='ma')
        a = clamp((t - st) / .5)
        text(d, cx, by + 18, item['label'], F(ARCH, 30), ex.INK, a, anchor='ma'); text(d, cx, by + 62, item['sub'], F(MONO, 20), ex.DIM, a, anchor='ma')
    if t > 3.4:
        a = clamp((t - 3.4) / .5); x = 1010; y0, y1 = sorted(tops)
        d.line([(x * S, y0 * S), (x * S, y1 * S)], fill=lerp(ex.ACC, a), width=4 * S)
        for y in (y0, y1): d.line([((x - 14) * S, y * S), ((x + 14) * S, y * S)], fill=lerp(ex.ACC, a), width=4 * S)
        text(d, x + 28, (y0 + y1) / 2 - 38, 'GAP', F(MONO, 20), ex.DIM, a); text(d, x + 28, (y0 + y1) / 2 - 12, num(abs(R['value'] - L['value']), pre, suf), F(ARCH, 44), ex.ACC, a)
    if p['note'] and t > .7: text(d, 86, 108, p['note'], F(HAND, 28), ex.DIM, clamp((t - .7) / .5))
    return _out(im)

# ---------------------------------------------------------------- growth: compound vs plain interest, drawn as a chart
def growth(t, tg, p):
    im = ex.base(tg, p.get('bg')); d = ImageDraw.Draw(im); _title(d, t, p['title'])
    amount, r, years = p['amount'], p['rate'] / 100, p['years']; comp = lambda y: amount * (1 + r) ** y; plain = lambda y: amount * (1 + r * y)
    top = comp(years); X0, X1, Y0, Y1 = 150, 1040, 190, 560
    px = lambda y: X0 + (X1 - X0) * y / years; py = lambda v: Y1 - (Y1 - Y0) * v / top
    q = ease_io(clamp((t - .8) / 6.4)); cur = years * q; a0 = clamp(t / .5)
    for k in range(1, 5): d.line([(X0 * S, py(top * k / 4) * S), (X1 * S, py(top * k / 4) * S)], fill=lerp(_dimmed(.16), a0), width=S)
    d.line([(X0 * S, Y1 * S), (X1 * S, Y1 * S)], fill=lerp(ex.DIM, a0 * .7), width=2 * S)
    for k in range(5):
        y = years * k / 4
        if y <= cur + 1e-9: text(d, px(y), Y1 + 14, f'YR {round(y)}', F(MONO, 19), ex.DIM, 1, anchor='ma')
    if cur > 0:
        n = max(2, int(150 * q)); ys = [cur * i / n for i in range(n + 1)]
        for i in range(0, n + 1, 1):
            x = px(ys[i]); d.line([(x * S, py(comp(ys[i])) * S), (x * S, (Y1 - 2) * S)], fill=lerp(ex.GREEN, .10), width=int(max(2, (X1 - X0) / n + 1) * S))
        d.line([(px(y) * S, py(plain(y)) * S) for y in ys], fill=lerp(ex.DIM, .9), width=4 * S, joint='curve')
        d.line([(px(y) * S, py(comp(y)) * S) for y in ys], fill=ex.GREEN, width=6 * S, joint='curve')
        hx, hy = px(cur), py(comp(cur)); rr = 11 * S
        d.ellipse([hx * S - rr, hy * S - rr, hx * S + rr, hy * S + rr], fill=ex.INK, outline=ex.GREEN, width=4 * S)
        if q < 1: text(d, max(hx - 18, 330), hy - 66, num(comp(cur), '$'), F(ARCH, 40), ex.GREEN, 1, anchor='ra')
    for i, (lab, col) in enumerate((('Compound interest', ex.GREEN), ('Plain interest', ex.DIM))):
        if t > .6 + i * .15:
            a = clamp((t - .6 - i * .15) / .3); x, y = 110, 128 + i * 34
            d.ellipse([(x - 9) * S, (y - 9) * S, (x + 9) * S, (y + 9) * S], fill=lerp(col, a)); text(d, x + 22, y - 14, lab, F(MONO, 22), ex.INK, a)
    if q >= 1:
        a = clamp((t - 7.4) / .5); ey_c, ey_p = py(comp(years)), py(plain(years))
        if a > 0:
            text(d, X1 + 22, ey_c - 24, num(comp(years), '$'), F(ARCH, 40), ex.GREEN, a); text(d, X1 + 22, ey_p - 20, num(plain(years), '$'), F(ARCH, 34), ex.DIM, a)
        b = clamp((t - 8.3) / .5)
        if b > 0:
            xb = X1 + 14; d.line([(xb * S, ey_c * S), (xb * S, ey_p * S)], fill=lerp(ex.ACC, b), width=4 * S)
            text(d, X1 + 22, (ey_c + ey_p) / 2 - 16, '+' + num(comp(years) - plain(years), '$'), F(ARCH, 34), ex.ACC, b)
    return _out(im)

# ---------------------------------------------------------------- steps: a numbered path with cards
def steps(t, tg, p):
    im = ex.base(tg, p.get('bg')); d = ImageDraw.Draw(im); _title(d, t, p['title'])
    st = p['steps']; n = len(st); x0, x1, ly = 200, 1080, 290; xs = [x0 + (x1 - x0) * i / max(1, n - 1) for i in range(n)]; cw = min(300, (x1 - x0) / max(1, n - 1) - 26 if n > 1 else 300)
    prog = ease_io(clamp((t - .6) / (1.4 * n)))
    d.line([(x0 * S, ly * S), (x1 * S, ly * S)], fill=lerp(_dimmed(.2), clamp(t / .6)), width=4 * S)
    if prog > 0: d.line([(x0 * S, ly * S), ((x0 + (x1 - x0) * prog) * S, ly * S)], fill=ex.GREEN, width=6 * S)
    for i, s in enumerate(st):
        at = 1.0 + i * 1.4; pp = clamp((t - at) / .5)
        if pp <= 0: continue
        sc = ease_out_back(pp); x = xs[i]; rr = 38 * sc
        d.ellipse([(x - rr) * S, (ly - rr) * S, (x + rr) * S, (ly + rr) * S], fill=ex.GREEN)
        text(d, x, ly - 24 * sc, str(i + 1), F(ARCH, 40 * max(.3, sc)), ex.BG, 1, anchor='ma')
        cy = 372 + (1 - clamp(sc)) * 24; _rr(d, x - cw / 2, cy, x + cw / 2, cy + 170, 18, fill=lerp(ex.PANEL, clamp(sc * 2.5)), outline=lerp(ex.INK, clamp(sc * 2.5) * .8), w=3)
        la = clamp((t - at - .3) / .3)
        if la > 0: text(d, x, cy + 38, s['title'], F(ARCH, 32), ex.INK, la, anchor='ma'); text(d, x, cy + 100, s['sub'], F(MONO, 19), ex.DIM, la, anchor='ma')
    if p['takeaway'] and t > 1.0 + n * 1.4 + .4:
        a = clamp((t - 1.0 - n * 1.4 - .4) / .5); text(d, 640, 556, p['takeaway'], F(ARCH, 40), ex.GREEN, a, anchor='ma')
    return _out(im)
