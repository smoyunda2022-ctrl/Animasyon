"""Builds the still layers for Episode 1 into assets/ ."""
import os, math, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import style_game as sg

os.makedirs("assets", exist_ok=True)
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FM = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
fnt = lambda p, s: ImageFont.truetype(p, int(s))

K, M = 1.25, 1.12            # resolution scale, extra field-of-view margin
BW, BH = int(1080 * K * M), int(1920 * K * M)

def set_big():
    sg.W, sg.H = BW, BH
    sg.F = 1000.0 * K
    sg.CX = BW / 2
    sg.CY = BH / 2 + (860 - 960) * K

def set_small():
    sg.W, sg.H, sg.F, sg.CX, sg.CY = 1080, 1920, 1000.0, 540.0, 860.0

def nameplates(img, tags):
    d = ImageDraw.Draw(img)
    for x, y, name, lv, quest, Z in tags:
        s = int(max(18, min(30, 260 / Z)) * K)
        f1 = fnt(FB, s)
        label = f"{name}  Sv.{lv}"
        tw = d.textlength(label, font=f1)
        d.text((x - tw / 2, y - s * 2.2), label, font=f1, fill=(255, 120, 110, 255), stroke_width=3, stroke_fill=(0, 0, 0, 255))
        bw = tw * 0.8
        d.rectangle([x - bw / 2, y - s * 0.8, x + bw / 2, y - s * 0.8 + 7], fill=(30, 0, 0, 230), outline=(0, 0, 0, 255))
        d.rectangle([x - bw / 2 + 1, y - s * 0.8 + 1, x + bw / 2 - 1, y - s * 0.8 + 6], fill=(200, 40, 40, 255))
        if quest:
            qf = fnt(FB, s * 2.4)
            d.text((x - s * 0.35, y - s * 5.6), "!", font=qf, fill=(255, 214, 60, 255), stroke_width=4, stroke_fill=(60, 30, 0, 255))

def town():
    set_big()
    col, info = sg.render_world()
    base = Image.fromarray(np.clip(col * 255, 0, 255).astype(np.uint8))
    img, tags = sg.draw_props(base, info)
    sg.embers(img)
    out = Image.fromarray(sg.post(np.asarray(img.convert("RGB")))).convert("RGBA")
    out.convert("RGB").save("assets/town.png")
    # guard position for camera focus
    g = [t for t in tags if t[2] == "Muhafız"][0]
    open("assets/guard_pos.txt", "w").write(f"{g[0]} {g[1]}")
    set_small()
    sg.fp_hands().save("assets/hands.png")

