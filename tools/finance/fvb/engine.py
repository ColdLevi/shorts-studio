"""Spec (JSON) -> mp4. Templates: explainer_hook, stat, versus, growth, steps, explainer_flow, endcard (clean) + retro_bank, retro_compound (pixel-art, optional)."""
import shutil, subprocess
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from . import explainer as ex, backgrounds as bgs, scenes2 as sc2, facts
from .retro import RetroBank, RetroCompound, fmt, pct

OW, OH = 1280, 720
DURATIONS = {'explainer_hook': 6.0, 'retro_bank': 14.0, 'explainer_flow': 9.5, 'endcard': 3.5, 'retro_compound': 12.0,
             'stat': 6.0, 'versus': 8.0, 'growth': 10.0, 'steps': 9.0}
STYLE = {'explainer_hook': 'sketch', 'explainer_flow': 'sketch', 'endcard': 'sketch', 'retro_bank': 'retro', 'retro_compound': 'retro',
         'stat': 'sketch', 'versus': 'sketch', 'growth': 'sketch', 'steps': 'sketch'}
MAX_SEGMENTS, MAX_SECONDS = 8, 75.0
FADE = .3   # crossfade between neighbouring non-pixel scenes
BL = [2, 4, 8, 16, 32, 64]

class SpecError(ValueError): pass

def _s(v, n, default=''):
    v = (default if v is None else str(v)).strip()
    if len(v) <= n: return v
    cut = v[:n]
    if v[n] != ' ' and ' ' in cut and cut.rfind(' ') >= n * .6: cut = cut[:cut.rfind(' ')]   # never cut a word in half
    return cut.rstrip(' ,;:-')
def _num(v, lo, hi, default):
    try: x = float(v)
    except (TypeError, ValueError): return default
    return max(lo, min(hi, x))

def _caps(raw, dur, defaults):
    caps = raw if isinstance(raw, list) and raw else defaults
    out = []
    for c in caps[:6]:
        if isinstance(c, (list, tuple)) and len(c) == 3: c = {'t0': c[0], 't1': c[1], 'text': c[2]}   # already-normalised form, so normalising twice is safe
        if not isinstance(c, dict): continue
        t0, t1 = _num(c.get('t0'), 0, dur, 0), _num(c.get('t1'), 0, dur, dur)
        txt = _s(c.get('text'), 70)
        if txt and t1 > t0: out.append((t0, t1, txt))
    return out

