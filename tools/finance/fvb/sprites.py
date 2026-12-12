"""Pixel sprites: the box-head Professor, bank, hand, bag, coin, house, card, icons."""
import math, numpy as np
from PIL import Image, ImageDraw
from . import pixfont

LW, LH, OW, OH = 320, 180, 1280, 720
C = dict(sky=(92,148,252), white=(252,252,252), black=(0,0,0), box1=(236,176,96), box2=(190,120,52), box3=(252,214,140),
         coat=(244,244,252), coats=(168,172,212), navy=(36,40,84), navy2=(58,62,112), red=(216,40,40), skin=(240,176,112),
         book=(56,72,168), gold=(252,200,56), shoe=(24,24,24), brown=(150,100,50), yel=(252,216,48), green=(56,200,72), cyan=(80,200,255))

def outline(im):
    a = np.array(im); al = a[..., 3] > 0
    pad = np.pad(al, 1)
    nb = pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]
    a[nb & ~al] = (0, 0, 0, 255)
    return Image.fromarray(a)

def mk(lean=0, bob=0, legs=((0,0),(0,0)), arm='down', tail=0, face='n', star=False, spark=0):
    im = Image.new('RGBA', (48, 38), (0,0,0,0)); d = ImageDraw.Draw(im); GX, GYo = 6, 3
    def R(x0, y0, x1, y1, c): d.rectangle([x0+GX, y0+GYo, x1+GX, y1+GYo], fill=c)
    def P(x, y, c): d.point((x+GX, y+GYo), fill=c)
    ux, uy = lean, bob
    (fx, fl), (bx, bl) = legs
    R(9+bx, 24, 12+bx, 31-bl, C['navy']);  R(9+bx, 32-bl, 13+bx, 33-bl, C['shoe'])
    R(14+fx, 24, 17+fx, 31-fl, C['navy2']); R(14+fx, 32-fl, 18+fx, 33-fl, C['shoe'])
    R(7+ux+tail, 26+uy, 20+ux+tail, 28+uy, C['coat']); R(18+ux+tail, 26+uy, 20+ux+tail, 28+uy, C['coats'])
    R(8+ux, 14+uy, 19+ux, 25+uy, C['coat']); R(18+ux, 14+uy, 19+ux, 25+uy, C['coats'])
    R(12+ux, 14+uy, 15+ux, 25+uy, C['navy']); R(13+ux, 14+uy, 14+ux, 21+uy, C['red'])
    P(12+ux, 14+uy, C['white']); P(15+ux, 14+uy, C['white']); R(13+ux, 23+uy, 14+ux, 23+uy, C['gold'])
    # left arm + book
    R(6+ux, 15+uy, 8+ux, 23+uy, C['coat']); R(6+ux, 15+uy, 6+ux, 23+uy, C['coats']); R(6+ux, 24+uy, 8+ux, 25+uy, C['skin'])
    R(2+ux, 18+uy, 7+ux, 24+uy, C['book']); R(2+ux, 18+uy, 2+ux, 24+uy, (30,40,110)); R(4+ux, 20+uy, 5+ux, 21+uy, C['gold'])
    R(3+ux, 24+uy, 7+ux, 24+uy, C['white'])
    # right arm
    if arm == 'down':
        R(20+ux, 15+uy, 21+ux, 23+uy, C['coat']); R(21+ux, 15+uy, 21+ux, 23+uy, C['coats']); R(20+ux, 24+uy, 21+ux, 25+uy, C['skin'])
    elif arm == 'up':
        R(20+ux, 9+uy, 21+ux, 16+uy, C['coat']); R(21+ux, 9+uy, 21+ux, 16+uy, C['coats']); R(20+ux, 7+uy, 21+ux, 8+uy, C['skin'])
    elif arm == 'out':
        R(20+ux, 14+uy, 24+ux, 15+uy, C['coat']); R(25+ux, 14+uy, 26+ux, 15+uy, C['skin'])
    elif arm == 'point':
        R(20+ux, 15+uy, 25+ux, 16+uy, C['coat']); R(26+ux, 15+uy, 27+ux, 16+uy, C['skin'])
        R(28+ux, 14+uy, 34+ux, 14+uy, C['brown'])
        if spark:
            sx, sy = 35+ux, 14+uy; P(sx, sy, C['white'])
            if spark == 2:
                for dx, dy in ((-1,0),(1,0),(0,-1),(0,1)): P(sx+dx, sy+dy, C['cyan'])
                for dx, dy in ((2,0),(-2,0),(0,-2),(0,2)): P(sx+dx, sy+dy, C['white'])
            else:
                for dx, dy in ((1,0),(0,-1)): P(sx+dx, sy+dy, C['cyan'])
    # head: 3D cardboard cube (top face + front face + side face)
    R(8+ux, 0+uy, 21+ux, 0+uy, C['box3']); R(7+ux, 1+uy, 20+ux, 1+uy, C['box3']); R(6+ux, 2+uy, 19+ux, 2+uy, C['box3'])
    R(6+ux, 3+uy, 18+ux, 14+uy, C['box1'])                       # front face
    R(19+ux, 3+uy, 21+ux, 13+uy, C['box2']); P(20+ux, 2+uy, C['box2']); P(21+ux, 1+uy, C['box2']); P(21+ux, 2+uy, C['box2'])  # side face
    R(6+ux, 14+uy, 18+ux, 14+uy, C['box2']); R(19+ux, 13+uy, 21+ux, 13+uy, C['box2'])
    R(11+ux, 0+uy, 14+ux, 2+uy, (255,236,190)); R(11+ux, 3+uy, 13+ux, 5+uy, (255,236,190))   # tape
    # glasses with visible eyes
    for lx in (7, 13):
        R(lx+ux, 6+uy, lx+4+ux, 10+uy, C['black']); R(lx+1+ux, 7+uy, lx+3+ux, 9+uy, C['white'])
    P(12+ux, 7+uy, C['black']); P(6+ux, 7+uy, C['black'])
    if face == 'n':
        for lx in (7, 13): P(lx+2+ux, 8+uy, C['black']); P(lx+2+ux, 9+uy, C['black'])
    elif face == 'hurt':
        for lx in (8, 14): P(lx+ux, 7+uy, C['black']); P(lx+2+ux, 7+uy, C['black']); P(lx+1+ux, 8+uy, C['black']); P(lx+ux, 9+uy, C['black']); P(lx+2+ux, 9+uy, C['black'])
        P(22+ux, 6+uy, C['cyan']); P(22+ux, 7+uy, C['cyan'])
    else:
        for lx in (8, 14):
            for (dx, dy) in ((0,0),(2,0),(1,1),(0,2),(2,2)): P(lx+dx+ux, 7+dy+uy, C['red'])
    if star:
        for k in range(5): P(24+ux, 0+uy+k, C['yel']); P(22+ux+k, 2+uy, C['yel'])
    return outline(im)

