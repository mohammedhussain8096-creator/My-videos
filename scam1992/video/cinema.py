"""Cinematic renderer for the 1992 scam video. A new look, unrelated to the earlier videos' engine: 2.39:1 letterbox,
teal/orange grade, anamorphic flares, film grain, slow camera drift; every scene is drawn procedurally (skyline, newspaper,
LED ticker board, 3D charts, money flow, spotlight titles, kinetic typography). No photos, no maps.
Usage: python3 cinema.py preview SECONDS | full | still N [t]"""
import json, math, os, subprocess, sys, wave
from functools import lru_cache
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, 'assets'); OUT = os.path.join(HERE, 'build')
W, H, FPS = 1920, 1080, 30
BAR = 120                                                   # letterbox height (2.39:1 picture area is 1920x840)
T = json.load(open(os.path.join(OUT, 'timing.json'))); SC = T['scenes']; PH = T['phrases']
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
GOLD, TEAL, RED, GREEN, CREAM = (255, 196, 92), (40, 170, 180), (230, 50, 45), (60, 210, 120), (245, 238, 225)

# ------------------------------------------------------------------ text
@lru_cache(None)
def F(kind, size):
    return ImageFont.truetype(os.path.join(A, 'fonts', {'b': 'Mukta-ExtraBold.ttf', 'm': 'Mukta-Medium.ttf', 's': 'TiroDevanagariHindi.ttf'}[kind]), size,
                              layout_engine=ImageFont.Layout.RAQM)

def txt(s, kind, size, col=CREAM, track=0, glow=None, shadow=True):
    f = F(kind, size)
    if track and not s.isascii(): track = 0
    if track:                                                # letter-spaced Latin titles
        ws = [f.getlength(c) for c in s]; w = int(sum(ws) + track * (len(s) - 1)) + 40
    else: w = int(f.getlength(s)) + 40
    asc, desc = f.getmetrics(); h = asc + desc + 30
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if track:
        x = 20
        for c, cw in zip(s, ws): d.text((x, 10), c, font=f, fill=col); x += cw + track
    else: d.text((20, 10), s, font=f, fill=col)
    out = Image.new('RGBA', (w + 80, h + 80), (0, 0, 0, 0))
    if glow:
        g = Image.new('RGBA', im.size, glow + (0,)); g.putalpha(im.getchannel('A').filter(ImageFilter.GaussianBlur(14)))
        out.alpha_composite(g, (40, 40)); out.alpha_composite(g, (40, 40))
    if shadow:
        s_ = Image.new('RGBA', im.size, (0, 0, 0, 0)); s_.putalpha(im.getchannel('A').filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * 0.8)))
        out.alpha_composite(s_, (44, 48))
    out.alpha_composite(im, (40, 40)); return out

