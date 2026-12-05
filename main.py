#!/usr/bin/env python3
"""THE WORLD IN ONE DAY - Saturday 5 December 2026. Premium one-page news image.
Stdlib only. Renders at 4x supersample, box-downsamples to 1024x1024 entry.png."""
import os, math, zlib, struct

SS = 4
FW, FH = 1024, 1024
W, H = FW * SS, FH * SS
cv = bytearray(W * H * 3)

PAPER = (250, 246, 238)
INK = (26, 26, 24)
RED = (179, 32, 44)
NAVY = (30, 58, 95)
NAVY_D = (22, 42, 70)
GOLD = (201, 149, 40)
GRAY = (90, 86, 78)
LGRAY = (210, 203, 188)
WHITE = (255, 253, 248)
CREAM = (244, 238, 222)

# ---------------- low-level canvas (final-pixel coords, scaled by SS) ----------------
def _span(sy, sx0, sx1, col, alpha=1.0):
    if sx1 <= sx0 or sy < 0 or sy >= H:
        return
    if sx0 < 0: sx0 = 0
    if sx1 > W: sx1 = W
    i = (sy * W + sx0) * 3
    n = (sx1 - sx0) * 3
    if alpha >= 0.999:
        cv[i:i+n] = bytes(col) * (sx1 - sx0)
    else:
        r, g, b = col
        ia = 1.0 - alpha
        for k in range(i, i + n, 3):
            cv[k] = int(cv[k] * ia + r * alpha)
            cv[k+1] = int(cv[k+1] * ia + g * alpha)
            cv[k+2] = int(cv[k+2] * ia + b * alpha)

def rect(x, y, w, h, col, alpha=1.0):
    sx0, sx1 = int(x * SS), int((x + w) * SS)
    for sy in range(int(y * SS), int((y + h) * SS)):
        _span(sy, sx0, sx1, col, alpha)

def vgrad(x, y, w, h, c1, c2):
    sx0, sx1 = int(x * SS), int((x + w) * SS)
    sy0, sy1 = int(y * SS), int((y + h) * SS)
    span = max(1, sy1 - sy0 - 1)
    for sy in range(sy0, sy1):
        t = (sy - sy0) / span
        col = (int(c1[0] + (c2[0]-c1[0]) * t), int(c1[1] + (c2[1]-c1[1]) * t), int(c1[2] + (c2[2]-c1[2]) * t))
        _span(sy, sx0, sx1, col)

def circle(cx, cy, r, col, alpha=1.0):
    scx, scy, sr = cx * SS, cy * SS, r * SS
    for sy in range(int(scy - sr), int(scy + sr) + 1):
        dy = sy + 0.5 - scy
        if abs(dy) >= sr: continue
        dx = math.sqrt(sr * sr - dy * dy)
        _span(sy, int(scx - dx), int(scx + dx), col, alpha)

def ellipse(cx, cy, rx, ry, col, alpha=1.0):
    scx, scy, srx, sry = cx * SS, cy * SS, rx * SS, ry * SS
    for sy in range(int(scy - sry), int(scy + sry) + 1):
        dy = (sy + 0.5 - scy) / sry
        if abs(dy) >= 1: continue
        dx = srx * math.sqrt(1 - dy * dy)
        _span(sy, int(scx - dx), int(scx + dx), col, alpha)

def poly(pts, col, alpha=1.0):
    sp = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in sp]
    sy0, sy1 = int(min(ys)), int(max(ys)) + 1
    n = len(sp)
    edges = [(sp[i], sp[(i + 1) % n]) for i in range(n)]
    for sy in range(sy0, sy1):
        yc = sy + 0.5
        xs = []
        for (x1, y1), (x2, y2) in edges:
            if (y1 <= yc < y2) or (y2 <= yc < y1):
                xs.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(sy, int(xs[i]), int(xs[i+1]), col, alpha)

def line(x1, y1, x2, y2, wdt, col, alpha=1.0):
    dx, dy = x2 - x1, y2 - y1
    ln = math.hypot(dx, dy)
    if ln < 1e-6:
        circle(x1, y1, wdt / 2, col, alpha); return
    nx, ny = -dy / ln * wdt / 2, dx / ln * wdt / 2
    poly([(x1+nx, y1+ny), (x2+nx, y2+ny), (x2-nx, y2-ny), (x1-nx, y1-ny)], col, alpha)
    circle(x1, y1, wdt / 2, col, alpha)
    circle(x2, y2, wdt / 2, col, alpha)

def polyline(pts, wdt, col, alpha=1.0, close=False):
    p = list(pts) + ([pts[0]] if close else [])
    for i in range(len(p) - 1):
        dx, dy = p[i+1][0] - p[i][0], p[i+1][1] - p[i][1]
        ln = math.hypot(dx, dy)
        if ln < 1e-6: continue
        nx, ny = -dy / ln * wdt / 2, dx / ln * wdt / 2
        poly([(p[i][0]+nx, p[i][1]+ny), (p[i+1][0]+nx, p[i+1][1]+ny),
              (p[i+1][0]-nx, p[i+1][1]-ny), (p[i][0]-nx, p[i][1]-ny)], col, alpha)
    for (x, y) in p:
        circle(x, y, wdt / 2, col, alpha)

def rrect(x, y, w, h, r, col, alpha=1.0):
    rect(x + r, y, w - 2 * r, h, col, alpha)
    rect(x, y + r, w, h - 2 * r, col, alpha)
    for cx, cy in ((x+r, y+r), (x+w-r, y+r), (x+r, y+h-r), (x+w-r, y+h-r)):
        circle(cx, cy, r, col, alpha)

def shadow_poly(pts, dx=3, dy=4, alpha=0.18):
    poly([(x + dx, y + dy) for x, y in pts], (52, 74, 88))

def shadow_rect(x, y, w, h, dx=3, dy=4, alpha=0.16):
    rect(x + dx, y + dy, w, h, (208, 200, 184))

def bez(p0, p1, p2, n=24):
    out = []
    for i in range(n + 1):
        t = i / n
        out.append(((1-t)**2 * p0[0] + 2*(1-t)*t * p1[0] + t*t * p2[0],
                    (1-t)**2 * p0[1] + 2*(1-t)*t * p1[1] + t*t * p2[1]))
    return out

# ---------------- vector font (duplex skeletons, thick round strokes) ----------------
def _ell(cx, cy, rx, ry, n=18):
    return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]

