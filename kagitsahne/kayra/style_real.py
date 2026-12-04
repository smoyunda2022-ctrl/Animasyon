"""Real-world (flashback) style frame: muted, book-illustration look. Kayra's desk at 03:47, first person."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
S = 2
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FM = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
fnt = lambda p, s: ImageFont.truetype(p, s * S)
rnd = random.Random(4)

img = Image.new("RGB", (W * S, H * S), (30, 30, 36))
d = ImageDraw.Draw(img)
P = lambda pts: [(x * S, y * S) for x, y in pts]
def R(box): return [v * S for v in box]

# ---- wall (dark, slight texture) ----
for y in range(0, 1180 * S):
    t = y / (1180 * S)
    c = (int(38 + 10 * t), int(40 + 8 * t), int(52 + 6 * t))
    d.line([(0, y), (W * S, y)], fill=c)
# poster on wall (game poster, blurred later)
d.rectangle(R([70, 260, 330, 640]), fill=(52, 50, 66))
d.rectangle(R([86, 276, 314, 624]), fill=(70, 56, 70))
d.polygon(P([(110, 600), (200, 330), (290, 600)]), fill=(46, 40, 60))
d.text((104, 560 * 1.0), "", fill=(0, 0, 0))
# window with rain + city
wx0, wy0, wx1, wy1 = 700, 150, 1040, 720
d.rectangle(R([wx0 - 18, wy0 - 18, wx1 + 18, wy1 + 18]), fill=(58, 56, 62))
for y in range(wy0 * S, wy1 * S):
    t = (y - wy0 * S) / ((wy1 - wy0) * S)
    d.line([(wx0 * S, y), (wx1 * S, y)], fill=(int(18 + 30 * t), int(22 + 26 * t), int(40 + 30 * t)))
for _ in range(14):  # city blocks
    bx = rnd.uniform(wx0, wx1 - 40); bw = rnd.uniform(30, 80); bh = rnd.uniform(80, 300)
    d.rectangle(R([bx, wy1 - bh, bx + bw, wy1]), fill=(22, 24, 34))
    for _ in range(int(bh / 18)):
        if rnd.random() < 0.5:
            x = rnd.uniform(bx + 4, bx + bw - 10); y = rnd.uniform(wy1 - bh + 6, wy1 - 8)
            d.rectangle(R([x, y, x + 6, y + 8]), fill=(230, 180, 100) if rnd.random() < 0.8 else (160, 200, 255))
d.line(P([((wx0 + wx1) / 2, wy0), ((wx0 + wx1) / 2, wy1)]), fill=(58, 56, 62), width=12 * S)
d.line(P([(wx0, (wy0 + wy1) / 2), (wx1, (wy0 + wy1) / 2)]), fill=(58, 56, 62), width=12 * S)
for _ in range(160):  # rain streaks on glass
    x = rnd.uniform(wx0, wx1); y = rnd.uniform(wy0, wy1); l = rnd.uniform(10, 40)
    d.line(P([(x, y), (x + 2, y + l)]), fill=(150, 160, 190), width=max(1, int(S * 0.8)))
# wall clock showing 03:47
cx, cy, cr = 520, 300, 70
d.ellipse(R([cx - cr, cy - cr, cx + cr, cy + cr]), fill=(200, 196, 184), outline=(70, 60, 50), width=6 * S)
for k in range(12):
    a = k / 12 * 2 * math.pi
    d.line(P([(cx + math.sin(a) * cr * 0.78, cy - math.cos(a) * cr * 0.78), (cx + math.sin(a) * cr * 0.9, cy - math.cos(a) * cr * 0.9)]), fill=(60, 50, 40), width=3 * S)
ha = (3 + 47 / 60) / 12 * 2 * math.pi; ma = 47 / 60 * 2 * math.pi
d.line(P([(cx, cy), (cx + math.sin(ha) * cr * 0.5, cy - math.cos(ha) * cr * 0.5)]), fill=(30, 26, 24), width=6 * S)
d.line(P([(cx, cy), (cx + math.sin(ma) * cr * 0.78, cy - math.cos(ma) * cr * 0.78)]), fill=(30, 26, 24), width=4 * S)

# ---- desk in perspective ----
desk_top = 1180
d.polygon(P([(-200, H), (-60, desk_top), (W + 60, desk_top), (W + 200, H)]), fill=(86, 62, 46))
for k in range(26):  # wood grain
    x0 = -200 + k * 60
    xt = -60 + k * (W + 120) / 25
    d.line(P([(xt, desk_top), (x0 * 1.0 + (k - 12) * 18, H)]), fill=(76, 54, 40), width=2 * S)
d.rectangle(R([0, desk_top - 6, W, desk_top + 4]), fill=(60, 44, 34))

# ---- monitor ----
mx0, my0, mx1, my1 = 150, 520, 930, 1000
d.polygon(P([(500, 1000), (580, 1000), (610, 1150), (470, 1150)]), fill=(26, 26, 30))
d.ellipse(R([400, 1130, 680, 1190]), fill=(24, 24, 28))
d.rounded_rectangle(R([mx0 - 18, my0 - 18, mx1 + 18, my1 + 18]), 14 * S, fill=(18, 18, 22))
# screen: game title / character select
scr = Image.new("RGB", ((mx1 - mx0) * S, (my1 - my0) * S))
sd = ImageDraw.Draw(scr)
sw, sh = scr.size
for y in range(sh):
    t = y / sh
    sd.line([(0, y), (sw, y)], fill=(int(20 + 40 * t), int(30 + 30 * t), int(70 + 30 * t)))
# a tiny painted town on the screen
sd.polygon([(0, sh * 0.75), (sw * 0.3, sh * 0.45), (sw * 0.55, sh * 0.6), (sw * 0.8, sh * 0.4), (sw, sh * 0.6), (sw, sh), (0, sh)], fill=(30, 34, 60))
sd.rectangle([sw * 0.44, sh * 0.32, sw * 0.56, sh * 0.62], fill=(24, 26, 44))
sd.polygon([(sw * 0.42, sh * 0.32), (sw * 0.5, sh * 0.2), (sw * 0.58, sh * 0.32)], fill=(24, 26, 44))
t1 = "ELDORIA ONLINE"
f1 = fnt(FB, 46); tw = sd.textlength(t1, font=f1)
sd.text(((sw - tw) / 2, sh * 0.07), t1, font=f1, fill=(240, 210, 140))
# character card
cx0, cy0 = sw * 0.08, sh * 0.62
sd.rounded_rectangle([cx0, cy0, cx0 + sw * 0.5, cy0 + sh * 0.3], 10 * S, fill=(10, 12, 26), outline=(220, 190, 120), width=3 * S)
sd.text((cx0 + 26 * S, cy0 + 18 * S), "KAYRA", font=fnt(FB, 34), fill=(250, 240, 220))
sd.text((cx0 + 26 * S, cy0 + 66 * S), "Seviye 87  •  Gölge Şövalyesi", font=fnt(FR, 20), fill=(200, 190, 160))
sd.text((cx0 + 26 * S, cy0 + 96 * S), "Sunucu sıralaması: #7", font=fnt(FR, 20), fill=(160, 200, 255))
bx0, by0 = sw * 0.66, sh * 0.72
sd.rounded_rectangle([bx0, by0, bx0 + sw * 0.28, by0 + sh * 0.12], 8 * S, fill=(150, 110, 40), outline=(250, 220, 150), width=3 * S)
f2 = fnt(FB, 26); tw = sd.textlength("OYUNA GİR", font=f2)
sd.text((bx0 + (sw * 0.28 - tw) / 2, by0 + sh * 0.025), "OYUNA GİR", font=f2, fill=(255, 245, 220))
img.paste(scr, (mx0 * S, my0 * S))

# ---- keyboard (backlit), mouse, headphones, can, phone ----
kb = [(250, 1300), (830, 1300), (900, 1460), (180, 1460)]
d.polygon(P(kb), fill=(28, 28, 32))
for r_ in range(5):
    for c_ in range(14):
        u0, u1 = c_ / 14, (c_ + 0.82) / 14
        v0, v1 = r_ / 5, (r_ + 0.75) / 5
        def lerp2(u, v):
            tl, tr, br, bl = kb
            top = (tl[0] + (tr[0] - tl[0]) * u, tl[1] + (tr[1] - tl[1]) * u)
            bot = (bl[0] + (br[0] - bl[0]) * u, bl[1] + (br[1] - bl[1]) * u)
            return (top[0] + (bot[0] - top[0]) * v, top[1] + (bot[1] - top[1]) * v)
        q = [lerp2(u0 + 0.01, v0 + 0.04), lerp2(u1, v0 + 0.04), lerp2(u1, v1), lerp2(u0 + 0.01, v1)]
        d.polygon(P(q), fill=(44, 44, 52), outline=(90, 70, 150))
d.ellipse(R([930, 1330, 1010, 1450]), fill=(30, 30, 34))
d.line(P([(970, 1340), (970, 1380)]), fill=(80, 60, 140), width=3 * S)
# headphones lying on desk (left)
d.arc(R([30, 1180, 270, 1400]), 180, 360, fill=(22, 22, 26), width=22 * S)
d.ellipse(R([20, 1260, 110, 1380]), fill=(26, 26, 30)); d.ellipse(R([190, 1260, 280, 1380]), fill=(26, 26, 30))
d.ellipse(R([40, 1280, 90, 1360]), fill=(50, 40, 60))
# energy drink can
d.rounded_rectangle(R([860, 1080, 940, 1250]), 12 * S, fill=(40, 80, 60))
d.rectangle(R([860, 1130, 940, 1180]), fill=(210, 220, 200))
d.ellipse(R([860, 1070, 940, 1094]), fill=(150, 150, 150))
# phone face-up showing 03:47 (bottom left)
ph = [(110, 1560), (330, 1530), (380, 1840), (150, 1880)]
d.polygon(P(ph), fill=(16, 16, 20))
d.polygon(P([(124, 1572), (318, 1545), (364, 1828), (160, 1862)]), fill=(26, 30, 50))
txt = Image.new("RGBA", (220 * S, 90 * S), (0, 0, 0, 0))
ImageDraw.Draw(txt).text((10 * S, 4 * S), "03:47", font=fnt(FB, 62), fill=(220, 225, 245, 255))
txt = txt.rotate(8, expand=True, resample=Image.BICUBIC)
img.paste(txt, (140 * S, 1620 * S), txt)
d.text((182 * S, 1720 * S), "Yarın 09:00 – Vize", font=fnt(FR, 18), fill=(170, 175, 200))
# open notebook (right bottom)
nb = [(620, 1560), (1040, 1530), (1100, 1900), (660, 1920)]
d.polygon(P(nb), fill=(214, 206, 186))
for k in range(9):
    y0 = 1600 + k * 34
    d.line(P([(640, y0 + 4 - k * 2), (1060, y0 - 26 - k * 2 + 40 * 0.1)]), fill=(170, 170, 190), width=2 * S)
d.text((680 * S, 1590 * S), "Fizik II – Ödev 3", font=fnt(FR, 24), fill=(60, 60, 90))

img = img.resize((W, H), Image.LANCZOS)

# ---- lighting: monitor is the only light ----
a = np.asarray(img).astype(np.float32) / 255
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
mon_c = np.array([0.55, 0.68, 1.0])
mcx, mcy = 540, 760
dmon = np.sqrt(((xx - mcx) / 1.3) ** 2 + ((yy - mcy) * 0.9) ** 2)
mlight = 1.9 * np.exp(-dmon / 420)
on_screen = (xx > mx0) & (xx < mx1) & (yy > my0) & (yy < my1)
ambient = np.array([0.42, 0.42, 0.50])
lit = a * (ambient + mlight[..., None] * mon_c)
lit[on_screen] = a[on_screen] * 1.15
# warm street glow through window
wglow = np.exp(-(((xx - 870) / 260) ** 2 + ((yy - 520) / 330) ** 2))
lit += wglow[..., None] * np.array([0.10, 0.06, 0.02])
# screen glow bloom
scr_only = np.zeros_like(lit); scr_only[on_screen] = lit[on_screen]
g = np.asarray(Image.fromarray((np.clip(scr_only, 0, 1) * 255).astype(np.uint8)).resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(14)).resize((W, H))).astype(np.float32) / 255
lit += g * 0.6

# ---- 'romanvari' treatment: painterly, muted, paper grain ----
im8 = Image.fromarray((np.clip(lit, 0, 1) * 255).astype(np.uint8))
sharp = np.asarray(im8).copy()
im8 = im8.filter(ImageFilter.ModeFilter(5)).filter(ImageFilter.SMOOTH_MORE)
im8a = np.asarray(im8).copy()
keep = on_screen | ((xx > 110) & (xx < 390) & (yy > 1530) & (yy < 1890)) | ((xx > 620) & (xx < 1100) & (yy > 1530))
im8a[keep] = sharp[keep]
im8 = Image.fromarray(im8a)
b = np.asarray(im8).astype(np.float32) / 255
lum = b.mean(axis=2, keepdims=True)
b = b * 0.72 + lum * 0.28                          # desaturate
b = b * 0.95 + 0.05                                 # lift blacks, soften contrast
b = b * np.array([1.03, 1.0, 0.94])                 # slight warm paper cast
rng = np.random.default_rng(3)
paper = np.asarray(Image.fromarray((rng.random((H // 3, W // 3)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32) / 255
b *= (0.94 + 0.08 * paper)[..., None]
fiber = rng.normal(0, 0.018, (H, W))[..., None]
b += fiber
# soft edge darkening like a printed illustration
v = 1 - 0.5 * np.clip(((xx - W / 2) / (W * 0.65)) ** 2 + ((yy - H * 0.5) / (H * 0.6)) ** 2, 0, 1) ** 1.3
b *= v[..., None]
out = Image.fromarray((np.clip(b, 0, 1) * 255).astype(np.uint8))
# subtle caption band like a chapter illustration
dd = ImageDraw.Draw(out)
out.save("style_real.png")
print("ok")
