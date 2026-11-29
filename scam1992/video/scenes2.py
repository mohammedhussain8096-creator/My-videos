"""Scene templates and the plan for scenes 12-92 of the scam video (imported by cinema.py)."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import cinema as C
from cinema import W, H, BAR, GOLD, TEAL, RED, GREEN, CREAM, txt, put, ease, eout, lerp, kinetic, wt, flare, spotlight, silhouette

MID = H / 2
def bgrad(top=(10, 14, 22), bot=(4, 6, 10), glow=None, gx=0.5, gy=0.45, gk=0.6):
    k = (C.yy / H)[..., None]; a = np.array(top, np.float32) * (1 - k) + np.array(bot, np.float32) * k
    if glow: a += np.exp(-(((C.xx - W * gx) / (W * 0.35)) ** 2 + ((C.yy - H * gy) / (H * 0.35)) ** 2))[..., None] * np.array(glow, np.float32) * gk
    return Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert('RGBA')

def dust(img, t, n=60, col=(255, 220, 170), seed=3):
    d = ImageDraw.Draw(img); r = np.random.default_rng(seed)
    for i in range(n):
        x = (r.random() * W + t * (8 + r.random() * 20)) % W; y = (r.random() * H - t * (4 + r.random() * 10)) % H; s = 1 + r.random() * 3
        d.ellipse([x - s, y - s, x + s, y + s], fill=col + (int(40 + 80 * r.random()),))

BG = {'dark': lambda: bgrad(), 'red': lambda: bgrad((30, 6, 6), (8, 2, 2), (160, 20, 20)), 'gold': lambda: bgrad((24, 16, 6), (6, 4, 2), (180, 120, 40)),
      'teal': lambda: bgrad((6, 20, 24), (2, 6, 8), (20, 120, 130)), 'blue': lambda: bgrad((8, 14, 34), (2, 4, 10), (40, 70, 160))}

# ------------------------------------------------------------------ templates
def KIN(lines, bg='dark', at=0.2, sizes=None, cols=None, gap=150, cy=None, glow=None):
    """lines: list of (text, start) where start is seconds or a spoken word"""
    def f(t, d, n):
        img = BG[bg](); dust(img, t)
        cy0 = (cy or MID) - gap * (len(lines) - 1) / 2
        for k, (text, start) in enumerate(lines):
            if isinstance(start, str):
                try: start = wt(n, start)
                except KeyError: start = at + 0.7 * k
            kinetic(img, text, t, start, W / 2, cy0 + k * gap, (sizes or [110] * 9)[k], (cols or [CREAM] * 9)[k], glow=glow)
        return img
    return f

def COUNT(val, pre='', suf='', col=GOLD, sub='', bg='dark', start=0.3, dur=1.6, fmt='{:,.0f}', sub_at=1.4):
    def f(t, d, n):
        img = BG[bg](); dust(img, t)
        st = wt(n, start) if isinstance(start, str) else start
        v = val * eout((t - st) / dur) if t > st else 0
        if t > st:
            flare(img, W // 2, int(MID - 30), 0.5 * ease((t - st) / 0.4))
            put(img, txt(pre + fmt.format(v) + suf, 'b', 190, col, glow=col), W / 2, MID - 40, 1, lerp(1.2, 1.0, eout((t - st) / 0.5)))
        if sub: put(img, txt(sub, 'b', 70, CREAM), W / 2, MID + 120, ease((t - st - sub_at) / 0.5))
        return img
    return f

def GOLDPLANE():
    def f(t, d, n):
        img = bgrad((40, 50, 80), (180, 120, 70), (255, 170, 90), 0.75, 0.75, 0.5); dd = ImageDraw.Draw(img)
        dd.rectangle([0, H - BAR - 120, W, H], fill=(30, 26, 24, 255))                                  # runway
        for i in range(12): dd.rectangle([60 + i * 160, H - BAR - 64, 140 + i * 160, H - BAR - 56], fill=(220, 200, 150, 255))
        for i in range(10):                                                                           # gold bars stacking
            k = eout((t - i * 0.18) / 0.5)
            if k <= 0: continue
            bx = 260 + (i % 4) * 120 + (i // 4) * 60; by = H - BAR - 150 - (i // 4) * 54 - (1 - k) * 200
            dd.polygon([(bx, by), (bx + 100, by), (bx + 115, by + 50), (bx - 15, by + 50)], fill=(230, 180, 60, 255), outline=(120, 80, 20, 255))
            dd.polygon([(bx + 10, by + 6), (bx + 90, by + 6), (bx + 98, by + 20), (bx + 2, by + 20)], fill=(255, 225, 130, 255))
        u = max(0, (t - 1.6) / max(1, d - 1.6)); px, py = lerp(900, W + 300, u), lerp(H - BAR - 200, 200, u ** 1.4)
        pl = Image.new('RGBA', (420, 160), (0, 0, 0, 0)); dp = ImageDraw.Draw(pl)
        dp.ellipse([20, 60, 400, 100], fill=(20, 20, 26, 255)); dp.polygon([(160, 80), (260, 80), (200, 0), (170, 0)], fill=(20, 20, 26, 255))
        dp.polygon([(170, 80), (260, 80), (200, 160), (170, 160)], fill=(20, 20, 26, 255)); dp.polygon([(20, 80), (60, 80), (30, 20), (10, 20)], fill=(20, 20, 26, 255))
        put(img, pl.rotate(math.degrees(math.atan2(1.4 * (H - 400) * u ** 0.4, W)) * 0.6, expand=True), px, py)
        put(img, txt('47 टन सोना', 'b', 120, GOLD, glow=GOLD), W / 2 + 300, 280, ease((t - wt(n, 'सैंतालीस')) / 0.5) if n == 15 else ease((t - 0.5) / 0.5))
        put(img, txt('लंदन की ओर', 'b', 70, CREAM), W / 2 + 300, 400, ease((t - 1.8) / 0.5))
        return img
    return f

def CROWD(text=None):
    """trading floor: many silhouettes waving slips, ring rail, board glow"""
    def f(t, d, n):
        img = bgrad((40, 28, 14), (8, 6, 4), (255, 160, 60), 0.5, 0.15, 0.6); dd = ImageDraw.Draw(img); r = np.random.default_rng(7)
        for row in range(4):
            y = 560 + row * 90; s = 0.55 + row * 0.18
            for k in range(26 - row * 3):
                x = (k * (W / (26 - row * 3)) + r.random() * 40 + (row % 2) * 30)
                arm = math.sin(t * (5 + r.random() * 4) + k) * 30 * s
                col = (14 + row * 2, 12, 10, 255)
                dd.ellipse([x - 22 * s, y - 120 * s, x + 22 * s, y - 76 * s], fill=col)
                dd.rounded_rectangle([x - 40 * s, y - 76 * s, x + 40 * s, y + 80 * s], radius=int(20 * s), fill=col)
                if r.random() < 0.55:
                    ax, ay = x + 30 * s, y - 60 * s; hx, hy = ax + 20 * s, ay - 90 * s - arm
                    dd.line([ax, ay, hx, hy], fill=col, width=int(14 * s)); dd.rectangle([hx - 14 * s, hy - 24 * s, hx + 14 * s, hy], fill=(235, 225, 200, 255))
        dust(img, t, 90)
        if text: put(img, txt(text, 'b', 90, GOLD, glow=GOLD), W / 2, 250, ease((t - 0.4) / 0.5))
        return img
    return f

def CERT(stamp=None, stamp_at=None, sub=None):
    def f(t, d, n):
        img = BG['dark'](); dust(img, t)
        for i in range(5):
            cw, ch = 820, 520; pg = Image.new('RGBA', (cw, ch), (236, 226, 200, 255)); dp = ImageDraw.Draw(pg)
            dp.rectangle([14, 14, cw - 14, ch - 14], outline=(120, 90, 50, 255), width=6); dp.rectangle([30, 30, cw - 30, ch - 30], outline=(160, 130, 80, 255), width=2)
            tt_ = txt('शेयर सर्टिफ़िकेट', 'b', 60, (90, 60, 30), shadow=False); pg.alpha_composite(tt_, ((cw - tt_.width) // 2, 30))
            for j in range(6): dp.line([90, 200 + j * 44, cw - 90, 200 + j * 44], fill=(150, 130, 100, 255), width=4)
            k = eout((t - i * 0.25) / 0.6); put(img, pg.rotate(-12 + i * 6, expand=True, resample=Image.BICUBIC), W / 2 - 200 + i * 90, MID + 20 - i * 16 + (1 - k) * 300, k, 0.9)
        if stamp:
            st = wt(n, stamp_at) if isinstance(stamp_at, str) else (stamp_at or 1.5)
            if t > st:
                k = eout((t - st) / 0.25); s = txt(stamp, 'b', 90, RED, shadow=False)
                box = Image.new('RGBA', (s.width, s.height), (0, 0, 0, 0)); ImageDraw.Draw(box).rounded_rectangle([20, 30, s.width - 20, s.height - 30], radius=16, outline=RED + (255,), width=8)
                box.alpha_composite(s); put(img, box.rotate(10, expand=True), W / 2 + 380, MID + 160, k, lerp(1.8, 1.0, k))
        if sub: put(img, txt(sub, 'b', 74, CREAM), W / 2, 220, ease((t - 0.3) / 0.5))
        return img
    return f

def SEA(text, sub=None):
    def f(t, d, n):
        img = bgrad((50, 40, 80), (230, 130, 70), None); dd = ImageDraw.Draw(img)
        hor = 620; a = np.asarray(img).copy(); sea = C.yy[hor:] - hor
        img2 = Image.fromarray(a); ds = ImageDraw.Draw(img2)
        ds.rectangle([0, hor, W, H], fill=(30, 40, 70, 255))
        for i in range(40):
            y = hor + 10 + i * 9; w_ = 300 - i * 5 + 40 * math.sin(t * 2 + i)
            ds.line([W * 0.62 - w_, y, W * 0.62 + w_, y], fill=(255, 190, 120, 160), width=3)
        flare(img2, int(W * 0.62), hor - 30, 0.8)
        ds.rectangle([180, 380, 520, hor], fill=(16, 14, 20, 255))                                    # sea-facing building
        for wy in range(400, hor - 10, 34):
            for wx in range(200, 500, 46): ds.rectangle([wx, wy, wx + 22, wy + 18], fill=(255, 200, 120, 200))
        for k in range(2):                                                                         # cars
            cx = 700 + k * 340 + (t * 40 if k == 0 else -t * 30) % 60
            ds.rounded_rectangle([cx, hor - 70, cx + 260, hor - 20], radius=16, fill=(10, 10, 12, 255)); ds.rounded_rectangle([cx + 50, hor - 110, cx + 200, hor - 60], radius=20, fill=(10, 10, 12, 255))
            for wx in (cx + 50, cx + 210): ds.ellipse([wx - 24, hor - 44, wx + 24, hor + 4], fill=(4, 4, 4, 255))
        kinetic(img2, text, t, 0.3, W / 2, 230, 96, GOLD, glow=GOLD)
        if sub: kinetic(img2, sub, t, 1.2, W / 2, 340, 70, CREAM)
        return img2
    return f

def QMARK(text=None, bg='dark'):
    def f(t, d, n):
        img = BG[bg](); spotlight(img, W / 2, 1.0); dust(img, t)
        k = eout(t / 0.6); put(img, txt('?', 'b', 420, GOLD, glow=GOLD), W / 2, MID - 40, k, lerp(1.4, 1.0, k))
        if text: put(img, txt(text, 'b', 80, CREAM), W / 2, H - BAR - 120, ease((t - 0.8) / 0.5))
        return img
    return f

def NODE(img, cx, cy, kind, label, a=1.0, col=(200, 210, 230)):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.ellipse([cx - 130, cy - 130, cx + 130, cy + 130], fill=(20, 26, 40, 230), outline=col + (255,), width=5)
    if kind == 'bank': C.bank_icon(d, cx, cy + 10, 0.9, col + (255,))
    elif kind == 'broker': C.person_icon(d, cx, cy + 20, 0.9, col + (255,))
    else:
        pts = [(cx - 80 + i * 32, cy + 40 - [0, 20, 10, 50, 40, 80][i]) for i in range(6)]; d.line(pts, fill=col + (255,), width=10)
    if a < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * a)))
    img.alpha_composite(lay); put(img, txt(label, 'b', 52, CREAM), cx, cy + 180, a)

def ARROW(img, p0, p1, p, col=(255, 200, 80), label=None, width=10):
    if p <= 0: return
    d = ImageDraw.Draw(img); x = lerp(p0[0], p1[0], p); y = lerp(p0[1], p1[1], p)
    g = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(g).line([p0, (x, y)], fill=col + (255,), width=width * 3); img.alpha_composite(g.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(img); d.line([p0, (x, y)], fill=col + (255,), width=width)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0]); L = 34
    d.polygon([(x, y), (x - L * math.cos(ang - 0.5), y - L * math.sin(ang - 0.5)), (x - L * math.cos(ang + 0.5), y - L * math.sin(ang + 0.5))], fill=col + (255,))
    if label and p > 0.6: put(img, txt(label, 'b', 46, col), (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2 - 50, ease((p - 0.6) / 0.3))

def FLOW(step):
    """the ready-forward trick as an animated diagram; step picks what is shown"""
    A_, B_, K_, M_ = (330, 470), (1590, 470), (960, 470), (960, 470)
    def f(t, d, n):
        img = BG['blue'](); dust(img, t, 40)
        if step in ('bonds', 'rf'):
            NODE(img, *A_, 'bank', 'बैंक', ease(t / 0.4)); NODE(img, *B_, 'bank', 'बैंक', ease((t - 0.3) / 0.4))
            put(img, txt('सरकारी बॉन्ड', 'b', 70, GOLD, glow=GOLD), W / 2, 230, ease((t - 0.4) / 0.5))
            if step == 'rf':
                ARROW(img, (A_[0] + 150, 430), (B_[0] - 150, 430), ease((t - 1.0) / 1.2), label='बॉन्ड उधार')
                ARROW(img, (B_[0] - 150, 520), (A_[0] + 150, 520), ease((t - 2.2) / 1.2), (120, 220, 255), label='पैसा')
        elif step == 'middle':
            NODE(img, *A_, 'bank', 'बैंक'); NODE(img, *B_, 'bank', 'बैंक'); NODE(img, *K_, 'broker', 'ब्रोकर (बिचौलिया)', ease(t / 0.5), (255, 200, 80))
        elif step in ('divert', 'divert2'):
            NODE(img, *A_, 'bank', 'बैंक'); NODE(img, *B_, 'bank', 'बैंक'); NODE(img, 960, 760 - BAR, 'broker', 'ब्रोकर का खाता', 1, (255, 200, 80))
            ARROW(img, (A_[0] + 150, 470), (B_[0] - 150, 470), min(0.5, ease((t - 0.5) / 1.0)), (120, 220, 255))
            if t > 1.6:
                d_ = ImageDraw.Draw(img); x = 960; d_.line([x - 40, 430, x + 40, 510], fill=RED + (255,), width=12); d_.line([x + 40, 430, x - 40, 510], fill=RED + (255,), width=12)
                ARROW(img, (A_[0] + 120, 560), (840, 680 - BAR), ease((t - 1.8) / 1.0), (255, 200, 80), label='पैसा')
                C.money_flow(img, t, (A_[0] + 120, 560), (880, 700 - BAR), 2.4, 14)
        elif step == 'market':
            NODE(img, 330, 520, 'broker', 'ब्रोकर', 1, (255, 200, 80)); NODE(img, 1590, 520, 'market', 'शेयर बाज़ार', ease(t / 0.5), (120, 230, 140))
            C.money_flow(img, t, (480, 480), (1440, 480), 0.6, 22)
        elif step == 'back':
            NODE(img, 330, 520, 'market', 'शेयर बाज़ार', 1, (120, 230, 140)); NODE(img, 1590, 520, 'bank', 'बैंक', 1)
            C.money_flow(img, t, (480, 480), (1440, 480), 0.3, 22, )
            put(img, txt('किसी को पता चलने से पहले', 'b', 70, GOLD), W / 2, 230, ease((t - wt(n, 'इससे')) / 0.5) if n == 47 else 0)
        return img
    return f

def EXAMPLE(stage):
    A_, B_, K_ = (330, 420), (1590, 420), (960, 760 - BAR)
    def f(t, d, n):
        img = BG['blue'](); dust(img, t, 30)
        put(img, txt('उदाहरण', 'm', 46, (170, 190, 230), track=4), W / 2, 175, 1)
        NODE(img, *A_, 'bank', 'बैंक A'); NODE(img, *B_, 'bank', 'बैंक B')
        if stage >= 1: NODE(img, *K_, 'broker', 'ब्रोकर', ease(t / 0.5) if stage == 1 else 1, (255, 200, 80))
        if stage == 0:
            put(img, txt('₹100 करोड़ के बॉन्ड चाहिए', 'b', 52, CREAM), A_[0], 210, ease((t - 0.8) / 0.5))
            put(img, txt('बॉन्ड हैं', 'b', 52, CREAM), B_[0], 210, ease((t - wt(n, 'बैंक बी')) / 0.5))
        if stage == 1:
            chk = Image.new('RGBA', (360, 150), (230, 235, 220, 255)); dc = ImageDraw.Draw(chk); dc.rectangle([6, 6, 354, 144], outline=(60, 80, 60, 255), width=4)
            chk.alpha_composite(txt('चेक ₹100 करोड़', 'b', 40, (30, 50, 30), shadow=False), (10, 30))
            u = ease((t - 0.6) / 1.4); put(img, chk, lerp(A_[0] + 120, B_[0] - 120, u * 0.5), 420, 1)
        if stage == 2:
            chk = Image.new('RGBA', (360, 150), (230, 235, 220, 255)); dc = ImageDraw.Draw(chk); dc.rectangle([6, 6, 354, 144], outline=(60, 80, 60, 255), width=4)
            chk.alpha_composite(txt('चेक ₹100 करोड़', 'b', 40, (30, 50, 30), shadow=False), (10, 30))
            u = ease((t - 0.3) / 1.4); put(img, chk, lerp(960, K_[0], u), lerp(420, K_[1] - 60, u), 1)
            if t > wt(n, 'रसीद'):
                rc = Image.new('RGBA', (300, 120), (250, 240, 210, 255)); ImageDraw.Draw(rc).rectangle([4, 4, 296, 116], outline=(120, 90, 50, 255), width=4)
                rc.alpha_composite(txt('बैंक रसीद', 'b', 40, (90, 60, 30), shadow=False), (30, 20)); put(img, rc, A_[0], 650 - BAR, ease((t - wt(n, 'रसीद')) / 0.4))
        if stage == 3:
            put(img, txt('₹100 करोड़', 'b', 120, GOLD, glow=GOLD), K_[0], 300, ease(t / 0.5))
            put(img, txt('कोई ब्याज नहीं • कोई सवाल नहीं', 'b', 56, CREAM), W / 2, 470, ease((t - wt(n, 'बिना')) / 0.5))
        return img
    return f

def RECEIPT(empty_at=None, sub=None):
    def f(t, d, n):
        img = BG['dark'](); dust(img, t)
        rw, rh = 900, 560; pg = Image.new('RGBA', (rw, rh), (245, 236, 210, 255)); dp = ImageDraw.Draw(pg)
        dp.rectangle([10, 10, rw - 10, rh - 10], outline=(120, 90, 50, 255), width=6)
        pg.alpha_composite(txt('बैंक रसीद', 'b', 80, (80, 50, 25), shadow=False), (40, 20))
        pg.alpha_composite(txt('सरकारी बॉन्ड: ₹ __________', 'm', 50, (60, 45, 30), shadow=False), (40, 170))
        pg.alpha_composite(txt('समय पर दे दिए जाएँगे', 'm', 50, (60, 45, 30), shadow=False), (40, 260))
        k = eout(t / 0.7); im = pg.rotate(-4, expand=True, resample=Image.BICUBIC)
        put(img, im, W / 2, MID + (1 - k) * 200, k)
        if empty_at is not None:
            st = wt(n, empty_at) if isinstance(empty_at, str) else empty_at
            if t > st:
                kk = eout((t - st) / 0.4)
                s = txt('खाली', 'b', 110, RED, shadow=False); box = Image.new('RGBA', s.size, (0, 0, 0, 0)); ImageDraw.Draw(box).rounded_rectangle([20, 30, s.width - 20, s.height - 30], radius=16, outline=RED + (255,), width=9)
                box.alpha_composite(s); put(img, box.rotate(12, expand=True), W / 2 + 260, MID + 120, kk, lerp(1.8, 1.0, kk))
        if sub: put(img, txt(sub, 'b', 70, GOLD), W / 2, 200, ease((t - 0.5) / 0.5))
        return img
    return f

def CHART(kind, col, y0='1991', y1='1992', big=None, big_at=None, sub=None, p_end=0.95):
    def f(t, d, n):
        img = BG['teal' if col == GREEN else 'red'](); C.draw_chart(img, t, ease(t / (d * p_end)), kind, col)
        put(img, txt(y0, 'b', 46, (170, 180, 180)), 170, 900); put(img, txt(y1, 'b', 46, (170, 180, 180)), 1750, 900)
        if big:
            st = wt(n, big_at) if isinstance(big_at, str) else (big_at or 0.6)
            put(img, txt(big, 'b', 150, col, glow=col), 560, 380, ease((t - st) / 0.4), lerp(1.3, 1.0, eout((t - st) / 0.4)))
        if sub: put(img, txt(sub, 'b', 64, CREAM), 560, 520, ease((t - (wt(n, big_at) if isinstance(big_at, str) else 0.6) - 0.5) / 0.5))
        return img
    return f

def ACC():
    def f(t, d, n):
        img = BG['teal'](); dd = ImageDraw.Draw(img)
        k = eout((t - 0.8) / (d - 1.6)); h0, h1 = 40, 560
        for i, (lab, v, x) in enumerate((('पहले', 200, 640), ('बाद में', 9000, 1280))):
            hh = h0 if i == 0 else lerp(h0, h1, k); col = (120, 140, 150) if i == 0 else GREEN
            g = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(g).rectangle([x - 110, H - BAR - 120 - hh, x + 110, H - BAR - 120], fill=col + (255,)); img.alpha_composite(g)
            val = v if i == 0 else int(lerp(200, 9000, k))
            put(img, txt(f'₹{val:,}', 'b', 80, col, glow=col if i else None), x, H - BAR - 180 - hh)
            put(img, txt(lab, 'b', 54, CREAM), x, H - BAR - 70)
        put(img, txt('ACC (सीमेंट कंपनी)', 'b', 80, GOLD), 520, 220, ease((t - 0.2) / 0.5))
        return img
    return f

def NEWS(head, sub, push=True):
    def f(t, d, n):
        img = Image.new('RGBA', (W, H), (14, 16, 20, 255)); pg = C.newspaper(head, sub, seed=6)
        put(img, pg, W / 2, MID + lerp(80, 260, ease(t / d)), 1, lerp(0.6, 0.95, ease(t / d)) if push else 0.62)
        return img
    return f

def INVESTOR(col_fade=True, text=None):
    def f(t, d, n):
        img = BG['red'](); dd = ImageDraw.Draw(img); r = np.random.default_rng(12)
        for row in range(4):
            for k in range(14):
                x = 200 + k * 116 + (row % 2) * 58; y = 420 + row * 120
                a = 1 - 0.7 * ease((t - 0.5 - r.random() * (d - 1)) / 0.8) if col_fade else 1
                C.person_icon(dd, x, y, 0.42, (int(lerp(90, 230, 1 - a)), int(lerp(80, 60, 1 - a)), int(lerp(70, 60, 1 - a)), int(255 * (0.3 + 0.7 * a))))
        if text: put(img, txt(text, 'b', 84, CREAM), W / 2, 230, ease((t - 0.3) / 0.5))
        return img
    return f

def BANKCOLLAPSE(text):
    def f(t, d, n):
        img = BG['red'](); lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        C.bank_icon(dl, W / 2, MID + 40, 2.6, (200, 190, 180, 255))
        k = ease((t - 1.0) / 1.5); lay = lay.rotate(-14 * k, center=(W / 2 + 260, MID + 220), resample=Image.BICUBIC)
        lay.putalpha(lay.getchannel('A').point(lambda v: int(v * (1 - 0.5 * k)))); img.alpha_composite(lay)
        put(img, txt(text, 'b', 80, CREAM), W / 2, 200, ease((t - 0.3) / 0.5))
        return img
    return f

def COMMITTEE(title, lines):
    def f(t, d, n):
        img = BG['dark'](); dust(img, t)
        pw, ph = 1100, 600; pg = Image.new('RGBA', (pw, ph), (18, 22, 30, 235)); dp = ImageDraw.Draw(pg)
        dp.rectangle([0, 0, pw - 1, ph - 1], outline=GOLD + (255,), width=3); dp.rectangle([0, 0, 14, ph], fill=GOLD + (255,))
        pg.alpha_composite(txt(title, 'b', 64, GOLD, shadow=False), (50, 30))
        for k, (s, at) in enumerate(lines):
            st = wt(n, at) if isinstance(at, str) else at
            if t > st: pg.alpha_composite(C.reveal_text(s, t - st), (60, 170 + k * 110))
        put(img, pg, W / 2, MID, ease(t / 0.5))
        return img
    return f

def GAVEL(text, sub=None):
    def f(t, d, n):
        img = bgrad((30, 20, 12), (6, 4, 2), (200, 140, 60)); lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        ang = -35 + 35 * min(1, eout((t - 0.6) / 0.25)) if t < 0.85 else 0
        dl.rounded_rectangle([W / 2 - 60, MID - 260, W / 2 + 200, MID - 150], radius=20, fill=(120, 70, 30, 255)); dl.rectangle([W / 2 + 50, MID - 160, W / 2 + 80, MID + 80], fill=(100, 60, 25, 255))
        lay = lay.rotate(ang, center=(W / 2 + 65, MID + 80), resample=Image.BICUBIC); img.alpha_composite(lay)
        ImageDraw.Draw(img).rounded_rectangle([W / 2 - 220, MID + 140, W / 2 + 320, MID + 200], radius=14, fill=(90, 55, 25, 255))
        if t > 0.85: flare(img, int(W / 2 + 60), int(MID + 150), max(0, 1 - (t - 0.85) * 2))
        put(img, txt(text, 'b', 96, GOLD, glow=GOLD), W / 2, 220, ease((t - 0.9) / 0.5))
        if sub: put(img, txt(sub, 'b', 64, CREAM), W / 2, H - BAR - 110, ease((t - 1.4) / 0.5))
        return img
    return f

def BARS(text, sub=None):
    def f(t, d, n):
        img = bgrad((14, 16, 20), (4, 4, 6), (120, 120, 140), 0.5, 0.4, 0.4); dd = ImageDraw.Draw(img)
        for i in range(12):
            x = 120 + i * 150; dd.rectangle([x, BAR, x + 26, H - BAR], fill=(40, 42, 48, 255)); dd.rectangle([x + 4, BAR, x + 10, H - BAR], fill=(90, 92, 100, 255))
        dark = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(dark).rounded_rectangle([W / 2 - 560, MID - 130, W / 2 + 560, MID + 140], radius=30, fill=(0, 0, 0, 190))
        img.alpha_composite(dark.filter(ImageFilter.GaussianBlur(20)))
        put(img, txt(text, 'b', 100, CREAM), W / 2, MID - 40, ease((t - 0.4) / 0.6))
        if sub: put(img, txt(sub, 'm', 60, (190, 190, 200)), W / 2, MID + 80, ease((t - 1.2) / 0.6))
        return img
    return f

def SCREENS(text, sub=None):
    def f(t, d, n):
        img = BG['teal'](); r = np.random.default_rng(4)
        for row in range(3):
            for k in range(6):
                x, y = 220 + k * 296, 330 + row * 200; on = ease((t - 0.3 - (row * 6 + k) * 0.08) / 0.3)
                g = Image.new('RGBA', (260, 170), (8, 20, 24, 255)); dg = ImageDraw.Draw(g); dg.rectangle([0, 0, 259, 169], outline=(60, 160, 170, 255), width=4)
                if on > 0:
                    pts = [(14 + i * 26, 140 - r.random() * 90) for i in range(10)]; dg.line(pts, fill=(80, 230, 150, int(255 * on)), width=4)
                put(img, g, x, y, 1)
        put(img, txt(text, 'b', 86, GOLD, glow=GOLD), W / 2, 200, ease((t - 0.3) / 0.5))
        if sub: put(img, txt(sub, 'b', 60, CREAM), W / 2, H - BAR - 60, ease((t - 1.0) / 0.5))
        return img
    return f

def PHONE(text):
    def f(t, d, n):
        img = BG['teal'](); lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        x0, y0, x1, y1 = W / 2 - 200, 190, W / 2 + 200, H - BAR - 20
        dl.rounded_rectangle([x0, y0, x1, y1], radius=50, fill=(12, 14, 18, 255), outline=(150, 160, 170, 255), width=8)
        dl.rounded_rectangle([x0 + 24, y0 + 60, x1 - 24, y1 - 60], radius=20, fill=(10, 30, 32, 255))
        pts = [(x0 + 50 + i * 30, y1 - 200 - 260 * (i / 9) ** 1.4 - 30 * math.sin(i + t)) for i in range(10)]; dl.line(pts, fill=GREEN + (255,), width=8)
        img.alpha_composite(lay); put(img, txt(text, 'b', 70, GOLD), 400, MID, ease((t - 0.4) / 0.5)); put(img, txt('डीमैट', 'b', 70, GOLD), W - 400, MID, ease((t - 1.0) / 0.5))
        return img
    return f

def SAFE(text):
    def f(t, d, n):
        img = BG['blue'](); lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        k = ease((t - 0.3) / 1.0)
        dl.rounded_rectangle([W / 2 - 260, MID - 260, W / 2 + 260, MID + 240], radius=30, fill=(60, 66, 80, 255), outline=(150, 160, 180, 255), width=8)
        dl.ellipse([W / 2 - 90, MID - 90, W / 2 + 90, MID + 90], outline=(200, 210, 230, 255), width=12)
        for a in range(0, 360, 60):
            r_ = math.radians(a + 120 * k); dl.line([W / 2, MID, W / 2 + 80 * math.cos(r_), MID + 80 * math.sin(r_)], fill=(200, 210, 230, 255), width=8)
        img.alpha_composite(lay); put(img, txt(text, 'b', 80, GOLD, glow=GOLD), W / 2, 200, ease((t - 0.4) / 0.5))
        return img
    return f

def REPORTER(text=None):
    """a journalist at a desk lamp with a typewriter (generic figure)"""
    def f(t, d, n):
        img = bgrad((12, 12, 16), (4, 4, 6), (255, 190, 110), 0.38, 0.35, 0.7); dd = ImageDraw.Draw(img)
        dd.rectangle([0, 760, W, H], fill=(30, 22, 14, 255))
        dd.line([520, 760, 600, 470], fill=(60, 60, 64, 255), width=14); dd.polygon([(560, 470), (700, 470), (660, 410), (590, 410)], fill=(60, 60, 64, 255))
        flare(img, 630, 480, 0.6)
        C.person_icon(dd, 1150, 760, 2.2, (8, 8, 10, 255))
        dd.rounded_rectangle([850, 650, 1250, 770], radius=14, fill=(40, 40, 44, 255))
        for k in range(4):
            pg = Image.new('RGBA', (220, 280), (235, 228, 210, 255)); dp = ImageDraw.Draw(pg)
            for j in range(9): dp.line([20, 30 + j * 26, 200 - (j * 13) % 60, 30 + j * 26], fill=(90, 85, 78, 255), width=6)
            put(img, pg.rotate(-10 + k * 7, expand=True), 400 + k * 70, 680, 1, 0.7)
        if text: kinetic(img, text, t, 0.4, W / 2, 230, 90, GOLD, glow=GOLD)
        return img
    return f

def TITLE(text, sub=None, col=GOLD):
    def f(t, d, n):
        img = BG['dark'](); flare(img, W // 2, int(MID - 20), ease(t / 0.6) * 0.8); dust(img, t)
        put(img, txt(sub or '', 'm', 50, (190, 180, 170), track=6), W / 2, MID - 120, ease((t - 0.2) / 0.5))
        put(img, txt(text, 'b', 150, col, glow=col), W / 2, MID + 10, ease((t - 0.5) / 0.6), lerp(1.15, 1.0, eout((t - 0.5) / 0.8)))
        return img
    return f

def SKY(text, sub=None, dawn=0.6):
    def f(t, d, n):
        img = C.sky(t, dawn); far, near = C.skyline(); img.alpha_composite(far, (int(-60 - t * 12), H - BAR - 620)); img.alpha_composite(near, (int(-200 - t * 26), H - BAR - 560))
        kinetic(img, text, t, 0.3, W / 2, 300, 110, CREAM, glow=GOLD)
        if sub: kinetic(img, sub, t, 1.2, W / 2, 430, 70, GOLD)
        return img
    return f

def MAN(text=None, sub=None, side=0.72):
    def f(t, d, n):
        img = Image.new('RGBA', (W, H), (6, 6, 8, 255)); spotlight(img, W * side, 1.0); silhouette(img, W * side, H - BAR, 660)
        if text: kinetic(img, text, t, 0.3, 620 if side > 0.5 else 1300, 430, 96, GOLD, glow=GOLD)
        if sub: kinetic(img, sub, t, 1.0, 620 if side > 0.5 else 1300, 560, 70, CREAM)
        return img
    return f

# ------------------------------------------------------------------ plan (scenes 12-92)
P = {
    12: TITLE('1991', 'अंक 1  •  दलाल स्ट्रीट'),
    13: COUNT(3, '', ' हफ़्ते', RED, 'का विदेशी मुद्रा भंडार', 'red', 0.4, 1.0, '{:.0f}', 1.0),
    14: GOLDPLANE(), 15: GOLDPLANE(),
    16: SKY('आर्थिक सुधार', 'बाज़ार खुले • नई उम्मीद', 0.8),
    17: KIN([('न कंप्यूटर स्क्रीन', 'न कंप्यूटर'), ('न ऑनलाइन ट्रेडिंग', 'न ऑनलाइन')], 'dark', sizes=[100, 100], cols=[CREAM, CREAM]),
    18: CROWD('बॉम्बे स्टॉक एक्सचेंज'),
    19: CERT(sub='काग़ज़ के शेयर • हफ़्तों का हिसाब'),
    20: KIN([('SEBI', 0.3), ('कोई क़ानूनी ताक़त नहीं', 'कोई')], 'dark', sizes=[170, 90], cols=[GOLD, RED], glow=GOLD),
    21: KIN([('पैसा तेज़ी से घूमता था', 'पैसा'), ('नज़र रखने वाला कोई नहीं', 'नज़र')], 'dark', sizes=[96, 96], cols=[CREAM, RED]),
    22: CROWD(),
    23: TITLE('1954', 'अंक 2  •  बिग बुल'),
    24: SKY('राजकोट से बॉम्बे', None, 0.5),
    25: KIN([('कॉमर्स की पढ़ाई', 'कॉमर्स'), ('छोटी-मोटी नौकरियाँ', 'छोटी')], 'dark', sizes=[96, 96], cols=[CREAM, GOLD]),
    26: CROWD('1980 का दशक'),
    27: MAN('तेज़ • बोलने में माहिर', 'बड़े दाँव से नहीं डरते'),
    28: MAN('सबसे चर्चित ब्रोकर', None, 0.3),
    29: CHART('rise', GREEN, big='आसमान पर', big_at=1.0),
    30: ACC(),
    31: CHART('rise', GREEN, big='1,000', big_at='एक हज़ार', sub='1991 की शुरुआत'),
    32: CHART('rise', GREEN, big='4,000+', big_at='चार हज़ार', sub='मार्च 1992'),
    33: SEA('समुद्र के सामने घर', 'विदेश से मँगवाई गई कारें'),
    34: MAN('THE BIG BULL', None),
    35: QMARK('पैसा आ कहाँ से रहा था?'),
    36: TITLE('बैंक रसीद', 'अंक 3  •  खेल'),
    37: FLOW('bonds'), 38: FLOW('rf'), 39: FLOW('middle'),
    40: RECEIPT(sub='असली बॉन्ड की जगह एक काग़ज़'), 41: RECEIPT(sub='बैंक रसीद (BR)  •  एक वादा'),
    42: FLOW('divert'), 43: FLOW('divert2'),
    44: RECEIPT(empty_at='कोई बॉन्ड', sub='कुछ छोटे बैंकों की रसीदें'),
    45: FLOW('market'), 46: FLOW('back'), 47: FLOW('back'),
    48: EXAMPLE(0), 49: EXAMPLE(1), 50: EXAMPLE(2), 51: EXAMPLE(3),
    52: CHART('rise', GREEN, big='ज़्यादा ख़रीदारी', big_at=0.4, sub='भाव चढ़ा'),
    53: INVESTOR(False, 'आम निवेशक भी कूद पड़े'),
    54: KIN([('जब तक बाज़ार चढ़ता रहा...', 0.3), ('एक ही शर्त', 'एक ही')], 'gold', sizes=[90, 120], cols=[CREAM, GOLD], glow=GOLD),
    55: KIN([('बाज़ार को कभी गिरना नहीं था', 0.2)], 'red', sizes=[110], cols=[RED], glow=RED),
    56: TITLE('अप्रैल 1992', 'अंक 4  •  ख़बर'),
    57: COMMITTEE('स्टेट बैंक: बॉन्ड का हिसाब', [('काग़ज़ पर: बॉन्ड होने चाहिए', 0.3), ('असल में: मौजूद नहीं', 'मौजूद')]),
    58: COUNT(500, '₹', ' करोड़', RED, 'का अंतर', 'red', 0.2, 1.2),
    59: REPORTER('सुचेता दलाल, पत्रकार'), 60: REPORTER(), 61: QMARK('कमाई इतनी तेज़ी से कैसे?'),
    62: NEWS('स्टेट बैंक: ₹500 करोड़ का हिसाब नहीं', 'सरकारी बॉन्ड के खाते में बड़ा अंतर'),
    63: TITLE('गिरावट', 'अंक 5'),
    64: FLOW('back'),
    65: CHART('crash', RED, '23 अप्रैल', 'कुछ हफ़्ते बाद', big='धड़ाम', big_at='गिरा'),
    66: CHART('crash', RED, '23 अप्रैल', 'कुछ हफ़्ते बाद'),
    67: INVESTOR(True, 'लाखों आम निवेशक'), 68: INVESTOR(True, 'कर्ज़ • बच्चों की पढ़ाई • रिटायरमेंट'),
    69: BANKCOLLAPSE('कुछ छोटे बैंक डूब गए'), 70: BANKCOLLAPSE('कराड का एक सहकारी बैंक'),
    71: COMMITTEE('जानकीरमन समिति', [('अध्यक्ष: आर. जानकीरमन', 0.4), ('रिज़र्व बैंक, डिप्टी गवर्नर', 1.4)]),
    72: COUNT(4000, '₹', ' करोड़', GOLD, 'समिति का अंदाज़ा', 'gold', 0.4, 1.6),
    73: COMMITTEE('संयुक्त संसदीय समिति', [('संसद की जाँच', 0.4), ('9 नवंबर 1992', 'नौ')]),
    74: BARS('गिरफ़्तारी', 'CBI  •  दर्जनों मुक़दमे'),
    75: GAVEL('1999: दोषी', '5 साल की सज़ा'),
    76: BARS('31 दिसंबर 2001', 'ठाणे जेल'),
    77: MAN('1954 – 2001', 'बिग बुल चले गए', 0.3),
    78: TITLE('बदलाव', 'अंक 6  •  हिसाब', TEAL),
    79: SCREENS('नेशनल स्टॉक एक्सचेंज', '1994: स्क्रीन पर ट्रेडिंग'),
    80: CERT('रद्द', 'इलेक्ट्रॉनिक', 'काग़ज़ के शेयर ख़त्म'),
    81: PHONE('आज: फ़ोन पर शेयर'),
    82: RECEIPT(sub='नए नियम: रसीद पर आँख मूँदकर भरोसा नहीं'),
    83: COMMITTEE('हर सौदा', [('सीधे रिज़र्व बैंक के रिकॉर्ड में', 0.4)]),
    84: SCREENS('1996: NSDL', 'इलेक्ट्रॉनिक शेयर'), 85: SAFE('सुरक्षित डीमैट खाता'),
    86: TITLE('आख़िरी बात', None, CREAM),
    87: RECEIPT(sub='एक काग़ज़ का वादा'), 88: KIN([('करोड़ों रुपये', 0.2), ('कोई पूछने वाला नहीं', 'कोई')], 'dark', sizes=[120, 90], cols=[GOLD, CREAM], glow=GOLD),
    89: REPORTER('एक पत्रकार, एक सवाल'), 90: QMARK('पैसा कहाँ से आ रहा है?'),
    91: CHART('rise', GREEN, big='?', big_at=0.6, sub='बिना वजह आसमान छूता शेयर'),
    92: QMARK('कमेंट में बताइए', 'gold'),
}
CUTS = {12, 23, 36, 56, 63, 78, 86}
