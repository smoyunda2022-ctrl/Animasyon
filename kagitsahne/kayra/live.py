"""Animated layers: living town (flicker, idle NPCs, laughing guard, walkers), fog, embers,
acting hands, and the visual beats of the system intro."""
import math, json, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from timeline import CUES, MARKS
from words import WORDS

W, H = 1080, 1920
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FM = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
_fc = {}
def fnt(p, s):
    k = (p, int(s))
    if k not in _fc: _fc[k] = ImageFont.truetype(p, int(s))
    return _fc[k]
def sstep(a, b, t):
    if b <= a: return 1.0 if t >= b else 0.0
    x = min(max((t - a) / (b - a), 0), 1); return x * x * (3 - 2 * x)
def win(t, a, b, ein=0.3, eout=0.3):
    return sstep(a, a + ein, t) * (1 - sstep(b - eout, b, t))
def w0(i, k): return WORDS[i][k][1]
def w1(i, k): return WORDS[i][k][2]
def lend(i): return WORDS[i][-1][2]

# ---------------- living town ----------------
TOWN_LO = Image.open("assets/town_lo.png").convert("RGB")
TOWN_HI = Image.open("assets/town_hi.png").convert("RGB")
NPCS = json.load(open("assets/npcs.json"))
NPC_IMG = {m["name"]: Image.open(f"assets/npc_{m['name']}.png").convert("RGBA") for m in NPCS}
WALK = [Image.open(f"assets/walker_{f}.png").convert("RGBA") for f in range(2)]
FOG = Image.open("assets/fog.png").convert("RGBA")
GUARD = [m for m in NPCS if m["name"] == "guard"][0]
BW, BH = TOWN_LO.size
K = BW / (1080 * 1.12)
F_, CX_, CY_, EYE = 1000.0 * K, BW / 2, BH / 2 + (860 - 960) * K, 1.7
def proj(X, Y, Z): return CX_ + X * F_ / Z, CY_ - (Y - EYE) * F_ / Z

def flicker(t):
    return min(1, max(0, 0.55 + 0.18 * math.sin(t * 7.3) + 0.12 * math.sin(t * 13.1 + 1) + 0.08 * math.sin(t * 23.7 + 2)))

def guard_laugh(t):
    if "N01" not in WORDS: return 0.0
    s = CUES["N01"][0]
    return win(t, s + 0.05, w0("N01", 0) + 0.1, 0.1, 0.25)

def guard_talk(t):
    if "N01" not in WORDS: return 0.0
    return win(t, w0("N01", 0), lend("N01"), 0.1, 0.2)

WALKERS = [dict(Z=13.0, x0=-1.9, x1=1.9, period=11.0, ph=0.0), dict(Z=19.0, x0=1.8, x1=-1.8, period=14.0, ph=5.0),
           dict(Z=28.0, x0=-1.5, x1=1.5, period=17.0, ph=9.0)]

def town_big(t):
    base = Image.blend(TOWN_LO, TOWN_HI, flicker(t))
    items = []
    for m in NPCS:
        ph = sum(map(ord, m["name"])) % 7
        s = m["h"] / 300.0
        dy = math.sin(t * 1.4 + ph) * 1.6 * s
        dx = math.sin(t * 0.6 + ph * 2) * 1.2 * s
        if m["name"] == "guard":
            lg = guard_laugh(t); tk = guard_talk(t)
            dy += -abs(math.sin(t * 17)) * 9 * s * lg + math.sin(t * 9) * 3 * s * tk
            dx += math.sin(t * 6) * 3 * s * tk
        items.append((m["Z"], NPC_IMG[m["name"]], int(m["x0"] + dx), int(m["y0"] + dy)))
    for wk in WALKERS:
        p = ((t + wk["ph"]) % wk["period"]) / wk["period"]
        X = wk["x0"] + (wk["x1"] - wk["x0"]) * p
        x, yb = proj(X, 0, wk["Z"]); _, yt = proj(X, 1.7, wk["Z"])
        h = yb - yt
        fr = WALK[int(t * 4 + wk["ph"]) % 2]
        if wk["x1"] < wk["x0"]: fr = fr.transpose(Image.FLIP_LEFT_RIGHT)
        sz = (max(4, int(h * 0.5)), max(8, int(h)))
        spr = fr.resize(sz, Image.BILINEAR)
        bob = abs(math.sin(t * 6.3 + wk["ph"])) * h * 0.015
        a = 1.0 if 0.06 < p < 0.94 else 0.0
        if a > 0: items.append((wk["Z"], spr, int(x - sz[0] / 2), int(yb - sz[1] - bob)))
    for _, spr, x, y in sorted(items, key=lambda it: -it[0]):
        base.paste(spr, (x, y), spr)
    return base