def normalize_spec(spec):
    """Validate + clamp everything an LLM (or a user) can send. Raises SpecError on structural problems."""
    if not isinstance(spec, dict) or not isinstance(spec.get('segments'), list) or not spec['segments']:
        raise SpecError("spec needs a non-empty 'segments' list")
    try: spec = facts.resolve(spec)     # {final}, {fv:5000,8,30} ... become exact numbers
    except ValueError as e: raise SpecError(str(e))
    segs = spec['segments'][:MAX_SEGMENTS]; out = []
    for i, sg in enumerate(segs):
        if not isinstance(sg, dict) or sg.get('type') not in DURATIONS:
            raise SpecError(f"segment {i}: type must be one of {sorted(DURATIONS)}")
        t = sg['type']; dur = DURATIONS[t]; n = {'type': t, 'dur': dur}
        if t == 'explainer_hook':
            n.update(big_text=_s(sg.get('big_text'), 7, '$1,000'), sub_text=_s(sg.get('sub_text'), 40, 'you deposit it'),
                     node_label=_s(sg.get('node_label'), 20, 'BANK VAULT'), doubt=_s(sg.get('doubt'), 30, 'just sitting there?'),
                     stamp=_s(sg.get('stamp'), 18, "IT DOESN'T SIT."))
            default_caps = []
        elif t == 'retro_bank':
            amount = _num(sg.get('amount'), 1, 1e7, 1000); loan = _num(sg.get('loan_rate'), .1, 99, 7)
            save = min(_num(sg.get('save_rate'), 0, 99, 1), loan)
            n.update(amount=amount, loan_rate=loan, save_rate=save, stage_label=_s(sg.get('stage_label'), 18, 'STAGE 2: THE BANK'),
                     slam=_s(sg.get('slam'), 12, 'THE BIG BANK'), borrower=_s(sg.get('borrower'), 9, 'BORROWER'))
            default_caps = [dict(t0=.2, t1=3.2, text='Meet the bank.'), dict(t0=3.2, t1=6.0, text=f'Your {fmt(amount)} goes in.'),
                            dict(t0=6.0, t1=10.0, text=f'Then the bank lends it out at {pct(loan)}.'), dict(t0=10.0, t1=14.0, text=f'And pays you {pct(save)}.')]
        elif t == 'retro_compound':
            amount = _num(sg.get('amount'), 1, 1e7, 1000); rate = _num(sg.get('rate'), .1, 50, 7); years = int(_num(sg.get('years'), 2, 60, 30))
            n.update(amount=amount, rate=rate, years=years, stage_label=_s(sg.get('stage_label'), 18, 'STAGE 3: TIME'), slam=_s(sg.get('slam'), 12, 'COMPOUNDING'))
            r_ = rate/100; fin, simp = amount*(1+r_)**years, amount*(1+r_*years)
            default_caps = [dict(t0=.2, t1=2.0, text=f'Start with {fmt(amount)} at {pct(rate)} a year.'), dict(t0=2.0, t1=6.0, text='Each year, interest earns interest too.'),
                            dict(t0=6.0, t1=10.0, text='Gold is compounding. Gray is plain interest.'), dict(t0=10.0, t1=12.0, text=f'{years} years: ${fin:,.0f} vs ${simp:,.0f}.')]
        elif t == 'explainer_flow':
            nodes = sg.get('nodes') if isinstance(sg.get('nodes'), list) else []
            nodes = [{'title': _s((nodes[k] if k < len(nodes) and isinstance(nodes[k], dict) else {}).get('title'), 8, d_[0]),
                      'sub': _s((nodes[k] if k < len(nodes) and isinstance(nodes[k], dict) else {}).get('sub'), 16, d_[1])}
                     for k, d_ in enumerate((('YOU', 'saver'), ('BANK', 'middleman'), ('BORROWER', 'needs a loan')))]
            top = sg.get('top_labels') if isinstance(sg.get('top_labels'), list) else []
            top = [_s(top[k] if k < len(top) else None, 15, d_) for k, d_ in enumerate(('deposit $1,000', 'loan $1,000'))]
            bot = sg.get('bottom_labels') if isinstance(sg.get('bottom_labels'), list) else []
            bl = []
            for k, d_ in enumerate((('1% = $10 / yr', 'yellow'), ('7% = $70 / yr', 'green'))):
                b = bot[k] if k < len(bot) and isinstance(bot[k], dict) else {}
                col = b.get('color') if b.get('color') in ('yellow', 'green', 'white', 'red') else d_[1]
                bl.append({'text': _s(b.get('text'), 16, d_[0]), 'color': col})
            n.update(title=_s(sg.get('title'), 18, 'THE SPREAD'), subtitle=_s(sg.get('subtitle'), 48, 'how the bank makes its money'),
                     nodes=nodes, top_labels=top, bottom_labels=bl, highlight=_s(sg.get('highlight'), 15, 'BANK KEEPS $60'),
                     aphorism=_s(sg.get('aphorism'), 50, "Your deposit is the bank's inventory."),
                     footnote=_s(sg.get('footnote'), 70, 'illustrative rates. real rates vary; costs and defaults ignored.'))
            default_caps = []
        elif t == 'stat':
            to = _num(sg.get('to'), -1e12, 1e12, 7612); fr = _num(sg.get('from'), -1e12, 1e12, 0); pre, suf = _s(sg.get('prefix'), 4, '$'), _s(sg.get('suffix'), 6, '')
            n.update(label=_s(sg.get('label'), 40, 'after 30 years'), to=to, **{'from': fr}, prefix=pre, suffix=suf, note=_s(sg.get('note'), 60, ''),
                     decimals=(int(_num(sg.get('decimals'), 0, 4, 0)) if sg.get('decimals') is not None else None))
            default_caps = [dict(t0=.3, t1=4.0, text=_s(f"{n['label']}: {sc2.num(to, pre, suf)}", 70))]
        elif t == 'versus':
            def side(k, dl):
                x = sg.get(k) if isinstance(sg.get(k), dict) else {}
                return {'label': _s(x.get('label'), 16, dl), 'value': _num(x.get('value'), 0, 1e12, 1), 'sub': _s(x.get('sub'), 24, '')}
            L, R = side('left', 'YOU'), side('right', 'THE BANK'); pre = _s(sg.get('prefix'), 4, ''); suf = _s(sg.get('suffix'), 6, '') if sg.get('suffix') is not None else ('' if pre else '%')   # '$' amounts get no '%'
            n.update(title=_s(sg.get('title'), 28, 'THE GAP'), left=L, right=R, prefix=pre, suffix=suf, note=_s(sg.get('note'), 60, ''))
            default_caps = [dict(t0=.5, t1=4.5, text=_s(f"{L['label']} {sc2.num(L['value'], pre, suf)}, {R['label']} {sc2.num(R['value'], pre, suf)}.", 70))]
        elif t == 'growth':
            amount = _num(sg.get('amount'), 1, 1e7, 1000); rate = _num(sg.get('rate'), .1, 50, 7); years = int(_num(sg.get('years'), 2, 60, 30)); r_ = rate / 100
            n.update(amount=amount, rate=rate, years=years, title=_s(sg.get('title'), 34, f'{fmt(amount)} at {pct(rate)} a year'))
            default_caps = [dict(t0=.5, t1=7.0, text=f'Interest earns interest, so growth speeds up over time.'), dict(t0=7.4, t1=10.0, text=_s(f"{years} years: ${amount * (1 + r_) ** years:,.0f} vs ${amount * (1 + r_ * years):,.0f}.", 70))]
        elif t == 'steps':
            raw = sg.get('steps') if isinstance(sg.get('steps'), list) else []; sts = []
            for k, x in enumerate(raw[:4]):
                x = x if isinstance(x, dict) else {}; sts.append({'title': _s(x.get('title'), 14, f'STEP {k + 1}'), 'sub': _s(x.get('sub'), 26, '')})
            while len(sts) < 2: sts.append({'title': f'STEP {len(sts) + 1}', 'sub': ''})
            n.update(title=_s(sg.get('title'), 28, 'HOW IT WORKS'), steps=sts, takeaway=_s(sg.get('takeaway'), 40, ''))
            default_caps = [dict(t0=.5, t1=8.0, text=_s('. '.join(x['title'].capitalize() for x in sts) + '.', 70))]
        else:
            n.update(big=_s(sg.get('big'), 14, 'PART 2'), line=_s(sg.get('line'), 30, 'WHAT NEXT?'), cta=_s(sg.get('cta'), 30, 'SAVE THIS  +  FOLLOW'))
            default_caps = []
        n['captions'] = _caps(sg.get('captions'), dur, default_caps)
        n['bg'] = _s(sg.get('bg'), 14, 'auto').lower() if STYLE[t] != 'retro' else ''
        out.append(n)
    if sum(s['dur'] for s in out) > MAX_SECONDS: raise SpecError('video too long')
    theme = spec.get('theme') if spec.get('theme') in bgs.THEMES else 'classic'; prev = None
    for i, n in enumerate(out):
        if STYLE[n['type']] == 'retro': continue
        if theme == 'classic': n['bg'] = 'classic'
        elif n['bg'] not in bgs.BACKGROUNDS: n['bg'] = bgs.pick_auto(i, prev)
        prev = n['bg']
    return {'title': _s(spec.get('title'), 80, 'video'), 'theme': theme, 'segments': out}