G = {}
def _g(ch, adv, strokes): G[ch] = (adv, strokes)
_g('A',7.5,[[(0,0),(3.5,10),(7,0)],[(1.6,3.4),(5.4,3.4)]])
_g('B',6.6,[[(0,0),(0,10)],[(0,10),(4,10),(5.5,8.6),(5.5,6.6),(4,5.1),(0,5.1)],[(4,5.1),(5.8,3.9),(5.8,1.6),(4,0),(0,0)]])
_g('C',6.6,[[(6,8.6),(4.6,10),(2,10),(0.4,8),(0.4,2),(2,0),(4.6,0),(6,1.4)]])
_g('D',6.9,[[(0,0),(0,10)],[(0,10),(3.6,10),(6,7.4),(6,2.6),(3.6,0),(0,0)]])
_g('E',6.3,[[(6,10),(0,10),(0,0),(6,0)],[(0,5),(4.4,5)]])
_g('F',6.0,[[(6,10),(0,10),(0,0)],[(0,5),(4.4,5)]])
_g('G',6.9,[[(6,8.6),(4.6,10),(2,10),(0.4,8),(0.4,2),(2,0),(4.6,0),(6,1.6),(6,4.6),(3.4,4.6)]])
_g('H',7.5,[[(0,0),(0,10)],[(7,0),(7,10)],[(0,5),(7,5)]])
_g('I',4.4,[[(2.2,0),(2.2,10)],[(0.6,10),(3.8,10)],[(0.6,0),(3.8,0)]])
_g('J',6.4,[[(6,10),(6,2.2),(4.6,0.2),(2.2,0),(0.6,1.6)]])
_g('K',7.1,[[(0,0),(0,10)],[(6.2,10),(0.6,4.4)],[(2.2,6),(6.6,0)]])
_g('L',6.3,[[(0,10),(0,0),(6,0)]])
_g('M',8.6,[[(0,0),(0,10),(4,3.8),(8,10),(8,0)]])
_g('N',7.6,[[(0,0),(0,10),(7,0),(7,10)]])
_g('O',7.3,[_ell(3.5,5,3.2,5)])
_g('P',6.6,[[(0,0),(0,10)],[(0,10),(4.5,10),(6,8.1),(6,6.1),(4.5,4.6),(0,4.6)]])
_g('Q',7.3,[_ell(3.5,5,3.2,5),[(4.6,2.2),(7,-1)]])
_g('R',6.9,[[(0,0),(0,10)],[(0,10),(4.5,10),(6,8.1),(6,6.1),(4.5,4.6),(0,4.6)],[(4,4.6),(6.6,0)]])
_g('S',6.6,[[(6,8.6),(4.6,10),(2,10),(0.5,8.5),(0.5,6.6),(2,5.1),(4.9,5.1),(6.4,3.6),(6.4,1.6),(5,0),(2,0),(0.5,1.4)]])
_g('T',7.2,[[(0,10),(7,10)],[(3.5,10),(3.5,0)]])
_g('U',7.6,[[(0,10),(0,2.2),(1.6,0),(5.6,0),(7,2.2),(7,10)]])
_g('V',7.2,[[(0,10),(3.5,0),(7,10)]])
_g('W',8.8,[[(0,10),(2,0),(4.2,7.4),(6.4,0),(8.4,10)]])
_g('X',7.2,[[(0,10),(7,0)],[(0,0),(7,10)]])
_g('Y',7.2,[[(0,10),(3.5,5),(7,10)],[(3.5,5),(3.5,0)]])
_g('Z',7.2,[[(0,10),(7,10),(0,0),(7,0)]])
_g('a',6.4,[[(5.6,7),(2,7),(0.5,5.4),(0.5,1.6),(2,0),(5.6,0)],[(5.6,7),(5.6,0)]])
_g('b',6.9,[[(0.6,10),(0.6,0)],[(0.6,5),(2.2,7),(4.6,7),(6,5),(6,2),(4.6,0),(2.2,0),(0.6,1.6)]])
_g('c',6.0,[[(5.6,5.6),(4,7),(2,7),(0.5,5),(0.5,2),(2,0),(4,0),(5.6,1.4)]])
_g('d',6.9,[[(5.6,10),(5.6,0)],[(5.6,5),(4,7),(1.6,7),(0.2,5),(0.2,2),(1.6,0),(4,0),(5.6,1.6)]])
_g('e',6.4,[[(0.5,3.6),(6,3.6)],[(6,3.6),(6,5),(4.6,7),(2,7),(0.5,5),(0.5,2),(2,0),(4.6,0),(6,1.4)]])
_g('f',4.6,[[(5,10),(3.4,10),(2,8.4),(2,0)],[(0.4,6.6),(4,6.6)]])
_g('g',6.4,[[(5.6,7),(2,7),(0.5,5),(0.5,2),(2,0),(5.6,0)],[(5.6,7),(5.6,-1.8),(4.2,-3.4),(1.6,-3.4),(0.6,-2.4)]])
_g('h',6.9,[[(0.6,10),(0.6,0)],[(0.6,4),(2.2,7),(4.6,7),(6,5),(6,0)]])
_g('i',3.8,[[(1.9,7),(1.9,0)],[(1.9,9.6),(1.9,10)]])
_g('j',4.6,[[(3.6,7),(3.6,-1.8),(2.4,-3.4),(0.6,-3.2)],[(3.6,9.6),(3.6,10)]])
_g('k',6.6,[[(0.6,10),(0.6,0)],[(5.6,7),(1.2,3)],[(2.6,4.6),(6,0)]])
_g('l',3.8,[[(1.9,10),(1.9,0)]])
_g('m',10.2,[[(0.6,7),(0.6,0)],[(0.6,4),(2,7),(3.8,7),(4.8,5.2),(4.8,0)],[(4.8,4),(6.2,7),(8,7),(9.2,5.2),(9.2,0)]])
_g('n',6.9,[[(0.6,7),(0.6,0)],[(0.6,4),(2.2,7),(4.6,7),(6,5),(6,0)]])
_g('o',6.4,[_ell(3,3.5,2.8,3.5)])
_g('p',6.9,[[(0.6,7),(0.6,-3.4)],[(0.6,5),(2.2,7),(4.6,7),(6,5),(6,2),(4.6,0),(2.2,0),(0.6,1.6)]])
_g('q',6.9,[[(5.6,7),(5.6,-3.4)],[(5.6,5),(4,7),(1.6,7),(0.2,5),(0.2,2),(1.6,0),(4,0),(5.6,1.6)]])
_g('r',6.0,[[(0.6,7),(0.6,0)],[(0.6,4),(2.2,7),(4.4,7),(5.8,5.6)]])
_g('s',6.0,[[(5.6,5.8),(4,7),(2,7),(0.5,5.8),(0.5,4.6),(2,3.5),(4.4,3.5),(5.8,2.3),(5.8,1.1),(4.4,0),(2,0),(0.5,1)]])
_g('t',5.4,[[(2.8,10),(2.8,1.6),(3.8,0),(5.2,0.4)],[(0.6,6.6),(5,6.6)]])
_g('u',6.9,[[(0.6,7),(0.6,2),(2.2,0),(5,0)],[(5.8,7),(5.8,0)]])
_g('v',6.4,[[(0,7),(3,0),(6,7)]])
_g('w',8.2,[[(0,7),(1.8,0),(3.8,5.6),(5.8,0),(7.6,7)]])
_g('x',6.4,[[(0,7),(6,0)],[(0,0),(6,7)]])
_g('y',6.4,[[(0,7),(3,0.6)],[(6,7),(3,0.6),(1.8,-2.8),(0.4,-3.4)]])
_g('z',6.4,[[(0,7),(6,7),(0,0),(6,0)]])
_g('0',6.9,[_ell(3.2,5,2.9,5)])
_g('1',6.4,[[(1.8,8.2),(3.8,10),(3.8,0)],[(1.6,0),(6,0)]])
_g('2',6.6,[[(0.8,8.6),(2,10),(4.8,10),(6,8.5),(6,6.6),(0.8,0),(6.2,0)]])
_g('3',6.6,[[(0.8,9),(3,10),(5,10),(6,8.5),(5,6.6),(3,5.6)],[(3,5.6),(5,5.1),(6.2,3.6),(6.2,1.6),(5,0),(2.4,0),(0.8,1)]])
_g('4',6.9,[[(4.6,0),(4.6,10),(0.4,3.4),(6.6,3.4)]])
_g('5',6.6,[[(6,10),(1,10),(1,6.1),(3,6.9),(5.2,6.9),(6.2,5),(6.2,2),(5,0),(2,0),(0.8,1)]])
_g('6',6.6,[[(5.6,9.2),(3.6,10),(1.6,8.2),(0.5,4.2),(0.5,2),(2,0),(4.6,0),(6,1.6),(6,4),(4.6,5.6),(2,5.6),(0.5,4.2)]])
_g('7',6.6,[[(0.4,10),(6.4,10),(3.4,0)]])
_g('8',6.6,[_ell(3.2,7.4,2.3,2.6),_ell(3.2,2.5,2.8,2.5)])
_g('9',6.6,[[(1,0.8),(3,0),(5,1.8),(6,5.8),(6,8),(4.6,10),(2,10),(0.5,8.4),(0.5,6),(2,4.4),(4.6,4.4),(6,5.8)]])
_g(' ',3.4,[])
_g('.',3.6,[[(1.8,0.2),(1.8,0.5)]])
_g(',',3.6,[[(2.2,0.6),(1.6,-1.6)]])
_g(':',3.6,[[(1.8,6.8),(1.8,7.1)],[(1.8,0.2),(1.8,0.5)]])
_g(';',3.6,[[(1.8,6.8),(1.8,7.1)],[(2.2,0.6),(1.6,-1.6)]])
_g('!',3.6,[[(1.8,10),(1.8,2.6)],[(1.8,0.2),(1.8,0.5)]])
_g('?',6.4,[[(0.8,8.6),(2,10),(4.6,10),(5.8,8.5),(5.8,6.6),(3.4,5),(3.4,3.2)],[(3.4,0.2),(3.4,0.5)]])
_g("'",3.2,[[(2,10),(1.5,7.4)]])
_g('"',5.2,[[(1.4,10),(0.9,7.4)],[(3.8,10),(3.3,7.4)]])
_g('-',5.6,[[(0.4,5),(5.2,5)]])
_g('·',3.8,[[(1.9,4.9),(1.9,5.2)]])
_g('/',6.6,[[(6,10),(0.6,-1)]])
_g('(',5.4,[[(4.6,10),(2.2,7.4),(2.2,2.6),(4.6,0)]])
_g(')',5.4,[[(0.8,10),(3.2,7.4),(3.2,2.6),(0.8,0)]])
_g('$',6.6,[[(6,8.6),(4.6,10),(2,10),(0.5,8.5),(0.5,6.6),(2,5.1),(4.9,5.1),(6.4,3.6),(6.4,1.6),(5,0),(2,0),(0.5,1.4)],[(3.2,11),(3.2,-1)]])
_g('%',7.4,[_ell(1.9,8,1.6,1.9),_ell(5.2,2,1.6,1.9),[(6.2,10),(1,0)]])
_g('+',6.4,[[(3.1,8.4),(3.1,1.6)],[(0,5),(6.2,5)]])
_g('&',7.2,[[(5.8,8.2),(4.2,10),(2.2,10),(1.2,8.4),(3.2,4.8),(6,0.8),(4.2,0),(1.6,0),(0.5,1.6),(2.2,4.4),(5.2,7.2)],[(4.4,2.2),(6.8,-0.4)]])
_g('½',7.2,[[(0.4,8),(1.7,10),(1.7,5.2)],[(4.6,10),(1.4,0)],[(3.4,3.4),(4.4,5),(5.9,5),(6.4,3.6),(3.4,0),(6.4,0)]])
_g('→',7.4,[[(0,5),(6.2,5)],[(4,8.2),(6.6,5),(4,1.8)]])
_g('°',4.6,[_ell(2.2,8.6,1.7,1.7)])
_g('×',6.2,[[(0.8,8.2),(5.4,1.8)],[(0.8,1.8),(5.4,8.2)]])
_g('—',10.4,[[(0.4,5),(10,5)]])
_g('–',7.2,[[(0.4,5),(6.8,5)]])
ACC = {'á':'a','é':'e','í':'i','ó':'o','ú':'u','Á':'A','É':'E','Í':'I','Ó':'O','Ú':'U','ñ':'n','Ñ':'N'}
NORM = {'−':'-','‘':"'",'’':"'",'“':'"','”':'"',' ':' '}

