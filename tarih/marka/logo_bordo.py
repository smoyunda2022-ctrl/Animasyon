# Biraz Tarihten - profil logosu (madalyon)
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
S = 4320; C = S / 2
GOLD = (222, 178, 92); GOLD_D = (150, 108, 45); GOLD_L = (255, 226, 150)
CF = "/root/.fonts/Cinzel%5Bwght%5D.ttf"

def font(sz, w=800):
    f = ImageFont.truetype(CF, sz)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f

# arka plan: radyal koyu lacivert -> siyah
bg = Image.new("RGB", (S, S))
px = bg.load()
small = Image.new("RGB", (540, 540)); sp = small.load()
for y in range(540):
    for x in range(540):
        d = math.hypot(x - 270, y - 250) / 380
        k = max(0, 1 - d)
        sp[x, y] = (int(34 + 70 * k), int(6 + 12 * k), int(10 + 16 * k))
bg = small.resize((S, S), Image.BICUBIC)
d = ImageDraw.Draw(bg)

def ring(r, w, col):
    d.ellipse((C - r, C - r, C + r, C + r), outline=col, width=w)

ring(2000, 70, GOLD)
ring(1900, 18, GOLD_D)
ring(1430, 18, GOLD_D)
ring(1380, 40, GOLD)

# halka arası noktalar
for i in range(72):
    a = math.radians(i * 5)
    if -60 < (i * 5 - 90 + 360) % 360 - 180 < 60:  # yazı alanları dışında
        pass
