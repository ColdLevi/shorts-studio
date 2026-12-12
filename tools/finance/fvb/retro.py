"""Retro 'drama' scene: the Professor, a giant hand dropping the bank, inventory hotbar, loan/interest animation."""
import math
import numpy as np
from PIL import Image, ImageDraw
from .sprites import (C as PC, T as PT, bar as pbar, portrait, coin as small_coin, mk, PRE, spr, ANCHOR,
                      bank, hand, bag, bigcoin, house, icon, tint, LW, LH, OW, OH)

GY = 146
C = PC

# ---- background ----
def cloud(d, x, y):
    for (dx, dy, w, h) in ((6, 6, 28, 8), (0, 10, 40, 6), (12, 2, 16, 8)): d.rectangle([x+dx, y+dy, x+dx+w, y+dy+h], fill=(252,252,252))
    d.rectangle([x, y+14, x+40, y+16], fill=(200,220,252))
def building(d, x):
    c1, c2, win = (150,172,224), (120,144,204), (70,90,160)
    d.rectangle([x, 92, x+120, GY-1], fill=c1); d.rectangle([x+36, 78, x+84, GY-1], fill=c2)
    d.ellipse([x+40, 52, x+80, 92], fill=c2); d.rectangle([x+58, 40, x+62, 56], fill=c2)
    for wx in range(x+6, x+116, 12):
        for wy in (100, 118): d.rectangle([wx, wy, wx+5, wy+9], fill=win)
    for wy in (86, 102, 118): d.rectangle([x+54, wy, x+66, wy+7], fill=win)
def bush(d, x):
    d.ellipse([x, 128, x+34, 150], fill=(32,120,56)); d.ellipse([x+8, 122, x+40, 148], fill=(48,152,68)); d.ellipse([x+10, 126, x+20, 134], fill=(96,200,104))
def ground(d, sc):
    d.rectangle([0, GY, LW, GY], fill=(152,240,112)); d.rectangle([0, GY+1, LW, GY+5], fill=(56,184,64)); d.rectangle([0, GY+6, LW, GY+6], fill=(32,120,48))
    d.rectangle([0, GY+7, LW, LH], fill=(96,56,32))
    off = sc % 24
    for row, y in enumerate(range(GY+7, LH, 8)):
        sh = 12 if row % 2 else 0
        for bx in range(-24, LW+24, 24):
            x = bx - off + sh
            d.rectangle([x+1, y+1, x+22, y+6], fill=(176,112,64)); d.rectangle([x+1, y+1, x+22, y+1], fill=(208,144,88)); d.rectangle([x+1, y+6, x+22, y+6], fill=(128,76,40))
def background(d, sc, tq):
    d.rectangle([0, 0, LW, GY], fill=C['sky'])
    for (bx, by) in ((20, 28), (170, 16), (270, 40)):
        x = int((bx - sc*0.15) % 380) - 50; cloud(d, x, by)
    for bx in (30, 250):
        x = int((bx - sc*0.3) % 420) - 130; building(d, x)
    for bx in range(0, 460, 70):
        x = int((bx - sc*0.6) % 460) - 40; bush(d, x)
    ground(d, sc)


# ---------------- scene ----------------
BX, HX = 210, 288
def ez(p): return 4*p**3 if p < .5 else 1 - (-2*p+2)**3/2
def cl(x, a=0, b=1): return max(a, min(b, x))
def arc(p, a, b, h): return a[0]+(b[0]-a[0])*p, a[1]+(b[1]-a[1])*p - h*math.sin(math.pi*p)
def fmt(x):
    return f"${x:,.0f}" if abs(x-round(x)) < .005 else f"${x:,.2f}"
def pct(x): return f"{x:g}%"

SQY = [.55, 1.2, .85, 1.08, .96, 1.0]; SQX = [1.25, .9, 1.1, .96, 1.02, 1.0]
SHAKE = [(6, 4), (-6, -4), (5, 3), (-4, -3), (3, 2), (-2, -2), (1, 1), (0, 0)]
JUMP = [0, 6, 14, 22, 28, 32, 34, 32, 28, 22, 14, 6]