def guard_center():
    return GUARD["foot_x"], GUARD["foot_y"] - GUARD["h"] * 0.55

# ---------------- fog + embers (screen space) ----------------
def fog(img, t, y=860, alpha=1.0, speed=22):
    off = int(t * speed) % (FOG.width - W)
    lay = FOG.crop((off, 0, off + W, FOG.height))
    if alpha < 0.999:
        a = np.asarray(lay.getchannel("A")).astype(np.float32) * alpha
        lay = lay.copy(); lay.putalpha(Image.fromarray(a.astype(np.uint8)))
    img.alpha_composite(lay, (0, y))

_EMB = [(random.Random(k).uniform(0, W), random.Random(k + 99).uniform(0, H + 300), random.Random(k + 7).uniform(30, 90),
         random.Random(k + 3).uniform(0, 6.28), random.Random(k + 5).choice([2, 3, 3, 4])) for k in range(34)]
def embers(img, t, warm=True):
    d = ImageDraw.Draw(img)
    for x0, y0, sp, ph, r in _EMB:
        y = H + 150 - ((y0 + t * sp) % (H + 300))
        x = x0 + math.sin(t * 0.8 + ph) * 36
        b = 0.6 + 0.4 * math.sin(t * 5 + ph)
        c = (255, int(150 + 60 * b), int(70 * b)) if warm else (int(170 * b), 255, int(140 * b))
        d.ellipse([x - r, y - r, x + r, y + r], fill=c + (255,))

# ---------------- acting hands ----------------
def _prep(path):
    im = Image.open(path).convert("RGBA")
    bx = im.getbbox(); m = 160
    box = (max(0, bx[0] - m), max(0, bx[1] - m), min(W, bx[2] + m), H)
    c = im.crop(box)
    ext = 700
    out = Image.new("RGBA", (c.width, c.height + ext), (0, 0, 0, 0)); out.paste(c, (0, 0))
    row = np.asarray(c.crop((0, c.height - 6, c.width, c.height - 5))).astype(np.float32)[0]  # (w,4)
    a = row[:, 3] > 0
    shade = np.zeros(c.width, np.float32)
    k = 0
    while k < c.width:  # cylinder shading across each sleeve
        if a[k]:
            j = k
            while j < c.width and a[j]: j += 1
            u = (np.arange(k, j) - k) / max(j - k - 1, 1)
            shade[k:j] = 0.55 + 0.5 * np.sin(np.pi * u) ** 0.7
            k = j
        else: k += 1
    vert = np.linspace(1.0, 0.55, ext)[:, None]
    ex = np.zeros((ext, c.width, 4), np.float32)
    ex[..., :3] = row[None, :, :3] * shade[None, :, None] * vert[..., None]
    ex[..., 3] = row[None, :, 3]
    # a few cloth folds
    for fx in range(0, c.width, 37):
        ex[:, fx:fx + 3, :3] *= 0.8
    out.paste(Image.fromarray(ex.clip(0, 255).astype(np.uint8)), (0, c.height))
    return out, box
HL, HL_BOX = _prep("assets/hand_left.png")
HR, HR_BOX = _prep("assets/hand_right.png")