# ---------------- path with tombstone (game style) ----------------
def tomb_path():
    W, H = BW, BH
    rng = np.random.default_rng(5); r = random.Random(5)
    set_big()
    sky = (sg.sky_backdrop() * 255).astype(np.uint8)
    set_small()
    img = Image.fromarray(sky).convert("RGB")
    S = 2
    big = img.resize((W * S, H * S))
    d = ImageDraw.Draw(big)
    hz = int(H * 0.43) * S
    # far treeline silhouettes
    for layer, (col, base, amp) in enumerate([((34, 34, 56), 80, 120), ((22, 24, 36), 20, 90)]):
        pts = [(0, hz + 40 * S)]
        x = 0
        while x < W * S:
            y = hz - base * S - r.uniform(0, amp) * S
            pts += [(x, hz - base * S + 20 * S), (x + 20 * S, y), (x + 40 * S, hz - base * S + 20 * S)]
            x += r.uniform(25, 55) * S
        pts.append((W * S, hz + 40 * S))
        d.polygon(pts, fill=col)
    # town wall + gate far right, lit
    gx = W * 0.82 * S
    d.rectangle([gx - 260 * S, hz - 170 * S, W * S, hz + 10 * S], fill=(30, 28, 40))
    d.rectangle([gx - 60 * S, hz - 240 * S, gx + 60 * S, hz + 10 * S], fill=(26, 24, 36))
    d.pieslice([gx - 40 * S, hz - 110 * S, gx + 40 * S, hz - 30 * S], 180, 360, fill=(255, 170, 80))
    d.rectangle([gx - 40 * S, hz - 70 * S, gx + 40 * S, hz + 10 * S], fill=(255, 170, 80))
    for k in range(6):
        d.rectangle([gx - 240 * S + k * 40 * S, hz - 190 * S, gx - 220 * S + k * 40 * S, hz - 170 * S], fill=(30, 28, 40))
    # ground: dark grass
    d.rectangle([0, hz + 10 * S, W * S, H * S], fill=(28, 34, 30))
    # dirt path: from bottom centre curving to the left into the trees
    def path_pts(off):
        pts = []
        for i in range(60):
            v = i / 59  # 0 = near (bottom), 1 = far
            y = H * S - (H * S - hz) * (1 - (1 - v) ** 1.0) * 1.0
            y = hz + (H * S - hz) * (1 - v) ** 2.2
            xc = W * S * (0.52 - 0.32 * v ** 1.5)
            half = (W * 0.55 * S) * (1 - v) ** 1.6 + 14 * S
            pts.append((xc + off * half, y))
        return pts
    left, right = path_pts(-1), path_pts(1)
    d.polygon(left + right[::-1], fill=(84, 70, 56))
    img = big.resize((W, H), Image.LANCZOS)
    a = np.asarray(img).astype(np.float32) / 255
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ground = yy > H * 0.44
    # texture: grass noise + path pebbles
    n1 = sg.fbm(xx / 18, yy / 6, 3, 3)
    n2 = sg.fbm(xx / 4, yy / 2, 7, 2)
    tex = (0.7 + 0.5 * n1 * (0.6 + 0.4 * n2))[..., None]
    a = np.where(ground[..., None], a * tex, a)
    # moonlight + lantern warmth from gate, fog bands
    moon = np.exp(-(((xx - W * 0.75) / (W * 0.9)) ** 2 + ((yy - H * 0.1) / (H * 0.7)) ** 2))
    a = a * (0.55 + 0.6 * moon[..., None] * np.array([0.8, 0.9, 1.2]))
    gate = np.exp(-(((xx - W * 0.82) / 260) ** 2 + ((yy - H * 0.42) / 120) ** 2))
    a += gate[..., None] * np.array([0.5, 0.25, 0.08])
    for fy, fa in [(0.45, 0.35), (0.52, 0.22), (0.62, 0.12)]:
        band = np.exp(-((yy - H * fy) / (H * 0.03)) ** 2) * (0.6 + 0.4 * sg.fbm(xx / 160, yy / 60, fy * 10, 2))
        a = a * (1 - band[..., None] * fa) + band[..., None] * fa * np.array([0.55, 0.55, 0.7])
    img = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).convert("RGBA")

    lay = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    # dead tree left
    def branch(x, y, ang, ln, w, depth):
        if depth == 0 or ln < 10: return
        x2, y2 = x + math.cos(ang) * ln, y + math.sin(ang) * ln
        d.line([(x * S, y * S), (x2 * S, y2 * S)], fill=(10, 10, 14, 255), width=max(1, int(w * S)))
        for da in (-0.45, 0.35):
            branch(x2, y2, ang + da + r.uniform(-0.2, 0.2), ln * r.uniform(0.62, 0.78), w * 0.65, depth - 1)
    branch(W * 0.12, H * 0.62, -math.pi / 2 - 0.1, H * 0.13, 36, 8)
    # fence posts along the path (right side)
    for i in range(7):
        v = 0.05 + i * 0.12
        y = H * 0.44 + (H * 0.56) * (1 - v) ** 2.2
        x = W * (0.52 - 0.32 * v ** 1.5) + (W * 0.55) * (1 - v) ** 1.6 + 40 * (1 - v)
        h = 230 * (1 - v) ** 2 + 18
        w = 26 * (1 - v) ** 2 + 4
        d.rectangle([(x - w / 2) * S, (y - h) * S, (x + w / 2) * S, y * S], fill=(40, 30, 24, 255))
        if i < 6:
            v2 = v + 0.12
            y2 = H * 0.44 + (H * 0.56) * (1 - v2) ** 2.2
            x2 = W * (0.52 - 0.32 * v2 ** 1.5) + (W * 0.55) * (1 - v2) ** 1.6 + 40 * (1 - v2)
            h2 = 230 * (1 - v2) ** 2 + 18
            d.line([(x * S, (y - h * 0.7) * S), (x2 * S, (y2 - h2 * 0.7) * S)], fill=(52, 40, 30, 255), width=max(2, int(w * 0.5 * S)))
    # signpost at the fork
    sx, sy = W * 0.80, H * 0.70
    d.rectangle([(sx - 10) * S, (sy - 300) * S, (sx + 10) * S, sy * S], fill=(46, 34, 26, 255))
    d.polygon([((sx - 150) * S, (sy - 290) * S), ((sx + 20) * S, (sy - 290) * S), ((sx + 20) * S, (sy - 230) * S), ((sx - 150) * S, (sy - 230) * S), ((sx - 185) * S, (sy - 260) * S)], fill=(92, 70, 50, 255))
    d.text(((sx - 140) * S, (sy - 284) * S), "SOL YOL", font=fnt(FB, 30 * S), fill=(40, 26, 18, 255))
    lay = lay.resize((W, H), Image.LANCZOS)
    img.alpha_composite(lay)

    # tombstone on the path where the chest should be
    tw_, th_ = 420, 560
    SCL = 0.72
    ts = Image.new("RGBA", (tw_ * S, th_ * S), (0, 0, 0, 0)); td = ImageDraw.Draw(ts)
    td.rounded_rectangle([20 * S, 60 * S, 400 * S, 560 * S], radius=170 * S, fill=(120, 120, 130, 255))
    td.rectangle([20 * S, 300 * S, 400 * S, 560 * S], fill=(120, 120, 130, 255))
    ta = np.asarray(ts).astype(np.float32)
    hh, ww = ta.shape[:2]
    ty, tx = np.mgrid[0:hh, 0:ww].astype(np.float32)
    stone_n = sg.fbm(tx / 30, ty / 30, 11, 4)
    light = 0.55 + 0.6 * np.clip(1 - tx / ww, 0, 1) * 0.6 + 0.25 * stone_n
    ta[..., :3] *= light[..., None]
    ts = Image.fromarray(np.clip(ta, 0, 255).astype(np.uint8))
    td = ImageDraw.Draw(ts)
    # cracks
    cr = random.Random(2)
    x, y = 300 * S, 90 * S
    for _ in range(9):
        x2, y2 = x + cr.uniform(-40, 30) * S, y + cr.uniform(25, 50) * S
        td.line([(x, y), (x2, y2)], fill=(40, 40, 46, 255), width=4 * S); x, y = x2, y2
    # moss
    moss = Image.new("RGBA", ts.size, (0, 0, 0, 0)); mdr = ImageDraw.Draw(moss)
    for _ in range(420):
        mx, my = cr.uniform(25, 395) * S, 560 * S - abs(cr.gauss(0, 70)) * S
        rr = cr.uniform(2, 6) * S
        mdr.ellipse([mx - rr, my - rr, mx + rr, my + rr], fill=(54, 76, 44, 150))
    moss = moss.filter(ImageFilter.GaussianBlur(3 * S))
    ma = np.asarray(moss).copy(); ma[..., 3] = np.minimum(ma[..., 3], np.asarray(ts)[..., 3]); ts.alpha_composite(Image.fromarray(ma))
    td = ImageDraw.Draw(ts)
    # bevel: lit left edge, dark right edge
    td.arc([20 * S, 60 * S, 400 * S, 400 * S], 180, 250, fill=(210, 214, 230, 255), width=6 * S)
    td.line([(22 * S, 230 * S), (22 * S, 560 * S)], fill=(200, 204, 222, 255), width=6 * S)
    td.line([(397 * S, 230 * S), (397 * S, 560 * S)], fill=(40, 40, 48, 255), width=8 * S)
    # engraving
    f = fnt(FB, 96 * S)
    txt = "KAYRA"; twt = td.textlength(txt, font=f)
    td.text(((tw_ * S - twt) / 2 + 4 * S, 230 * S + 4 * S), txt, font=f, fill=(190, 190, 200, 255))
    td.text(((tw_ * S - twt) / 2, 230 * S), txt, font=f, fill=(34, 34, 40, 255))
    f2 = fnt(FB, 40 * S); t2 = "Sv. 87"; tw2 = td.textlength(t2, font=f2)
    td.text(((tw_ * S - tw2) / 2, 360 * S), t2, font=f2, fill=(40, 40, 46, 255))
    td.line([(110 * S, 200 * S), (310 * S, 200 * S)], fill=(50, 50, 56, 255), width=4 * S)
    tw_, th_ = int(tw_ * SCL), int(th_ * SCL)
    ts = ts.resize((tw_, th_), Image.LANCZOS).rotate(-3, expand=False, resample=Image.BICUBIC)
    tpos = (int(W * 0.47 - tw_ / 2), int(H * 0.60 - th_))
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse([tpos[0] - 40, tpos[1] + th_ - 40, tpos[0] + tw_ + 120, tpos[1] + th_ + 40], fill=(0, 0, 0, 160))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(20)))
    img.alpha_composite(ts, tpos)
    gr = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gdr = ImageDraw.Draw(gr)
    for _ in range(260):
        gx_ = tpos[0] + r.uniform(-60, tw_ + 60); gy_ = tpos[1] + th_ + r.uniform(-10, 18)
        gh_ = r.uniform(14, 44)
        gdr.line([(gx_, gy_), (gx_ + r.uniform(-10, 10), gy_ - gh_)], fill=(r.randint(30, 60), r.randint(50, 80), r.randint(30, 50), 255), width=3)
    img.alpha_composite(gr)
    # fireflies
    ff = Image.new("RGBA", (W, H), (0, 0, 0, 0)); fd = ImageDraw.Draw(ff)
    for _ in range(30):
        x, y = r.uniform(0, W), r.uniform(H * 0.4, H * 0.8); s = r.uniform(3, 7)
        fd.ellipse([x - s, y - s, x + s, y + s], fill=(200, 255, 150, 220))
    img.alpha_composite(ff.filter(ImageFilter.GaussianBlur(2)))
    out = sg.post.__wrapped__(np.asarray(img.convert("RGB"))) if hasattr(sg.post, "__wrapped__") else None
    set_big()
    out = sg.post(np.asarray(img.convert("RGB")))
    set_small()
    Image.fromarray(out).save("assets/tomb.png")
    open("assets/tomb_pos.txt", "w").write(f"{tpos[0] + tw_ / 2} {tpos[1] + th_ * 0.45}")

