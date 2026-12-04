"""Episode 1 renderer. Usage: python3 ep1.py scene <name> [...] | still <t> [...]"""
import os, sys, math, random, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from timeline import CUES, MARKS, LINES, SCENES, TOTAL, dur
from words import WORDS, wt, reveal, toks, phrase_chunks
import live

W, H, FPS = 1080, 1920, 30
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FM = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
_fc = {}
def fnt(p, s):
    k = (p, int(s))
    if k not in _fc: _fc[k] = ImageFont.truetype(p, int(s))
    return _fc[k]

def sstep(a, b, t):
    if b == a: return 1.0 if t >= b else 0.0
    x = min(max((t - a) / (b - a), 0), 1); return x * x * (3 - 2 * x)
def M(n): return MARKS[n]
def C(i): return CUES[i]  # (start, dur)
def cue_prog(i, t):
    s, d = CUES[i]; return (t - s) / d

# ---------------- assets ----------------
TOWN = Image.open("assets/town.png").convert("RGB")
TOMB = Image.open("assets/tomb.png").convert("RGB")
ROOM = Image.open("assets/room.png").convert("RGB")
BUS_STRIP = Image.open("assets/bus_strip.png").convert("RGB")
BUS_FG = Image.open("assets/bus_fg.png").convert("RGBA")
HANDS = Image.open("assets/hands.png").convert("RGBA")
DRAGON = Image.open("assets/dragon.png").convert("RGBA")
GX, GY = map(float, open("assets/guard_pos.txt").read().split())
TX, TY = map(float, open("assets/tomb_pos.txt").read().split())
BW, BH = TOWN.size
K = BW / (1080 * 1.12)  # 1.25
BASE_W, BASE_H = 1080 * K, 1920 * K  # crop size at zoom 1 (original framing)

def view(img, z=1.0, cx=None, cy=None, rot=0.0):
    """crop the big image: z = zoom relative to original framing, (cx, cy) = centre in big coords"""
    iw, ih = img.size
    cx = iw / 2 if cx is None else cx; cy = ih / 2 if cy is None else cy
    cw, ch = BASE_W / z, BASE_H / z
    if img is ROOM or img.size == (1080, 1920):
        cw, ch = 1080 / z, 1920 / z
    cw, ch = min(cw, iw), min(ch, ih)
    cx = min(max(cx, cw / 2), iw - cw / 2); cy = min(max(cy, ch / 2), ih - ch / 2)
    box = (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)
    return img.resize((W, H), Image.BILINEAR, box=box)

# ---------------- effects ----------------
def glitch(arr, amt, rnd):
    if amt <= 0: return arr
    out = arr.copy()
    for _ in range(int(5 + 12 * amt)):
        y = rnd.randint(0, H - 40); h = rnd.randint(6, int(24 + 100 * amt))
        out[y:y + h] = np.roll(out[y:y + h], rnd.randint(-int(80 * amt), int(80 * amt)), axis=1)
    k = int(12 * amt)
    out[..., 0] = np.roll(out[..., 0], k, axis=1); out[..., 2] = np.roll(out[..., 2], -k, axis=1)
    return out

_ey = None
def eyelids(arr, o):
    """o = openness 0..1"""
    if o >= 0.999: return arr
    if o <= 0.001: return np.zeros_like(arr)
    global _ey
    if _ey is None:
        yy, xx = np.mgrid[0:240, 0:135].astype(np.float32)
        _ey = (((xx - 67.5) / (135 * 0.78)) ** 2, (yy - 120) / 240.0)
    ex2, ey = _ey
    bh = 0.62 * o
    m = np.clip((1 - ex2 - (ey / bh) ** 2) * 4, 0, 1)
    mi = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)).astype(np.uint16)
    return (arr.astype(np.uint16) * mi[..., None] // 255).astype(np.uint8)

def blur_img(img, r):
    if r < 0.5: return img
    sm = img.resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(r / 4))
    return sm.resize((W, H), Image.BILINEAR)

def darken(img, k):
    if k <= 0: return img
    return Image.blend(img, Image.new(img.mode, img.size, (0, 0, 0) if img.mode == "RGB" else (0, 0, 0, 255)), k)

def brighten(arr, k):
    return np.clip(arr.astype(np.float32) * k, 0, 255).astype(np.uint8)

