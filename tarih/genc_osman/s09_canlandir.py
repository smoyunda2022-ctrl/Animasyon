"""S09: Gemini görselinden kodla klip (zsky filtreye takıldı).
Yavaş push-in (padişaha doğru), hafif el kamerası salınımı, uçuşan toz, ışık nefesi, grain.
Çıktı: klip/S09.mp4 (720x1280, 24fps, ~5.4 sn)"""
import os, subprocess
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

KOK = os.path.dirname(os.path.abspath(__file__))
SRC = Image.open(os.path.join(KOK, "ref", "S09.jpg")).convert("RGB")
SW, SH = SRC.size                    # 756x1344
BIG = SRC.resize((SW * 3, SH * 3), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 50, 2))
W, H, FPS, SURE = 720, 1280, 24, 5.4
N = int(SURE * FPS)
FX, FY = 380 / SW, 560 / SH         # odak: atlı padişahın göğsü
rng = np.random.default_rng(9)

# toz parçacıkları
P = 140
px = rng.uniform(0, W, P); py = rng.uniform(0, H, P)
pr = rng.uniform(0.8, 3.2, P); pv = rng.uniform(4, 18, P); pa = rng.uniform(0.15, 0.5, P)
pph = rng.uniform(0, 6.28, P)

def ease(u):
    return u * u * (3 - 2 * u)

yol = os.path.join(KOK, "klip", "S09.mp4")
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                        "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p", yol], stdin=subprocess.PIPE)
for f in range(N):
    t = f / FPS; u = ease(f / (N - 1))
    z = 1.0 + 0.30 * u                                  # push-in
    sway_x = 3.0 * np.sin(t * 1.3) + 1.5 * np.sin(t * 2.9)
    sway_y = 2.5 * np.sin(t * 1.1 + 1) + 1.2 * np.sin(t * 3.7)
    cw, ch = SW * 3 / z, SH * 3 / z
    cx = (0.5 + (FX - 0.5) * u) * SW * 3 + sway_x * 3
    cy = (0.5 + (FY - 0.5) * u * 0.9) * SH * 3 + sway_y * 3
    x0 = min(max(0, cx - cw / 2), SW * 3 - cw); y0 = min(max(0, cy - ch / 2), SH * 3 - ch)
    im = BIG.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))
    a = np.asarray(im).astype(np.float32)
    # ışık nefesi (bulut geçişi)
    a *= 0.97 + 0.04 * np.sin(t * 0.9)
    # toz
    lay = Image.new("L", (W, H), 0); d = ImageDraw.Draw(lay)
    for i in range(P):
        x = (px[i] + 6 * np.sin(t * 0.8 + pph[i]) + t * 5) % W
        y = (py[i] - pv[i] * t) % H
        r = pr[i]
        d.ellipse((x - r, y - r, x + r, y + r), fill=int(255 * pa[i]))
    lay = np.asarray(lay.filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32)[..., None] / 255
    a = a * (1 - lay * 0.6) + np.array([235, 225, 205], np.float32) * lay * 0.6
    a += rng.normal(0, 3.0, (H, W, 1))
    enc.stdin.write(np.clip(a, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait()
print(yol, N / FPS)