def put(img, im, cx, cy, a=1.0, scale=1.0):
    if a <= 0: return
    if scale != 1.0: im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
    if a < 1: im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * a)))
    img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def eout(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3
def lerp(a, b, k): return a + (b - a) * k

def wt(n, word):
    sc = SC[n - 1]
    for p in PH:
        if sc['start'] - 0.2 <= p['start'] < sc['end'] - 0.05:
            i = p['text'].find(word)
            if i >= 0: return max(0.0, p['start'] - sc['start'] + (p['end'] - p['start']) * i / max(1, len(p['text'])) - 0.08)
    raise KeyError(f'{n}: {word}')

def kinetic(img, s, t, at, cx, cy, size=110, col=CREAM, kind='b', glow=None, rise=40, dur=0.5):
    """word-by-word reveal: each word slides up and fades in"""
    if t < at: return
    words = s.split(' '); f = F(kind, size); widths = [f.getlength(w + ' ') for w in words]; total = sum(widths); x = cx - total / 2
    for i, (w, ww) in enumerate(zip(words, widths)):
        k = eout((t - at - i * 0.09) / dur)
        if k > 0:
            im = txt(w, kind, size, col, glow=glow); put(img, im, x + ww / 2 - 10, cy + (1 - k) * rise, k)
        x += ww

def reveal_text(s, dt, size=54, col=CREAM):
    im = txt(s, 'b', size, col, shadow=False); k = min(1.0, dt / max(0.5, len(s) * 0.035))
    w = im.width; ramp = np.clip((k * (w + 40) - np.arange(w, dtype=np.float32)) / 40, 0, 1)
    im.putalpha(Image.fromarray((np.asarray(im.getchannel('A'), np.float32) * ramp[None, :]).astype(np.uint8))); return im

# ------------------------------------------------------------------ captions (inside the bottom letterbox bar)
def caption_at(gt):
    for p in PH:
        if p['start'] - 0.05 <= gt < p['end'] + 0.25: return p
    return None

@lru_cache(512)
def caption_img(s):
    f = F('m', 44); words = s.split(); rows, cur = [], ''
    for w in words:
        tt = (cur + ' ' + w).strip()
        if f.getlength(tt) <= 1760 or not cur: cur = tt
        else: rows.append(cur); cur = w
    rows.append(cur)
    if len(rows) > 1: f = F('m', 38)
    lh = 46 if len(rows) > 1 else 0
    im = Image.new('RGBA', (W, BAR), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    y0 = BAR / 2 - lh / 2 * (len(rows) - 1)
    for k, r in enumerate(rows[:2]):
        d.text((W / 2, y0 + k * lh), r, font=f, fill=(245, 240, 230), anchor='mm', stroke_width=2, stroke_fill=(0, 0, 0))
    return im

def draw_caption(arr, gt):
    p = caption_at(gt)
    if not p: return arr
    im = Image.fromarray(arr); cap = caption_img(p['text'])
    a = min(1, (gt - p['start'] + 0.05) / 0.15, (p['end'] + 0.25 - gt) / 0.15)
    if a < 1: cap = cap.copy(); cap.putalpha(cap.getchannel('A').point(lambda v: int(v * max(0, a))))
    im.paste(cap, (0, H - BAR), cap); return np.asarray(im)

# ------------------------------------------------------------------ cinematic finish
@lru_cache(None)
def vign():
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    return (1 - 0.55 * np.clip(r - 0.35, 0, 1) ** 1.4)[..., None]

@lru_cache(None)
def grain(i):
    g = np.random.default_rng(i).normal(0, 1, (H // 2, W // 2)).astype(np.float32)
    return np.asarray(Image.fromarray(((g * 40) + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32)[..., None] - 128

def grade(a):
    """teal shadows, warm highlights, gentle S-curve"""
    a = a / 255.0
    lum = a.mean(axis=2, keepdims=True)
    a = a + (1 - lum) * np.array([-0.03, 0.01, 0.04]) * 1.2 + lum * np.array([0.05, 0.015, -0.04])
    a = 0.5 + (a - 0.5) * 1.08
    return np.clip(a, 0, 1) * 255

def finish(img, t, gi):
    a = grade(np.asarray(img.convert('RGB'), np.float32)) * vign()
    a += grain(gi % 8) * 0.09
    a[:BAR] = 0; a[H - BAR:] = 0                              # letterbox
    return a.clip(0, 255).astype(np.uint8)

def flare(img, x, y, strength=1.0, col=(255, 170, 90)):
    """anamorphic horizontal streak + soft bloom"""
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for wd, al in ((900, 40), (500, 70), (220, 120)):
        d.ellipse([x - wd, y - 6, x + wd, y + 6], fill=col + (int(al * strength),))
    d.ellipse([x - 60, y - 60, x + 60, y + 60], fill=col + (int(90 * strength),))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(10)))

# ------------------------------------------------------------------ backgrounds / props
def sky(t, dawn):
    """night-to-dawn sky gradient over Bombay"""
    top = np.array(lerp(np.array([8, 12, 30]), np.array([40, 60, 110]), dawn)); mid = np.array(lerp(np.array([20, 24, 50]), np.array([230, 140, 80]), dawn))
    k = (yy / H)[..., None] ** 1.3
    a = top * (1 - k) + mid * k
    sun = np.exp(-(((xx - W * 0.68) / 420) ** 2 + ((yy - H * 0.82) / 160) ** 2))[..., None] * np.array([255, 170, 90]) * dawn
    return Image.fromarray((a + sun).clip(0, 255).astype(np.uint8)).convert('RGBA')

@lru_cache(None)
def skyline(seed=3):
    """procedural city silhouette with lit windows (two layers for parallax)"""
    r = np.random.default_rng(seed); layers = []
    for depth, (col, hmin, hmax, wmin, wmax) in enumerate([((30, 34, 52), 160, 380, 60, 140), ((10, 12, 20), 220, 560, 80, 200)]):
        im = Image.new('RGBA', (W + 400, 700), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 0
        while x < im.width:
            bw = int(r.integers(wmin, wmax)); bh = int(r.integers(hmin, hmax)); y0 = 700 - bh
            d.rectangle([x, y0, x + bw, 700], fill=col + (255,))
            if r.random() < 0.3: d.rectangle([x + bw // 2 - 3, y0 - 40, x + bw // 2 + 3, y0], fill=col + (255,))
            for wy in range(y0 + 14, 690, 22):
                for wx in range(x + 8, x + bw - 10, 18):
                    if r.random() < (0.25 if depth else 0.12): d.rectangle([wx, wy, wx + 7, wy + 10], fill=(255, 200, 120, int(r.integers(120, 255))))
            x += bw + int(r.integers(0, 12))
        layers.append(im)
    return layers

def newspaper(head, sub, w=1100, h=1400, seed=1):
    """a generic newspaper page (no real masthead)"""
    r = np.random.default_rng(seed)
    n = np.asarray(Image.fromarray(r.normal(128, 50, (h // 8, w // 8)).clip(0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32)[..., None] / 255
    pg = Image.fromarray((np.array([232, 224, 205], np.float32) * (0.9 + 0.12 * n)).clip(0, 255).astype(np.uint8)).convert('RGBA'); d = ImageDraw.Draw(pg)
    m = txt('दैनिक समाचार', 'b', 96, (25, 22, 20), shadow=False); pg.alpha_composite(m, ((w - m.width) // 2, -10))
    d.line([40, 130, w - 40, 130], fill=(25, 22, 20, 255), width=4); d.line([40, 140, w - 40, 140], fill=(25, 22, 20, 255), width=1)
    dl = txt('बॉम्बे, गुरुवार, 23 अप्रैल 1992', 'm', 30, (60, 55, 50), shadow=False); pg.alpha_composite(dl, (40, 120))
    hd = txt(head, 'b', 84, (15, 12, 12), shadow=False)
    if hd.width > w - 40: hd = hd.resize((w - 40, int(hd.height * (w - 40) / hd.width)), Image.LANCZOS)
    pg.alpha_composite(hd, ((w - hd.width) // 2, 200))
    sb = txt(sub, 'm', 46, (40, 35, 32), shadow=False); pg.alpha_composite(sb, ((w - sb.width) // 2, 320))
    for col in range(3):
        x0 = 60 + col * (w - 120) // 3
        for row in range(48):
            y = 440 + row * 19
            if y > h - 60: break
            d.line([x0, y, x0 + (w - 120) // 3 - 30 - int(r.random() * 40), y], fill=(90, 85, 78, 210), width=7)
    return pg

def chart_points(kind, n=120, seed=4):
    r = np.random.default_rng(seed); x = np.linspace(0, 1, n)
    if kind == 'rise': base = 1000 + 3200 * x ** 1.8
    elif kind == 'crash': base = 4300 - 1800 * (1 - np.exp(-4 * x))
    else: base = 1000 + 3300 * x ** 1.8
    return base + r.normal(0, 60, n) * (0.4 + x)

def draw_chart(img, t, p, kind, col, box=(160, 220, 1760, 860), label=True):
    """3D-ish neon line chart revealing to fraction p, with grid and glowing head"""
    x0, y0, x1, y1 = box; d = ImageDraw.Draw(img)
    for i in range(9):
        gx = x0 + (x1 - x0) * i / 8; d.line([gx, y0, gx, y1], fill=(255, 255, 255, 22), width=1)
    for j in range(6):
        gy = y0 + (y1 - y0) * j / 5; d.line([x0, gy, x1, gy], fill=(255, 255, 255, 22), width=1)
    v = chart_points(kind); n = max(2, int(len(v) * p)); lo, hi = 500, 4800
    pts = [(x0 + (x1 - x0) * i / (len(v) - 1), y1 - (y1 - y0) * (v[i] - lo) / (hi - lo)) for i in range(n)]
    fill = Image.new('RGBA', (W, H), (0, 0, 0, 0)); df = ImageDraw.Draw(fill)
    df.polygon(pts + [(pts[-1][0], y1), (pts[0][0], y1)], fill=col + (60,)); img.alpha_composite(fill.filter(ImageFilter.GaussianBlur(2)))
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dg = ImageDraw.Draw(glow); dg.line(pts, fill=col + (255,), width=14, joint='curve')
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(12))); d = ImageDraw.Draw(img); d.line(pts, fill=(255, 255, 255, 255), width=4, joint='curve')
    hx, hy = pts[-1]; d.ellipse([hx - 12, hy - 12, hx + 12, hy + 12], fill=col + (255,))
    if label:
        val = int(v[n - 1]); put(img, txt(f'{val:,}', 'b', 64, col, glow=col), hx - 20, hy - 70)
    return pts[-1]

def ticker_board(img, t, rows, falling=False, speed=1.0):
    """amber LED stock board"""
    d = ImageDraw.Draw(img); bx0, by0, bx1, by1 = 140, 250, 1780, 900
    d.rectangle([bx0, by0, bx1, by1], fill=(10, 8, 6, 255)); d.rectangle([bx0, by0, bx1, by1], outline=(70, 60, 40, 255), width=6)
    f = F('b', 110); rh = (by1 - by0 - 40) / len(rows)
    for i, (name, price, chg) in enumerate(rows):
        y = by0 + 20 + i * rh
        p = price * (1 - (0.02 * t * speed if falling else -0.004 * t * speed) * (1 + 0.3 * math.sin(i)))
        c = (255, 80, 60) if falling else (255, 190, 60)
        d.text((bx0 + 60, y), name, font=f, fill=(255, 190, 60)); d.text((bx0 + 860, y), f'{p:,.0f}', font=f, fill=c)
        ax, ay = bx0 + 1250, y + 70
        if falling: d.polygon([(ax - 20, ay - 14), (ax + 20, ay - 14), (ax, ay + 18)], fill=c)
        else: d.polygon([(ax - 20, ay + 14), (ax + 20, ay + 14), (ax, ay - 18)], fill=c)
        d.text((bx0 + 1290, y + 18), f'{abs(chg * (1 + t * 0.4)):.1f}%', font=F('b', 90), fill=c)
    grid = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dg = ImageDraw.Draw(grid)          # LED dot mask
    for gy in range(by0, by1, 6): dg.line([bx0, gy, bx1, gy], fill=(0, 0, 0, 90), width=2)
    img.alpha_composite(grid)

def bank_icon(d, cx, cy, s, col):
    d.polygon([(cx - 90 * s, cy - 40 * s), (cx, cy - 100 * s), (cx + 90 * s, cy - 40 * s)], fill=col)
    for k in range(-2, 3): d.rectangle([cx + k * 34 * s - 9 * s, cy - 32 * s, cx + k * 34 * s + 9 * s, cy + 50 * s], fill=col)
    d.rectangle([cx - 100 * s, cy + 50 * s, cx + 100 * s, cy + 68 * s], fill=col)

def person_icon(d, cx, cy, s, col):
    d.ellipse([cx - 32 * s, cy - 110 * s, cx + 32 * s, cy - 46 * s], fill=col)
    d.rounded_rectangle([cx - 60 * s, cy - 40 * s, cx + 60 * s, cy + 70 * s], radius=int(40 * s), fill=col)

def note(sz, rot):
    n = Image.new('RGBA', (int(120 * sz), int(60 * sz)), (0, 0, 0, 0)); d = ImageDraw.Draw(n)
    d.rounded_rectangle([0, 0, n.width - 1, n.height - 1], radius=6, fill=(120, 170, 110, 235), outline=(40, 70, 40, 255), width=2)
    d.ellipse([n.width / 2 - 14 * sz, n.height / 2 - 14 * sz, n.width / 2 + 14 * sz, n.height / 2 + 14 * sz], outline=(40, 70, 40, 255), width=2)
    d.text((8 * sz, 4 * sz), '₹', font=F('b', int(30 * sz)), fill=(30, 60, 30))
    return n.rotate(rot, expand=True, resample=Image.BICUBIC)

def money_flow(img, t, p0, p1, start, count=26, col=(140, 220, 140)):
    """banknotes travelling along an arc from p0 to p1"""
    r = np.random.default_rng(int(p0[0] + p1[1]))
    for i in range(count):
        u = ((t - start) * 0.45 + i / count) % 1.0
        if t < start + i * 0.06: continue
        x = lerp(p0[0], p1[0], u); y = lerp(p0[1], p1[1], u) - math.sin(math.pi * u) * 160 + r.normal(0, 10)
        put(img, note(0.8 + 0.3 * r.random(), (u * 240 + i * 37) % 360), x, y, min(1, (1 - abs(u - 0.5) * 2) * 3))

def spotlight(img, cx, strength=1.0):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.polygon([(cx - 60, 0), (cx + 60, 0), (cx + 420, H), (cx - 420, H)], fill=(255, 230, 190, int(60 * strength)))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(40)))

def silhouette(img, cx, base, h, col=(6, 6, 8)):
    """a man in a suit, back-lit (a generic figure, no likeness of any real person)"""
    s = h / 600; lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.ellipse([cx - 50 * s, base - 600 * s, cx + 50 * s, base - 474 * s], fill=col + (255,))                       # head
    d.rectangle([cx - 24 * s, base - 490 * s, cx + 24 * s, base - 440 * s], fill=col + (255,))                    # neck
    body = [(cx - 30 * s, base - 450 * s), (cx + 30 * s, base - 450 * s), (cx + 150 * s, base - 410 * s), (cx + 178 * s, base - 370 * s),
            (cx + 196 * s, base - 120 * s), (cx + 200 * s, base), (cx - 200 * s, base), (cx - 196 * s, base - 120 * s), (cx - 178 * s, base - 370 * s),
            (cx - 150 * s, base - 410 * s)]
    d.polygon(body, fill=col + (255,))
    lay = lay.filter(ImageFilter.GaussianBlur(1.2))
    rim = lay.getchannel('A').filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(2.5))
    r_ = Image.new('RGBA', (W, H), (255, 190, 110, 0)); r_.putalpha(rim.point(lambda v: min(255, v * 4)))
    img.alpha_composite(lay); img.alpha_composite(r_)
    d2 = ImageDraw.Draw(img)                                                                                    # lapels + tie, faint
    d2.line([(cx - 30 * s, base - 448 * s), (cx - 6 * s, base - 300 * s), (cx - 60 * s, base - 200 * s)], fill=(60, 50, 40, 255), width=max(2, int(4 * s)))
    d2.line([(cx + 30 * s, base - 448 * s), (cx + 6 * s, base - 300 * s), (cx + 60 * s, base - 200 * s)], fill=(60, 50, 40, 255), width=max(2, int(4 * s)))
    d2.polygon([(cx - 10 * s, base - 440 * s), (cx + 10 * s, base - 440 * s), (cx + 14 * s, base - 270 * s), (cx, base - 250 * s), (cx - 14 * s, base - 270 * s)], fill=(90, 20, 20, 255))

# ------------------------------------------------------------------ scenes
def S1(t, d):        # 23 April 1992, Bombay: dawn skyline + date
    img = sky(t, 0.15 + 0.1 * t / d)
    far, near = skyline()
    img.alpha_composite(far, (int(-60 - t * 12), H - BAR - 620)); img.alpha_composite(near, (int(-200 - t * 26), H - BAR - 560))
    flare(img, int(W * 0.68), int(H * 0.72), 0.6)
    kinetic(img, '23 अप्रैल 1992', t, 0.3, W / 2, 420, 150, CREAM, glow=GOLD)
    put(img, txt('B O M B A Y', 'm', 54, GOLD, track=6), W / 2, 560, ease((t - wt(1, 'बॉम्बे')) / 0.6))
    return img

def S2(t, d):        # 6 a.m., newspaper vans: pages rolling off a press
    img = sky(t, 0.35)
    far, near = skyline(); img.alpha_composite(far, (-120, H - BAR - 620))
    dim = Image.new('RGBA', (W, H), (0, 0, 0, 120)); img.alpha_composite(dim)
    put(img, txt('सुबह 6:00', 'b', 90, GOLD, glow=GOLD), 300, 230, ease(t / 0.5))
    for i in range(7):                                        # pages flying past on a conveyor
        u = (t * 0.55 + i / 7) % 1.0
        pg = newspaper('', '', 520, 680, seed=i + 5).rotate(-8 + i * 3, expand=True, resample=Image.BICUBIC)
        put(img, pg, lerp(-300, W + 300, u), 640 + 40 * math.sin(i), 0.95, 0.6)
    return img

def S3(t, d):        # the newspaper spins into frame
    img = Image.new('RGBA', (W, H), (14, 16, 20, 255))
    pg = newspaper('स्टेट बैंक: ₹500 करोड़ का हिसाब नहीं', 'सरकारी बॉन्ड के खाते में बड़ा अंतर', seed=2)
    k = eout(t / 1.2); ang = (1 - k) * 540; sc = lerp(0.15, 0.62, k) + t * 0.01
    p = pg.rotate(ang, expand=True, resample=Image.BICUBIC); put(img, p, W / 2, H / 2 + 40, min(1, t / 0.3), sc)
    return img

def S4(t, d):        # push-in on the headline
    img = Image.new('RGBA', (W, H), (14, 16, 20, 255))
    pg = newspaper('स्टेट बैंक: ₹500 करोड़ का हिसाब नहीं', 'सरकारी बॉन्ड के खाते में बड़ा अंतर', seed=2)
    sc = lerp(0.62, 1.15, ease(t / d)); put(img, pg, W / 2, H / 2 + lerp(40, 300, ease(t / d)), 1, sc)
    lab = txt('STATE BANK OF INDIA', 'b', 46, GOLD, track=4); pill = Image.new('RGBA', (lab.width - 40, lab.height - 50), (0, 0, 0, 200))
    k = ease((t - wt(4, 'स्टेट')) / 0.5); put(img, pill, W / 2, H - BAR - 90, k); put(img, lab, W / 2, H - BAR - 90, k)
    return img

def S5(t, d):        # ₹500 crore counter, then the market opens
    img = Image.new('RGBA', (W, H), (10, 10, 14, 255)); tb = wt(5, 'दस बजे')
    if t < tb:
        k = eout(t / 1.6); v = int(500 * k)
        put(img, txt(f'₹{v} करोड़', 'b', 200, RED, glow=RED), W / 2, H / 2 - 20)
        put(img, txt('ग़ायब', 'b', 90, CREAM), W / 2, H / 2 + 150, ease((t - 1.2) / 0.5))
    else:
        tt = t - tb; ticker_board(img, tt, [('BSE SENSEX', 4467, 1.8), ('ACC', 9000, 4.2)])
        put(img, txt('10:00 AM  •  दलाल स्ट्रीट', 'b', 60, GOLD), W / 2, 195, ease(tt / 0.4))
        if tt < 0.5: img.alpha_composite(Image.new('RGBA', (W, H), (255, 240, 210, int(200 * (1 - tt / 0.5)))))   # bell flash
    return img

def S6(t, d):        # minutes later the market falls
    img = Image.new('RGBA', (W, H), (12, 8, 8, 255))
    ticker_board(img, t, [('BSE SENSEX', 4467, 3.9), ('ACC', 9000, 6.5)], falling=True, speed=2.2)
    red = Image.new('RGBA', (W, H), (200, 20, 20, int(40 + 30 * math.sin(t * 6)))); img.alpha_composite(red)
    return img

def S7(t, d):        # four-fold rise in one year
    img = Image.new('RGBA', (W, H), (8, 14, 16, 255))
    draw_chart(img, t, ease(t / (d * 0.95)), 'rise', GREEN)
    put(img, txt('1991', 'b', 50, (160, 170, 170)), 170, 900); put(img, txt('1992', 'b', 50, (160, 170, 170)), 1750, 900)
    put(img, txt('4×', 'b', 220, GREEN, glow=GREEN), 520, 400, ease((t - wt(7, 'चार')) / 0.4), lerp(1.4, 1.0, eout((t - wt(7, 'चार')) / 0.4)))
    return img

def S8(t, d):        # the ground turns hollow: the chart cracks, then the man in silhouette
    img = Image.new('RGBA', (W, H), (8, 10, 12, 255)); ts = wt(8, 'और इस')
    if t < ts:
        k = min(1, t / ts); col = tuple(int(c) for c in lerp(np.array(GREEN, float), np.array(RED, float), k))
        draw_chart(img, t, 1.0, 'rise', col, label=False)
        if t > ts * 0.4:                                   # cracks
            d_ = ImageDraw.Draw(img); r = np.random.default_rng(9)
            for c in range(7):
                x, y = 400 + c * 180, 560
                pts = [(x, y)]
                for _ in range(6): x += r.normal(0, 40); y += r.uniform(30, 70); pts.append((x, y))
                d_.line(pts, fill=(0, 0, 0, 255), width=6); d_.line(pts, fill=(255, 80, 60, 140), width=2)
        sh = int(16 * ease((t - ts * 0.4) / 0.3) * (1 - ease((t - ts * 0.8) / 0.3)))
        if sh: img = img.transform(img.size, Image.AFFINE, (1, 0, sh * math.sin(t * 60), 0, 1, sh * math.cos(t * 50)))
    else:
        tt = t - ts; spotlight(img, W / 2, ease(tt / 0.6)); silhouette(img, W / 2, H - BAR, 640)
    return img

def S9(t, d):        # "the Big Bull". Harshad Mehta.
    img = Image.new('RGBA', (W, H), (6, 6, 8, 255)); spotlight(img, W * 0.72, 1.0); silhouette(img, W * 0.72, H - BAR, 700)
    flare(img, int(W * 0.72), 240, 0.8)
    put(img, txt('THE  BIG  BULL', 'b', 110, GOLD, track=10, glow=GOLD), 620, 430, ease((t - wt(9, 'बिग')) / 0.5))
    kinetic(img, 'हर्षद मेहता', t, wt(9, 'हर्षद'), 620, 600, 130, CREAM)
    put(img, txt('1954 – 2001', 'm', 46, (180, 170, 160)), 620, 720, ease((t - wt(9, 'हर्षद') - 0.8) / 0.5))
    return img

def S10(t, d):       # bank money flows to the stock market
    img = Image.new('RGBA', (W, H), (8, 12, 18, 255)); dd = ImageDraw.Draw(img)
    bank_icon(dd, 330, 560, 1.6, (180, 190, 210, 255)); put(img, txt('बैंक', 'b', 64, CREAM), 330, 760)
    draw_chart(img, t, 1.0, 'rise', GREEN, box=(1180, 380, 1760, 760), label=False); put(img, txt('शेयर बाज़ार', 'b', 64, CREAM), 1470, 820)
    money_flow(img, t, (450, 520), (1200, 540), 0.4)
    return img

def S11(t, d):       # ₹4,000 crore + title card
    img = Image.new('RGBA', (W, H), (6, 6, 8, 255)); tc = wt(11, 'लगभग')
    if t < tc:
        money_flow(img, t, (300, 600), (1600, 520), 0.0, 34)
        put(img, txt('किसी को पता नहीं चला', 'b', 80, CREAM), W / 2, 260, ease(t / 0.5))
    else:
        tt = t - tc; v = int(4000 * eout(tt / 1.4))
        flare(img, W // 2, H // 2 - 40, ease(tt / 0.4))
        put(img, txt(f'₹{v:,} करोड़', 'b', 190, GOLD, glow=GOLD), W / 2, H / 2 - 40, 1, lerp(1.25, 1.0, eout(tt / 0.6)))
        put(img, txt('1 9 9 2   का   शेयर   बाज़ार   घोटाला', 'm', 50, CREAM, track=2), W / 2, H / 2 + 120, ease((tt - 1.2) / 0.6))
    return img

SCENES = {1: S1, 2: S2, 3: S3, 4: S4, 5: S5, 6: S6, 7: S7, 8: S8, 9: S9, 10: S10, 11: S11}
CUT = {3, 5, 6, 9}
def _load_plan():
    import scenes2
    for k, fn in scenes2.P.items(): SCENES[k] = (lambda fn_, k_: (lambda t, d: fn_(t, d, k_)))(fn, k)
    CUT.update(scenes2.CUTS)                                          # hard cuts (thriller rhythm); others crossfade

def frame(i, t):
    if len(SCENES) < 12: _load_plan()
    sc = SC[i]; d = sc['end'] - sc['start']
    fn = SCENES.get(i + 1)
    img = fn(t, d) if fn else Image.new('RGBA', (W, H), (0, 0, 0, 255))
    return img

def render_scene(i):
    sc = SC[i]; path = os.path.join(OUT, 'cscenes', f'{i + 1:03d}.mp4'); os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path) and os.environ.get('KEEP'): return path
    nf = int(round(sc['end'] * FPS)) - int(round(sc['start'] * FPS))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', path], stdin=subprocess.PIPE)
    prev = None
    if i > 0 and (i + 1) not in CUT:
        ps = SC[i - 1]; prev = np.asarray(frame(i - 1, ps['end'] - ps['start'] - 0.5 / FPS).convert('RGB'), np.float32)
    for f in range(nf):
        t = f / FPS; img = frame(i, t)
        if i == 0: img.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 0, int(255 * (1 - ease(t / 1.2))))))
        a = np.asarray(img.convert('RGB'), np.float32)
        if prev is not None and t < 0.4: k = ease(t / 0.4); a = prev * (1 - k) + a * k
        p.stdin.write(draw_caption(finish(Image.fromarray(a.astype(np.uint8)), sc['start'] + t, int((sc['start'] + t) * FPS)), sc['start'] + t).tobytes())
    p.stdin.close(); p.wait(); print('scene', i + 1, flush=True); return path

def sfx_track(n, total, sr=48000):
    out = np.zeros(int(total * sr) + sr, np.float32); r = np.random.default_rng(1)
    def add(at, s):
        k = int(at * sr); e = min(len(out), k + len(s)); out[k:e] += s[:e - k]
    def whoosh(d=0.6):
        m = int(d * sr); t = np.arange(m) / sr; s = r.normal(0, 1, m).astype(np.float32)
        s = np.convolve(s, np.ones(60) / 60, 'same') * np.sin(np.pi * t / d) ** 2; return s * 0.07
    def boom(d=2.4):
        m = int(d * sr); t = np.arange(m) / sr; return (np.sin(2 * np.pi * (38 + 40 * np.exp(-t * 5)) * t) * np.exp(-t * 2.0) * 0.5).astype(np.float32)
    def bell(d=2.0):
        m = int(d * sr); t = np.arange(m) / sr; return (sum(np.sin(2 * np.pi * f * t) * a for f, a in ((880, .5), (1320, .3), (2210, .15))) * np.exp(-t * 2.5) * 0.25).astype(np.float32)
    if len(SCENES) < 12: _load_plan()
    for i in range(n):
        st = SC[i]['start']
        if (i + 1) in CUT: add(max(0, st - 0.25), whoosh())
    add(SC[4]['start'] + wt(5, 'दस बजे'), bell()); add(SC[5]['start'] + 0.1, boom()); add(SC[8]['start'] + wt(9, 'हर्षद'), boom())
    add(SC[10]['start'] + wt(11, 'लगभग'), boom())
    return out

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'preview'
    if mode == 'still':
        i = int(sys.argv[2]) - 1; t = float(sys.argv[3]) if len(sys.argv) > 3 else (SC[i]['end'] - SC[i]['start']) * 0.7
        Image.fromarray(draw_caption(finish(frame(i, t), t, 0), SC[i]['start'] + t)).save(os.path.join(OUT, f'cstill_{i + 1:03d}.jpg'), quality=90); return
    lim = float(sys.argv[2]) if mode == 'preview' and len(sys.argv) > 2 else 1e9
    n = len([s for s in SC if s['start'] < lim]) if mode == 'preview' else len(SC)
    with Pool(4) as pool: paths = pool.map(render_scene, range(n), chunksize=1)
    total = SC[n - 1]['end']; lst = os.path.join(OUT, 'cconcat.txt'); open(lst, 'w').write(''.join(f"file '{p}'\n" for p in paths))
    s = sfx_track(n, total)
    with wave.open(os.path.join(OUT, 'sfx.wav'), 'wb') as wf: wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(48000); wf.writeframes((np.clip(s, -1, 1) * 32767).astype(np.int16).tobytes())
    name = 'Scam1992_Preview.mp4' if mode == 'preview' else 'Scam1992_Full.mp4'; out = os.path.join(OUT, name)
    fc = (f'[1:a]atrim=0:{total},asplit=2[v][vk];[2:a]atrim=0:{total}[s];[3:a]atrim=0:{total},volume=0.30[m0];'
          f'[m0][vk]sidechaincompress=threshold=0.03:ratio=5:attack=30:release=500[m];[v][s][m]amix=inputs=3:normalize=0:duration=first,'
          f'afade=t=out:st={total - 1.5}:d=1.5,alimiter=limit=0.95[a]')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-i', os.path.join(OUT, 'narration.wav'),
                    '-i', os.path.join(OUT, 'sfx.wav'), '-i', os.path.join(OUT, 'score.wav'), '-filter_complex', fc,
                    '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-t', str(total), '-movflags', '+faststart', out], check=True)
    print('wrote', out, round(total, 1))

if __name__ == '__main__':
    main()