PRE = {
 ('idle',0): {}, ('idle',1): dict(bob=-1),
 ('walk',0): dict(legs=((2,0),(-2,0))), ('walk',1): dict(legs=((0,0),(0,3)), bob=-1),
 ('walk',2): dict(legs=((-2,0),(2,0))), ('walk',3): dict(legs=((0,3),(0,0)), bob=-1),
 ('run',0): dict(lean=2, legs=((5,0),(-4,4)), tail=-3), ('run',1): dict(lean=2, bob=-1, legs=((1,3),(-1,1)), tail=-4),
 ('run',2): dict(lean=2, legs=((-4,4),(5,0)), tail=-3), ('run',3): dict(lean=2, bob=-1, legs=((-1,1),(1,3)), tail=-4),
 ('jump',0): dict(lean=1, legs=((3,3),(-2,2)), arm='up', tail=-2), ('jump',1): dict(bob=-1, legs=((4,5),(-3,5)), arm='up', tail=-1),
 ('jump',2): dict(legs=((2,2),(-2,1)), arm='out', tail=-2),
 ('attack',0): dict(lean=-1, arm='up'), ('attack',1): dict(lean=1, arm='point', spark=2), ('attack',2): dict(lean=2, arm='point', spark=1),
 ('hurt',0): dict(lean=-3, legs=((-1,0),(3,0)), arm='out', face='hurt', star=True),
}
_s = {}
def spr(name, f=0):
    k = (name, f)
    if k not in _s:
        if name == 'die': _s[k] = mk(face='dead').rotate(90, expand=True)
        else: _s[k] = mk(**PRE[k])
    return _s[k]
ANCHOR = (20, 36)  # body-centre x, feet row y inside the 48x38 sprite

