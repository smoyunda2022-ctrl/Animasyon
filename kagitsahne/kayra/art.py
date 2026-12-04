import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_M = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

def font(sz, mono=False):
    return ImageFont.truetype(FONT_M if mono else FONT_B, sz)

def lerp(a, b, t):
    return a + (b - a) * t

def lerpc(c1, c2, t):
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))

# ---------------- Town background ----------------
CX, CY, F = 540, 860, 950
EYE = 1.7

def proj(X, Y, Z):
    return (CX + X * F / Z, CY + (EYE - Y) * F / Z)

def quad_point(q, u, v):
    # q: TL, TR, BR, BL ; u along TL->TR, v along TL->BL
    tl, tr, br, bl = q
    top = (lerp(tl[0], tr[0], u), lerp(tl[1], tr[1], u))
    bot = (lerp(bl[0], br[0], u), lerp(bl[1], br[1], u))
    return (lerp(top[0], bot[0], v), lerp(top[1], bot[1], v))

def town_background(seed=3):
    rnd = random.Random(seed)
    S = 2
    BW, BH = int(W * 1.12), int(H * 1.12)
    img = Image.new("RGB", (BW * S, BH * S))
    d = ImageDraw.Draw(img)
    ox, oy = (BW - W) / 2, (BH - H) / 2

    def P(X, Y, Z):
        x, y = proj(X, Y, Z)
        return ((x + ox) * S, (y + oy) * S)

    # sky gradient (dawn, cold top -> ember horizon)
    top, mid, hor = (8, 14, 32), (38, 44, 78), (196, 112, 70)
    hy = (CY + oy) * S
    for y in range(BH * S):
        t = y / hy
        if t < 0.6:
            c = lerpc(top, mid, t / 0.6)
        elif t < 1:
            c = lerpc(mid, hor, (t - 0.6) / 0.4)
        else:
            c = (40, 30, 34)
        d.line([(0, y), (BW * S, y)], fill=c)
    # stars
    for _ in range(140):
        x, y = rnd.uniform(0, BW * S), rnd.uniform(0, hy * 0.45)
        r = rnd.choice([1, 1, 2, 3])
        d.ellipse([x, y, x + r, y + r], fill=(200, 210, 240))
    # moon
    mx, my = (790 + ox) * S, (300 + oy) * S
    d.ellipse([mx - 70, my - 70, mx + 70, my + 70], fill=(230, 226, 210))
    d.ellipse([mx - 40, my - 82, mx + 96, my + 54], fill=lerpc(top, mid, 0.3))
    # mountains
    for layer, (col, amp, base) in enumerate([((52, 52, 86), 230, 0), ((40, 38, 64), 150, 40)]):
        pts = [(0, hy)]
        x = 0
        while x <= BW * S:
            y = hy - base * S - rnd.uniform(0.3, 1) * amp * S
            pts.append((x, y))
            x += rnd.uniform(60, 160) * S
        pts += [(BW * S, hy)]
        d.polygon(pts, fill=col)
    # castle on hill at the end of the road
    cx0 = (CX + ox) * S
    d.polygon([(cx0 - 420, hy), (cx0 - 160, hy - 120), (cx0 + 180, hy - 130), (cx0 + 420, hy)], fill=(30, 26, 44))
    cc = (24, 20, 36)
    d.rectangle([cx0 - 150, hy - 330, cx0 + 150, hy - 120], fill=cc)
    for tx, th in [(-170, 470), (170, 430), (0, 560)]:
        d.rectangle([cx0 + tx - 42, hy - th, cx0 + tx + 42, hy - 120], fill=cc)
        d.polygon([(cx0 + tx - 58, hy - th), (cx0 + tx, hy - th - 120), (cx0 + tx + 58, hy - th)], fill=cc)
    for k in range(9):
        wx = cx0 - 130 + k * 32
        d.rectangle([wx, hy - 260, wx + 10, hy - 238], fill=(255, 190, 110))
    d.rectangle([cx0 - 8, hy - 520, cx0 + 8, hy - 500], fill=(255, 200, 120))
    # flag
    d.line([(cx0, hy - 680), (cx0, hy - 760)], fill=cc, width=6)
    d.polygon([(cx0, hy - 760), (cx0 + 70, hy - 745), (cx0, hy - 728)], fill=(120, 30, 40))

    # ground
    d.rectangle([0, hy, BW * S, BH * S], fill=(34, 30, 36))
    # road
    zf, zn = 60, 1.2
    road = [P(-2.2, 0, zf), P(2.2, 0, zf), P(2.2, 0, zn), P(-2.2, 0, zn)]
    d.polygon(road, fill=(58, 52, 56))
    # cobblestones
    z = zn
    row = 0
    while z < zf:
        z2 = z * 1.09
        n = 9
        off = 0.5 if row % 2 else 0
        for i in range(-1, n + 1):
            u1 = (i + off) / n
            u2 = (i + 1 + off) / n
            if u2 <= 0 or u1 >= 1:
                continue
            u1, u2 = max(u1, 0), min(u2, 1)
            X1, X2 = lerp(-2.2, 2.2, u1), lerp(-2.2, 2.2, u2)
            g = rnd.randint(-10, 12)
            shade = max(0.25, 1 - z / 40)
            base = int((70 + g) * shade + 20)
            col = (base, int(base * 0.92), int(base * 0.95))
            pts = [P(X1 + 0.02, 0, z * 1.005), P(X2 - 0.02, 0, z * 1.005), P(X2 - 0.02, 0, z2 * 0.995), P(X1 + 0.02, 0, z2 * 0.995)]
            d.polygon(pts, fill=col)
        z = z2
        row += 1

    # houses both sides
    def house(side, z1, depth, hgt, wall, roofc):
        Xw = side * 2.4
        q = [P(Xw, hgt, z1), P(Xw, hgt, z1 + depth), P(Xw, 0, z1 + depth), P(Xw, 0, z1)]
        if side > 0:
            q = [P(Xw, hgt, z1 + depth), P(Xw, hgt, z1), P(Xw, 0, z1), P(Xw, 0, z1 + depth)]
        # front gable face (facing camera)
        Xo = side * 7.5
        front = [P(Xw, 0, z1), P(Xo, 0, z1), P(Xo, hgt, z1), P(Xw, hgt, z1)]
        dk = tuple(int(c * 0.62) for c in wall)
        d.polygon(front, fill=dk)
        d.polygon(q, fill=wall)
        # timber frame
        tc = (40, 28, 26)
        for u in [0, 0.5, 1]:
            a, b = quad_point(q, u, 0), quad_point(q, u, 1)
            d.line([a, b], fill=tc, width=max(2, int(14 * 6 / z1)))
        for v in [0, 0.5, 1]:
            a, b = quad_point(q, 0, v), quad_point(q, 1, v)
            d.line([a, b], fill=tc, width=max(2, int(12 * 6 / z1)))
        a, b = quad_point(q, 0, 0.5), quad_point(q, 0.5, 1)
        d.line([a, b], fill=tc, width=max(2, int(10 * 6 / z1)))
        # windows
        for (u0, v0) in [(0.15, 0.13), (0.62, 0.13), (0.15, 0.6)]:
            lit = rnd.random() < 0.7
            col = (255, 186, 96) if lit else (30, 30, 46)
            wq = [quad_point(q, u0, v0), quad_point(q, u0 + 0.22, v0), quad_point(q, u0 + 0.22, v0 + 0.25), quad_point(q, u0, v0 + 0.25)]
            d.polygon(wq, fill=col)
            if lit:
                c = quad_point(q, u0 + 0.11, v0 + 0.125)
                g = 90 * 6 / z1 * S
                glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        # door
        dq = [quad_point(q, 0.62, 0.62), quad_point(q, 0.82, 0.62), quad_point(q, 0.82, 1), quad_point(q, 0.62, 1)]
        d.polygon(dq, fill=(46, 30, 24))
        # roof: overhang ridge going along z
        ridgeX = side * 4.4
        r1, r2 = P(ridgeX, hgt + 2.4, z1), P(ridgeX, hgt + 2.4, z1 + depth)
        e1, e2 = P(Xw - side * 0.3, hgt - 0.2, z1), P(Xw - side * 0.3, hgt - 0.2, z1 + depth)
        d.polygon([e1, e2, r2, r1], fill=roofc)
        fo = P(Xo + side * 0.3, hgt - 0.2, z1)
        d.polygon([e1, r1, fo], fill=tuple(int(c * 0.7) for c in roofc))
        # chimney
        if rnd.random() < 0.5:
            c0 = P(side * 3.6, hgt + 2.6, z1 + depth * 0.6)
            c1 = P(side * 3.9, hgt + 1.0, z1 + depth * 0.6)
            d.rectangle([min(c0[0], c1[0]), c0[1], max(c0[0], c1[0]), c1[1]], fill=(50, 40, 44))

    walls = [(150, 130, 110), (132, 118, 104), (164, 146, 120), (120, 108, 100)]
    roofs = [(92, 40, 38), (70, 50, 60), (84, 56, 40), (60, 44, 52)]
    for side in (-1, 1):
        z = 52
        items = []
        while z > 3.0:
            depth = rnd.uniform(3.2, 5.0)
            z1 = z - depth
            items.append((z1, depth))
            z = z1 - rnd.uniform(0.2, 0.8)
        for z1, depth in items:  # far -> near
            house(side, max(z1, 2.6), depth, rnd.uniform(4.0, 6.2), rnd.choice(walls), rnd.choice(roofs))

    # lanterns (posts) along road
    for side in (-1, 1):
        for z in [26, 16, 10, 6.5]:
            b = P(side * 2.05, 0, z)
            t = P(side * 2.05, 3.0, z)
            w = max(2, 50 / z) * S / 2
            d.line([b, t], fill=(26, 22, 26), width=int(w))
            r = 34 / z * S * 3
            d.ellipse([t[0] - r, t[1] - r, t[0] + r, t[1] + r], fill=(255, 210, 130))

    img = img.resize((BW, BH), Image.LANCZOS)

    # warm glows (lantern / windows) via blurred additive layer
    glow = Image.new("RGB", (BW, BH))
    gd = ImageDraw.Draw(glow)
    for side in (-1, 1):
        for z in [26, 16, 10, 6.5]:
            x, y = proj(side * 2.05, 3.0, z)
            x += ox; y += oy
            r = 900 / z
            gd.ellipse([x - r, y - r, x + r, y + r], fill=(150, 90, 30))
    gd.ellipse([CX + ox - 380, CY + oy - 300, CX + ox + 380, CY + oy + 40], fill=(90, 50, 30))
    glow = glow.filter(ImageFilter.GaussianBlur(60))
    arr = np.asarray(img).astype(np.float32) + np.asarray(glow).astype(np.float32) * 0.8

    # fog band at horizon
    yy = np.arange(BH)[:, None].astype(np.float32)
    fog = np.exp(-((yy - (CY + oy)) / 140.0) ** 2) * 0.35
    arr = arr * (1 - fog[..., None]) + np.array([150, 120, 120]) * fog[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def npc_layer(seed=5):
    """A few armored townsfolk silhouettes standing on the road (RGBA, same size as bg)."""
    rnd = random.Random(seed)
    BW, BH = int(W * 1.12), int(H * 1.12)
    ox, oy = (BW - W) / 2, (BH - H) / 2
    S = 2
    lay = Image.new("RGBA", (BW * S, BH * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for X, Z, armor in [(-1.3, 9, True), (1.1, 12, True), (-0.4, 18, False), (1.6, 7.5, True), (0.3, 26, False)]:
        x, yb = proj(X, 0, Z)
        _, yt = proj(X, 1.85, Z)
        x = (x + ox) * S; yb = (yb + oy) * S; yt = (yt + oy) * S
        h = yb - yt
        w = h * 0.26
        body = (28, 26, 34)
        d.ellipse([x - w * 0.32, yt, x + w * 0.32, yt + h * 0.16], fill=body)
        d.polygon([(x - w * 0.55, yt + h * 0.17), (x + w * 0.55, yt + h * 0.17), (x + w * 0.45, yt + h * 0.62), (x - w * 0.45, yt + h * 0.62)], fill=body)
        d.rectangle([x - w * 0.38, yt + h * 0.6, x - w * 0.08, yb], fill=body)
        d.rectangle([x + w * 0.08, yt + h * 0.6, x + w * 0.38, yb], fill=body)
        if armor:  # shiny armor highlights
            hl = (200, 210, 235, 255)
            d.polygon([(x - w * 0.5, yt + h * 0.18), (x - w * 0.1, yt + h * 0.18), (x - w * 0.2, yt + h * 0.45)], fill=hl)
            d.ellipse([x - w * 0.62, yt + h * 0.15, x - w * 0.3, yt + h * 0.26], fill=(170, 180, 210, 255))
            d.ellipse([x + w * 0.3, yt + h * 0.15, x + w * 0.62, yt + h * 0.26], fill=(120, 130, 160, 255))
            # spear / sword
            d.line([(x + w * 0.7, yt - h * 0.1), (x + w * 0.7, yb)], fill=(150, 150, 170, 255), width=max(2, int(w * 0.08)))
    return lay.resize((BW, BH), Image.LANCZOS)


# ---------------- Hands & sword (first person) ----------------
def draw_hand(mirror=False):
    S = 2
    w, h = 520, 980
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    skin, skin_d, skin_l = (214, 160, 128), (150, 98, 78), (236, 192, 160)
    def rr(box, r, fill):
        d.rounded_rectangle([v * S for v in box], radius=r * S, fill=fill)
    # forearm
    d.polygon([(v[0] * S, v[1] * S) for v in [(150, 560), (380, 560), (420, 980), (110, 980)]], fill=skin_d)
    d.polygon([(v[0] * S, v[1] * S) for v in [(165, 560), (365, 560), (395, 980), (130, 980)]], fill=skin)
    # palm
    rr((120, 330, 400, 620), 90, skin_d)
    rr((130, 336, 392, 610), 84, skin)
    # fingers (index..pinky), slight spread
    fingers = [(140, 120, 58, 250, -8), (205, 70, 60, 290, -2), (272, 88, 58, 270, 4), (334, 150, 52, 220, 10)]
    for fx, fy, fw, fh, ang in fingers:
        f = Image.new("RGBA", (fw * S + 20, fh * S + 20), (0, 0, 0, 0))
        fd = ImageDraw.Draw(f)
        fd.rounded_rectangle([4, 4, fw * S + 4, fh * S + 4], radius=fw * S // 2, fill=skin_d)
        fd.rounded_rectangle([8, 6, fw * S, fh * S], radius=fw * S // 2 - 4, fill=skin)
        # knuckle creases
        for k in (0.33, 0.62):
            y = int(fh * S * k)
            fd.arc([fw * S * 0.2, y - 10, fw * S * 0.8, y + 10], 200, 340, fill=skin_d, width=4)
        fd.ellipse([fw * S * 0.25, 14, fw * S * 0.75, fw * S * 0.6], fill=skin_l)
        f = f.rotate(ang, expand=True, resample=Image.BICUBIC)
        im.alpha_composite(f, (fx * S, fy * S))
    # thumb
    t = Image.new("RGBA", (70 * S + 20, 230 * S + 20), (0, 0, 0, 0))
    td = ImageDraw.Draw(t)
    td.rounded_rectangle([4, 4, 70 * S, 230 * S], radius=70 * S // 2, fill=skin_d)
    td.rounded_rectangle([8, 8, 70 * S - 6, 230 * S - 6], radius=70 * S // 2 - 4, fill=skin)
    t = t.rotate(-38, expand=True, resample=Image.BICUBIC)
    im.alpha_composite(t, (318 * S, 370 * S))
    # palm lines & dirt
    d.arc([170 * S, 400 * S, 380 * S, 560 * S], 190, 330, fill=skin_d, width=5)
    d.arc([150 * S, 450 * S, 330 * S, 620 * S], 200, 300, fill=skin_d, width=4)
    rnd = random.Random(9)
    for _ in range(40):
        x, y = rnd.uniform(140, 380) * S, rnd.uniform(360, 900) * S
        r = rnd.uniform(2, 6) * S
        d.ellipse([x, y, x + r, y + r], fill=(120, 84, 66, 120))
    # torn sleeve
    pts = [(90, 980)]
    x = 90
    while x < 440:
        pts.append((x, 700 + rnd.uniform(-35, 35)))
        x += rnd.uniform(25, 45)
    pts += [(440, 700), (450, 980)]
    d.polygon([(a * S, b * S) for a, b in pts], fill=(78, 60, 46))
    for _ in range(6):
        x = rnd.uniform(120, 400) * S
        d.line([(x, 760 * S), (x + rnd.uniform(-20, 20) * S, 980 * S)], fill=(60, 44, 34), width=6)
    # a few threads
    for _ in range(5):
        x = rnd.uniform(110, 420) * S
        d.line([(x, 705 * S), (x + rnd.uniform(-8, 8) * S, 660 * S)], fill=(90, 70, 54), width=4)
    im = im.resize((w, h), Image.LANCZOS)
    if mirror:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    return im


def draw_sword():
    S = 2
    w, h = 300, 900
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rnd = random.Random(4)
    # broken blade: jagged tip
    blade = [(120, 300), (180, 300), (176, 60), (160, 30), (150, 70), (132, 40), (124, 90)]
    d.polygon([(a * S, b * S) for a, b in blade], fill=(118, 104, 96))
    d.polygon([(a * S, b * S) for a, b in [(150, 300), (180, 300), (176, 60), (160, 30), (150, 70)]], fill=(150, 136, 124))
    # rust spots
    for _ in range(60):
        x, y = rnd.uniform(122, 178) * S, rnd.uniform(50, 300) * S
        r = rnd.uniform(3, 10) * S
        d.ellipse([x, y, x + r, y + r], fill=rnd.choice([(130, 64, 30), (150, 80, 36), (100, 50, 28)]))
    # notches
    for y in (120, 190, 250):
        d.polygon([(118 * S, y * S), (132 * S, (y + 6) * S), (118 * S, (y + 14) * S)], fill=(0, 0, 0, 0))
    # guard
    d.rounded_rectangle([60 * S, 300 * S, 240 * S, 330 * S], radius=8 * S, fill=(80, 64, 50))
    # grip with wrapping
    d.rectangle([132 * S, 330 * S, 168 * S, 470 * S], fill=(70, 44, 30))
    for y in range(335, 470, 14):
        d.line([(132 * S, y * S), (168 * S, (y + 8) * S)], fill=(50, 30, 20), width=6)
    d.ellipse([124 * S, 466 * S, 176 * S, 512 * S], fill=(90, 72, 56))
    im = im.resize((w, h), Image.LANCZOS)
    return im


def dragon_silhouette(scale=1.0):
    S = 2
    w, h = int(1500 * scale), int(700 * scale)
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    k = S * scale
    c = (6, 6, 12, 255)
    P = lambda pts: [(x * k, y * k) for x, y in pts]
    # body
    d.ellipse(P([(560, 300), (940, 420)]), fill=c)
    # neck & head
    d.polygon(P([(900, 330), (1150, 230), (1200, 250), (1180, 280), (940, 400)]), fill=c)
    d.polygon(P([(1150, 220), (1290, 240), (1330, 262), (1210, 285), (1160, 280)]), fill=c)
    d.polygon(P([(1170, 225), (1150, 170), (1200, 222)]), fill=c)
    # tail
    d.polygon(P([(580, 340), (300, 380), (60, 330), (10, 300), (80, 350), (300, 405), (600, 400)]), fill=c)
    d.polygon(P([(10, 300), (-10 + 20, 270), (60, 330)]), fill=c)
    # near wing (raised, trailing back) with finger spars
    d.polygon(P([(760, 340), (820, 30), (380, 40), (470, 120), (430, 170), (530, 210), (500, 280), (610, 285), (620, 330), (700, 350)]), fill=c)
    # far wing (down-stroke)
    d.polygon(P([(790, 380), (900, 640), (600, 650), (670, 580), (620, 530), (720, 500), (700, 440), (760, 420)]), fill=c)
    # legs
    d.polygon(P([(640, 400), (610, 470), (640, 480), (680, 410)]), fill=c)
    d.polygon(P([(840, 400), (860, 470), (890, 470), (870, 400)]), fill=c)
    # eye glow
    d.ellipse(P([(1238, 244), (1252, 256)]), fill=(255, 90, 30, 255))
    return im.resize((w, h), Image.LANCZOS)