# ---------------- bus window (real world, romanvari) ----------------
def romanvari(a, xx=None, yy=None):
    H_, W_ = a.shape[:2]
    im8 = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.ModeFilter(5)).filter(ImageFilter.SMOOTH_MORE)
    b = np.asarray(im8).astype(np.float32) / 255
    lum = b.mean(axis=2, keepdims=True)
    b = b * 0.72 + lum * 0.28
    b = b * 0.95 + 0.05
    b = b * np.array([1.03, 1.0, 0.94])
    rng = np.random.default_rng(3)
    paper = np.asarray(Image.fromarray((rng.random((H_ // 3, W_ // 3)) * 255).astype(np.uint8)).resize((W_, H_), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32) / 255
    b *= (0.94 + 0.08 * paper)[..., None]
    return np.clip(b, 0, 1)

def bus():
    # wide bokeh strip of city lights (pans while bus moves)
    SW, H = 3600, 1920
    r = random.Random(9)
    strip = Image.new("RGB", (SW, H))
    d = ImageDraw.Draw(strip)
    for y in range(H):
        t = y / H
        d.line([(0, y), (SW, y)], fill=(int(40 + 50 * t), int(44 + 30 * t), int(70 + 10 * t)))
    # dusk sky top
    for y in range(0, 700):
        t = y / 700
        d.line([(0, y), (SW, y)], fill=(int(120 - 70 * (1 - t)), int(90 - 50 * (1 - t)), int(110 - 40 * (1 - t))))
    for _ in range(50):  # building blocks
        x = r.uniform(0, SW); w = r.uniform(120, 300); h = r.uniform(300, 900)
        d.rectangle([x, 1150 - h, x + w, 1300], fill=(46, 46, 62))
    strip = strip.filter(ImageFilter.GaussianBlur(14))
    bok = Image.new("RGB", (SW, H)); bd = ImageDraw.Draw(bok)
    for _ in range(260):
        x = r.uniform(0, SW); y = r.uniform(500, 1500); s = r.uniform(12, 44)
        c = r.choice([(255, 170, 80), (255, 210, 120), (120, 190, 255), (255, 90, 70), (180, 255, 200)])
        k = r.uniform(0.25, 0.6)
        bd.ellipse([x - s, y - s, x + s, y + s], fill=tuple(int(v * k) for v in c))
    bok = bok.filter(ImageFilter.GaussianBlur(4))
    a = np.asarray(strip).astype(np.float32) / 255 + np.asarray(bok).astype(np.float32) / 255 * 0.7
    a = romanvari(a)
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save("assets/bus_strip.png")
    # foreground: window frame, rain drops, seat, faint reflection (RGBA)
    W = 1080
    fg = Image.new("RGBA", (W, H), (0, 0, 0, 0)); fd = ImageDraw.Draw(fg)
    fd.rectangle([0, 0, W, 210], fill=(52, 52, 58, 255))
    fd.rectangle([0, 1500, W, H], fill=(48, 48, 54, 255))
    fd.rectangle([0, 0, 70, H], fill=(44, 44, 50, 255))
    fd.rectangle([W - 120, 0, W, H], fill=(40, 40, 46, 255))
    fd.rounded_rectangle([60, 200, W - 110, 1510], 40, outline=(30, 30, 34, 255), width=24)
    fd.rectangle([0, 1560, W, H], fill=(70, 40, 40, 255))  # seat back
    for k in range(10):
        fd.line([(0, 1600 + k * 34), (W, 1600 + k * 34)], fill=(60, 34, 34, 255), width=3)
    # reflection of hooded figure (faint)
    fd.ellipse([520, 760, 760, 1020], fill=(200, 200, 220, 22))
    fd.polygon([(420, 1500), (480, 1080), (800, 1080), (860, 1500)], fill=(200, 200, 220, 18))
    for _ in range(170):  # raindrops
        x, y = r.uniform(80, W - 130), r.uniform(220, 1490); s = r.uniform(3, 10)
        fd.ellipse([x - s, y - s, x + s, y + s * 1.3], fill=(220, 230, 255, 70))
        fd.ellipse([x - s * 0.4, y - s * 0.6, x, y - s * 0.1], fill=(255, 255, 255, 120))
    for _ in range(40):
        x, y = r.uniform(80, W - 130), r.uniform(220, 1300)
        fd.line([(x, y), (x + r.uniform(-6, 6), y + r.uniform(60, 180))], fill=(210, 220, 255, 60), width=3)
    fg.save("assets/bus_fg.png")

def room_assets():
    os.system("python3 style_real.py > /dev/null")
    Image.open("style_real.png").save("assets/room.png")

def dragon():
    S = 2; w, h = 1500, 700
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = (8, 6, 12, 255)
    P = lambda pts: [(x * S, y * S) for x, y in pts]
    d.ellipse(P([(560, 300), (940, 420)]), fill=c)
    d.polygon(P([(900, 330), (1150, 230), (1200, 250), (1180, 280), (940, 400)]), fill=c)
    d.polygon(P([(1150, 220), (1290, 240), (1330, 262), (1210, 285), (1160, 280)]), fill=c)
    d.polygon(P([(1170, 225), (1140, 160), (1200, 222)]), fill=c)
    d.polygon(P([(1190, 228), (1180, 170), (1220, 226)]), fill=c)
    d.polygon(P([(580, 340), (300, 380), (60, 330), (10, 300), (80, 350), (300, 405), (600, 400)]), fill=c)
    d.polygon(P([(10, 300), (30, 260), (60, 330)]), fill=c)
    d.polygon(P([(760, 340), (820, 30), (380, 40), (470, 120), (430, 170), (530, 210), (500, 280), (610, 285), (620, 330), (700, 350)]), fill=c)
    for a_, b_ in [((820, 30), (380, 40)), ((820, 30), (430, 170)), ((820, 30), (500, 280))]:
        d.line(P([a_, b_]), fill=(30, 20, 26, 255), width=5 * S)
    d.polygon(P([(790, 380), (900, 640), (600, 650), (670, 580), (620, 530), (720, 500), (700, 440), (760, 420)]), fill=c)
    d.polygon(P([(640, 400), (610, 470), (640, 480), (680, 410)]), fill=c)
    d.polygon(P([(840, 400), (860, 470), (890, 470), (870, 400)]), fill=c)
    d.ellipse(P([(1236, 242), (1254, 258)]), fill=(255, 90, 30, 255))
    im = im.resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(2))
    im.save("assets/dragon.png")

if __name__ == "__main__" and (len(sys.argv) < 2 or sys.argv[1] != "layers"):
    which = sys.argv[1:] or ["town", "tomb", "bus", "room", "dragon"]
    for w in which:
        {"town": town, "tomb": tomb_path, "bus": bus, "room": room_assets, "dragon": dragon}[w]()
        print("built", w)

# ---------------- layered town (for animation) ----------------
NPCS = [(-1.2, 8.5, "guard", True), (1.15, 11.5, "a", False), (1.6, 6.8, "b", True), (-0.3, 17, "c", False), (0.5, 24, "d", False)]

def town_layers():
    import json
    set_big()
    col, info = sg.render_world()
    base = Image.fromarray(np.clip(col * 255, 0, 255).astype(np.uint8))
    for name, gk in [("lo", 0.22), ("hi", 0.62)]:
        img, _ = sg.draw_props(base, info, npcs=[], glow_k=gk)
        out = sg.post(np.asarray(img.convert("RGB")))
        Image.fromarray(out).save(f"assets/town_{name}.png")
    meta = []
    S = 2
    for X, Z, nm, cape in NPCS:
        x, yb = sg.proj(X, 0, Z); _, yt = sg.proj(X, 1.9, Z)
        h = yb - yt; w = h * 0.28
        pad = h * 0.4
        x0, y0 = x - w - pad * 0.3, yt - h * 0.3
        sw, shh = int((w * 2 + pad * 0.6) * S) + 4, int(h * 1.35 * S) + 4
        spr = Image.new("RGBA", (sw, shh), (0, 0, 0, 0)); d = ImageDraw.Draw(spr)
        sg.draw_npc(d, (x - x0) * S, (yt - y0) * S, (yb - y0) * S, w * S, h * S, cape)
        spr = spr.resize((sw // S, shh // S), Image.LANCZOS)
        a = np.asarray(spr).astype(np.float32); a[..., :3] *= np.array([0.74, 0.72, 0.80]); spr = Image.fromarray(a.clip(0, 255).astype(np.uint8))
        spr.save(f"assets/npc_{nm}.png")
        meta.append(dict(name=nm, x0=x0, y0=y0, foot_x=x, foot_y=yb, h=h, Z=Z))
    json.dump(meta, open("assets/npcs.json", "w"))
    set_small()

def walker():
    """hooded townsfolk, 2 walk frames, reference height 600 px (feet at bottom centre)"""
    for f in range(2):
        S = 2; Hh = 600; Wd = 300
        im = Image.new("RGBA", (Wd * S, Hh * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        c = (34, 30, 36, 255); c2 = (60, 46, 40, 255)
        P = lambda pts: [(x * S, y * S) for x, y in pts]
        sp = 34 if f == 0 else 4
        d.polygon(P([(150 - 20 - sp, 600), (150 - 20 - sp + 34, 600), (150, 420), (128, 420)]), fill=c)
        d.polygon(P([(150 + 20 + sp - 34, 600), (150 + 20 + sp, 600), (172, 420), (150, 420)]), fill=c)
        d.polygon(P([(95, 170), (205, 170), (225, 470), (75, 470)]), fill=c2)       # robe
        d.polygon(P([(95, 170), (130, 170), (110, 470), (75, 470)]), fill=(84, 64, 52, 255))  # lit side
        d.ellipse(P([(112, 60), (188, 170)]), fill=c2)                            # hood
        d.ellipse(P([(128, 92), (172, 150)]), fill=(14, 12, 16, 255))              # face shadow
        d.polygon(P([(205, 200), (240, 330 if f == 0 else 300), (225, 340), (200, 260)]), fill=c2)  # arm
        d.rectangle(P([(222, 300), (232, 380)]), fill=(200, 150, 70, 255))         # little lantern
        im.resize((Wd, Hh), Image.LANCZOS).save(f"assets/walker_{f}.png")

def fog_tex():
    Wt, Ht = 2160, 700
    yy, xx = np.mgrid[0:Ht, 0:Wt].astype(np.float32)
    n = sg.fbm(xx / 260, yy / 90, 21, 4)
    n = np.concatenate([n[:, : Wt // 2], n[:, : Wt // 2][:, ::-1]], axis=1)  # seamless-ish mirror tile
    band = np.exp(-((yy - Ht * 0.55) / (Ht * 0.28)) ** 2)
    a = np.clip((n - 0.35) * 2.2, 0, 1) * band
    img = np.zeros((Ht, Wt, 4), np.uint8)
    img[..., :3] = (170, 160, 190); img[..., 3] = (a * 150).astype(np.uint8)
    Image.fromarray(img).filter(ImageFilter.GaussianBlur(6)).save("assets/fog.png")

if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "layers":
    town_layers(); walker(); fog_tex(); print("layers ok")