# kavisli yazı
def arc_text(txt, r, center_deg, fsz, top=True, w=800, gap=1.0):
    f = font(fsz, w)
    widths = [f.getlength(ch) * gap for ch in txt]
    total = sum(widths)
    ang = total / r  # radyan
    a = math.radians(center_deg) - (ang / 2 if top else -ang / 2)
    for ch, wd in zip(txt, widths):
        da = wd / r
        mid = a + (da / 2 if top else -da / 2)
        x = C + r * math.cos(mid); y = C + r * math.sin(mid)
        im = Image.new("RGBA", (fsz * 2, fsz * 2), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((fsz, fsz), ch, font=f, fill=GOLD_L, anchor="mm")
        rot = -math.degrees(mid) - 90 if top else -math.degrees(mid) + 90
        im = im.rotate(rot, resample=Image.BICUBIC)
        bg.paste(im, (int(x - fsz), int(y - fsz)), im)
        a += da if top else -da

arc_text("BİRAZ TARİHTEN", 1650, -90, 300, top=True, gap=1.12)
arc_text("GERÇEK HİKÂYELER", 1690, 90, 210, top=False, w=700, gap=1.25)
d = ImageDraw.Draw(bg)
for deg in (180, 0):  # yan yıldızlar
    x = C + 1660 * math.cos(math.radians(deg)); y = C + 1660 * math.sin(math.radians(deg))
    pts = []
    for k in range(10):
        rr = 75 if k % 2 == 0 else 30
        aa = math.radians(k * 36 - 90)
        pts.append((x + rr * math.cos(aa), y + rr * math.sin(aa)))
    d.polygon(pts, fill=GOLD)

# kum saati
cx, cy = C, C - 40
W, H = 520, 1500
top, bot = cy - H / 2, cy + H / 2
# kapaklar
for yy in (top, bot):
    d.rounded_rectangle((cx - W - 110, yy - 70, cx + W + 110, yy + 70), 40, fill=GOLD)
    d.rounded_rectangle((cx - W - 60, yy - 30 + (100 if yy == top else -100) - 20, cx + W + 60, yy + 30 + (100 if yy == top else -100) - 20 + 40), 20, fill=GOLD_D)
# direkler
for sx in (-1, 1):
    x = cx + sx * (W + 40)
    d.rounded_rectangle((x - 32, top + 60, x + 32, bot - 60), 30, fill=GOLD)
    for yy in (top + 260, cy, bot - 260):
        d.ellipse((x - 55, yy - 55, x + 55, yy + 55), fill=GOLD)
# cam gövde
def glass(yoff):
    pts = []
    for i in range(61):
        t = i / 60
        y = top + 190 + t * (H - 380)
        u = abs(t - 0.5) * 2
        w = 50 + (W - 120) * (u ** 0.7)
        pts.append((cx - w, y))
    pts2 = [(2 * cx - x, y) for x, y in reversed(pts)]
    return pts + pts2
gl = glass(0)
d.polygon(gl, fill=(70, 14, 20))
d.line(gl + [gl[0]], fill=GOLD_L, width=26, joint="curve")
# kum: üst (az) ve alt (yığın)
sand = (240, 196, 108)
ys = top + 190 + (H - 380) * 0.30
yb = top + 190 + (H - 380) * 0.5
up = [(x, y) for x, y in gl if ys <= y <= yb + 1 and x < cx] 
d.polygon([(cx - (50 + (W - 120) * ((abs((ys - top - 190) / (H - 380) - 0.5) * 2) ** 0.7)), ys)] + [p for p in gl if ys < p[1] < yb and p[0] < cx] + [(cx, yb - 20)] + [p for p in gl[::-1] if ys < p[1] < yb and p[0] > cx] + [(cx + (50 + (W - 120) * ((abs((ys - top - 190) / (H - 380) - 0.5) * 2) ** 0.7)), ys)], fill=sand)
d.line((cx, yb - 20, cx, bot - 330), fill=sand, width=22)
d.polygon([(cx - W + 150, bot - 215), (cx - 250, bot - 330), (cx, bot - 420), (cx + 250, bot - 330), (cx + W - 150, bot - 215)], fill=sand)
# parlama
d.line((cx - W + 190, top + 260, cx - 200, cy - 120), fill=(255, 255, 255), width=18)

# defne dalları: alttan iki yana kavis yapan sap + çift yapraklar
def laurel(side):
    R = 1080
    d2 = ImageDraw.Draw(bg)
    a0, a1 = 92, 205          # derece (aşağıdan sola doğru)
    pts = []
    for i in range(41):
        deg = a0 + (a1 - a0) * i / 40
        if side > 0: deg = 180 - deg
        r = math.radians(deg)
        pts.append((C + R * math.cos(r), C + 60 + R * math.sin(r)))
    d2.line(pts, fill=GOLD, width=26, joint="curve")
    for i in range(1, 11):
        t = i / 11
        deg = a0 + (a1 - a0) * t
        if side > 0: deg = 180 - deg
        r = math.radians(deg)
        x = C + R * math.cos(r); y = C + 60 + R * math.sin(r)
        tang = math.degrees(r) + (90 if side < 0 else -90)   # büyüme yönü
        sz = int(215 - 80 * t)
        for k, off in ((0, 38), (1, -38)):
            leaf = Image.new("RGBA", (600, 600), (0, 0, 0, 0))
            ld = ImageDraw.Draw(leaf)
            ld.ellipse((300 - sz * 0.22, 300 - sz, 300 + sz * 0.22, 300), fill=GOLD)
            ld.line((300, 300 - sz * 0.9, 300, 300), fill=GOLD_D, width=8)
            rot = -(tang + 90) + off * side * -1 + (off if side > 0 else 0) * 0
            lf = leaf.rotate(-(tang + 90 + off), resample=Image.BICUBIC, center=(300, 300))
            bg.paste(lf, (int(x - 300), int(y - 300)), lf)
laurel(-1); laurel(1)

# dairesel maske dışı siyah
out = bg.resize((1080, 1080), Image.LANCZOS)
out.save("/home/user/animasyon/tarih/marka/logo_biraztarihten_bordo.png")
bg.resize((2160, 2160), Image.LANCZOS).save("/home/user/animasyon/tarih/marka/logo_biraztarihten_bordo_2k.png")
m = Image.new("L", (1080, 1080), 0); ImageDraw.Draw(m).ellipse((0, 0, 1079, 1079), fill=255)
prev = Image.new("RGB", (1080, 1080), (255, 255, 255)); prev.paste(out, (0, 0), m)
prev.resize((320, 320), Image.LANCZOS).save("/tmp/claude-0/s/817311568472/scratchpad/logo_k.png")