def _glyph(ch):
    ch = NORM.get(ch, ch)
    if ch in ACC:
        adv, st = G[ACC[ch]]
        return adv, st + [[(2.4, 11.4), (4.2, 12.6)]]
    return G.get(ch, G['?'])

def text_w(s, size, ls=0.0):
    sc = size * 0.072
    return sum(_glyph(c)[0] * sc + ls for c in s)

def draw_text(x, ybase, s, size, col=INK, bold=False, ls=0.0, italic=False, align='l'):
    sc = size * 0.072
    cap = 10 * sc
    wdt = cap * (0.185 if bold else 0.128)
    w = text_w(s, size, ls)
    if align == 'c': x -= w / 2
    elif align == 'r': x -= w
    cx = x
    for ch in s:
        adv, strokes = _glyph(ch)
        for st in strokes:
            pts = []
            for gx, gy in st:
                px = cx + gx * sc
                py = ybase - gy * sc
                if italic: px += (ybase - py) * 0.16
                pts.append((px, py))
            if len(pts) == 1:
                circle(pts[0][0], pts[0][1], wdt / 2, col)
            else:
                polyline(pts, wdt, col)
        cx += adv * sc + ls
    return w

def wrap(s, size, maxw, ls=0.0):
    words = s.split()
    lines, cur = [], ''
    for wd in words:
        t = (cur + ' ' + wd).strip()
        if text_w(t, size, ls) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = wd
    if cur: lines.append(cur)
    return lines

def draw_wrap(x, ybase, s, size, maxw, col=INK, bold=False, leading=None, maxlines=99, align='l', ls=0.0, italic=False):
    if leading is None: leading = size * 1.28
    lines = wrap(s, size, maxw, ls)[:maxlines]
    for i, ln in enumerate(lines):
        xx = x + (maxw / 2 if align == 'c' else (maxw if align == 'r' else 0))
        draw_text(xx, ybase + i * leading, ln, size, col, bold, ls, italic, align)
    return len(lines)

def hline(x, y, w, col=INK, t=1.2):
    rect(x, y, w, t, col)

def badge(cx, cy, r, txt, fill=RED, tcol=WHITE, size=12):
    circle(cx, cy, r + 1.2, WHITE)
    circle(cx, cy, r, fill)
    draw_text(cx, cy + size * 0.36, txt, size, tcol, True, align='c')

# ---------------- art scenes ----------------
def art_frame(x, y, w, h):
    shadow_rect(x, y, w, h, 3, 4, 0.14)

def lead1_art(x, y, w, h):
    art_frame(x, y, w, h)
    vgrad(x, y, w, h, (64, 140, 160), (18, 62, 96))
    # land: Iran top, Oman bottom
    iran = [(x, y), (x + w * 0.52, y), (x + w * 0.40, y + h * 0.34), (x + w * 0.30, y + h * 0.40), (x, y + h * 0.46)]
    oman = [(x, y + h), (x + w * 0.62, y + h), (x + w * 0.48, y + h * 0.66), (x + w * 0.34, y + h * 0.62), (x, y + h * 0.74)]
    shadow_poly(iran); shadow_poly(oman)
    poly(iran, (222, 196, 148)); poly(oman, (210, 182, 132))
    poly([(x, y), (x + w * 0.52, y), (x + w * 0.46, y + h * 0.16), (x, y + h * 0.2)], (232, 210, 168))
    # channel lanes
    polyline([(x + w * 0.30, y + h * 0.52), (x + w * 0.62, y + h * 0.50), (x + w * 0.97, y + h * 0.54)], 1.4, (150, 200, 218))
    # tankers right
    for tx, ty, s in ((0.72, 0.30, 1.0), (0.80, 0.62, 0.8)):
        bx, by = x + w * tx, y + h * ty
        shadow_poly([(bx, by), (bx + 52 * s, by), (bx + 46 * s, by + 9 * s), (bx + 6 * s, by + 9 * s)], 2, 3, 0.25)
        poly([(bx, by), (bx + 52 * s, by), (bx + 46 * s, by + 9 * s), (bx + 6 * s, by + 9 * s)], (52, 58, 66))
        rect(bx + 8 * s, by - 6 * s, 30 * s, 6 * s, (150, 60, 50))
        rect(bx + 40 * s, by - 9 * s, 8 * s, 9 * s, (220, 220, 214))
    # mines
    for mx, my in ((0.58, 0.44), (0.66, 0.58), (0.54, 0.60)):
        cx, cy = x + w * mx, y + h * my
        for a in range(0, 360, 60):
            line(cx, cy, cx + 6 * math.cos(math.radians(a)), cy + 6 * math.sin(math.radians(a)), 1.6, (30, 30, 30))
        circle(cx, cy, 3.4, (30, 30, 30))
    # drone boat centre with wake
    bx, by = x + w * 0.44, y + h * 0.56
    poly([(bx - 34, by + 12), (bx - 4, by + 6), (bx - 6, by + 16)], (170, 215, 228))
    poly([(bx - 30, by + 20), (bx - 4, by + 12), (bx - 8, by + 24)], (140, 195, 215))
    shadow_poly([(bx, by), (bx + 34, by - 3), (bx + 28, by + 7), (bx + 4, by + 8)], 2, 3, 0.3)
    poly([(bx, by), (bx + 34, by - 3), (bx + 28, by + 7), (bx + 4, by + 8)], (238, 240, 236))
    poly([(bx + 8, by - 6), (bx + 22, by - 7), (bx + 20, by - 1), (bx + 9, by - 1)], (70, 90, 110))
    circle(bx + 15, by - 10, 2.2, RED)
    # F-16 top-left + parachute pilot
    jx, jy = x + w * 0.20, y + h * 0.24
    jet = [(jx, jy + 2), (jx + 18, jy - 3), (jx + 44, jy - 2), (jx + 62, jy + 4), (jx + 44, jy + 7), (jx + 16, jy + 7)]
    shadow_poly(jet, 3, 4, 0.25)
    poly(jet, (76, 92, 112))
    poly([(jx + 22, jy + 5), (jx + 34, jy + 16), (jx + 40, jy + 6)], (54, 68, 88))
    poly([(jx + 4, jy + 1), (jx + 8, jy - 10), (jx + 16, jy - 2)], (54, 68, 88))
    ellipse(jx + 44, jy + 1, 9, 3.4, (185, 212, 232))
    px, py = jx + 30, jy + 28
    poly(bez((px - 15, py), (px, py - 14), (px + 15, py)), (245, 140, 60))
    line(px - 5, py - 9, px - 5, py, 1.4, WHITE); line(px + 5, py - 9, px + 5, py, 1.4, WHITE)
    line(px - 14, py, px, py + 10, 1.2, (240, 240, 240)); line(px + 14, py, px, py + 10, 1.2, (240, 240, 240))
    circle(px, py + 12, 2.6, (245, 210, 170))
    line(px, py + 14, px, py + 21, 2.4, (60, 70, 60))
    line(px, py + 21, px - 4, py + 27, 2, (60, 70, 60)); line(px, py + 21, px + 4, py + 27, 2, (60, 70, 60))
    draw_text(jx - 6, jy - 16, "F-16", 12, WHITE, True)
    draw_text(bx - 8, by - 16, "DRONE BOAT", 11, WHITE, True)
    draw_text(x + w - 8, y + h - 22, "TANKERS", 11, WHITE, True, align='r')
    draw_text(x + 8, y + h - 22, "OMAN", 11, (90, 70, 40), True)
    draw_text(x + w * 0.45, y + 16, "IRAN", 11, (90, 70, 40), True)

