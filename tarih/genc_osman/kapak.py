"""Genç Osman 4K Reels kapağı (2160x3840)."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

KOK = os.path.dirname(os.path.abspath(__file__))
W, H = 2160, 3840
CIN = "/root/.fonts/Cinzel%5Bwght%5D.ttf"
INTER = "/usr/share/fonts/opentype/inter/Inter-Black.otf"

def font(yol, sz, w=None):
    f = ImageFont.truetype(yol, sz)
    if w:
        try: f.set_variation_by_axes([w])
        except Exception: pass
    return f

src = Image.open(os.path.join(KOK, "ref", "osman_portre.jpg")).convert("RGB")
s = W / src.width
im = src.resize((W, int(src.height * s)), Image.LANCZOS)
im = im.crop((0, 0, W, H)) if im.height >= H else im.resize((W, H), Image.LANCZOS)
im = im.filter(ImageFilter.UnsharpMask(3, 70, 2))
im = ImageEnhance.Contrast(im).enhance(1.08)
a = np.asarray(im).astype(np.float32)
a[..., 0] *= 1.04; a[..., 2] *= 0.92                         # sıcak ton
yy, xx = np.mgrid[0:H, 0:W]
vin = 1 - 0.55 * np.clip(((xx - W / 2) / (W * 0.7)) ** 2 + ((yy - H * 0.38) / (H * 0.75)) ** 2, 0, 1)
a *= vin[..., None]
alt = np.clip((yy - H * 0.52) / (H * 0.3), 0, 1) ** 1.3      # alt yarı karanlık geçiş
a = a * (1 - 0.88 * alt[..., None]) + np.array([20, 6, 8]) * 0.88 * alt[..., None]
im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
d = ImageDraw.Draw(im)
ALTIN = (240, 196, 106); KREM = (250, 240, 220); KIR = (200, 30, 40)

def ortala(txt, y, f, renk, kontur=0, golge=True):
    w = d.textlength(txt, font=f)
    x = (W - w) / 2
    if golge:
        d.text((x + 8, y + 12), txt, font=f, fill=(0, 0, 0))
    d.text((x, y), txt, font=f, fill=renk, stroke_width=kontur, stroke_fill=(0, 0, 0))
    return w

# kırmızı etiket
f1 = font(INTER, 120)
t1 = "17 YAŞINDAKİ PADİŞAH"
w1 = d.textlength(t1, font=f1)
y1 = 2330
d.rounded_rectangle(((W - w1) / 2 - 60, y1 - 30, (W + w1) / 2 + 60, y1 + 160), 40, fill=KIR)
d.text(((W - w1) / 2, y1), t1, font=f1, fill=(255, 255, 255))
# başlık
sz = 330
while d.textlength("GENÇ OSMAN", font=font(CIN, sz, 900)) > W - 220: sz -= 6
ortala("GENÇ OSMAN", 2600 + (330 - sz) // 2, font(CIN, sz, 900), ALTIN, kontur=6)
# çizgiler + yıl
y3 = 3010
d.line((W / 2 - 700, y3 + 70, W / 2 - 230, y3 + 70), fill=ALTIN, width=8)
d.line((W / 2 + 230, y3 + 70, W / 2 + 700, y3 + 70), fill=ALTIN, width=8)
ortala("1622", y3, font(CIN, 150, 800), KREM)
ortala("KENDİ ASKERLERİ TAHTTAN İNDİRDİ", 3230, font(INTER, 92), KREM)
# logo + kanal adı (üstte, yarı saydam)
lg = Image.open(os.path.join(KOK, "..", "marka", "logo_biraztarihten_bordo.png")).convert("RGBA").resize((300, 300), Image.LANCZOS)
m = Image.new("L", lg.size, 0); ImageDraw.Draw(m).ellipse((0, 0, 299, 299), fill=255)
lg.putalpha(m.point(lambda v: int(v * 0.85)))
im.paste(lg, (W // 2 - 150, 3440), lg)
im.save(os.path.join(KOK, "kapak_GENC_OSMAN.png"))
im.save(os.path.join(KOK, "kapak_GENC_OSMAN.jpg"), quality=95)
print(im.size)