def _segments():
    """additive pose deltas: (side, t0, t1, dx, dy, ang, scale, ein, eout)"""
    S = []
    if "K03" in WORDS:  # "Bir mi?" - raises the left hand and looks at it
        S += [("L", w0("K03", 0) - 0.15, lend("K03") + 0.2, 150, -210, -12, 0.12, 0.35, 0.45),
              ("R", w0("K03", 0) - 0.15, lend("K03") + 0.2, 40, 90, 6, 0, 0.35, 0.45)]
    if "S05" in WORDS:  # "Envanter: bos" - turns the empty palm
        S += [("L", w0("S05", 4) - 0.1, lend("S05") + 0.4, 60, -90, 10, 0.05, 0.3, 0.4)]
    if "S07" in WORDS:  # "ölüm kalıcıdır" - grips the sword
        S += [("R", w0("S07", 1), CUES["K05"][0] + 0.2, -20, -70, -6, 0.04, 0.15, 0.5)]
    if "K05" in WORDS:  # "Kalıcı mı...?" - hands sink
        S += [("L", w0("K05", 0), MARKS["panel_close"] + 0.6, 0, 420, 8, 0, 0.9, 0.5),
              ("R", w0("K05", 0) + 0.15, MARKS["panel_close"] + 0.6, 0, 360, -6, 0, 0.9, 0.5)]
    if "N01" in WORDS:  # look at the guard: hands drop out of view
        S += [("L", CUES["N01"][0] - 0.2, w0("K14", 0) if "K14" in WORDS else lend("N01") + 1.5, 0, 560, 0, 0, 0.5, 0.5),
              ("R", CUES["N01"][0] - 0.2, w0("K14", 0) if "K14" in WORDS else lend("N01") + 1.5, 0, 520, 0, 0, 0.5, 0.5)]
    if "K16" in WORDS:  # "...başlangıç kılıcı" - lifts the sword proudly
        S += [("R", w0("K16", 7) - 0.2, lend("K16") + 0.9, -40, -150, 9, 0.06, 0.35, 0.5)]
    if "K19" in WORDS:  # reaches out to the tombstone
        S += [("L", w0("K19", 2) - 0.2, MARKS["dragon"] + 0.2, 210, -250, -10, 0.2, 0.7, 0.4),
              ("R", w0("K19", 0), MARKS["dragon"] + 0.2, 60, 200, -4, 0, 0.6, 0.4)]
    # dragon passes: left arm up as a shield
    S += [("L", MARKS["dragon"] + 0.1, MARKS["quest"] - 0.2, -40, 170, 6, 0, 0.3, 0.5),
          ("R", MARKS["dragon"] + 0.1, MARKS["quest"] - 0.2, 30, 150, -6, 0, 0.3, 0.5)]
    return S
SEG = _segments()

def hand_pose(side, t):
    dx = dy = ang = sc = 0.0
    for s, a, b, ddx, ddy, da, dsc, ein, eout in SEG:
        if s != side or not (a <= t <= b): continue
        k = win(t, a, b, ein, eout)
        dx += ddx * k; dy += ddy * k; ang += da * k; sc += dsc * k
    return dx, dy, ang, 1 + sc

def tremble_amt(t):
    tr = 2.5
    if "K19" in WORDS: tr += 6 * win(t, w0("K19", 2), MARKS["dragon"], 0.5, 0.3)
    if "S07" in WORDS: tr += 6 * win(t, w0("S07", 1), CUES["K05"][0] + 0.3, 0.1, 0.4)
    tr += 9 * win(t, MARKS["dragon"] + 0.1, MARKS["quest"], 0.2, 0.5)
    return tr

def _cyan(spr, k):
    if k <= 0: return spr
    c = Image.new("RGBA", spr.size, (90, 220, 255, 255))
    out = Image.blend(spr, c, 0.45 * k); out.putalpha(spr.getchannel("A"))
    return out

def sync_glow(t):
    if "S04" not in WORDS: return 0.0
    a = w0("S04", 6)
    return win(t, a, a + 1.1, 0.15, 0.7)

def draw_hands(img, t, rise=1.0, rnd=None, run=0.0, extra_dy=0.0):
    if rise <= 0.01: return
    rnd = rnd or random
    tr = tremble_amt(t)
    glow = sync_glow(t)
    for side, spr0, box in (("R", HR, HR_BOX), ("L", HL, HL_BOX)):
        dx, dy, ang, sc = hand_pose(side, t)
        if run > 0:
            phs = 0 if side == "L" else math.pi
            dy += run * 110 * math.sin(t * 15 + phs); ang += run * 6 * math.sin(t * 15 + phs)
        dy += (1 - rise) * 800 + extra_dy
        spr = spr0
        if abs(ang) > 0.2 or abs(sc - 1) > 0.005:
            pw, ph = spr.size
            if abs(sc - 1) > 0.005:
                spr = spr.resize((int(pw * sc), int(ph * sc)), Image.BILINEAR)
            spr = spr.rotate(ang, center=(spr.width / 2, spr.height), resample=Image.BILINEAR)
            ox = box[0] - (spr.width - pw) / 2; oy = box[1] - (spr.height - ph)
        else:
            ox, oy = box[0], box[1]
        spr = _cyan(spr, glow)
        x = int(ox + dx + rnd.uniform(-tr, tr)); y = int(oy + dy + rnd.uniform(-tr, tr))
        if y < H: img.alpha_composite(spr, (x, y)) if x > -spr.width and x < W else None