def lead2_art(x, y, w, h):
    art_frame(x, y, w, h)
    vgrad(x, y, w, h, (34, 48, 74), (16, 24, 42))
    base = y + h * 0.58
    # ghost +90K bar
    gx = x + 34
    shadow_rect(gx, base - 48, 40, 48, 3, 4, 0.3)
    rect(gx, base - 48, 40, 48, (120, 150, 190))
    poly([(gx, base - 48), (gx + 9, base - 56), (gx + 49, base - 56), (gx + 40, base - 48)], (160, 185, 215))
    poly([(gx + 40, base - 48), (gx + 49, base - 56), (gx + 49, base - 8), (gx + 40, base)], (84, 112, 152))
    draw_text(gx + 20, base - 32, "+90K", 13, WHITE, True, align='c')
    draw_text(gx + 20, base + 16, "FORECAST", 11, (170, 195, 225), True, align='c')
    # -6K red bar below zero
    rx = x + 104
    shadow_rect(rx, base, 40, 22, 3, 4, 0.3)
    rect(rx, base, 40, 22, RED)
    poly([(rx, base + 22), (rx + 9, base + 29), (rx + 49, base + 29), (rx + 40, base + 22)], (150, 24, 34))
    poly([(rx + 40, base), (rx + 49, base + 7), (rx + 49, base + 29), (rx + 40, base + 22)], (140, 22, 32))
    draw_text(rx + 20, base + 16, "-6,000", 12, WHITE, True, align='c')
    line(x + 12, base, x + w * 0.52, base, 2, (220, 228, 240))
    draw_text(x + 12, base - 6, "0", 11, WHITE, True)
    # cracked chip
    cx0, cy0 = x + w * 0.56, y + 15
    shadow_rect(cx0, cy0, 52, 52, 3, 4, 0.35)
    rect(cx0, cy0, 52, 52, (36, 90, 70))
    rect(cx0 + 8, cy0 + 8, 36, 36, (24, 66, 52))
    for i in range(5):
        rect(cx0 - 6, cy0 + 6 + i * 10, 6, 3, GOLD); rect(cx0 + 52, cy0 + 6 + i * 10, 6, 3, GOLD)
        rect(cx0 + 6 + i * 10, cy0 - 6, 3, 6, GOLD); rect(cx0 + 6 + i * 10, cy0 + 52, 3, 6, GOLD)
    polyline([(cx0 + 10, cy0 + 4), (cx0 + 24, cy0 + 20), (cx0 + 18, cy0 + 32), (cx0 + 34, cy0 + 48)], 2.2, (255, 220, 120))
    draw_text(cx0 + 26, cy0 + 70, "AI CHIP", 11, (180, 230, 200), True, align='c')
    # BTC coin + falling chart
    bx, by = x + w * 0.86, y + h * 0.34
    circle(bx + 3, by + 4, 21, (12, 18, 30))
    circle(bx, by, 21, (240, 180, 60))
    circle(bx, by, 16.5, (250, 200, 90))
    draw_text(bx, by + 8, "B", 24, (150, 95, 20), True, align='c')
    pts = [(x + w * 0.70, y + h * 0.76), (x + w * 0.77, y + h * 0.70), (x + w * 0.82, y + h * 0.78), (x + w * 0.89, y + h * 0.84), (x + w * 0.96, y + h * 0.88)]
    polyline(pts, 2.6, (255, 110, 100))
    for p in pts: circle(p[0], p[1], 3, (255, 150, 140))
    draw_text(x + w - 8, y + 72, "BTC $44,077", 12, (255, 200, 130), True, align='r')

def lead3_art(x, y, w, h):
    art_frame(x, y, w, h)
    vgrad(x, y, w, h, (150, 190, 205), (220, 232, 220))
    # isometric highland ridges
    ridges = [((70, 110, 84), 0.30), ((88, 132, 92), 0.48), ((110, 152, 100), 0.66), ((140, 168, 112), 0.84)]
    for i, (col, fy) in enumerate(ridges):
        pts = [(x, y + h)]
        for k in range(7):
            px = x + w * k / 6
            py = y + h * fy + (14 if k % 2 else -10) - i * 2
            pts.append((px, py))
        pts.append((x + w, y + h))
        poly(pts, col)
    # valley town dots
    for tx, ty in ((0.30, 0.70), (0.36, 0.74), (0.42, 0.71), (0.48, 0.75), (0.54, 0.72)):
        rect(x + w * tx, y + h * ty, 9, 6, (240, 235, 220))
        poly([(x + w * tx - 1, y + h * ty), (x + w * tx + 4.5, y + h * ty - 4), (x + w * tx + 10, y + h * ty)], (150, 70, 50))
    # Wamena pin
    px, py = x + w * 0.42, y + h * 0.31
    circle(px, py, 11, WHITE); circle(px, py, 9, RED)
    poly([(px - 5, py + 7), (px + 5, py + 7), (px, py + 18)], RED)
    circle(px, py, 3.4, WHITE)
    draw_text(px + 14, py + 4, "WAMENA", 12, (40, 60, 40), True)
    # counters
    counters = [("62", "DEAD", RED), ("69", "INJURED", (200, 120, 30)), ("11,111", "DISPLACED", NAVY)]
    cw = (w - 24) / 3
    for i, (num, lab, col) in enumerate(counters):
        bx = x + 8 + i * (cw + 4)
        by = y + h - 54
        shadow_rect(bx, by, cw, 28, 2, 3, 0.2)
        rrect(bx, by, cw, 28, 4, WHITE)
        draw_text(bx + cw / 2, by + 15, num, 15, col, True, align='c')
        draw_text(bx + cw / 2, by + 25, lab, 11, GRAY, True, align='c')

def mini_base(x, y, w, h, c1, c2):
    shadow_rect(x, y, w, h, 2, 3, 0.13)
    vgrad(x, y, w, h, c1, c2)

def mini_kyiv(x, y, w, h):
    mini_base(x, y, w, h, (24, 30, 54), (52, 66, 96))
    for i, (bx, bh) in enumerate(((0.08, 26), (0.26, 34), (0.44, 22), (0.62, 30), (0.80, 24))):
        rect(x + w * bx, y + h - bh, 22, bh, (70, 80, 100))
        for wy in range(3):
            rect(x + w * bx + 4, y + h - bh + 5 + wy * 8, 4, 4, (250, 220, 140))
            rect(x + w * bx + 12, y + h - bh + 5 + wy * 8, 4, 4, (250, 220, 140))
    for p0, p1, p2 in (((x+10, y+8), (x+w*0.4, y-2), (x+w*0.66, y+h-24)), ((x+30, y+4), (x+w*0.55, y-4), (x+w*0.84, y+h-20))):
        polyline(bez(p0, p1, p2), 2.6, (255, 170, 90))
        circle(p2[0], p2[1], 7, (255, 190, 90)); circle(p2[0], p2[1], 3.5, (255, 240, 190))
    draw_text(x + w - 6, y + 15, "KYIV", 11, WHITE, True, align='r')

def mini_reko(x, y, w, h):
    mini_base(x, y, w, h, (238, 205, 150), (205, 160, 105))
    poly([(x, y+h), (x+w*0.3, y+h*0.45), (x+w*0.55, y+h*0.62), (x+w*0.8, y+h*0.4), (x+w, y+h)], (190, 145, 92))
    for bx, by in ((0.12, 0.62), (0.30, 0.66), (0.48, 0.63)):
        rect(x + w * bx, y + h * by, 26, 12, (240, 238, 230))
        poly([(x + w * bx - 2, y + h * by), (x + w * bx + 13, y + h * by - 6), (x + w * bx + 28, y + h * by)], (120, 90, 60))
    for hx, hy in ((0.68, 0.22), (0.84, 0.34)):
        cx, cy = x + w * hx, y + h * hy
        ellipse(cx, cy, 13, 5, (60, 66, 74))
        line(cx - 16, cy - 7, cx + 16, cy - 7, 2, (40, 44, 50))
        line(cx + 12, cy, cx + 24, cy - 3, 2.4, (60, 66, 74))
    rect(x + w * 0.66, y + h * 0.72, 34, 12, (200, 120, 50))
    circle(x + w * 0.70, y + h * 0.72 + 13, 4, (40, 40, 40)); circle(x + w * 0.82, y + h * 0.72 + 13, 4, (40, 40, 40))

