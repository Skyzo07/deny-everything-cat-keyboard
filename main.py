#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.
Pure-stdlib rasterizer: draws one 1024x1024 PNG to /output/entry.png
(falls back to ./entry.png when /output is not writable).
"""
import math, os, struct, zlib

S = 2                 # supersample factor
W = H = 1024
PW, PH = W * S, H * S
px = bytearray(PW * PH * 3)

def C(hexs):
    return bytes((int(hexs[1:3], 16), int(hexs[3:5], 16), int(hexs[5:7], 16)))

def span(y, x0, x1, col):
    if y < 0 or y >= PH:
        return
    x0 = max(0, int(x0)); x1 = min(PW - 1, int(x1))
    if x1 < x0:
        return
    i = (y * PW + x0) * 3
    px[i:i + (x1 - x0 + 1) * 3] = col * (x1 - x0 + 1)

def ellipse(cx, cy, rx, ry, col):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(y, cx - dx, cx + dx, col)

def ring(cx, cy, rx, ry, thick, col):
    cx, cy, rx, ry, thick = cx * S, cy * S, rx * S, ry * S, thick * S
    irx, iry = rx - thick, ry - thick
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        ti = (y - cy) / iry if iry > 0 else 2
        if abs(ti) < 1:
            dxi = irx * math.sqrt(1 - ti * ti)
            span(y, cx - dx, cx - dxi, col)
            span(y, cx + dxi, cx + dx, col)
        else:
            span(y, cx - dx, cx + dx, col)

def rrect(x0, y0, x1, y1, r, col):
    x0, y0, x1, y1, r = x0 * S, y0 * S, x1 * S, y1 * S, r * S
    for y in range(int(y0), int(y1) + 1):
        if y < y0 + r:
            dy = y0 + r - y
            dx = r - math.sqrt(max(0, r * r - dy * dy))
        elif y > y1 - r:
            dy = y - (y1 - r)
            dx = r - math.sqrt(max(0, r * r - dy * dy))
        else:
            dx = 0
        span(y, x0 + dx, x1 - dx, col)

def poly(pts, col):
    pts = [(x * S, y * S) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], col)

def line(x0, y0, x1, y1, thick, col):
    d = math.hypot(x1 - x0, y1 - y0) or 1
    nx, ny = -(y1 - y0) / d * thick / 2, (x1 - x0) / d * thick / 2
    poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], col)
    ellipse(x0, y0, thick / 2, thick / 2, col)
    ellipse(x1, y1, thick / 2, thick / 2, col)

def arc(cx, cy, rx, ry, a0, a1, thick, col):
    steps = max(8, int(abs(a1 - a0) * 40))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], thick, col)
        prev = p

# ---- 5x7 bitmap font -------------------------------------------------------
FONT = {
 'A':"01110 10001 10001 11111 10001 10001 10001",'B':"11110 10001 10001 11110 10001 10001 11110",
 'C':"01110 10001 10000 10000 10000 10001 01110",'D':"11100 10010 10001 10001 10001 10010 11100",
 'E':"11111 10000 10000 11110 10000 10000 11111",'F':"11111 10000 10000 11110 10000 10000 10000",
 'G':"01110 10001 10000 10111 10001 10001 01111",'H':"10001 10001 10001 11111 10001 10001 10001",
 'I':"01110 00100 00100 00100 00100 00100 01110",'J':"00111 00010 00010 00010 00010 10010 01100",
 'K':"10001 10010 10100 11000 10100 10010 10001",'L':"10000 10000 10000 10000 10000 10000 11111",
 'M':"10001 11011 10101 10101 10001 10001 10001",'N':"10001 11001 10101 10011 10001 10001 10001",
 'O':"01110 10001 10001 10001 10001 10001 01110",'P':"11110 10001 10001 11110 10000 10000 10000",
 'Q':"01110 10001 10001 10001 10101 10010 01101",'R':"11110 10001 10001 11110 10100 10010 10001",
 'S':"01111 10000 10000 01110 00001 00001 11110",'T':"11111 00100 00100 00100 00100 00100 00100",
 'U':"10001 10001 10001 10001 10001 10001 01110",'V':"10001 10001 10001 10001 10001 01010 00100",
 'W':"10001 10001 10001 10101 10101 10101 01010",'X':"10001 01010 00100 00100 00100 01010 10001",
 'Y':"10001 10001 01010 00100 00100 00100 00100",'Z':"11111 00001 00010 00100 01000 10000 11111",
 '0':"01110 10001 10011 10101 11001 10001 01110",'1':"00100 01100 00100 00100 00100 00100 01110",
 '9':"01110 10001 10001 01111 00001 00001 01110",
 ';':"00000 00100 00100 00000 00100 00100 01000",',':"00000 00000 00000 00000 00100 00100 01000",
 '.':"00000 00000 00000 00000 00000 00110 00110",'!':"00100 00100 00100 00100 00100 00000 00100",
 '?':"01110 10001 00001 00110 00100 00000 00100",':':"00000 00110 00110 00000 00110 00110 00000",
 '-':"00000 00000 00000 01110 00000 00000 00000",'/':"00001 00010 00010 00100 01000 01000 10000",
 ' ':"00000 00000 00000 00000 00000 00000 00000",
}
def text(x, y, s, scale, col, bold=False):
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' ']).split()
        for row, bits in enumerate(glyph):
            for ci, b in enumerate(bits):
                if b == '1':
                    rrect(cx + ci * scale, y + row * scale,
                          cx + (ci + 1) * scale, y + (row + 1) * scale,
                          scale * 0.16, col)
                    if bold:
                        rrect(cx + ci * scale + scale * 0.45, y + row * scale,
                              cx + (ci + 1) * scale + scale * 0.45,
                              y + (row + 1) * scale, scale * 0.16, col)
        cx += scale * 6.4
    return cx

def text_w(s, scale):
    return len(s) * scale * 6.4

# ---- palette ---------------------------------------------------------------
NAVY, NAVY2 = C('#1b2340'), C('#2a3560')
BEZEL, SCREEN, SCREEN2 = C('#23262e'), C('#dff6ff'), C('#bfe9f7')
INK, GREEN, RED = C('#20303c'), C('#12a150'), C('#e23b3b')
DESK, DESK2 = C('#8a5a34'), C('#6f4525')
KB, KEY, KEYSH = C('#3a3f4a'), C('#e8eaf0'), C('#c9ccd6')
FUR, FURD, CREAM = C('#f59a3c'), C('#d97a24'), C('#fff1dc')
PINK, DARK = C('#ff9db0'), C('#2b1c12')
GOLD, WHITE = C('#ffd23e'), C('#ffffff')

# ---- background: night room + desk ----------------------------------------
for y in range(PH):
    t = y / PH
    if t < 0.58:
        col = bytes(int(NAVY[i] + (NAVY2[i] - NAVY[i]) * t / 0.58) for i in range(3))
    else:
        col = bytes(int(DESK[i] + (DESK2[i] - DESK[i]) * (t - 0.58) / 0.42) for i in range(3))
    span(y, 0, PW - 1, col)
# wall stars / glow dots
for (x, y, r) in [(60,90,5),(960,70,6),(905,180,4),(45,300,4),(975,330,5),(120,180,3)]:
    ellipse(x, y, r, r, C('#ffe9a3'))

# ---- monitor ---------------------------------------------------------------
rrect(78, 46, 946, 566, 34, BEZEL)
rrect(104, 72, 920, 512, 20, SCREEN)
rrect(104, 72, 920, 128, 20, SCREEN2)
for i, cc in enumerate(['#e23b3b', '#ffd23e', '#12a150']):
    ellipse(140 + i * 42, 100, 13, 13, C(cc))
text(300, 84, 'MAIL - DRAFT', 4.6, INK, bold=True)
# gibberish the cat typed
text(132, 148, 'ASDFGHJKL;;', 7.5, INK, bold=True)
text(132, 220, 'QWERTYUIOP', 7.5, INK, bold=True)
text(132, 292, 'ZXCVBNM,,,', 7.5, C('#5a7182'), bold=True)
text(688, 396, ';;;;!!', 6, INK, bold=True)
text(688, 452, 'ASDF;;', 6, C('#5a7182'), bold=True)
# big SENT stamp, top right of screen
ring(802, 218, 98, 80, 10, GREEN)
text(802 - text_w('SENT!', 7.0) / 2, 184, 'SENT!', 7.0, GREEN, bold=True)
line(766, 262, 790, 284, 12, GREEN)
line(790, 284, 842, 236, 12, GREEN)
# monitor stand
poly([(452, 566), (572, 566), (606, 640), (418, 640)], BEZEL)
rrect(372, 632, 652, 660, 14, BEZEL)

# ---- keyboard (foreground, cat sits ON it) ---------------------------------
rrect(46, 688, 978, 986, 36, C('#262a33'))
rrect(46, 688, 978, 962, 36, KB)
rows = [(716, 13, 0), (782, 13, 18), (848, 12, 34)]
for (ky, n, off) in rows:
    for i in range(n):
        kx = 76 + off + i * 66
        if kx > 880:
            break
        rrect(kx, ky + 6, kx + 56, ky + 56, 10, KEYSH)
        rrect(kx, ky, kx + 56, ky + 50, 10, KEY)
# spacebar
rrect(300, 914, 640, 956, 12, KEYSH)
rrect(300, 908, 640, 950, 12, KEY)
# red ENTER key, right side — the crime scene
rrect(694, 848, 936, 922, 14, C('#a81f1f'))
rrect(694, 840, 936, 914, 14, RED)
text(706, 866, 'ENTER', 4.4, WHITE, bold=True)
# glow ring around ENTER
ring(815, 878, 150, 66, 7, C('#ffb3b3'))

# ---- cat tail curling around keyboard left ---------------------------------
arc(210, 900, 150, 74, math.radians(150), math.radians(395), 52, FUR)
arc(210, 900, 150, 74, math.radians(330), math.radians(395), 52, FURD)

# ---- cat body sitting on keyboard ------------------------------------------
ellipse(428, 742, 238, 212, FUR)                    # body
ellipse(428, 800, 150, 140, CREAM)                  # belly
for dx in (-150, -52, 52, 150):                     # body stripes
    arc(428 + dx, 640, 30, 60, math.radians(200), math.radians(340), 15, FURD)
# haunches / feet on keys
ellipse(252, 896, 96, 58, FUR)
ellipse(604, 896, 96, 58, FUR)
for fx in (252, 604):
    for t in (-34, 0, 34):
        line(fx + t, 928, fx + t, 946, 7, FURD)

# ---- raised shrug paw (left, "wasn't me") ----------------------------------
line(268, 668, 168, 540, 86, FUR)
ellipse(156, 516, 62, 70, FUR)
ellipse(156, 528, 30, 34, PINK)                     # main pad
for (tx, ty) in [(112, 470), (156, 456), (200, 470)]:
    ellipse(tx, ty, 17, 21, PINK)                   # toe beans

# ---- arm reaching to ENTER, paw planted ------------------------------------
line(586, 700, 812, 828, 84, FUR)
ellipse(852, 856, 70, 50, FUR)                      # paw ON the red key
for t in (-44, -15, 15, 44):
    ellipse(852 + t, 816, 17, 22, FUR)
    line(852 + t, 828, 852 + t, 846, 6, FURD)

# ---- head: huge, innocent, caught ------------------------------------------
# ears flattened sideways (caught!)
poly([(258, 336), (128, 252), (336, 222)], FUR)
poly([(598, 336), (694, 258), (520, 222)], FUR)
poly([(262, 310), (182, 262), (308, 246)], PINK)
poly([(594, 310), (652, 268), (548, 246)], PINK)
ellipse(428, 428, 232, 204, FUR)                    # head
ellipse(428, 512, 150, 104, CREAM)                  # muzzle
for dx in (-88, 0, 88):                             # forehead stripes
    line(428 + dx, 238, 428 + dx, 292, 17, FURD)
for sx in (-1, 1):                                  # cheek stripes
    line(428 + sx * 196, 452, 428 + sx * 152, 466, 13, FURD)
    line(428 + sx * 192, 502, 428 + sx * 150, 506, 13, FURD)
# blush
ellipse(268, 500, 44, 26, C('#ffb08a'))
ellipse(588, 500, 44, 26, C('#ffb08a'))
# huge innocent eyes, looking up at viewer
for ex in (336, 520):
    ellipse(ex, 424, 56, 68, WHITE)
    ellipse(ex, 412, 40, 52, C('#3a7d44'))
    ellipse(ex, 408, 24, 36, DARK)
    ellipse(ex - 13, 384, 13, 17, WHITE)
    ellipse(ex + 12, 436, 7, 9, WHITE)
    arc(ex, 356, 58, 30, math.radians(195), math.radians(345), 11, FURD)  # raised brows
# nose + tiny "o" mouth of denial
poly([(406, 492), (450, 492), (428, 516)], C('#e2607e'))
ring(428, 548, 21, 25, 9, DARK)
# whiskers
for sx in (-1, 1):
    for i, dy in enumerate((-16, 8, 32)):
        line(428 + sx * 96, 508 + dy, 428 + sx * 238, 492 + dy * 2, 6, WHITE)

# ---- tilted halo: deny everything ------------------------------------------
ring(488, 176, 84, 25, 15, GOLD)
ring(488, 176, 84, 25, 5, C('#fff3b0'))

# ---- popped keycap flying + motion lines -----------------------------------
for (x0, y0, x1, y1) in [(700, 700, 652, 664), (736, 676, 700, 630), (778, 668, 762, 618)]:
    line(x0, y0, x1, y1, 9, WHITE)
poly([(664, 596), (736, 572), (752, 640), (680, 664)], KEYSH)
poly([(664, 596), (736, 572), (744, 622), (672, 646)], KEY)
text(692, 596, 'A', 6, INK, bold=True)

# ---- downscale + write PNG --------------------------------------------------
out = bytearray(W * H * 3)
for y in range(H):
    for x in range(W):
        acc0 = acc1 = acc2 = 0
        for dy in range(S):
            base = ((y * S + dy) * PW + x * S) * 3
            for dx in range(S):
                i = base + dx * 3
                acc0 += px[i]; acc1 += px[i + 1]; acc2 += px[i + 2]
        o = (y * W + x) * 3
        out[o] = acc0 // (S * S); out[o + 1] = acc1 // (S * S); out[o + 2] = acc2 // (S * S)

raw = b''.join(b'\x00' + bytes(out[y * W * 3:(y + 1) * W * 3]) for y in range(H))
def chunk(tag, data):
    c = struct.pack('>I', len(data)) + tag + data
    return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
png = (b'\x89PNG\r\n\x1a\n'
       + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
       + chunk(b'IDAT', zlib.compress(raw, 9))
       + chunk(b'IEND', b''))
path = '/output/entry.png'
try:
    os.makedirs('/output', exist_ok=True)
    with open(path, 'wb') as f:
        f.write(png)
except OSError:
    path = 'entry.png'
    with open(path, 'wb') as f:
        f.write(png)
print('wrote', path, len(png), 'bytes')