def enemy(flash=False):
    im = Image.new('RGBA', (22, 20), (0,0,0,0)); d = ImageDraw.Draw(im)
    body, shade = ((252,252,252), (200,200,200)) if flash else ((200,40,48), (140,20,30))
    R = lambda a,b,c,e,col: d.rectangle([a,b,c,e], fill=col)
    R(3,0,18,1,body); R(1,2,20,4,body); R(0,5,21,15,body); R(1,16,6,18,body); R(15,16,20,18,body); R(8,16,13,17,body)
    R(0,14,21,15,shade); R(1,17,6,18,shade); R(15,17,20,18,shade)
    if not flash:
        R(5,5,8,8,C['white']); R(13,5,16,8,C['white']); R(7,6,8,8,C['black']); R(13,6,14,8,C['black'])
        for (x,y) in ((4,3),(5,3),(6,4),(7,4),(17,3),(16,3),(15,4),(14,4)): d.point((x,y), fill=C['black'])
        for i, x in enumerate(range(6,16)): d.point((x, 11 + (i%2)), fill=C['black'])
    return outline(im.crop((0,0,22,20)).resize((22,20)))

def coin(w):
    im = Image.new('RGBA', (8, 8), (0,0,0,0)); d = ImageDraw.Draw(im)
    x0 = (8-w)//2
    d.ellipse([x0, 0, x0+w-1, 7], fill=C['yel'])
    if w > 4: d.point((x0+1, 2), fill=C['white']); d.line([(x0+w//2, 2), (x0+w//2, 5)], fill=(180,120,0))
    return outline(im)

def T(d, x, y, s, col, sc=1, anchor='la', shadow=True):
    if shadow: pixfont.text(d, x+sc, y+sc, s, (0,0,0), sc, anchor)
    pixfont.text(d, x, y, s, col, sc, anchor)

def bar(d, x, y, w, frac, col, hi):
    d.rectangle([x-1, y-1, x+w, y+5], fill=(10,10,30)); d.rectangle([x-1, y-1, x+w, y+5], outline=C['white'])
    fw = round(w*frac)
    if fw > 0: d.rectangle([x, y, x+fw-1, y+4], fill=col); d.rectangle([x, y, x+fw-1, y], fill=hi)

def portrait(d, x, y):
    d.rectangle([x, y, x+21, y+21], fill=(20,28,80), outline=C['white'])
    d.rectangle([x+2, y+2, x+19, y+19], outline=(80,100,220))
    d.rectangle([x+5, y+3, x+16, y+13], fill=C['box1']); d.rectangle([x+5, y+3, x+16, y+3], fill=C['box3'])
    d.rectangle([x+5, y+7, x+8, y+9], fill=C['black']); d.rectangle([x+13, y+7, x+16, y+9], fill=C['black'])
    d.point((x+6, y+8), fill=C['white']); d.point((x+14, y+8), fill=C['white'])
    d.rectangle([x+3, y+14, x+18, y+19], fill=C['coat']); d.rectangle([x+10, y+14, x+11, y+19], fill=C['red'])


# ---------------- props ----------------

STONE, STONE2, NAVY, GOLD = (232,224,200), (196,186,160), (40,52,110), (252,200,56)

def bank():
    im = Image.new('RGBA', (60, 52), (0,0,0,0)); d = ImageDraw.Draw(im); ox, oy = 2, 2
    d.polygon([(ox, oy+14), (ox+28, oy), (ox+56, oy+14)], fill=STONE)
    d.polygon([(ox+8, oy+13), (ox+28, oy+4), (ox+48, oy+13)], fill=STONE2)
    d.ellipse([ox+22, oy+4, ox+34, oy+13], fill=GOLD); pixfont.text(d, ox+26, oy+5, '$', (120,80,0), 1)
    d.rectangle([ox+1, oy+14, ox+54, oy+22], fill=NAVY); pixfont.text(d, ox+28, oy+15, 'BANK', GOLD, 1, 'ma')
    for cx in (3, 12, 38, 47):
        d.rectangle([ox+cx, oy+23, ox+cx+5, oy+42], fill=STONE); d.rectangle([ox+cx+4, oy+23, ox+cx+5, oy+42], fill=STONE2)
        d.rectangle([ox+cx-1, oy+23, ox+cx+6, oy+24], fill=STONE2); d.rectangle([ox+cx-1, oy+41, ox+cx+6, oy+42], fill=STONE2)
    d.rectangle([ox+21, oy+25, ox+34, oy+42], fill=NAVY); d.rectangle([ox+22, oy+26, ox+33, oy+42], fill=(70,90,160))
    d.rectangle([ox+23, oy+30, ox+32, oy+31], fill=GOLD); d.point((ox+28, oy+36), fill=GOLD)
    d.rectangle([ox+1, oy+43, ox+54, oy+44], fill=STONE); d.rectangle([ox, oy+45, ox+55, oy+47], fill=STONE2)
    return outline(im)

def hand(opened):
    im = Image.new('RGBA', (48, 58), (0,0,0,0)); d = ImageDraw.Draw(im); W_, sh, ox = (252,252,252), (196,200,224), 6
    d.rectangle([ox+6, 0, ox+29, 8], fill=(40,52,130)); d.rectangle([ox+6, 7, ox+29, 8], fill=GOLD)
    d.rectangle([ox+4, 9, ox+31, 27], fill=W_); d.rectangle([ox+28, 9, ox+31, 27], fill=sh)
    if not opened:
        d.rectangle([ox-3, 16, ox+4, 25], fill=W_); d.rectangle([ox-3, 24, ox+4, 25], fill=sh)
        for i in range(4):
            x0 = ox+4+i*7; d.rectangle([x0, 28, x0+6, 40], fill=W_); d.rectangle([x0, 38, x0+6, 40], fill=sh); d.line([(x0, 33), (x0+6, 33)], fill=sh)
    else:
        d.rectangle([ox-9, 10, ox-1, 17], fill=W_); d.rectangle([ox-9, 16, ox-1, 17], fill=sh)
        for i in range(4):
            x0 = ox+2+i*8; d.rectangle([x0, 28, x0+5, 50], fill=W_); d.rectangle([x0, 48, x0+5, 50], fill=sh)
    return outline(im)

def bag():
    im = Image.new('RGBA', (16, 18), (0,0,0,0)); d = ImageDraw.Draw(im); tan, tan2 = (204,164,92), (160,120,60)
    d.ellipse([1, 5, 14, 16], fill=tan); d.rectangle([11, 8, 13, 13], fill=tan2)
    d.polygon([(4, 0), (7, 3), (8, 3), (11, 0), (10, 5), (5, 5)], fill=tan); d.rectangle([4, 5, 11, 6], fill=(216,40,40))
    pixfont.text(d, 5, 8, '$', (40,100,40), 1)
    return outline(im)

def bigcoin():
    im = Image.new('RGBA', (16, 16), (0,0,0,0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, 15, 15], fill=(252,216,48)); d.ellipse([2, 2, 13, 13], outline=(220,160,0))
    pixfont.text(d, 5, 4, '$', (150,90,0), 1)
    for p in ((3, 3), (4, 3), (3, 4)): d.point(p, fill=(255,255,255))
    return outline(im)

def house():
    im = Image.new('RGBA', (28, 32), (0,0,0,0)); d = ImageDraw.Draw(im)
    d.rectangle([20, 3, 23, 10], fill=(150,70,50)); d.polygon([(0, 13), (14, 0), (27, 13)], fill=(200,50,50))
    d.rectangle([3, 13, 24, 30], fill=(232,200,150)); d.rectangle([11, 20, 16, 30], fill=(120,70,40))
    for x in (5, 18): d.rectangle([x, 16, x+4, 20], fill=(255,240,140), outline=(120,80,40))
    return outline(im)

def card():
    im = Image.new('RGBA', (16, 11), (0,0,0,0)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 15, 10], fill=NAVY); d.rectangle([0, 3, 15, 4], fill=(20,24,60)); d.rectangle([2, 6, 5, 8], fill=GOLD)
    return outline(im)

def icon(name):
    im = Image.new('RGBA', (12, 12), (0,0,0,0)); d = ImageDraw.Draw(im)
    if name == 'book':
        d.rectangle([1, 0, 10, 11], fill=(56,72,168)); d.rectangle([1, 0, 2, 11], fill=(30,40,110)); d.rectangle([4, 3, 8, 6], fill=GOLD); d.rectangle([9, 1, 10, 10], fill=(240,240,250))
    elif name == 'coin':
        d.ellipse([0, 0, 11, 11], fill=(252,216,48), outline=(150,100,0)); d.rectangle([5, 3, 6, 8], fill=(150,90,0)); d.point((2, 2), fill=(255,255,255))
    elif name == 'bag':
        d.ellipse([1, 4, 10, 11], fill=(204,164,92)); d.polygon([(3, 0), (5, 3), (6, 3), (8, 0), (8, 4), (3, 4)], fill=(204,164,92)); d.rectangle([3, 4, 8, 4], fill=(216,40,40)); d.rectangle([5, 6, 6, 9], fill=(40,100,40))
    elif name == 'card':
        d.rectangle([0, 2, 11, 9], fill=NAVY); d.rectangle([0, 4, 11, 4], fill=(20,24,60)); d.rectangle([1, 6, 3, 7], fill=GOLD)
    return im

def tint(sp, col, a):
    arr = np.array(sp).astype(float); m = arr[..., 3] > 0
    for i in range(3): arr[..., i][m] = arr[..., i][m]*(1-a) + col[i]*a
    return Image.fromarray(arr.astype(np.uint8))