def mini_sarov(x, y, w, h):
    mini_base(x, y, w, h, (170, 195, 215), (225, 235, 240))
    rect(x, y + h - 12, w, 12, (245, 248, 250))
    dx, dy = x + w * 0.42, y + h - 12
    poly(bez((dx - 34, dy), (dx, dy - 52), (dx + 34, dy)), (150, 165, 180))
    rect(dx - 34, dy - 6, 68, 6, (120, 135, 152))
    for px, py, pr in ((dx + 26, dy - 34, 10), (dx + 38, dy - 42, 13), (dx + 52, dy - 48, 16)):
        circle(px, py, pr, (138, 136, 132))
    circle(dx + 30, dy - 30, 6, (255, 170, 80))
    gx, gy = x + w * 0.80, y + h * 0.52
    circle(gx, gy, 13, WHITE); circle(gx, gy, 11, (240, 200, 60))
    draw_text(gx, gy + 5, "OK", 11, (90, 70, 20), True, align='c')

def mini_tunis(x, y, w, h):
    mini_base(x, y, w, h, (90, 160, 190), (24, 80, 120))
    for i in range(3):
        pts = [(x + w * k / 8, y + h * (0.55 + i * 0.14) + (4 if k % 2 else -3)) for k in range(9)]
        polyline(pts, 2, (190, 225, 240), 0.7)
    bx, by = x + w * 0.38, y + h * 0.44
    poly([(bx - 26, by), (bx + 28, by - 10), (bx + 20, by + 6), (bx - 16, by + 10)], (200, 90, 60))
    rect(bx - 4, by - 14, 16, 8, (240, 235, 225))
    circle(x + w * 0.78, y + h * 0.30, 5, (255, 240, 170))
    poly([(x + w * 0.78, y + h * 0.30), (x + w * 0.55, y + h * 0.42), (x + w * 0.60, y + h * 0.52)], (150, 200, 215))
    draw_text(x + w - 6, y + 15, "MAHDIA", 11, WHITE, True, align='r')

def mini_havana(x, y, w, h):
    mini_base(x, y, w, h, (150, 205, 235), (215, 238, 250))
    dx, dy = x + w * 0.72, y + h - 8
    poly(bez((dx - 22, dy - 14), (dx, dy - 40), (dx + 22, dy - 14)), (235, 228, 210))
    rect(dx - 26, dy - 14, 52, 14, (220, 212, 192))
    px, py = x + w * 0.30, y + h * 0.30
    ellipse(px, py, 24, 6, (240, 240, 238))
    poly([(px - 4, py - 2), (px + 10, py - 12), (px + 16, py - 2)], (200, 70, 60))
    poly([(px - 24, py), (px - 32, py - 9), (px - 26, py + 3)], (200, 70, 60))
    for lx, ly in ((0.42, 0.48), (0.52, 0.60), (0.36, 0.64), (0.60, 0.46), (0.48, 0.78)):
        rect(x + w * lx, y + h * ly, 7, 9, WHITE)

def mini_knesset(x, y, w, h):
    mini_base(x, y, w, h, (244, 238, 222), (232, 224, 202))
    base = y + h - 10
    line(x + 10, base, x + w - 10, base, 2, INK)
    line(x + 34, y + 16, x + w - 10, y + 16, 1.6, RED)
    draw_text(x + w - 8, y + 14, "61 TO WIN", 11, RED, True, align='r')
    for i, (val, col, lab) in enumerate(((48, NAVY, "48"), (46, (120, 120, 120), "46"), (7, GOLD, "7"))):
        bx = x + 36 + i * 46
        bh = max(5, (val / 61) * (h - 26))
        shadow_rect(bx, base - bh, 30, bh, 2, 2, 0.15)
        rect(bx, base - bh, 30, bh, col)
        draw_text(bx + 15, base - bh - 4, lab, 13, col, True, align='c')
    draw_text(x + 36 + 2 * 46 + 15, base - 21, "UTJ", 11, (150, 110, 20), True, align='c')

def mini_caracas(x, y, w, h):
    mini_base(x, y, w, h, (170, 210, 235), (230, 242, 248))
    tx = x + w * 0.22
    rect(tx, y + h * 0.34, 10, h * 0.55, (150, 160, 170))
    rect(tx - 7, y + h * 0.24, 24, 12, (70, 90, 115))
    fx = x + w * 0.48
    line(fx, y + h * 0.20, fx, y + h - 8, 2.4, (80, 80, 80))
    rect(fx, y + h * 0.20, 34, 8, (245, 200, 60)); rect(fx, y + h * 0.20 + 8, 34, 8, (40, 90, 170)); rect(fx, y + h * 0.20 + 16, 34, 8, (200, 50, 50))
    bx = x + w * 0.76
    rrect(bx, y + h * 0.52, 34, 24, 3, (240, 238, 230))
    rect(bx + 6, y + h * 0.52 - 3, 22, 4, (90, 90, 90))
    draw_text(bx + 17, y + h * 0.52 + 17, "2027", 12, NAVY, True, align='c')

def mini_wellington(x, y, w, h):
    mini_base(x, y, w, h, (244, 238, 222), (230, 222, 200))
    for i in range(4):
        rect(x + 16 + i * 3, y + h - 14 - i * 7, 44, 6, WHITE)
        rect(x + 16 + i * 3, y + h - 14 - i * 7, 44, 1.6, (190, 180, 160))
    draw_text(x + 38, y + 20, "19,863", 15, NAVY, True, align='c')
    base = y + h - 12
    for i, (val, col) in enumerate(((58, (200, 60, 60)), (59, NAVY))):
        bx = x + w * 0.58 + i * 34
        bh = val * 0.55
        rect(bx, base - bh, 24, bh, col)
    line(x + w * 0.55, base - 34, x + w - 8, base - 34, 1.8, RED)
    draw_text(x + w - 8, base - 38, "MAJORITY", 11, RED, True, align='r')

def mini_chess(x, y, w, h):
    mini_base(x, y, w, h, (60, 50, 44), (34, 28, 24))
    bx, by, bs = x + 14, y + 12, 9
    for r in range(4):
        for c in range(6):
            rect(bx + c * bs, by + r * bs, bs, bs, (238, 226, 198) if (r + c) % 2 == 0 else (110, 82, 58))
    for px, py, col in ((bx + 18, by + 26, WHITE), (bx + 40, by + 14, (30, 30, 30))):
        circle(px, py - 6, 4.5, col)
        poly([(px - 5, py + 8), (px + 5, py + 8), (px + 3, py - 2), (px - 3, py - 2)], col)
        line(px - 3, py - 11, px + 3, py - 11, 1.8, col); line(px, py - 13, px, py - 9, 1.8, col)
    draw_text(x + w - 10, y + 28, "5½-3½", 16, (255, 220, 150), True, align='r')
    draw_text(x + w - 10, y + 44, "SINDAROV", 11, WHITE, True, align='r')

def mini_yangon(x, y, w, h):
    mini_base(x, y, w, h, (250, 225, 175), (240, 200, 140))
    px, py = x + w * 0.34, y + h - 8
    poly([(px - 26, py), (px, py - 40), (px + 26, py)], GOLD)
    poly([(px - 14, py - 16), (px, py - 40), (px + 14, py - 16)], (220, 170, 70))
    line(px, py - 40, px, py - 48, 2.4, GOLD)
    for i in range(5):
        mx = x + w * 0.58 + i * 15
        circle(mx, y + h - 22, 3.4, (245, 210, 170))
        poly([(mx - 5, y + h - 8), (mx + 5, y + h - 8), (mx + 3, y + h - 18), (mx - 3, y + h - 18)], (235, 120, 30))

MINIS = [mini_kyiv, mini_reko, mini_sarov, mini_tunis, mini_havana, mini_knesset, mini_caracas, mini_wellington, mini_chess, mini_yangon]