_paper = None
def paper_grain(arr):
    global _paper
    if _paper is None:
        rng = np.random.default_rng(3)
        p = np.asarray(Image.fromarray((rng.random((H // 3, W // 3)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) / 255
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        v = 1 - 0.45 * np.clip(((xx - W / 2) / (W * 0.65)) ** 2 + ((yy - H * 0.5) / (H * 0.6)) ** 2, 0, 1) ** 1.3
        _paper = ((0.95 + 0.07 * p) * v * 256).astype(np.uint16)[..., None]
    return (arr.astype(np.uint16) * _paper >> 8).clip(0, 255).astype(np.uint8)

# ---------------- HUD ----------------
GOLD = (226, 190, 110, 255)
def build_hud(quest):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    x0, y0 = 36, 70
    d.ellipse([x0, y0, x0 + 150, y0 + 150], fill=(16, 18, 28, 230), outline=GOLD, width=5)
    d.ellipse([x0 + 22, y0 + 18, x0 + 128, y0 + 132], fill=(46, 40, 52, 255))
    d.ellipse([x0 + 52, y0 + 34, x0 + 98, y0 + 80], fill=(196, 150, 120, 255))
    d.pieslice([x0 + 34, y0 + 78, x0 + 116, y0 + 170], 180, 360, fill=(84, 64, 48, 255))
    d.ellipse([x0 + 104, y0 + 104, x0 + 160, y0 + 160], fill=(30, 22, 10, 255), outline=GOLD, width=4)
    d.text((x0 + 132, y0 + 132), "1", font=fnt(FB, 30), fill=(255, 230, 160, 255), anchor="mm")
    d.text((x0 + 172, y0 + 14), "KAYRA", font=fnt(FB, 40), fill=(245, 240, 230, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255))
    d.text((x0 + 340, y0 + 26), "Acemi", font=fnt(FB, 24), fill=(170, 170, 180, 255))
    def bar(y, frac, c1, c2, label):
        bx0, bx1 = x0 + 172, x0 + 520
        d.rounded_rectangle([bx0 - 3, y - 3, bx1 + 3, y + 31], 8, fill=(0, 0, 0, 220), outline=(90, 80, 60, 255), width=2)
        wf = bx0 + (bx1 - bx0) * frac
        for i in range(28):
            c = tuple(int(a + (b - a) * i / 28) for a, b in zip(c1, c2))
            d.line([(bx0, y + i), (wf, y + i)], fill=c + (255,))
        d.text(((bx0 + bx1) / 2, y + 14), label, font=fnt(FM, 22), fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255), anchor="mm")
    bar(y0 + 72, 0.35, (240, 70, 70), (130, 16, 24), "35 / 100")
    bar(y0 + 112, 0.12, (90, 150, 255), (20, 40, 140), "6 / 50")
    d.text((x0 + 172, y0 + 160), "TP 0 / 100", font=fnt(FM, 20), fill=(200, 190, 140, 255))
    # minimap
    mx, my, mr = W - 140, 170, 105
    mm = Image.new("RGBA", (mr * 2, mr * 2), (0, 0, 0, 0)); md = ImageDraw.Draw(mm)
    md.ellipse([0, 0, mr * 2, mr * 2], fill=(34, 40, 34, 235))
    md.rectangle([mr - 14, 0, mr + 14, mr * 2], fill=(110, 100, 86, 255))
    md.rectangle([0, mr - 50, mr * 2, mr - 34], fill=(110, 100, 86, 255))
    md.rectangle([0, mr + 40, mr * 2, mr + 52], fill=(110, 100, 86, 255))
    for bx, by in [(30, 20), (140, 20), (30, 110), (140, 120), (60, 160), (130, 170)]:
        md.rectangle([bx, by, bx + 34, by + 30], fill=(70, 60, 54, 255))
    md.polygon([(mr, mr - 16), (mr - 11, mr + 12), (mr, mr + 5), (mr + 11, mr + 12)], fill=(255, 255, 255, 255))
    mask = Image.new("L", mm.size, 0); ImageDraw.Draw(mask).ellipse([0, 0, mr * 2, mr * 2], fill=255)
    mm.putalpha(Image.fromarray(np.minimum(np.asarray(mm.getchannel("A")), np.asarray(mask))))
    lay.alpha_composite(mm, (mx - mr, my - mr))
    d.ellipse([mx - mr, my - mr, mx + mr, my + mr], outline=GOLD, width=5)
    d.text((mx, my - mr + 4), "K", font=fnt(FB, 24), fill=GOLD, stroke_width=2, stroke_fill=(0, 0, 0, 255), anchor="mm")
    d.text((mx, my + mr + 24), "Başlangıç Kasabası", font=fnt(FB, 24), fill=(240, 230, 210, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255), anchor="mm")
    # quests
    qx, qy = W - 330, 430
    d.text((qx, qy), "GÖREVLER", font=fnt(FB, 24), fill=GOLD, stroke_width=2, stroke_fill=(0, 0, 0, 255))
    if quest:
        for k, line in enumerate(quest):
            d.text((qx + (0 if k == 0 else 24), qy + 36 + k * 30), line, font=fnt(FB, 22), fill=(235, 235, 235, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255))
    else:
        d.text((qx, qy + 36), "—", font=fnt(FB, 22), fill=(160, 160, 160, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255))
    # hotbar
    n, sz, gp = 6, 104, 14
    tot = n * sz + (n - 1) * gp; bx = (W - tot) / 2; by = H - 160
    d.rounded_rectangle([bx - 18, by - 18, bx + tot + 18, by + sz + 18], 18, fill=(10, 10, 16, 190), outline=(110, 92, 60, 255), width=3)
    for i in range(n):
        x = bx + i * (sz + gp)
        d.rounded_rectangle([x, by, x + sz, by + sz], 10, fill=(28, 26, 34, 235), outline=GOLD if i == 0 else (90, 80, 60, 255), width=4 if i == 0 else 2)
        d.text((x + 8, by + 4), str(i + 1), font=fnt(FM, 20), fill=(200, 200, 200, 255))
        if i == 0:
            d.line([(x + 24, by + 80), (x + 78, by + 26)], fill=(150, 110, 80, 255), width=10)
            d.line([(x + 18, by + 66), (x + 38, by + 86)], fill=(90, 70, 50, 255), width=8)
        else:
            c_, cy_ = x + sz / 2, by + sz / 2
            d.rounded_rectangle([c_ - 16, cy_ - 4, c_ + 16, cy_ + 22], 4, fill=(70, 70, 80, 255))
            d.arc([c_ - 12, cy_ - 22, c_ + 12, cy_ + 6], 180, 360, fill=(70, 70, 80, 255), width=5)
    return lay
HUD0 = build_hud(None)
HUD1 = build_hud(["◆ Kasabanın çıkışındaki", "sandığı bul  0 / 1"])
HUD2 = build_hud(["◆ 24 saat hayatta kal"])

def with_alpha(img, a):
    if a >= 0.999: return img
    out = img.copy(); al = np.asarray(out.getchannel("A")).astype(np.float32) * a
    out.putalpha(Image.fromarray(al.astype(np.uint8))); return out

# ---------------- system panel (semi-transparent blue glass) ----------------
PX0, PX1 = 65, 960
def panel_bg(color, h):
    edge = color
    lay = Image.new("RGBA", (W, h + 80), (0, 0, 0, 0))
    g = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).rounded_rectangle([PX0 - 4, 36, PX1 + 4, h + 44], 26, outline=edge + (255,), width=14)
    lay.alpha_composite(g.filter(ImageFilter.GaussianBlur(14)))
    body = Image.new("RGBA", lay.size, (0, 0, 0, 0)); bd = ImageDraw.Draw(body)
    fill = tuple(int(c * 0.22) for c in edge)
    bd.rounded_rectangle([PX0, 40, PX1, h + 40], 22, fill=fill + (120,))
    for y in range(44, h + 38, 6):  # hologram scanlines
        bd.line([(PX0 + 8, y), (PX1 - 8, y)], fill=edge + (16,), width=1)
    bd.rounded_rectangle([PX0, 40, PX1, h + 40], 22, outline=edge + (230,), width=3)
    for (cx, cy, sx, sy) in [(PX0, 40, 1, 1), (PX1, 40, -1, 1), (PX0, h + 40, 1, -1), (PX1, h + 40, -1, -1)]:
        bd.line([(cx + sx * 8, cy + sy * 8), (cx + sx * 60, cy + sy * 8)], fill=(255, 255, 255, 220), width=4)
        bd.line([(cx + sx * 8, cy + sy * 8), (cx + sx * 8, cy + sy * 60)], fill=(255, 255, 255, 220), width=4)
    lay.alpha_composite(body)
    return lay
BLUE, RED, GOLDC = (90, 200, 255), (255, 70, 80), (255, 200, 90)
_pcache = {}
def get_panel(color, h):
    k = (color, h)
    if k not in _pcache: _pcache[k] = panel_bg(color, h)
    return _pcache[k]

def wrap(d, text, font, maxw):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        tryl = (cur + " " + w_).strip()
        if d.textlength(tryl, font=font) <= maxw: cur = tryl
        else: lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines

def _layout(d, entries):
    rows = []
    for ei, (text, col, sz) in enumerate(entries):
        f = fnt(FB, sz)
        for ln in (wrap(d, text, f, PX1 - PX0 - 110) or [""]):
            rows.append([ln, col, f, sz * 1.3, ei])
        if rows: rows[-1][3] += 10
    return rows

def draw_panel(img, t, y_center, color, header, entries, open_t0, close_t0=None, h=470, big=None, entries_fn=None):
    """entries: list of (text, color, size); entries_fn(t) gives entries at any time (used for smooth scrolling)."""
    op = sstep(open_t0, open_t0 + 0.35, t)
    if close_t0 is not None: op *= 1 - sstep(close_t0, close_t0 + 0.3, t)
    if op <= 0.01: return
    bg = get_panel(color, h)
    hh = max(8, int((h + 80) * op))
    img.alpha_composite(bg.resize((W, hh), Image.BILINEAR), (0, int(y_center - hh / 2)))
    if op < 0.97: return
    d = ImageDraw.Draw(img)
    top = y_center - h / 2
    d.text(((PX0 + PX1) / 2, top + 40), header, font=fnt(FB, 38), fill=color + (255,), anchor="mm")
    d.line([(PX0 + 50, top + 74), (PX1 - 50, top + 74)], fill=color + (150,), width=2)
    if big:
        lines, col, sz = big
        y = top + 92 + (h - 110 - 3 * sz * 1.25) / 2
        for ln in lines:
            if ln: d.text(((PX0 + PX1) / 2, y + sz * 0.6), ln, font=fnt(FB, sz), fill=col, anchor="mm", stroke_width=2, stroke_fill=(40, 0, 0, 255))
            y += sz * 1.25
        return
    avail = h - 120
    rows = _layout(d, entries)
    total = sum(r[3] for r in rows)
    # smooth scroll: average the overflow over the last 0.3 s
    if entries_fn is not None:
        offs = []
        for k in range(7):
            rr = _layout(d, entries_fn(t - k * 0.05))
            offs.append(max(0.0, sum(r[3] for r in rr) - avail))
        off = sum(offs) / len(offs)
    else:
        off = max(0.0, total - avail)
    area = Image.new("RGBA", (W, int(avail) + 10), (0, 0, 0, 0)); ad = ImageDraw.Draw(area)
    # a message leaves as a whole: all of its lines fade with its first line, so no orphan word stays behind
    ys, y = [], -off
    for r in rows: ys.append(y); y += r[3]
    last_y = y
    ent_a = {}
    for (ln, col, f, step, ei), yy in zip(rows, ys):
        if ei not in ent_a:
            ent_a[ei] = 1.0 if yy >= 0 else max(0.0, 1.0 + yy / (step * 0.3))
    for (ln, col, f, step, ei), yy in zip(rows, ys):
        a = ent_a[ei]
        if a > 0.02 and yy < avail - 4:
            ad.text((PX0 + 55, yy), ln, font=f, fill=col[:3] + (int(col[3] * a),), stroke_width=2, stroke_fill=(0, 10, 30, int(200 * a)))
    img.alpha_composite(area, (0, int(top + 96)))
    if int(t * 3) % 2 == 0 and rows and last_y < avail:
        cy_ = top + 96 + last_y
        d.rectangle([PX0 + 55, cy_ - 8, PX0 + 75, cy_ - 4], fill=color + (255,))

# ---------------- captions (Reels style, word by word) ----------------
_ALLCH = None
def _all_chunks():
    global _ALLCH
    if _ALLCH is None:
        lst = []
        for i in WORDS:
            if LINES[i][0] in "KN":
                for txt, a, b in phrase_chunks(i): lst.append([a, b, txt, i])
        lst.sort()
        for k in range(len(lst) - 1):  # never overlap the next caption
            lst[k][1] = min(lst[k][1], lst[k + 1][0])
        _ALLCH = lst
    return _ALLCH

def caption(img, t, ids, y=1300):
    for a, b, txt, i in _all_chunks():
        if i not in ids or not (a <= t < b): continue
        spk = LINES[i][0]
        al = sstep(a, a + 0.08, t)
        lay = Image.new("RGBA", (W, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        f = fnt(FB, 60)
        lines = wrap(d, txt, f, W - 150)
        yy = 210 - (len(lines) - 1) * 38
        col = (255, 255, 255, 255) if spk == "K" else (255, 196, 150, 255)
        for ln in lines:
            d.text((W / 2, yy), ln, font=f, fill=col, stroke_width=7, stroke_fill=(0, 0, 0, 255), anchor="mm")
            yy += 76
        if spk == "N":
            d.text((W / 2, 210 - (len(lines) - 1) * 38 - 70), "MUHAFIZ", font=fnt(FB, 36), fill=(255, 120, 110, 255), stroke_width=5, stroke_fill=(0, 0, 0, 255), anchor="mm")
        if al < 0.999: lay = with_alpha(lay, al)
        img.alpha_composite(lay, (0, int(y - 210)))

K_IDS = [i for i in LINES if LINES[i][0] in "KN"]

# ---------------- hands ----------------
def hands(img, t, rise=1.0, trem=3.0, rnd=None, dy=0):
    if rise <= 0.01: return
    rnd = rnd or random
    y = int((1 - rise) * 700 + dy + rnd.uniform(-trem, trem))
    x = int(rnd.uniform(-trem, trem))
    img.alpha_composite(HANDS, (x, y)) if y < H else None

# ---------------- scenes ----------------
def sc_hook(t, rnd):
    # tombstone close-up in lightning, red system message
    z = 2.3 + 0.25 * (t / M("wake"))
    img = view(TOMB, z, TX, TY - 40)
    f0 = M("flash")
    lum = 0.25
    if t >= f0:
        lum = 0.35 + 1.4 * math.exp(-(t - f0) * 5) + 0.35 * math.exp(-max(0, t - f0 - 1.6) * 7) * (t > f0 + 1.6)
    if t < f0: lum = 0.08
    arr = brighten(np.asarray(img), lum)
    if t >= M("hook_hit"):
        arr = np.zeros_like(arr)
    img = Image.fromarray(arr).convert("RGBA")
    if f0 + 0.1 < t < M("hook_hit"):
        txt = reveal("S01", t, toks("S01"))
        draw_panel(img, t, 1330, RED, "⚠  SİSTEM  ⚠", [(txt, (255, 230, 230, 255), 46)], f0 + 0.05, h=260)
    out = np.asarray(img.convert("RGB"))
    if f0 <= t < f0 + 0.12 or M("hook_hit") - 0.1 < t < M("hook_hit"):
        out = glitch(out, 0.8, rnd)
    return out

def eye_curve(t0, t):
    keys = [(0, 0), (0.4, 0.3), (0.55, 0.05), (0.7, 0.05), (1.3, 0.65), (1.42, 0.1), (1.55, 0.15), (2.2, 1.05)]
    x = t - t0
    if x <= 0: return 0.0
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if x <= b:
            return va + (vb - va) * sstep(a, b, x)
    return 1.05

def town_frame(t, rnd, z=1.0, cx=None, cy=None, hud=HUD0, hud_a=1.0, hands_rise=1.0, trem=None, shake=0.0, run=0.0, big=None):
    sx = math.sin(t * 0.8) * 8 + rnd.uniform(-shake, shake)
    sy = math.sin(t * 0.6 + 1) * 6 + rnd.uniform(-shake, shake)
    cx = (BW / 2 if cx is None else cx) + sx; cy = (BH / 2 if cy is None else cy) + sy
    big = big if big is not None else live.town_big(t)
    img = view(big, z, cx, cy).convert("RGBA")
    live.fog(img, t, y=880, alpha=0.85)
    live.embers(img, t)
    live.draw_hands(img, t, hands_rise, rnd, run=run)
    if hud_a > 0: img.alpha_composite(with_alpha(hud, hud_a))
    return img

def sc_wake(t, rnd):
    t0 = M("wake")
    o = eye_curve(t0, t)
    look = 1 - sstep(t0 + 0.4, t0 + 3.0, t)
    img = view(live.town_big(t), 1.0, BW / 2 + math.sin((t - t0) * 1.7) * 60 * look, BH / 2 + 60 * look).convert("RGBA")
    live.fog(img, t, y=880, alpha=0.85); live.embers(img, t)
    img = blur_img(img, 22 * (1 - sstep(t0 + 0.6, t0 + 2.6, t))).convert("RGBA")
    live.draw_hands(img, t, sstep(t0 + 2.0, t0 + 2.8, t), rnd)
    hb = M("hud")
    if t >= hb:
        a = sstep(hb, hb + 0.4, t)
        if not (t < hb + 0.35 and rnd.random() < 0.5):
            img.alpha_composite(with_alpha(HUD0, a))
    caption(img, t, ["K01"])
    arr = eyelids(np.asarray(img.convert("RGB")), min(o, 1.0))
    if hb <= t < hb + 0.3: arr = glitch(arr, 0.9, rnd)
    return arr

def sys_entries(t):
    """log of system messages for the main panel, revealed word by word as they are spoken"""
    W_ = (225, 240, 255, 255); B_ = (160, 215, 255, 255)
    ents = []
    def on(i): return i in WORDS and t >= WORDS[i][0][1]
    if on("S02"): ents.append((reveal("S02", t, toks("S02")), W_, 40))
    if on("S03"): ents.append((reveal("S03", t, toks("S03")), W_, 40))
    if on("S04"):
        ents.append((reveal("S04", t, toks("S04")[:4]), B_, 36))
        if t >= WORDS["S04"][4][1]:
            ents.append((reveal("S04", t, [("Fiziksel", 4, 4), ("beden", 5, 5), ("senkronizasyonu:", 6, 6), ("%100", 7, 8)]), B_, 36))
    if on("S05"):
        ents.append((reveal("S05", t, [("Seviye:", 0, 0), ("1", 1, 1), ("·", 2, 2), ("Sınıf:", 2, 2), ("tanımsız", 3, 3), ("·", 4, 4), ("Envanter:", 4, 4), ("boş", 5, 5)]), B_, 36))
    if on("S06"):
        ents.append((reveal("S06", t, toks("S06")[:5]), W_, 38))
        if t >= WORDS["S06"][5][1]:
            ents.append((reveal("S06", t, [("BULUNAMADI.", 5, 5)]), (255, 110, 110, 255), 50))
    return ents

def sc_system(t, rnd):
    s06, d06 = CUES["S06"]
    red_t = WORDS["S06"][5][1]
    s07, d07 = CUES["S07"]
    big_t = WORDS["S07"][1][1]
    shake = 22 * max(0, 1 - (t - big_t) / 0.6) if t >= big_t else 0
    z, cdx, cdy = live.system_camera(t)
    img = town_frame(t, rnd, z=z, cx=BW / 2 + cdx * K, cy=BH / 2 + cdy * K, hud=HUD0, shake=shake)
    # world slightly dimmed behind the glass
    dim = 0.28 * sstep(M("panel"), M("panel") + 0.4, t) * (1 - sstep(M("panel_close"), M("panel_close") + 0.3, t))
    if dim > 0:
        img = Image.blend(img, Image.new("RGBA", img.size, (0, 6, 20, 255)), dim)
    red = t >= red_t
    color = RED if red else BLUE
    if t < big_t:
        draw_panel(img, t, 860, color, "⚠  UYARI  ⚠" if red else "◆  SİSTEM  ◆", sys_entries(t), M("panel"), M("panel_close"), entries_fn=sys_entries)
    else:
        pulse = 0.75 + 0.25 * math.sin((t - big_t) * 14)
        c = (255, int(80 + 90 * pulse), int(80 + 90 * pulse), 255)
        draw_panel(img, t, 860, RED, "⚠  UYARI  ⚠", [], M("panel"), M("panel_close"), big=(["BU DÜNYADA", "ÖLÜM" if t >= WORDS["S07"][3][1] else "", "KALICIDIR." if t >= WORDS["S07"][4][1] else ""], c, 92))
    live.beats(img, t)
    caption(img, t, ["K02", "K03", "K04", "K05"])
    arr = np.asarray(img.convert("RGB"))
    if big_t <= t < big_t + 0.8:
        arr = arr.copy(); k = 0.4 * (1 - (t - big_t) / 0.8)
        arr[..., 1:] = (arr[..., 1:] * (1 - k)).astype(np.uint8)
    for g0, g1, a in [(M("panel"), M("panel") + 0.15, 0.6), (red_t - 0.05, red_t + 0.3, 1.0), (big_t, big_t + 0.2, 0.8)]:
        if g0 <= t < g1: arr = glitch(arr, a, rnd)
    return arr

def sc_rewind(t, rnd):
    t0 = M("rewind")
    if t < M("card12"):
        p = t - t0
        src = M("rewind") - 0.05 - p * 9.0
        arr = sc_system(max(src, M("panel") + 0.5), random.Random(int(p * 100))).astype(np.float32)
        g = arr.mean(axis=2, keepdims=True); arr = (arr * 0.35 + g * 0.65) * 0.85
        out = arr.copy()
        for _ in range(4):
            y = rnd.randint(0, H - 80); out[y:y + 60] = np.roll(out[y:y + 60], rnd.randint(-60, 60), axis=1) + 40
        out = np.roll(out, int((t * 2400) % H), axis=0)
        out[::6] *= 0.6; out[1::6] *= 0.6
        img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img)
        d.text((60, 90), "◀◀  GERİ SAR", font=fnt(FB, 40), fill=(240, 240, 240))
        fade = sstep(M("card12") - 0.25, M("card12"), t)
        return (np.asarray(img).astype(np.float32) * (1 - fade)).astype(np.uint8)
    c0 = M("card12")
    img = Image.new("RGB", (W, H)); d = ImageDraw.Draw(img)
    s = "12 SAAT ÖNCE"; n = int(min(1, (t - c0 - 0.1) / 0.8) * len(s)) if t > c0 + 0.1 else 0
    d.text((W / 2, 900), s[:n] + ("_" if int(t * 4) % 2 == 0 else " "), font=fnt(FM, 110), fill=(120, 255, 170), anchor="mm")
    if t > c0 + 1.0:
        d.text((W / 2, 1020), "Gerçek dünya  •  17:52", font=fnt(FM, 40), fill=(120, 180, 140), anchor="mm")
    arr = np.asarray(img).astype(np.float32)
    glow = np.asarray(img.filter(ImageFilter.GaussianBlur(18))).astype(np.float32)
    arr = np.clip(arr + glow * 1.2, 0, 255); arr[::4] *= 0.7
    fade = sstep(M("bus") - 0.3, M("bus"), t)
    arr = arr * (1 - fade)
    out = arr.astype(np.uint8)
    if c0 + 0.1 <= t < c0 + 0.25: out = glitch(out, 0.7, rnd)
    return out

def sc_bus(t, rnd):
    t0 = M("bus")
    x = 300 + (t - t0) * 140
    sway = math.sin(t * 2.3) * 4
    bg = BUS_STRIP.crop((int(x), 0, int(x) + W, H)).convert("RGBA")
    bg.alpha_composite(BUS_FG, (0, int(sway)))
    caption(bg, t, ["K06", "K07"])
    arr = paper_grain(np.asarray(bg.convert("RGB")))
    fin = sstep(t0, t0 + 0.6, t)
    fout = 1 - sstep(M("room") - 0.35, M("room"), t)
    return (arr.astype(np.float32) * fin * fout).astype(np.uint8)

ROOM_CLOCK = (520, 300, 70)
def room_base(t):
    img = ROOM.copy(); d = ImageDraw.Draw(img)
    s10, d10 = CUES["K10"]
    # time-lapse clock during K10 (17:52 -> 03:47)
    if t >= s10 - 0.4:
        p = sstep(s10, s10 + d10 + 0.3, t)
        minutes = (17 * 60 + 52) + p * ((24 + 3) * 60 + 47 - (17 * 60 + 52))
        cx, cy, cr = ROOM_CLOCK
        d.ellipse([cx - cr + 6, cy - cr + 6, cx + cr - 6, cy + cr - 6], fill=(168, 164, 156))
        for k in range(12):
            a = k / 12 * 2 * math.pi
            d.line([(cx + math.sin(a) * cr * 0.7, cy - math.cos(a) * cr * 0.7), (cx + math.sin(a) * cr * 0.84, cy - math.cos(a) * cr * 0.84)], fill=(60, 52, 44), width=3)
        ha = (minutes / 60 % 12) / 12 * 2 * math.pi; ma = (minutes % 60) / 60 * 2 * math.pi
        d.line([(cx, cy), (cx + math.sin(ha) * cr * 0.45, cy - math.cos(ha) * cr * 0.45)], fill=(30, 26, 24), width=6)
        d.line([(cx, cy), (cx + math.sin(ma) * cr * 0.72, cy - math.cos(ma) * cr * 0.72)], fill=(30, 26, 24), width=4)
    # sync glitch on the monitor during S08
    s8, d8 = CUES["S08"]
    if t >= s8 - 0.2:
        p = sstep(s8, s8 + d8, t)
        d.rectangle([150, 520, 930, 1000], fill=(6, 20, 50))
        d.text((540, 700), "SENKRONİZASYON", font=fnt(FB, 52), fill=(120, 210, 255), anchor="mm")
        d.text((540, 770), "BAŞLATILIYOR", font=fnt(FB, 52), fill=(120, 210, 255), anchor="mm")
        d.rectangle([250, 860, 830, 890], outline=(120, 210, 255), width=3)
        d.rectangle([254, 864, 254 + 572 * p, 886], fill=(120, 210, 255))
        d.text((540, 940), f"%{int(p * 100)}", font=fnt(FM, 34), fill=(180, 230, 255), anchor="mm")
    return img

def sc_room(t, rnd):
    t0 = M("room")
    s8, s9, s10, s11, s12 = (CUES[k][0] for k in ["K08", "K09", "K10", "K11", "K12"])
    e12 = CUES["K12"][0] + CUES["K12"][1]
    keys = [(t0, (1.0, 540, 980)), (s9 - 0.2, (1.15, 540, 900)), (s9 + 0.6, (2.1, 410, 890)), (s10 - 0.3, (2.1, 410, 890)),
            (s10 + 0.4, (2.0, 520, 330)), (s11 - 0.3, (2.0, 520, 330)), (s11 + 0.5, (2.2, 250, 1700)), (s12 - 0.2, (2.2, 250, 1700)),
            (s12 + 0.8, (1.05, 540, 900)), (CUES["S08"][0], (1.35, 540, 760)), (M("black2"), (1.6, 540, 760))]
    z, cx, cy = keys[-1][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if a <= t <= b:
            k = sstep(a, b, t); z, cx, cy = (va[j] + (vb[j] - va[j]) * k for j in range(3)); break
        if t < a:
            z, cx, cy = va; break
    img = view(room_base(t), z, cx, cy).convert("RGBA")
    caption(img, t, ["K08", "K09", "K10", "K11", "K12"])
    arr = paper_grain(np.asarray(img.convert("RGB")))
    # heavy eyelids from K12 on
    if t >= s12:
        x = t - s12
        o = 1 - 0.55 * sstep(0, 0.8, x) + 0.35 * sstep(1.0, 1.3, x) - 0.5 * sstep(1.5, 2.4, x)
        o = max(0.0, o - 0.5 * sstep(CUES["S08"][0] + CUES["S08"][1] * 0.6, M("black2"), t))
        arr = eyelids(arr, o)
    s8_ = CUES["S08"][0]
    if s8_ <= t < s8_ + 0.25 or M("black2") - 0.2 < t < M("black2"):
        arr = glitch(arr, 0.8, rnd)
    if t >= M("black2"): arr = np.zeros_like(arr)
    return (arr.astype(np.float32) * sstep(t0, t0 + 0.5, t)).astype(np.uint8)

def sc_town2(t, rnd):
    t0 = M("town2")
    o = min(1.0, sstep(t0, t0 + 0.35, t) * 1.05)
    sn, dn = CUES["N01"]
    s14 = CUES["K14"][0]
    s16, d16 = CUES["K16"]
    # camera: push toward the guard during N01, then drift back and pan slowly
    gz = sstep(sn - 0.3, sn + 0.6, t) * (1 - sstep(CUES["K13"][0] + 0.3, s14, t))
    z = 1.0 + 0.8 * gz
    GX_, GY_ = live.guard_center()
    cx = BW / 2 + (GX_ - BW / 2) * gz + 60 * math.sin((t - t0) * 0.35) * (1 - gz)
    cy = BH / 2 + (GY_ - BH / 2) * gz
    hud = HUD1 if t >= s16 + d16 * 0.35 else HUD0
    img = town_frame(t, rnd, z=z, cx=cx, cy=cy, hud=hud)
    if s16 + d16 * 0.35 <= t < s16 + d16 * 0.35 + 1.2:  # quest highlight
        d = ImageDraw.Draw(img); a = int(255 * (1 - (t - s16 - d16 * 0.35) / 1.2))
        d.rounded_rectangle([W - 345, 420, W - 20, 530], 12, outline=(255, 214, 60, a), width=4)
        d.text((W - 182, 560), "YENİ HEDEF", font=fnt(FB, 28), fill=(255, 214, 60, a), anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0, a))
    caption(img, t, ["N01", "K13", "K14", "K15", "K16", "K17"])
    arr = eyelids(np.asarray(img.convert("RGB")), o)
    return arr

def sc_run(t, rnd):
    t0 = M("run"); p = (t - t0) / (M("tomb") - t0)
    z = 1.0 + 1.1 * p ** 1.6
    bob = math.sin((t - t0) * 16) * 22
    big = live.town_big(t)
    img = town_frame(t, rnd, z=z, cy=BH / 2 + bob * K, hud=HUD1, run=1.0, big=big)
    arr = np.asarray(img.convert("RGB"))
    # radial motion blur feel: blend with a zoomed copy
    z2 = view(big, z * 1.06, BW / 2, BH / 2 + bob * K)
    arr = (arr.astype(np.uint16) + np.asarray(z2).astype(np.uint16)) // 2
    arr = arr.astype(np.uint8)
    w = sstep(0.75, 1.0, p)
    return (arr.astype(np.float32) * (1 - w) + 255 * w * 0.0).astype(np.uint8) if w > 0 else arr

def sc_tomb(t, rnd):
    t0 = M("tomb")
    s18, d18 = CUES["K18"]; s19 = CUES["K19"][0]; dr = M("dragon"); q = M("quest")
    walk = sstep(t0, s19, t)
    zc = sstep(s19 - 0.2, s19 + 1.0, t)
    z = 1.0 + 0.25 * walk + 0.95 * zc
    cx = BW / 2 + (TX - BW / 2) * zc
    cy = BH / 2 + (TY - BH / 2) * zc + math.sin((t - t0) * 9) * 14 * (1 - walk)
    shake = 0.0
    if dr <= t < dr + 1.8: shake = 26 * math.sin(math.pi * (t - dr) / 1.8)
    look_up = 260 * sstep(dr, dr + 0.5, t) * (1 - sstep(dr + 1.6, q, t))
    img = view(TOMB, z, cx + random.uniform(-shake, shake), cy - look_up + random.uniform(-shake, shake)).convert("RGBA")
    # dragon crossing the sky
    if dr <= t < dr + 1.9:
        p = (t - dr) / 1.9
        sc = 0.6 + 0.9 * p
        dw, dh = int(DRAGON.width * sc), int(DRAGON.height * sc * (0.9 + 0.1 * math.sin(t * 9)))
        di = DRAGON.resize((dw, dh), Image.BILINEAR)
        img.alpha_composite(di, (int(-dw + (W + dw) * p), int(300 - 200 * p)))
    live.fog(img, t, y=1020, alpha=0.9, speed=16)
    live.embers(img, t, warm=False)
    live.draw_hands(img, t, 1.0, rnd)
    if t >= M("tomb") + 0.3:
        img.alpha_composite(with_alpha(HUD2 if t >= CUES["S09"][0] + 1.0 else HUD1, 1.0))
    arr0 = np.asarray(img.convert("RGB")).astype(np.float32)
    if dr + 0.3 <= t < dr + 1.6:  # shadow sweep
        pp = (t - dr - 0.3) / 1.3
        yy = np.arange(H, dtype=np.float32)[:, None, None]
        band = np.exp(-((yy - (-300 + 2600 * pp)) / 520) ** 2)
        arr0 *= (1 - 0.7 * band)
    img = Image.fromarray(arr0.clip(0, 255).astype(np.uint8)).convert("RGBA")
    if t >= q:
        img = Image.blend(img, Image.new("RGBA", img.size, (0, 6, 20, 255)), 0.3 * sstep(q, q + 0.4, t))
        s9_, d9 = CUES["S09"]; s10_, d10 = CUES["S10"]
        ents = []
        if t >= WORDS["S09"][2][1]:
            ents.append((reveal("S09", t, [("24", 2, 3), ("saat", 4, 4), ("hayatta", 5, 5), ("kal.", 6, 6)]), (255, 240, 200, 255), 54))
        if t >= WORDS["S10"][0][1]:
            left = 24 * 3600 - 1 - int(max(0, t - WORDS["S10"][2][1]))
            lab = reveal("S10", t, [("Kalan", 0, 0), ("süre:", 1, 1)])
            if t >= WORDS["S10"][2][1]: lab += f"  {left // 3600:02d}:{left % 3600 // 60:02d}:{left % 60:02d}"
            ents.append((lab, (255, 214, 90, 255), 50))
        draw_panel(img, t, 900, GOLDC, "◆  YENİ GÖREV  ◆", ents, q + 0.1, M("end") - 0.2, h=360)
    caption(img, t, ["K18", "K19", "K20"])
    arr = np.asarray(img.convert("RGB"))
    if t < t0 + 0.25: arr = (arr.astype(np.float32) * sstep(t0, t0 + 0.25, t) + 255 * (1 - sstep(t0, t0 + 0.25, t)) * 0.0).astype(np.uint8)
    if dr <= t < dr + 0.15: arr = glitch(arr, 0.6, rnd)
    return arr

def sc_ff(t, rnd):
    """1.3 s flash-forward: dragon over the tomb, the run, the tombstone - then black"""
    cuts = [(0.0, 0.38, "tomb", M("dragon") + 0.85), (0.38, 0.72, "run", M("run") + 1.1), (0.72, 1.05, "tomb", M("dragon") - 0.15)]
    for a, b, sc, src in cuts:
        if a <= t < b:
            arr = SC[sc](src + (t - a) * 0.6, rnd).astype(np.float32)
            arr = arr * np.array([1.15, 0.85, 0.85])  # hot, desperate grade
            out = np.clip(arr, 0, 255).astype(np.uint8)
            if t - a < 0.06: out = np.clip(out.astype(np.int16) + 120, 0, 255).astype(np.uint8)  # flash on each cut
            return glitch(out, 0.5, rnd) if t - a < 0.1 else out
    k = sstep(1.05, 1.3, t)
    return np.zeros((H, W, 3), np.uint8) + np.uint8(int(255 * (1 - k) * 0.0))

def sc_end(t, rnd):
    t0 = M("end")
    img = Image.new("RGB", (W, H)); d = ImageDraw.Draw(img)
    a = sstep(t0 + 0.2, t0 + 0.8, t)
    c = lambda col: tuple(int(v * a) for v in col)
    d.text((W / 2, 820), "BÖLÜM 1", font=fnt(FB, 96), fill=c((240, 240, 240)), anchor="mm")
    d.text((W / 2, 930), "Kayra hayatta kalabilecek mi?", font=fnt(FB, 44), fill=c((255, 214, 90)), anchor="mm")
    b = sstep(t0 + 1.0, t0 + 1.6, t)
    c2 = lambda col: tuple(int(v * b) for v in col)
    d.text((W / 2, 1080), "Bölüm 2 yarın 21:00'de", font=fnt(FB, 40), fill=c2((180, 210, 255)), anchor="mm")
    d.text((W / 2, 1150), "Takip et, kaçırma.", font=fnt(FB, 40), fill=c2((180, 210, 255)), anchor="mm")
    return np.asarray(img)

SC = {"ff": sc_ff, "hook": sc_hook, "wake": sc_wake, "system": sc_system, "rewind": sc_rewind, "bus": sc_bus,
      "room": sc_room, "town2": sc_town2, "run": sc_run, "tomb": sc_tomb, "end": sc_end}

def scene_of(t):
    for name, a, b in SCENES:
        if MARKS[a] <= t < MARKS[b]: return name
    return SCENES[-1][0]

def frame_at(t):
    rnd = random.Random(int(t * 1000))
    random.seed(int(t * 1000) + 7)
    return SC[scene_of(t)](t, rnd)

def render_scene(name):
    a, b = [(x, y) for n, x, y in SCENES if n == name][0]
    n0, n1 = round(MARKS[a] * FPS), round(MARKS[b] * FPS)
    out, tmp = f"render/{name}.mp4", f"render/{name}.tmp.mp4"
    os.makedirs("render", exist_ok=True)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for n in range(n0, n1):
        p.stdin.write(np.ascontiguousarray(SC[name](n / FPS, random.Random(n)) if False else frame_at(n / FPS)).tobytes())
    p.stdin.close()
    if p.wait() == 0: os.replace(tmp, out)
    print("rendered", name, n1 - n0, "frames")

if __name__ == "__main__":
    if sys.argv[1] == "still":
        for s in sys.argv[2:]:
            t = float(s); Image.fromarray(frame_at(t)).save(f"still_{t:06.2f}.png")
    elif sys.argv[1] == "scene":
        for n in sys.argv[2:]: render_scene(n)