# ---------------- system intro beats ----------------
CYAN = (110, 215, 255)
BCX, BCY = 512, 610  # beats sit inside the system panel
def beat_scan(img, t):
    if "S02" not in WORDS: return
    a = w0("S02", 0) - 0.1
    if not (a <= t < a + 1.1): return
    p = (t - a) / 1.0
    y = int(-40 + (H + 80) * min(p, 1))
    lay = Image.new("RGBA", (W, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rectangle([0, 100, W, 108], fill=CYAN + (255,))
    for k in range(10):
        d.line([(0, 100 - k * 9), (W, 100 - k * 9)], fill=CYAN + (int(60 - k * 6),), width=2)
    lay = lay.filter(ImageFilter.GaussianBlur(3))
    img.alpha_composite(lay, (0, y - 104))

def _card(w, h, color):
    c = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle([4, 4, w - 4, h - 4], 18, fill=(8, 18, 40, 170), outline=color + (230,), width=3)
    return c, d

def beat_level(img, t):
    if "K03" not in WORDS: return
    a, b = w0("K03", 0) - 0.1, lend("K03") + 0.5
    if not (a <= t < b): return
    al = win(t, a, b, 0.2, 0.35)
    c, d = _card(560, 230, (255, 210, 110))
    d.text((280, 42), "SEVİYE", font=fnt(FB, 30), fill=(255, 220, 150, 255), anchor="mm")
    s87 = w0("K03", 4) - 0.1
    if t >= s87:
        d.text((150, 135), "87", font=fnt(FB, 96), fill=(150, 150, 160, 255), anchor="mm")
        k = sstep(s87, s87 + 0.35, t)
        d.line([(80, 140), (80 + 140 * k, 125)], fill=(255, 70, 70, 255), width=10)
        d.text((285, 135), "→", font=fnt(FB, 70), fill=(255, 220, 150, int(255 * k)), anchor="mm")
        d.text((420, 135), "1", font=fnt(FB, 110), fill=(255, 214, 90, 255), anchor="mm")
    else:
        pop = 0.8 + 0.2 * sstep(a, a + 0.2, t)
        d.text((280, 135), "1", font=fnt(FB, int(120 * pop)), fill=(255, 214, 90, 255), anchor="mm")
    if al < 1:
        c.putalpha(Image.fromarray((np.asarray(c.getchannel("A")) * al).astype(np.uint8)))
    img.alpha_composite(c, (BCX - 280, BCY - 115))

def beat_inventory(img, t):
    if "S05" not in WORDS: return
    a = w0("S05", 4) - 0.15
    b = min(lend("S05") + 1.4, (w0("K03", 0) - 0.15) if "K03" in WORDS else 1e9)
    if not (a <= t < b): return
    al = win(t, a, b, 0.2, 0.3)
    c, d = _card(600, 270, CYAN)
    d.text((300, 36), "ENVANTER   0 / 12", font=fnt(FB, 30), fill=CYAN + (255,), anchor="mm")
    for r in range(2):
        for k in range(6):
            x = 40 + k * 88; y = 70 + r * 92
            d.rounded_rectangle([x, y, x + 76, y + 80], 10, fill=(20, 30, 60, 200), outline=(80, 120, 170, 255), width=2)
    if t >= w0("S05", 5):
        k = sstep(w0("S05", 5), w0("S05", 5) + 0.25, t)
        d.text((300, 160), "BOŞ", font=fnt(FB, 64), fill=(255, 120, 120, int(255 * k)), anchor="mm", stroke_width=4, stroke_fill=(30, 0, 0, int(255 * k)))
    dy = int((1 - sstep(a, a + 0.25, t)) * 40)
    if al < 1: c.putalpha(Image.fromarray((np.asarray(c.getchannel("A")) * al).astype(np.uint8)))
    img.alpha_composite(c, (BCX - 300, BCY - 135 + dy))

def _s06_end():
    # the X result card holds until the big "BU DÜNYADA" warning, so no late text dump repeats what was already said
    return (w0("S07", 1) - 0.05) if "S07" in WORDS else lend("S06") + 0.8

def beat_radar(img, t):
    if "S06" not in WORDS: return
    a, b = CUES["S06"][0] - 0.05, _s06_end()
    if not (a <= t < b): return
    al = win(t, a, b, 0.2, 0.15)
    R = 118; cx, cy = BCX - 60, BCY
    lay = Image.new("RGBA", (W, 330), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    oy = cy - 165
    red = t >= w0("S06", 5)
    col = (255, 90, 90) if red else CYAN
    d.ellipse([cx - R, 165 - R, cx + R, 165 + R], fill=(6, 18, 34, 190), outline=col + (240,), width=3)
    for rr in (R * 0.66, R * 0.33):
        d.ellipse([cx - rr, 165 - rr, cx + rr, 165 + rr], outline=col + (90,), width=2)
    d.line([(cx - R, 165), (cx + R, 165)], fill=col + (70,), width=1); d.line([(cx, 165 - R), (cx, 165 + R)], fill=col + (70,), width=1)
    if not red:
        ang = (t - a) * 2 * math.pi * 0.9
        for k in range(14):
            aa = ang - k * 0.05
            d.line([(cx, 165), (cx + math.cos(aa) * R, 165 + math.sin(aa) * R)], fill=col + (int(200 - k * 14),), width=3)
        rng = random.Random(int((t - a) * 3))
        for _ in range(3):
            rr = rng.uniform(20, R - 10); ra = rng.uniform(0, 6.28)
            d.ellipse([cx + math.cos(ra) * rr - 4, 165 + math.sin(ra) * rr - 4, cx + math.cos(ra) * rr + 4, 165 + math.sin(ra) * rr + 4], fill=col + (180,))
        d.text((cx + R + 20, 165), "Doğma noktası\ntaranıyor", font=fnt(FB, 24), fill=col + (230,), anchor="lm")
    else:
        k = sstep(w0("S06", 5), w0("S06", 5) + 0.2, t)
        e = 60 * k
        d.line([(cx - e, 165 - e), (cx + e, 165 + e)], fill=(255, 70, 70, 255), width=12)
        d.line([(cx + e, 165 - e), (cx - e, 165 + e)], fill=(255, 70, 70, 255), width=12)
        d.text((cx + R + 24, 165), "BULUNAMADI", font=fnt(FB, 40), fill=(255, 110, 110, 255), anchor="lm")
    if al < 1: lay.putalpha(Image.fromarray((np.asarray(lay.getchannel("A")) * al).astype(np.uint8)))
    img.alpha_composite(lay, (0, oy))

def beat_active(t):
    on = False
    if "K03" in WORDS: on |= (w0("K03", 0) - 0.1 <= t < lend("K03") + 0.5)
    if "S05" in WORDS: on |= (w0("S05", 4) - 0.15 <= t < min(lend("S05") + 1.4, (w0("K03", 0) - 0.15) if "K03" in WORDS else 1e9))
    if "S06" in WORDS: on |= (CUES["S06"][0] - 0.05 <= t < _s06_end())
    return on

def beats(img, t):
    beat_scan(img, t); beat_level(img, t); beat_inventory(img, t); beat_radar(img, t)

def system_camera(t):
    """(zoom, dx, dy) keyframes during the system intro for visual variety"""
    keys = [(MARKS["panel"], (1.0, 0, 0))]
    def add(tt, v): keys.append((tt, v))
    if "S03" in WORDS: add(w0("S03", 0), (1.05, 50, -10))
    if "S04" in WORDS: add(w0("S04", 0), (1.03, -60, 0))
    if "K03" in WORDS: add(w0("K03", 0), (1.08, 30, 140)); add(lend("K03"), (1.06, 20, 120))
    if "S06" in WORDS: add(CUES["S06"][0], (1.07, -30, -20))
    if "S07" in WORDS: add(w0("S07", 1), (1.14, 0, 0))
    if "K05" in WORDS: add(w0("K05", 0), (1.02, 0, 60))
    add(MARKS["rewind"], (1.0, 0, 0))
    keys.sort()
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if a <= t <= b:
            k = sstep(a, a + min(0.9, b - a), t)
            return tuple(va[j] + (vb[j] - va[j]) * k for j in range(3))
    return keys[-1][1] if t > keys[-1][0] else keys[0][1]
