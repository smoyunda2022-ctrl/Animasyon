"""S09: Gemini görselinden kodla klip, 2.5D katmanlı (parallax) hareket.
Katmanlar: arka plan (sokak) yavaş, atlı grup kameraya yaklaşır + yürüyüş salınımı, sol öndeki kişi en hızlı.
Çıktı: klip/S09.mp4 (720x1280, 24fps, ~5.4 sn)"""
import os, subprocess
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

KOK = os.path.dirname(os.path.abspath(__file__))
SRC = Image.open(os.path.join(KOK, "ref", "S09.jpg")).convert("RGB")
SW, SH = SRC.size                    # 756x1344
K3 = 3
BIG = SRC.resize((SW * K3, SH * K3), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 50, 2))
W, H, FPS, SURE = 720, 1280, 24, 5.4
N = int(SURE * FPS)

def maske(poligonlar, yum):
    m = Image.new("L", (SW * K3, SH * K3), 0); d = ImageDraw.Draw(m)
    for pl in poligonlar:
        d.polygon([(x * K3, y * K3) for x, y in pl], fill=255)
    return m.filter(ImageFilter.GaussianBlur(yum * K3))

GRUP = [[(345, 476), (408, 474), (425, 560), (448, 582), (468, 640), (500, 612), (528, 604), (580, 606), (600, 640),
         (640, 700), (655, 790), (636, 900), (612, 990), (590, 1070), (600, 1200), (500, 1205), (480, 1090), (440, 1010),
         (405, 1160), (300, 1160), (292, 1040), (262, 980), (230, 1065), (165, 1065), (140, 930), (128, 760),
         (165, 612), (232, 610), (272, 650), (304, 588), (330, 560)]]
SOL = [[(0, 690), (40, 690), (75, 760), (95, 900), (92, 1100), (80, 1344), (0, 1344)]]
M_GRUP = maske(GRUP, 5)
M_SOL = maske(SOL, 6)
# arka planda grubun yerini doldur (ghost olmasın): genişletilmiş maske içinde yoğun bulanık dolgu
_dil = maske(GRUP, 1).filter(ImageFilter.MaxFilter(3 * 9)).filter(ImageFilter.GaussianBlur(10))
_dol = BIG.resize((SW // 4, SH // 4)).filter(ImageFilter.GaussianBlur(10)).resize(BIG.size, Image.BICUBIC)
BG = Image.composite(_dol, BIG, _dil)

def ease(u):
    return u * u * (3 - 2 * u)

def katman(img, z, fx, fy, dx=0, dy=0, rot=0.0):
    """odak (fx,fy) [kaynak px] etrafında z kat yakınlaştır, W x H çıktı."""
    cw, ch = SW * K3 / z, SH * K3 / z
    cx = 0.5 * SW * K3 + (fx * K3 - 0.5 * SW * K3) * (1 - 1 / z) + dx * K3
    cy = 0.5 * SH * K3 + (fy * K3 - 0.5 * SH * K3) * (1 - 1 / z) + dy * K3
    im = img
    if rot:
        im = img.rotate(rot, resample=Image.BICUBIC, center=(fx * K3, fy * K3))
    x0 = min(max(0, cx - cw / 2), SW * K3 - cw); y0 = min(max(0, cy - ch / 2), SH * K3 - ch)
    return im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))

rng = np.random.default_rng(9)
P = 120
px = rng.uniform(0, W, P); py = rng.uniform(0, H, P)
pr = rng.uniform(0.8, 3.0, P); pv = rng.uniform(4, 16, P); pa = rng.uniform(0.12, 0.45, P); pph = rng.uniform(0, 6.28, P)

yol = os.path.join(KOK, "klip", "S09.mp4")
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                        "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p", yol], stdin=subprocess.PIPE)
for f in range(N):
    t = f / FPS; u = ease(f / (N - 1))
    sx = 2.0 * np.sin(t * 1.3); sy = 1.5 * np.sin(t * 1.1 + 1)          # el kamerası
    # arka plan: hafif yakınlaşma
    bg = katman(BG, 1.02 + 0.10 * u, 378, 1190, sx, sy)
    # atlı grup: kameraya yaklaşıyor + adım salınımı (iki adım / sn)
    adim = np.sin(2 * np.pi * 1.6 * t)
    zg = 1.02 + 0.22 * u + 0.006 * abs(adim)
    fg = katman(BIG, zg, 378, 1190, sx, sy, rot=0.45 * adim)
    mg = katman(M_GRUP, zg, 378, 1190, sx, sy, rot=0.45 * adim)
    # sol öndeki kişi: en yakın katman, dışarı kayar
    zs = 1.0 + 0.40 * u
    sl = katman(BIG, zs, 0, 1344, sx * 1.6, sy * 1.6)
    ms = katman(M_SOL, zs, 0, 1344, sx * 1.6, sy * 1.6)
    a = np.asarray(bg).astype(np.float32)
    g = np.asarray(mg).astype(np.float32)[..., None] / 255
    a = a * (1 - g) + np.asarray(fg).astype(np.float32) * g
    s_ = np.asarray(ms).astype(np.float32)[..., None] / 255
    a = a * (1 - s_) + np.asarray(sl).astype(np.float32) * s_
    a *= 0.97 + 0.04 * np.sin(t * 0.9)
    lay = Image.new("L", (W, H), 0); d = ImageDraw.Draw(lay)
    for i in range(P):
        x = (px[i] + 6 * np.sin(t * 0.8 + pph[i]) + t * 5) % W
        y = (py[i] - pv[i] * t) % H
        d.ellipse((x - pr[i], y - pr[i], x + pr[i], y + pr[i]), fill=int(255 * pa[i]))
    lay = np.asarray(lay.filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32)[..., None] / 255
    a = a * (1 - lay * 0.6) + np.array([235, 225, 205], np.float32) * lay * 0.6
    a += rng.normal(0, 3.0, (H, W, 1))
    enc.stdin.write(np.clip(a, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait()
print(yol, N / FPS)