class RetroBank:
    DURATION, FLY = 14.0, True
    def __init__(self, p):
        self.p = p
        self.amount, self.loan, self.save = p['amount'], p['loan_rate'], p['save_rate']
        self.bank_earn = self.amount*self.loan/100; self.you_earn = self.amount*self.save/100
        self.cache, self._p = {}, {}
        self.BANK, self.HAND_G, self.HAND_O, self.BAG, self.BCOIN, self.HOUSE = bank(), hand(False), hand(True), bag(), bigcoin(), house()

    def psp(self, name, f=0):
        k = (name, f)
        if k not in self._p:
            if name == 'hold': self._p[k] = mk(arm='up')
            elif name == 'walkhold': self._p[k] = mk(**{**PRE[('walk', f)], 'arm': 'up'})
            else: self._p[k] = spr(name, f)
        return self._p[k]

    @staticmethod
    def _paste_c(im, sp, cx, by): im.paste(sp, (int(cx)-sp.width//2, int(by)-sp.height), sp)

    def world(self, r):
        s = int(r*12); rq = s/12; p = self.p
        im = Image.new('RGB', (LW, LH), PC['sky']); d = ImageDraw.Draw(im); d.fontmode = '1'
        background(d, 0, rq)
        im.paste(self.HOUSE, (HX-self.HOUSE.width//2, GY-self.HOUSE.height), self.HOUSE)
        info = dict(k2=None)
        yb, sx_, sy_, hand_sp, hand_top, k2 = None, 1, 1, self.HAND_G, None, None
        if rq >= .3:
            if rq < 1.35:
                yb = -20 + (GY-70+20)*ez(cl((rq-.3)/.9))
                hand_sp = self.HAND_G if rq < 1.2 else self.HAND_O; hand_top = yb - 50 - 33
            else:
                k = int((rq-1.35)*12); yb = min(GY, GY-70+2*k*k); hand_sp = self.HAND_O
                hand_top = (GY-70-50-33) - 6*k
                if yb >= GY: k2 = k - 6
            if k2 is not None and 0 <= k2 < 6: sx_, sy_ = SQX[k2], SQY[k2]
            if 5.5 <= rq < 5.8:
                sy_ = [.9, 1.06, 1.0][min(2, int((rq-5.5)*12))]; sx_ = 2-sy_ if sy_ != 1.0 else 1.0
            for i in range(5):
                arr = 7.9 + .15*i + 1.0
                if arr <= rq < arr+.17: sy_ = .95
            if yb < GY:
                w = int(14+30*cl((rq-.3)/1.5)); d.ellipse([BX-w//2, GY-1, BX+w//2, GY+3], fill=(30, 90, 40))
            bsp = self.BANK
            if 5.5 <= rq < 5.65: bsp = tint(self.BANK, PC['yel'], .45)
            if (sx_, sy_) != (1, 1): bsp = bsp.resize((max(1, int(bsp.width*sx_)), max(1, int(bsp.height*sy_))), Image.NEAREST)
            self._paste_c(im, bsp, BX, yb+2)
            if hand_top is not None and hand_top > -70: im.paste(hand_sp, (BX-hand_sp.width//2, int(hand_top)), hand_sp)
        if k2 is not None and 0 <= k2 < 8:
            for j in range(4):
                off = 10 + k2*4 + j*2; col = (236, 236, 236) if (k2+j) % 2 else (190, 190, 190); sz = max(1, 4 - k2//3)
                for sg in (-1, 1): d.rectangle([BX+sg*off, GY-3-k2-j, BX+sg*off+sz, GY-3-k2-j+sz], fill=col)
            info['k2'] = k2
        # professor
        x, pose, py = 70, ('idle', (s//3) % 2), 0
        if 1.85 <= rq < 2.35: pose = ('jump', 2)
        elif 3.2 <= rq < 3.8: pose = ('hold', 0)
        elif 3.8 <= rq < 5.0:
            st = int((rq-3.8)*12); x = min(165, 70+7*st); pose = ('walkhold', st % 4) if x < 165 else ('hold', 0)
        elif rq >= 5.0: x = 165
        if 5.0 <= rq < 5.1: pose = ('hold', 0)
        if 10.4 <= rq < 11.2: pose = ('hold', 0)
        if 12.0 <= rq < 13.0:
            kk = min(11, int((rq-12.0)*12)); py = -JUMP[kk]; pose = ('jump', 0 if kk < 4 else (1 if kk < 8 else 2))
        elif rq >= 13.0: pose = ('jump', 1)
        sp = self.psp(*pose); im.paste(sp, (x-ANCHOR[0], GY+py-ANCHOR[1]-1), sp)
        # held coin
        if 3.2 <= rq < 5.0:
            k = int((rq-3.2)*12); sc = [.4, .8, 1.2, 1.0][min(k, 3)]
            bc = self.BCOIN.resize((max(2, int(16*sc)), max(2, int(16*sc))), Image.NEAREST); cy = GY-39 - (1 if (k//3) % 2 else 0)
            im.paste(bc, (x+7-bc.width//2, cy-bc.height//2), bc)
            if k < 4:
                for (dx, dy) in ((-12, -6), (12, -8), (-9, 6), (13, 4)): d.rectangle([x+7+dx+k, cy+dy-k, x+7+dx+k+1, cy+dy-k+1], fill=(255, 255, 200))
            PT(d, x+7, GY-62, f"COIN {fmt(self.amount)}", PC['yel'], 1, 'ma')
        if 5.0 <= rq < 5.5:
            q = (rq-5.0)/.5; cx_, cy_ = arc(q, (165+7, GY-39), (BX, GY-20), 20)
            sc_ = small_coin((8, 6, 4, 6)[s % 4]); im.paste(sc_, (int(cx_)-4, int(cy_)-4), sc_)
        for t0 in (6.2, 6.6, 7.0):
            if t0 <= rq < t0+1.0:
                q = (rq-t0)/1.0; bx_, by_ = arc(q, (BX, GY-46), (HX-6, GY-14), 34); im.paste(self.BAG, (int(bx_)-8, int(by_)-9), self.BAG)
        for i in range(5):
            t0 = 7.9 + .15*i
            if t0 <= rq < t0+1.0:
                q = (rq-t0)/1.0; cx_, cy_ = arc(q, (HX-8, GY-18), (BX+22, GY-22), 28)
                sc_ = small_coin((8, 6, 4, 6)[(s+i) % 4]); im.paste(sc_, (int(cx_)-4, int(cy_)-4), sc_)
        if rq >= 6.4: PT(d, HX, GY-46, p['borrower'], PC['white'], 1, 'ma')
        if 10.2 <= rq < 10.62:
            q = (rq-10.2)/.42; cx_, cy_ = arc(q, (BX-14, GY-30), (165+7, GY-27), 10)
            sc_ = small_coin((8, 6, 4, 6)[s % 4]); im.paste(sc_, (int(cx_)-4, int(cy_)-4), sc_)
        pops = [(5.5, f"{fmt(self.amount)} IN!", PC['yel'], BX, GY-62, 1.0), (6.45, f"{pct(self.loan)} LOAN", PC['yel'], 250, GY-84, 1.4),
                (9.0, f"+{pct(self.loan)} = {fmt(self.bank_earn)}", PC['yel'], BX, GY-62, 1.3),
                (10.62, f"+{pct(self.save)} = {fmt(self.you_earn)}", (176, 255, 130), 165, GY-50, 1.4)]
        for (t0, txt, col, px_, py_, dur) in pops:
            age = rq - t0
            if 0 <= age < dur: PT(d, px_, py_ - int(age*10), txt, col, 1, 'ma')
        info.update(wallet=(self.amount if rq < 5.5 else (0 if rq < 10.62 else self.you_earn)),
                    paid=rq >= 10.62, bank=sum(self.bank_earn/5 for i in range(5) if rq >= 7.9+.15*i+1.0),
                    sel='coin' if (3.2 <= rq < 5.5 or 10.62 <= rq < 11.4) else None,
                    coincount=0 if 3.2 <= rq < 10.62 else 1, x=x, rq=rq)
        return im, info

    @staticmethod
    def camera(rq):
        if rq < 2.5: return (0, 0, 320, 180)
        if rq < 3.2: return (22, 33, 256, 144)
        if rq < 3.8: return (0, 66, 160, 90)
        if rq < 6.0: return (22, 33, 256, 144)
        if rq < 10.0: return (0, 0, 320, 180)
        return (22, 33, 256, 144)

    def hotbar(self, d, info):
        rq = info['rq']
        if rq < 2.5: return
        slide = int(14*(1-cl((rq-2.5)/.4))); x0, y0 = 101, 156 + slide
        items = [('book', 'x1'), ('coin', f"x{info['coincount']}"), ('bag', 'x3'), ('card', 'x1'), (None, '')]
        for i, (nm, cnt) in enumerate(items):
            sx = x0 + i*24; sel = (nm == info['sel']); flash = sel and int(rq*6) % 2 == 0
            d.rectangle([sx, y0, sx+21, y0+21], fill=(20, 24, 70), outline=PC['yel'] if flash else ((110, 120, 230) if not sel else (255, 255, 255)))
            if nm:
                ic = icon(nm)
                if nm == 'coin' and info['coincount'] == 0: ic = tint(ic, (20, 24, 70), .7)
                d._image.paste(ic, (sx+5, y0+4), ic)
            if cnt: PT(d, sx+20, y0+14, cnt, (230, 230, 250), 1, 'ra', shadow=False)

    def hud(self, info):
        rq = info['rq']; p = self.p
        h = Image.new('RGBA', (LW, LH), (0, 0, 0, 0)); d = ImageDraw.Draw(h); d.fontmode = '1'
        portrait(d, 4, 4); PT(d, 30, 3, 'PROFESSOR', PC['white'])
        PT(d, 30, 13, 'HP', PC['white']); pbar(d, 44, 13, 50, 1.0, (220, 32, 48), (255, 120, 120))
        PT(d, 30, 21, 'MP', PC['white']); pbar(d, 44, 21, 50, 1.0, (40, 120, 255), (140, 190, 255))
        PT(d, 160, 5, p['stage_label'], PC['yel'], 1, 'ma')
        w = info['wallet']; wc = PC['green'] if info['paid'] else (PC['red'] if w == 0 else PC['white'])
        PT(d, 316, 5, f"YOU {fmt(w)}", wc, 1, 'ra')
        PT(d, 316, 15, f"BANK {fmt(info['bank'])}", PC['yel'] if info['bank'] else (170, 170, 200), 1, 'ra')
        self.hotbar(d, info)
        if 1.85 <= rq < 3.4:
            kk = int((rq-1.85)*12); sc = 4 if kk == 0 else 3
            PT(d, 160, 36, p['slam'], PC['yel'], sc, 'ma')
        return h

    def frame(self, r):
        s = int(r*12)
        if s in self.cache: return self.cache[s].copy()
        im, info = self.world(r); rq = info['rq']
        x0, y0, cw, ch = self.camera(rq)
        out = im.crop((x0, y0, x0+cw, y0+ch)).resize((OW, OH), Image.NEAREST)
        h = self.hud(info)
        if self.FLY and 10.62 <= rq < 11.3:
            q = cl((rq-10.62)/.68); sxp = (info['x']+7-x0)*OW/cw/4; syp = (GY-30-y0)*OW/cw/4
            fx, fy = sxp+(125-sxp)*q, syp+(160-syp)*q - 20*math.sin(math.pi*q)
            ic = icon('coin'); h.paste(ic, (int(fx)-6, int(fy)-6), ic)
        hb = h.resize((OW, OH), Image.NEAREST); out.paste(hb, (0, 0), hb)
        a = np.array(out)
        if info['k2'] is not None and 0 <= info['k2'] < 8:
            dx, dy = SHAKE[info['k2']]; a = np.roll(np.roll(a, dx*2, axis=1), dy*2, axis=0)
            if info['k2'] < 2: a = (a*.5 + 255*.5).astype(np.uint8)
        a[3::4] = (a[3::4]*.85).astype(np.uint8)
        res = Image.fromarray(a); self.cache[s] = res
        return res.copy()


# ---------------- compound interest scene ----------------
def fmt_short(x):
    if x >= 1e6: return f"${x/1e6:.1f}M"
    if x >= 1e5: return f"${x/1e3:.0f}K"
    return f"${x:,.0f}"

class RetroCompound(RetroBank):
    """Gold bars = compound interest, gray bars = plain (simple) interest, grown year-milestone by year-milestone."""
    DURATION, FLY = 12.0, False
    T0, STEP, GROW, MAXH, BX0, BDX = 2.0, 2.2, 1.4, 100, 130, 52

    def __init__(self, p):
        self.p = p; self.amount, self.rate, self.years = p['amount'], p['rate'], p['years']
        r = self.rate/100
        self.ms = sorted({max(1, round(self.years*k/4)) for k in (1, 2, 3, 4)})
        self.comp = [self.amount*(1+r)**m for m in self.ms]; self.plain = [self.amount*(1+r*m) for m in self.ms]
        self.top = max(self.comp); self.cache, self._p = {}, {}; self.BCOIN = bigcoin()

    def _f(self, rq, i): return ez(cl((rq-self.T0-i*self.STEP)/self.GROW))

    def year_at(self, rq):
        y = prev = 0.0
        for i, m in enumerate(self.ms):
            if rq < self.T0+i*self.STEP: break
            y = prev + (m-prev)*self._f(rq, i); prev = m
        return y

    def value_at(self, rq):
        y = self.year_at(rq); r = self.rate/100
        return y, self.amount*(1+r)**y, self.amount*(1+r*y)

    @staticmethod
    def _bar(d, x0, x1, top, col, hi, lo):
        d.rectangle([x0, top, x1, GY-1], fill=col); d.rectangle([x0, top, x0, GY-1], fill=hi); d.rectangle([x1, top, x1, GY-1], fill=lo)
        d.rectangle([x0, top, x1, top], fill=hi)

    def world(self, r):
        s = int(r*12); rq = s/12; p = self.p
        im = Image.new('RGB', (LW, LH), PC['sky']); d = ImageDraw.Draw(im); d.fontmode = '1'
        background(d, 0, rq)
        for i, m in enumerate(self.ms):
            if rq < self.T0+i*self.STEP: continue
            f = self._f(rq, i); x = self.BX0 + i*self.BDX
            hc = max(2, int(self.MAXH*self.comp[i]/self.top*f)); hp = max(2, int(self.MAXH*self.plain[i]/self.top*f))
            self._bar(d, x-10, x-2, GY-hp, (150, 150, 176), (210, 210, 232), (100, 100, 124))
            self._bar(d, x+1, x+9, GY-hc, PC['yel'], (255, 244, 160), (200, 140, 20))
            PT(d, x, GY+10, f"YR {m}", PC['white'], 1, 'ma')
            if f >= 1: PT(d, x, GY-hc-9, fmt_short(self.comp[i]), PC['yel'], 1, 'ma')
        if rq >= self.T0:
            d.rectangle([100, 48, 105, 53], fill=PC['yel']); PT(d, 109, 48, 'COMPOUND', PC['white'], 1)
            d.rectangle([100, 58, 105, 63], fill=(150, 150, 176)); PT(d, 109, 58, 'PLAIN INTEREST', PC['white'], 1)
        # professor: holds the coin, tosses it into the first bar, then celebrates
        x, pose, py = 60, ('idle', (s//3) % 2), 0
        if rq < 1.6: pose = ('hold', 0)
        elif 1.6 <= rq < 1.9: pose = ('hold', 0)
        if rq >= 10.0:
            kk = min(11, int((rq-10.0)*12)); py = -JUMP[kk % 12] if rq < 11.0 else 0; pose = ('jump', 0 if kk < 4 else (1 if kk < 8 else 2)) if rq < 11.0 else ('jump', 1)
        sp = self.psp(*pose); im.paste(sp, (x-ANCHOR[0], GY+py-ANCHOR[1]-1), sp)
        if rq < 1.6:
            bc = self.BCOIN; im.paste(bc, (x+7-bc.width//2, GY-39-bc.height//2 - (1 if (s//3) % 2 else 0)), bc)
            PT(d, x+7, GY-62, f"COIN {fmt(self.amount)}", PC['yel'], 1, 'ma')
        elif rq < 2.0:
            q = (rq-1.6)/.4; cx_, cy_ = arc(q, (x+7, GY-39), (self.BX0, GY-6), 24)
            sc_ = small_coin((8, 6, 4, 6)[s % 4]); im.paste(sc_, (int(cx_)-4, int(cy_)-4), sc_)
        if rq >= 10.0:
            PT(d, 160, 36, f"{self.years} YEARS: {fmt_short(self.comp[-1])} VS {fmt_short(self.plain[-1])}", PC['yel'], 1, 'ma')
        y, v, pl = self.value_at(rq)
        return im, dict(k2=None, x=x, rq=rq, year=y, val=v, plain=pl)

    @staticmethod
    def camera(rq): return (0, 0, 320, 180)

    def hud(self, info):
        rq = info['rq']; p = self.p
        h = Image.new('RGBA', (LW, LH), (0, 0, 0, 0)); d = ImageDraw.Draw(h); d.fontmode = '1'
        portrait(d, 4, 4); PT(d, 30, 3, 'PROFESSOR', PC['white'])
        PT(d, 30, 13, 'HP', PC['white']); pbar(d, 44, 13, 50, 1.0, (220, 32, 48), (255, 120, 120))
        PT(d, 30, 21, 'MP', PC['white']); pbar(d, 44, 21, 50, 1.0, (40, 120, 255), (140, 190, 255))
        PT(d, 160, 5, p['stage_label'], PC['yel'], 1, 'ma'); PT(d, 160, 15, f"YEAR {int(info['year'])}", PC['white'], 1, 'ma')
        PT(d, 316, 5, f"YOU {fmt_short(info['val'])}", PC['green'] if rq >= 10 else PC['white'], 1, 'ra')
        PT(d, 316, 15, f"PLAIN {fmt_short(info['plain'])}", (170, 170, 200), 1, 'ra')
        if rq < 1.8: PT(d, 160, 36, p['slam'], PC['yel'], 4 if rq < .1 else 3, 'ma')
        return h