# ---------------- map ----------------
LAND = [
 [(-168,66),(-140,70),(-125,71),(-110,68),(-95,69),(-85,66),(-80,62),(-78,58),(-65,50),(-55,47),(-60,44),(-70,42),(-74,39),(-76,35),(-80,32),(-81,26),(-84,30),(-89,29),(-94,29),(-97,26),(-97,22),(-94,18),(-90,21),(-87,21),(-88,16),(-83,9),(-79,9),(-83,15),(-87,13),(-92,15),(-97,16),(-102,18),(-105,20),(-110,23),(-114,29),(-117,33),(-122,37),(-124,42),(-124,47),(-130,54),(-140,60),(-152,60),(-162,58)],
 [(-45,60),(-30,68),(-22,70),(-25,76),(-40,80),(-55,76),(-58,68),(-52,61)],
 [(-79,9),(-72,12),(-64,10),(-55,6),(-50,0),(-44,-3),(-35,-8),(-39,-13),(-40,-20),(-48,-26),(-52,-33),(-58,-39),(-65,-41),(-67,-46),(-69,-52),(-71,-54),(-74,-50),(-73,-44),(-73,-37),(-71,-30),(-70,-20),(-75,-15),(-79,-8),(-81,-4),(-80,1),(-77,4)],
 [(-17,15),(-10,29),(-6,35),(3,37),(10,37),(11,34),(20,32),(30,31),(33,28),(35,24),(38,20),(40,15),(43,12),(48,11),(51,12),(48,5),(42,-2),(40,-10),(38,-18),(36,-22),(33,-26),(28,-33),(20,-35),(17,-32),(15,-27),(12,-18),(13,-10),(9,-1),(9,4),(4,6),(-3,5),(-8,5),(-13,8)],
 [(-9,37),(-9,43),(-2,44),(0,46),(-5,48),(-1,50),(2,51),(5,53),(8,54),(8,57),(12,56),(18,56),(21,55),(24,58),(28,59),(30,60),(23,60),(21,65),(25,66),(30,70),(40,68),(55,69),(70,72),(90,75),(110,74),(130,72),(150,70),(170,66),(178,65),(170,60),(158,52),(156,50),(142,50),(141,45),(135,35),(129,33),(122,31),(120,25),(110,20),(108,12),(105,9),(100,6),(98,10),(94,17),(92,21),(88,22),(86,20),(80,15),(77,8),(72,20),(66,25),(61,25),(57,26),(52,28),(50,29),(48,30),(55,24),(59,22),(55,17),(45,12),(43,12),(40,15),(35,28),(36,36),(30,36),(27,37),(23,36),(19,40),(15,38),(10,44),(3,43),(0,39),(-2,37)],
 [(-5,50),(-3,53),(-5,56),(-3,58),(-1,57),(0,53),(1,51)],
 [(130,31),(133,34),(137,35),(140,36),(141,40),(142,44),(140,42),(139,38),(136,35),(132,33)],
 [(95,5),(100,0),(104,-3),(106,-6),(102,-4),(97,2)],
 [(109,1),(113,4),(117,6),(119,2),(117,-2),(112,-3)],
 [(131,-1),(136,-2),(141,-3),(146,-6),(150,-9),(147,-9),(142,-8),(137,-7),(132,-4)],
 [(105,-6),(110,-7),(114,-8),(114,-9),(106,-8)],
 [(120,18),(122,16),(121,13),(122,10),(120,8),(119,12)],
 [(113,-22),(114,-28),(115,-34),(118,-35),(124,-33),(130,-32),(132,-32),(135,-35),(138,-35),(140,-38),(145,-38),(150,-37),(153,-32),(153,-27),(151,-24),(149,-20),(146,-19),(142,-11),(142,-14),(141,-17),(136,-15),(135,-12),(132,-11),(130,-12),(126,-14),(122,-17),(118,-20)],
 [(167,-45),(169,-43),(172,-41),(174,-39),(176,-38),(178,-37),(176,-40),(174,-41),(172,-43),(169,-46)],
 [(43,-12),(47,-13),(50,-16),(49,-20),(47,-24),(45,-25),(44,-22),(43,-18)],
]

def chaikin(pts, iters=2):
    p = list(pts)
    for _ in range(iters):
        q = []
        n = len(p)
        for i in range(n):
            a, b = p[i], p[(i + 1) % n]
            q.append((a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25))
            q.append((a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75))
        p = q
    return p

PINS = {1:(26.56,56.25),2:(38.89,-77.03),3:(-4.10,138.95),4:(50.45,30.52),5:(29.00,61.80),6:(54.92,43.32),7:(35.50,11.06),8:(23.11,-82.36),9:(31.77,35.21),10:(10.48,-66.90),11:(-41.28,174.77),12:(46.20,6.14),13:(16.80,96.16),14:(35.68,139.69),15:(51.51,-0.13),16:(40.71,-74.00),17:(31.13,-97.73),18:(38.99,-76.88),19:(37.56,126.97),20:(32.62,36.10),21:(46.20,6.14),22:(48.85,2.35),23:(40.41,-3.70),24:(-18.91,47.52),25:(15.50,32.56),26:(-33.96,25.60),27:(53.96,-1.08),28:(37.35,-121.95),29:(37.77,-122.41),30:(37.56,126.97),31:(1.35,103.82),32:(26.16,56.24),33:(26.56,56.25),34:(-2.53,140.70),35:(46.20,6.14),36:(24.66,-81.45)}
NAMES = {1:"Hormuz",2:"Washington",3:"Wamena",4:"Kyiv",5:"Reko Diq",6:"Sarov",7:"Mahdia",8:"Havana",9:"Jerusalem",10:"Caracas",11:"Wellington",12:"Geneva",13:"Yangon",14:"Tokyo",15:"London",16:"New York",17:"Fort Hood",18:"Greenbelt",19:"Seoul",20:"Daraa",21:"Geneva",22:"Paris",23:"Madrid",24:"Madagascar",25:"Khartoum",26:"Gqeberha",27:"York",28:"Santa Clara",29:"San Francisco",30:"Seoul",31:"Singapore",32:"Khasab",33:"Hormuz",34:"Jayapura",35:"Geneva",36:"Florida Keys"}

def draw_map(mx, my, mw, mh):
    latmax, latmin = 57.0, -44.0
    def proj(lat, lon):
        return (mx + (lon + 180) / 360 * mw, my + (latmax - lat) / (latmax - latmin) * mh)
    vgrad(mx, my, mw, mh, (196, 222, 235), (168, 205, 228))
    polys = []
    for land in LAND:
        pts = [proj(lat, lon) for lon, lat in chaikin(land, 2)]
        polys.append(pts)
        poly(pts, (236, 224, 192))
        polyline(pts, 0.9, (160, 140, 100), close=True)
    # dotted relief inside land
    def inside(px, py, pts):
        c = False
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
            if (y1 <= py < y2) or (y2 <= py < y1):
                if px < x1 + (py - y1) * (x2 - x1) / (y2 - y1): c = not c
        return c
    gy = my + 4
    while gy < my + mh - 2:
        gx = mx + 4
        while gx < mx + mw - 2:
            for pts in polys:
                if inside(gx, gy, pts):
                    circle(gx, gy, 0.9, (198, 178, 138)); break
            gx += 7
        gy += 7
    rect(mx, my, mw, 1.2, (120, 150, 175)); rect(mx, my + mh - 1.2, mw, 1.2, (120, 150, 175))
    rect(mx, my, 1.2, mh, (120, 150, 175)); rect(mx + mw - 1.2, my, 1.2, mh, (120, 150, 175))

    def disc_at(cx, cy, txt, r=10):
        circle(cx + 1.5, cy + 2, r, (140, 165, 185))
        circle(cx, cy, r + 1.3, WHITE)
        circle(cx, cy, r, RED)
        draw_text(cx, cy + 4.3, txt, 12, WHITE, True, align='c')

    def pill_at(cx, cy, txt):
        tw = text_w(txt, 12, 0) + 14
        rrect(cx - tw / 2 + 1.5, cy - 9 + 2, tw, 18, 9, (140, 165, 185))
        rrect(cx - tw / 2 - 1, cy - 10, tw + 2, 20, 10, WHITE)
        rrect(cx - tw / 2, cy - 9, tw, 18, 9, RED)
        draw_text(cx, cy + 4.3, txt, 12, WHITE, True, align='c')

    def leader(num, dx, dy, txt=None, pill=False, r=9):
        lat, lon = PINS[num]
        tx, ty = proj(lat, lon)
        line(tx, ty, dx, dy, 1.1, (100, 80, 55))
        circle(tx, ty, 2.6, WHITE); circle(tx, ty, 1.9, RED)
        if pill: pill_at(dx, dy, txt)
        else: disc_at(dx, dy, txt or str(num), r)

    def callout(bx, by, bw, bh, label):
        rrect(bx + 2, by + 2, bw, bh, 4, (140, 165, 185))
        rrect(bx, by, bw, bh, 4, WHITE)
        draw_text(bx + bw / 2, by + 11, label, 11, NAVY, True, align='c')

    # isolated discs at true position
    for num in (5, 17, 25):
        lat, lon = PINS[num]
        cx, cy = proj(lat, lon)
        disc_at(cx, cy, str(num), 11)
    leader(26, *proj(-31, 27), r=10)
    # EUROPE callout over Atlantic (discs 15, 27, 22, 23)
    bx, by = mx + 122, my + 1
    callout(bx, by, 48, 44, "EUROPE")
    leader(15, bx + 13, by + 20, r=8); leader(27, bx + 35, by + 20, r=8)
    leader(22, bx + 13, by + 36, r=8); leader(23, bx + 35, by + 36, r=8)
    # east Europe / Med discs in sea spaces
    leader(4, *proj(45, 35), r=9)
    leader(6, *proj(44, 54), r=9)
    leader(12, mx + 164, my + 14, r=8.5)
    leader(21, mx + 175, my + 17, r=8.5)
    leader(35, mx + 186, my + 20, r=8.5)
    leader(7, mx + 176, my + 27, r=8.5)
    # US EAST callout over Atlantic
    ux, uy = mx + 111, my + 47
    callout(ux, uy, 66, 44, "US EAST")
    leader(2, ux + 13, uy + 20, r=8); leader(16, ux + 33, uy + 20, r=8); leader(18, ux + 53, uy + 20, r=8)
    leader(8, ux + 23, uy + 36, r=8); leader(36, ux + 43, uy + 36, r=8)
    # US West Pacific discs + Caracas
    leader(28, *proj(41, -134), r=9)
    leader(29, *proj(30, -129), r=9)
    leader(10, *proj(17, -72), r=9)
    # MIDEAST callout over Indian Ocean
    ax, ay = mx + 210, my + 47
    callout(ax, ay, 60, 44, "MIDEAST")
    leader(1, ax + 12, ay + 20, r=8); leader(33, ax + 31, ay + 20, r=8); leader(32, ax + 50, ay + 20, r=8)
    leader(9, ax + 21, ay + 36, r=8); leader(20, ax + 40, ay + 36, r=8)
    _lat, _lon = PINS[24]
    disc_at(*proj(_lat, _lon), "24", 11)
    leader(31, *proj(6, 122), r=9)
    # ASIA discs over Pacific + Bay of Bengal
    leader(19, mx + 280, my + 24, r=8.5)
    leader(30, mx + 290, my + 28, r=8.5)
    leader(14, mx + 302, my + 20, r=9)
    leader(13, *proj(12, 88), r=9)
    # Papua + NZ discs
    leader(3, *proj(-11, 135), r=9)
    leader(34, *proj(4, 146), r=9)
    leader(11, *proj(-35, 170), r=8.5)