def clamp01(x): return max(0.0, min(1.0, x))

def _pixelate(im, b):
    return im if b <= 1 else im.resize((OW//b, OH//b), Image.BOX).resize((OW, OH), Image.NEAREST)

_CAPF = ImageFont.truetype(ex.MONO, 32)
def _wrap(words, maxw):
    lines, w = [[]], 0
    for wd in words:
        ww = _CAPF.getlength(wd + ' ')
        if w + ww > maxw and lines[-1]: lines.append([]); w = 0
        lines[-1].append(wd); w += ww
    return lines

def _caption(im, caps, local, y=600):
    """Word-by-word captions: spoken words white, current word on a yellow box, coming words grey."""
    for a, b, s in caps:
        if not (a <= local < b): continue
        words = s.split()
        if not words: continue
        d = ImageDraw.Draw(im); wts = [len(w) + 1 for w in words]; tot = sum(wts); p = (local - a) / max(.01, b - a)
        act, acc = len(words) - 1, 0
        for i, wt in enumerate(wts):
            if p < (acc + wt) / tot: act = i; break
            acc += wt
        lines = _wrap(words, OW - 100); lh = 52; y0 = y - (len(lines) - 1) * lh // 2; idx = 0
        for li, ln in enumerate(lines):
            tw = sum(_CAPF.getlength(w + ' ') for w in ln) - _CAPF.getlength(' '); x = (OW - tw) / 2; y = y0 + li * lh
            for w in ln:
                wl = _CAPF.getlength(w)
                if idx == act:
                    d.rounded_rectangle([x - 9, y - 27, x + wl + 9, y + 27], 9, fill=(255, 204, 0)); d.text((x, y), w, font=_CAPF, fill=(0, 0, 0), anchor='lm')
                else:
                    d.text((x, y), w, font=_CAPF, fill=(255, 255, 255) if idx < act else (185, 185, 185), anchor='lm', stroke_width=5, stroke_fill=(0, 0, 0))
                x += _CAPF.getlength(w + ' '); idx += 1
    return im

def _ffmpeg():
    p = shutil.which('ffmpeg')
    if p: return p
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as e:
        raise RuntimeError('ffmpeg not found: install ffmpeg or `pip install imageio-ffmpeg`') from e

def render_spec(spec, out_path, fps=24, progress=None, crf=20):
    """Render a spec to out_path (mp4). `progress(frac)` is called ~once per second of video."""
    spec = normalize_spec(spec); segs = spec['segments']; ex.set_theme(spec['theme'])
    starts, t = [], 0.0
    for s in segs: starts.append(t); t += s['dur']
    total = t
    retros = {i: (RetroBank if s['type'] == 'retro_bank' else RetroCompound)(s) for i, s in enumerate(segs) if s['type'] in ('retro_bank', 'retro_compound')}

    def seg_frame(i, local, tg):
        s = segs[i]; ty = s['type']
        if ty in ('retro_bank', 'retro_compound'): im = retros[i].frame(local)
        elif ty == 'explainer_hook': im = ex.hook(local, tg, s)
        elif ty == 'explainer_flow': im = ex.flow(local, tg, s)
        elif ty in ('stat', 'versus', 'growth', 'steps'): im = getattr(sc2, ty)(local, tg, s)
        else: im = ex.endcard(local, tg, s)
        return _caption(im, s['captions'], local, 600 if STYLE[ty] == 'retro' else 656)

    pr = subprocess.Popen([_ffmpeg(), '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', str(fps),
                           '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', str(crf), '-movflags', '+faststart', out_path], stdin=subprocess.PIPE)
    try:
        for f in range(int(total*fps)):
            tg = f/fps
            i = max(k for k in range(len(segs)) if starts[k] <= tg); local = tg - starts[i]; dur = segs[i]['dur']
            im = seg_frame(i, local, tg)
            # soft crossfade between neighbouring non-pixel scenes
            if i > 0 and local < FADE and STYLE[segs[i-1]['type']] != 'retro' and STYLE[segs[i]['type']] != 'retro':
                im = Image.blend(seg_frame(i-1, segs[i-1]['dur'] - 1/fps, tg).convert('RGB'), im.convert('RGB'), ex.ease_io(clamp01(local/FADE)))
            # pixelate transition whenever the visual style changes at a boundary
            if i+1 < len(segs) and STYLE[segs[i+1]['type']] != STYLE[segs[i]['type']] and local >= dur-.3:
                im = _pixelate(im, BL[min(5, int((local-(dur-.3))/.3*6))])
            elif i > 0 and STYLE[segs[i-1]['type']] != STYLE[segs[i]['type']] and local < .3:
                im = _pixelate(im, BL[5-min(5, int(local/.3*6))])
            pr.stdin.write(np.asarray(im.convert('RGB')).tobytes())
            if progress and f % fps == 0: progress(f/(total*fps))
        pr.stdin.close(); rc = pr.wait()
    except BrokenPipeError:
        rc = pr.wait()
    if rc != 0: raise RuntimeError('ffmpeg failed')
    if progress: progress(1.0)
    return out_path