# ---------------- page layout ----------------
def build():
    rect(0, 0, FW, FH, PAPER)
    MX, CW = 28, 968
    # header
    draw_text(MX, 26, "THE WORLD IN ONE DAY", 11, RED, True, ls=2.2)
    draw_text(MX + CW, 26, "CUT-OFF 05:30 UTC", 11, GRAY, True, ls=1.6, align='r')
    draw_text(MX, 58, "Saturday 5 December 2026", 33, INK, True)
    draw_text(MX + CW, 42, "36 STORIES", 17, RED, True, align='r')
    draw_text(MX + CW, 58, "6 REGIONS · ONE PAGE", 11, GRAY, True, ls=1.2, align='r')
    hline(MX, 64, CW, INK, 2.2); hline(MX, 68.5, CW, INK, 0.9)
    draw_text(MX, 86, "F-16 down in Hormuz, pilot saved — US loses 6,000 jobs as Bitcoin plunges — Papua: 62 dead", 13.5, RED, True, italic=True)
    hline(MX, 92, CW, LGRAY, 1)
    # stat strip
    stats = [("-6,000", "US JOBS LOST IN NOVEMBER"), ("$44,077", "BITCOIN AT 04:10 UTC"), ("62", "PAPUA RIOT DEAD"),
             ("-7.81%", "NVIDIA FRIDAY CLOSE"), ("5½-3½", "SINDAROV LEADS GUKESH"), ("3.2%", "OECD 2026 WORLD GROWTH")]
    sw = CW / 6
    for i, (num, cap) in enumerate(stats):
        sx = MX + i * sw
        if i: rect(sx, 98, 1, 34, LGRAY)
        draw_text(sx + sw / 2, 116, num, 21, RED, True, align='c')
        draw_text(sx + sw / 2, 131, cap, 11, GRAY, True, align='c')
    # timeline
    ty = 138
    rect(MX, ty, CW, 46, NAVY_D)
    draw_text(MX + 12, ty + 19, "THE DAY IN UTC", 12, WHITE, True, ls=1.2)
    draw_text(MX + 12, ty + 34, "4 DEC 13:30 → 5 DEC 04:38 UTC", 11, (170, 195, 225), True, ls=0.4)
    events = [("13:30", "PAYROLLS -6,000 SHOCKS"), ("15:55", "HAVANA JET UP"), ("17:44", "MADAGASCAR WARRANT"), ("19:30", "TUNISIA 23 DROWN"),
              ("21:00", "NASDAQ -2.37% CLOSE"), ("21:28", "REKO DIQ ATTACK"), ("23:05", "BITCOIN LOW $41,541"), ("04:38", "NZ RECOUNT HOLDS")]
    ex0, ew = MX + 188, (CW - 188) / 8
    for i, (tm, lab) in enumerate(events):
        ex = ex0 + i * ew
        if i: rect(ex, ty + 6, 1, 34, (70, 100, 140))
        draw_text(ex + ew / 2, ty + 17, tm, 12.5, (255, 214, 120), True, align='c')
        draw_wrap(ex + 3, ty + 29, lab, 11, ew - 6, WHITE, True, leading=12, maxlines=2, align='c')
    # leads
    leads = [
        (lead1_art, "MUSANDAM / STRAIT OF HORMUZ — MIDDLE EAST", "F-16 down in Hormuz, pilot plucked from sea by drone boat",
         "A U.S. F-16 went down near Hormuz Friday; a drone boat rescued the pilot first, then Air Force rescuers, CENTCOM said. Trump: 'great shape'; cause unknown. CNN sources cite initial shootdown indications. Tanker attacks: Mon, Wed, Fri.",
         "CNN · CENTCOM · WSJ"),
        (lead2_art, "WASHINGTON / NEW YORK — AMERICAS", "America loses jobs, AI cracks, Bitcoin plunges to $44,077",
         "The U.S. lost 6,000 jobs in November vs +90,000 forecast; unemployment 4.0% as 178,000 left the labour force (BLS). Nasdaq -2.37% to 24,186.78; Nvidia -7.81% to $138.81. Bitcoin $44,077 at 04:10 UTC, -15.2% in 24h.",
         "REUTERS · BLS · WSJ · COINGECKO"),
        (lead3_art, "WAMENA, HIGHLAND PAPUA — ASIA-PACIFIC", "Papua unrest leaves 62 dead, 11,111 driven from homes",
         "62 died (39 in Wamena), 69 injured, 11,111 displaced (8,722 Wamena), police said Friday. Violence followed the 1 Dec independence-anniversary and a Kendari dormitory attack. No higher toll verified Saturday morning.",
         "AP · REUTERS · INDONESIA POLICE"),
    ]
    ly = 190
    lw = (CW - 32) / 3
    for i, (art, dat, head, body, src) in enumerate(leads):
        lx = MX + i * (lw + 16)
        art(lx, ly, lw, 110)
        rect(lx, ly + 94, lw, 16, (24, 24, 22))
        draw_text(lx + 8, ly + 106, dat, 11, WHITE, True)
        badge(lx + 16, ly + 16, 11, str(i + 1), RED, WHITE, 13)
        draw_wrap(lx, ly + 132, head, 22, lw, INK, True, leading=25, maxlines=2)
        draw_wrap(lx, ly + 186, body, 13, lw, (40, 40, 38), False, leading=16, maxlines=4)
        draw_text(lx, ly + 252, src, 11, RED, True)
    # grid
    gy = 454
    draw_text(MX, gy, "MORE TOP STORIES", 16, INK, True, ls=1.4)
    draw_text(MX + CW, gy, "4-13", 12, GRAY, True, align='r')
    hline(MX, gy + 5, CW, RED, 1.6)
    grid = [
        ("KYIV — EUROPE", "Ballistic missiles hit Kyiv: two dead, twelve wounded", "Alert lifted after an hour; two boys, 16, among wounded."),
        ("REKO DIQ — ASIA-PACIFIC", "Militants seize hostages at Pakistan copper giant", "Several hostages incl. foreigners; rescue operation under way."),
        ("SAROV — EUROPE", "Blast kills five at Russia's secret nuclear city", "Charge self-detonated Thu; radiation normal, officials said."),
        ("TUNIS / MAHDIA — AFRICA", "23 migrants drown off Tunisia, four of them children", "15 rescued; searches continued into the night off Maloulch."),
        ("HAVANA — AMERICAS", "Mystery plane rains 'free elections' leaflets on Havana", "Plane landed in Florida Keys; Cuba scrambled a jet."),
        ("JERUSALEM — MIDDLE EAST", "Eisenkot races Sunday deadline to replace Netanyahu", "Bloc holds 48 seats, needs 61; UTJ's 7 seats pivotal."),
        ("CARACAS — AMERICAS", "González comes home; opposition demands 2027 vote", "Landed Thu after 27 months' exile; greeted by Machado."),
        ("WELLINGTON — ASIA-PACIFIC", "Recount holds Labour seat, blocking Luxon majority", "McAnulty confirmed with 19,863 votes in Wairarapa."),
        ("GENEVA — EUROPE", "Sindarov survives Gukesh gamble, leads 5½-3½", "Game 9 drawn in 41 moves; two points from the title."),
        ("YANGON — ASIA-PACIFIC", "Monks lead marches against genocide verdict", "Hundreds marched Fri against the ICJ Rohingya ruling."),
    ]
    cw5 = (CW - 48) / 5
    for i, (dat, head, body) in enumerate(grid):
        gx = MX + (i % 5) * (cw5 + 12)
        gyy = gy + 12 + (i // 5) * 132
        MINIS[i](gx, gyy, cw5, 56)
        rect(gx, gyy + 42, cw5, 14, (24, 24, 22))
        draw_text(gx + 6, gyy + 52.5, dat, 11, WHITE, True)
        badge(gx + 14, gyy + 14, 10, str(i + 4), RED, WHITE, 12)
        draw_wrap(gx, gyy + 74, head, 15, cw5, INK, True, leading=18, maxlines=2)
        draw_wrap(gx, gyy + 108, body, 13, cw5, (40, 40, 38), False, leading=15.5, maxlines=2)
    # wires + map band
    by = 738
    draw_text(MX, by, "WIRES", 14, INK, True, ls=1.4)
    draw_text(MX + 520, by, "WHERE IT HAPPENED", 14, INK, True, ls=1.4)
    hline(MX, by + 5, 520, NAVY, 1.4); hline(MX + 520, by + 5, CW - 520, NAVY, 1.4)
    wires = [
        (14, "ASIA FUTURES STEADY", "Nikkei 60,150 · HS 22,352"), (15, "GOLD NEAR $3,800", "Brent $91.63"),
        (16, "FED HIKE PRICED", "25bp Wed · 94.6%"), (17, "EXECUTION CLEARED", "Hasan Sat 13:00 CT"),
        (18, "BOLTON JAILED", "6 months · $2.25m fine"), (19, "YOON SENTENCE CUT", "30 → 23 years"),
        (20, "SIX KILLED IN SYRIA", "Israel: gunmen, south"), (21, "LAGARDE TO CHAIR WEF", "From late March"),
        (22, "OECD LIFTS GROWTH", "3.2% for 2026"), (23, "SPAIN LEANS RIGHT", "PP-Vox 184 seats"),
        (24, "MADAGASCAR WARRANT", "Ex-president Rajoelina"), (25, "UAE QUITS SUDAN QUAD", "Khartoum welcomes exit"),
        (26, "STUBBS 136", "S. Africa beat Bangladesh"), (27, "CHANG 6-0 WILLIAMS", "York whitewash"),
        (28, "NVIDIA MISSES 10-Q", "Control weakness cited"), (29, "OPENAI STUCK $50BN", "Misses Q4 target"),
        (30, "KOSPI -5% FRIDAY", "5,241.55 close"), (31, "$3.7BN LIQUIDATED", "Fear gauge hits 9"),
        (32, "IRAN: 3 TANKERS MINED", "Claim flagged"), (33, "US KILLS MINE DRONE", "Second this week"),
        (34, "PAPUA TROOPS DUE SAT", "Services restored"), (35, "GAME 10 SUNDAY", "Gukesh White, must win"),
        (36, "HAVANA PILOT + DOG", "Landed in Keys"),
    ]
    wcol_w = 254
    for i, (num, head, det) in enumerate(wires):
        wx = MX + (i % 2) * (wcol_w + 12)
        wy = by + 21 + (i // 2) * 13.2
        draw_text(wx, wy, str(num), 12, RED, True)
        nw = text_w(str(num), 12) + 5
        draw_text(wx + nw, wy, head, 12, INK, True)
        hw = text_w(head, 12, 0)
        draw_text(wx + nw + hw + 4, wy, "· " + det, 12, (70, 68, 62), False)
    # map + legend (legend clear of date check below)
    mapw, maph = 328, 92
    mapx, mapy = MX + 520 + (CW - 520 - mapw) / 2, by + 11
    draw_map(mapx, mapy, mapw, maph)
    legx, legy = MX + 526, mapy + maph + 11
    legw = CW - 526
    for n in range(1, 37):
        col, row = (n - 1) % 6, (n - 1) // 6
        lx = legx + col * (legw / 6)
        lyy = legy + row * 10.9
        draw_text(lx, lyy, str(n), 11, RED, True)
        draw_text(lx + text_w(str(n), 11) + 3, lyy, NAMES[n], 11, (40, 40, 38), False)
    # date check band
    dy = 916
    rrect(MX, dy, CW, 68, 5, (252, 248, 240))
    polyline([(MX, dy + 5), (MX, dy + 63), (MX + 5, dy + 68), (MX + CW - 5, dy + 68), (MX + CW, dy + 63), (MX + CW, dy + 5), (MX + CW - 5, dy), (MX + 5, dy)], 1.6, RED, close=True)
    rect(MX + 10, dy - 7, 118, 14, PAPER)
    draw_text(MX + 16, dy + 3, "DATE CHECK", 13, RED, True, ls=1.2)
    buckets = [
        ("NEW IN THIS EDITION", "BTC $44k plunge; Reko Diq attack; NZ recount."),
        ("HAPPENED 5 DEC", "BTC $44,077 04:10 UTC; recount 04:38; rescue on."),
        ("EARLIER, REPORTED 5 DEC", "Payrolls Fri; Kyiv Fri night; F-16 Fri; Papua Fri."),
        ("BACKGROUND ONLY", "Papua 1 Dec; ICJ 19 Nov; Spain vote 29 Nov."),
        ("STILL TO COME", "Chess Sun; Eisenkot Sun; Fed Wed 9 Dec."),
        ("UNVERIFIED — FLAGGED", "Shootdown unconfirmed; mines disputed; Reko Diq counts conflict; Papua police-only."),
    ]
    bw = (CW - 20) / 6
    for i, (lab, txt) in enumerate(buckets):
        bx = MX + 10 + i * bw
        if i: rect(bx - 4, dy + 8, 1, 52, (232, 200, 195))
        draw_wrap(bx, dy + 16, lab, 11, bw - 8, RED, True, leading=12.5, maxlines=2)
        if i == 5:
            draw_wrap(bx, dy + 41, txt, 11, bw - 8, (40, 40, 38), False, leading=11.5, maxlines=3)
        else:
            draw_wrap(bx, dy + 43, txt, 11, bw - 8, (40, 40, 38), False, leading=12, maxlines=2)
    # sources + footer
    draw_text(MX, 993, "Sources: Reuters · AP · AFP · CNN · WSJ · BLS · CENTCOM · OECD · FedWatch · NZ Electoral Commission · Indonesia Police · FIDE · CoinGecko · CoinGlass — Cut-off 05:30 UTC, Saturday 5 December 2026.", 11, GRAY, False)
    hline(MX, 998, CW, LGRAY, 1)
    draw_text(MX, 1012, "THE WORLD IN ONE DAY", 12, INK, True, ls=1.2)
    draw_text(MX + CW, 1012, "SATURDAY 5 DECEMBER 2026 · ONE PAGE", 11, GRAY, True, ls=1, align='r')

# ---------------- output ----------------
def downsample():
    out = bytearray(FW * FH * 3)
    W3 = W * 3
    c = cv
    for oy in range(FH):
        y0 = oy * SS * W3
        o = oy * FW * 3
        for ox in range(FW):
            i = y0 + ox * 12
            j = i + W3; k = j + W3; m = k + W3
            r = c[i]+c[i+3]+c[i+6]+c[i+9] + c[j]+c[j+3]+c[j+6]+c[j+9] + c[k]+c[k+3]+c[k+6]+c[k+9] + c[m]+c[m+3]+c[m+6]+c[m+9]
            g = c[i+1]+c[i+4]+c[i+7]+c[i+10] + c[j+1]+c[j+4]+c[j+7]+c[j+10] + c[k+1]+c[k+4]+c[k+7]+c[k+10] + c[m+1]+c[m+4]+c[m+7]+c[m+10]
            b = c[i+2]+c[i+5]+c[i+8]+c[i+11] + c[j+2]+c[j+5]+c[j+8]+c[j+11] + c[k+2]+c[k+5]+c[k+8]+c[k+11] + c[m+2]+c[m+5]+c[m+8]+c[m+11]
            out[o] = r >> 4; out[o+1] = g >> 4; out[o+2] = b >> 4
            o += 3
    return out

def write_png(path, px):
    raw = bytearray()
    stride = FW * 3
    for y in range(FH):
        raw.append(0)
        raw += px[y * stride:(y + 1) * stride]
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", FW, FH, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)

def main():
    build()
    px = downsample()
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    write_png(os.path.join(outdir, "entry.png"), px)

if __name__ == "__main__":
    main()
