"""Bölüm 3 "Kızıl Diş": yeni motorla sahneler + kontrol kareleri.

python3 b3.py kareler <çıktı_klasörü>     # en kalabalık anlardan kontrol kareleri
"""
import functools
import math
import os
import random
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kagit as K
from kagit import egri, kavisli, boru, doldur, cizgi, daire, elips
import kayra
import kurt

KOK = os.path.dirname(HERE)
W, H = K.W, K.H
AY = (720, 600)
AY_R = 118

# ------------------------------------------------------------------ yazı
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FM = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
FI = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf"


@functools.lru_cache(None)
def fnt(p, s):
    return ImageFont.truetype(p, int(s))


# ------------------------------------------------------------- ışık yardımcıları
def boya(parcalar, L, L2=None, ortam=(150, 120, 140), rim=(255, 120, 100), rim2=(255, 170, 90),
         cel_koyu=None, ten_ortam=(196, 160, 168), golge=(6, 4, 4, 0.45), cel_gen=24):
    """Parça listesini ışıkla boyayıp tek katmanda birleştirir."""
    out = np.zeros_like(parcalar[0][1])
    for ad, k, g in parcalar:
        if g >= 0:
            koyu = (cel_koyu or {}).get(ad, (0.6, 0.56, 0.66))
            K.cel(k, L, cel_gen + (6 if ad == "bas" else 0), koyu)
            ten = ad in ("bas", "boyun", "on_kol", "arka_kol")
            K.tonla(k, ten_ortam if ten else ortam)
            K.kenar_isigi(k, L, 3, rim, 0.85, 2.0)
            if L2 is not None:
                K.kenar_isigi(k, L2, 3, rim2, 0.5, 3.0)
        else:
            K.tonla(k, ten_ortam)
        K.doku(k, abs(hash(ad)) % 997, 0.5 if ad in ("bas", "boyun", "yuz") else 1.0)
        K.yapistir(out, k, golge if g > 0 else None)
    return out


KAYRA_CEL = {'bas': (0.84, 0.68, 0.66), 'boyun': (0.84, 0.68, 0.66), 'sac': (0.55, 0.5, 0.6),
             'govde': (0.7, 0.62, 0.66), 'on_kol': (0.8, 0.66, 0.66), 'arka_kol': (0.64, 0.56, 0.62),
             'bacak': (0.6, 0.54, 0.62)}


def kayra_k(x, y, s, poz="dinlen", ifade="korku", agiz="fisilti", bak=(-0.6, 0.2), ter=True, ters=False, L=None):
    p = kayra.kayra_parcalar(x, y, s, poz, bak=bak, agiz=agiz, ifade=ifade, ter=ter, ters=ters)
    L = L or K.norm((AY[0] - x, AY[1] - y))
    return boya(p, L, None, (178, 150, 168), (255, 120, 104), cel_koyu=KAYRA_CEL, ten_ortam=(214, 176, 180))


def kurt_k(x, y, s, poz="dur", goz="kirmizi", ters=False, yara=False, karanlik=0.0):
    p = kurt.kurt_parcalar(x, y, s, poz, goz, ters, yara)
    L = K.norm((AY[0] - x, AY[1] - y))
    k = boya(p, L, None, (150, 120, 136), (255, 96, 84), golge=(5, 3, 3, 0.4), cel_gen=20)
    if karanlik:
        k[..., :3] *= 1 - karanlik
    return k


def goz_isiltisi(noktalar, r=7, renk=(255, 50, 40), guc=1.0):
    """Karanlıkta parlayan göz çiftleri: [(x, y, ölçek, yön)]"""
    def f(c):
        for x, y, s, a in noktalar:
            for dx in (-1, 1):
                ex = x + dx * 15 * s
                kavisli(c, [(ex - r * s, y), (ex, y - r * 0.45 * s + a * dx), (ex + r * s, y), (ex, y + r * 0.35 * s)], 0.1)
                c.set_source_rgba(*K.rgb(renk))
                c.fill()
    k = K.ciz(f)
    g = ndimage.gaussian_filter(k, (9, 9, 0)) * 3.0 * guc
    out = K.bos()
    out[..., :3] = k[..., :3] * 1.4 * guc + g[..., :3]
    return out


# ------------------------------------------------------------------ orman
def _cam(c, x, base, h, w, renk, tohum, katlar=6):
    rnd = random.Random(tohum)
    c.rectangle(x - w * 0.05, base - h * 0.2, w * 0.1, h * 0.2 + 30)
    c.set_source_rgba(*K.rgb(renk))
    c.fill()
    pts = [(x, base - h)]
    for k in range(katlar):
        f = (k + 1) / katlar
        yy = base - h + h * 0.86 * f
        ww = w * (0.18 + 0.82 * f) / 2
        pts.append((x + ww * rnd.uniform(0.9, 1.1), yy))
        if k < katlar - 1:
            pts.append((x + ww * 0.45, yy - h * 0.035))
    sag = pts[1:]
    sol = [(2 * x - px, py + rnd.uniform(-6, 6)) for px, py in reversed(sag)]
    kavisli(c, [pts[0]] + sag + [(x, base - h * 0.1)] + sol, 0.04)
    c.set_source_rgba(*K.rgb(renk))
    c.fill()


@functools.lru_cache(None)
def orman_kizil(sis_guc=1.0):
    """Kızıl Ay altında Kara Orman (statik katmanlar birleşik) -> float RGBA."""
    t = K.bos()
    t[..., 3] = 1

    def gok(c):
        g = K.cairo.LinearGradient(0, 0, 0, 1250)
        g.add_color_stop_rgb(0, *K.rgb((10, 3, 8))[:3])
        g.add_color_stop_rgb(0.5, *K.rgb((34, 8, 16))[:3])
        g.add_color_stop_rgb(1, *K.rgb((92, 22, 30))[:3])
        c.rectangle(0, 0, W, H)
        c.set_source(g)
        c.fill()
        rnd = random.Random(2)
        for _ in range(120):
            x, y = rnd.uniform(0, W), rnd.uniform(0, 900)
            daire(c, x, y, rnd.choice([0.8, 1.1, 1.5]))
            c.set_source_rgba(1, 0.86, 0.84, rnd.uniform(0.2, 0.7))
            c.fill()
    K.ustune(t, K.doku(K.ciz(gok), 5, 0.5))
    K.ekle(t, K.isilti(*AY, 760, (150, 26, 20), 0.85, us=1.4))
    K.ekle(t, K.isilti(*AY, 300, (255, 90, 60), 0.45, us=2.0))

    def ay(c):
        daire(c, *AY, AY_R)
        c.set_source_rgba(*K.rgb((222, 58, 46)))
        c.fill()
        rnd = random.Random(9)
        for _ in range(8):
            a, d = rnd.uniform(0, 6.28), rnd.uniform(0, AY_R * 0.72)
            r = rnd.uniform(10, 26)
            elips(c, AY[0] + math.cos(a) * d, AY[1] + math.sin(a) * d, r, r * 0.85)
            c.set_source_rgba(*K.rgb((178, 36, 32), 0.8))
            c.fill()
    ayk = K.ciz(ay)
    K.cel(ayk, (-0.6, -0.8), 40, (0.7, 0.6, 0.6))
    K.ustune(t, K.doku(ayk, 6, 0.8))

    def bulut(c):
        for (x0, y0, w, r, s) in [(380, 690, 640, 30, 1), (-60, 470, 460, 24, 2), (760, 880, 420, 22, 3)]:
            rnd = random.Random(s)
            x = x0
            while x < x0 + w:
                tt = (x - x0) / w
                rr = r * (0.6 + 0.9 * math.sin(tt * math.pi)) * rnd.uniform(0.8, 1.2)
                daire(c, x, y0 - rr * 0.35, rr)
                x += rr * rnd.uniform(0.9, 1.3)
            c.rectangle(x0, y0 - 6, w, 20)
            c.set_source_rgba(*K.rgb((30, 8, 14)))
            c.fill()
    bk = K.ciz(bulut)
    K.kenar_isigi(bk, (0, -1), 4, (255, 110, 90), 1.0)
    K.yapistir(t, K.doku(bk, 7), (0, 8, 8, 0.3))

    # çam katmanları: uzaktan yakına
    katmanlar = [
        (1150, (70, 22, 30), 0.55, 18, (150, 300), (60, 110), 11),
        (1210, (46, 14, 22), 0.35, 12, (260, 460), (90, 150), 12),
        (1290, (28, 9, 15), 0.15, 9, (420, 700), (130, 200), 13),
    ]
    for i, (base, renk, sis, n, hr, wr, tohum) in enumerate(katmanlar):
        def f(c, base=base, renk=renk, n=n, hr=hr, wr=wr, tohum=tohum, i=i):
            rnd = random.Random(tohum)
            for j in range(n):
                x = -60 + (W + 120) * (j + rnd.uniform(-0.3, 0.3)) / (n - 1)
                if i == 2 and 340 < x < 760:
                    continue  # patika açıklığı
                _cam(c, x, base + rnd.uniform(-20, 30), rnd.uniform(*hr), rnd.uniform(*wr), renk, tohum * 100 + j)
            c.rectangle(-10, base, W + 20, H)
            c.set_source_rgba(*K.rgb(renk))
            c.fill()
        k = K.ciz(f)
        K.kenar_isigi(k, K.norm((0.2, -1)), 3, (255, 90, 70), 0.9 - i * 0.2, 2.0)
        K.atmosfer(k, (110, 26, 30), sis * sis_guc)
        K.yapistir(t, K.doku(k, 20 + i), (0, -8, 10, 0.35))
        # katmanlar arası kızıl sis
        sis_k = _sis_bandi(base - 80, base + 70, 0.32 * sis_guc, (150, 36, 40), 30 + i)
        K.ustune(t, sis_k)

    # zemin + patika
    def zemin(c):
        egri(c, [(-20, 1330), (380, 1318), (700, 1322), (1100, 1310), (1100, 1960), (-20, 1960)])
        c.set_source_rgba(*K.rgb((24, 9, 14)))
        c.fill()
        g = K.cairo.LinearGradient(0, 1320, 0, H)
        g.add_color_stop_rgb(0, *K.rgb((70, 30, 34))[:3])
        g.add_color_stop_rgb(1, *K.rgb((52, 26, 26))[:3])
        egri(c, [(500, 1322), (600, 1324), (760, 1560), (980, 1960), (120, 1960), (380, 1560)])
        c.set_source(g)
        c.fill()
    zk = K.ciz(zemin)
    K.yapistir(t, K.doku(zk, 40), (0, -8, 10, 0.4))

    # yakın plan kalın gövdeler (kenarlarda)
    def govdeler(c):
        for x, w in [(40, 120), (1040, 150)]:
            egri(c, boru([(x, 2000), (x + 10, 1200), (x - 6, 300), (x + 4, -40)], [w * 1.3, w, w * 0.92, w * 0.9]))
            c.set_source_rgba(*K.rgb((14, 5, 9)))
            c.fill()
        for x0, y0, a, L in [(60, 700, -0.5, 260), (1000, 560, -2.6, 300), (1010, 980, -2.9, 200)]:
            egri(c, boru([(x0, y0), (x0 + math.cos(a) * L * 0.5, y0 + math.sin(a) * L * 0.5 + 10),
                          (x0 + math.cos(a) * L, y0 + math.sin(a) * L)], [30, 18, 6]))
            c.fill()
    gk = K.ciz(govdeler)
    K.kenar_isigi(gk, K.norm((0, -1)), 3, (200, 60, 50), 0.5)
    K.yapistir(t, K.doku(gk, 50), (14, 6, 14, 0.5))
    return t


def _sis_bandi(y0, y1, a, renk, tohum):
    def f(c):
        rnd = random.Random(tohum)
        ust = [(x, y0 + rnd.uniform(-16, 16)) for x in range(-40, 1161, 110)]
        egri(c, [(-40, y1)] + ust + [(1160, y1)])
        g = K.cairo.LinearGradient(0, y0 - 20, 0, y1)
        g.add_color_stop_rgba(0, *K.rgb(renk)[:3], a)
        g.add_color_stop_rgba(1, *K.rgb(renk)[:3], 0)
        c.set_source(g)
        c.fill()
    return K.doku(K.ciz(f), tohum, 0.5)


def on_cimen(renk=(10, 4, 8), tohum=9):
    def f(c):
        rnd = random.Random(tohum)
        for (x0, x1, yb, n) in [(-20, 380, 1940, 34), (760, 1100, 1940, 30)]:
            for _ in range(n):
                x = rnd.uniform(x0, x1)
                h = rnd.uniform(120, 320)
                lean = rnd.uniform(-70, 70)
                w = rnd.uniform(12, 24)
                kavisli(c, [(x - w, yb), (x + lean, yb - h), (x + w, yb)], [0.1, -0.1, 0])
                c.set_source_rgba(*K.rgb(renk))
                c.fill()
    k = ndimage.gaussian_filter(K.ciz(f), (3, 3, 0))
    K.kenar_isigi(k, (0.2, -1), 3, (190, 50, 44), 0.6)
    return k


def kul_parcacik(tohum=3, n=40, renk=(255, 120, 80)):
    rnd = random.Random(tohum)

    def f(c):
        for _ in range(n):
            x, y = rnd.uniform(0, W), rnd.uniform(500, 1700)
            daire(c, x, y, rnd.uniform(1.4, 3.2))
            c.set_source_rgba(*K.rgb(renk, rnd.uniform(0.4, 1)))
            c.fill()
    p = K.ciz(f)
    g = ndimage.gaussian_filter(p, (5, 5, 0)) * 2.0
    out = K.bos()
    out[..., :3] = p[..., :3] + g[..., :3]
    return out


def son_islem(t, tohum=0):
    K.bloom(t, 0.66, 16, 0.55)
    K.renk_tonu(t, (0.92, 0.98, 1.1), (1.08, 0.98, 0.92), 1.06)
    K.vinyet(t, 0.55)
    K.gren(t, 0.014, tohum)
    return Image.fromarray(K.bitir(t)).convert("RGBA")


# ------------------------------------------------------------------ arayüz
GOLD = (226, 190, 110)
MAVI, KIRMIZI, ALTIN, YESIL = (90, 200, 255), (255, 70, 80), (255, 200, 90), (120, 240, 150)
PX0, PX1 = 65, 960


def filigran(im):
    wm = Image.open(os.path.join(KOK, "kayra", "assets", "watermark.png")).convert("RGBA")
    wm.putalpha(wm.getchannel("A").point(lambda v: int(v * 0.8)))
    im.alpha_composite(wm, (65, 282))


DURUM_RENK = {"KANAMA": (220, 40, 50), "ÜŞÜME": (90, 170, 255), "ZEHİR": (120, 200, 60), "SERSEMLEME": (230, 190, 60),
              "YORGUN": (200, 160, 90), "TOK": (110, 210, 110),
              "SENK %94": (190, 120, 255), "SENK %93": (190, 120, 255)}


def hud(im, can=50, can_max=50, sv=2, sure="23:11:20", sayac_ad="KALAN SÜRE", eld=None, durum=(), sayac_renk=None,
        enerji=None):
    """HUD y 372-454 (kural). Sol: isim/seviye/can (+ durum ikonları, Eld), sağ: sayaç (kalan süre / Kızıl Ay)."""
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([65, 372, 520, 454], 14, fill=(10, 8, 14, 200), outline=GOLD + (230,), width=2)
    d.text((88, 384), "KAYRA", font=fnt(FB, 26), fill=(245, 240, 230, 255))
    d.text((200, 386), f"Sv. {sv}", font=fnt(FB, 24), fill=(200, 196, 220, 255))
    x = 284
    for ad in durum:      # durum çipleri: isim satırında, küçük renkli etiket
        col = DURUM_RENK.get(ad, (200, 200, 200))
        w = fnt(FB, 15).getlength(ad) + 18
        d.rounded_rectangle([x, 385, x + w, 409], 8, fill=tuple(int(c * 0.35) for c in col) + (235,),
                            outline=col + (255,), width=2)
        d.text((x + w / 2, 397), ad, font=fnt(FB, 15), fill=(255, 235, 235, 255), anchor="mm")
        x += w + 6
    if eld is not None:   # para: sağ üst köşe, altın sikke + miktar
        d.ellipse([400, 386, 422, 408], fill=(200, 150, 50, 255), outline=(255, 220, 120, 255), width=2)
        d.text((411, 397), "E", font=fnt(FB, 13), fill=(90, 60, 10, 255), anchor="mm")
        d.text((508, 397), f"{eld}", font=fnt(FM, 22), fill=ALTIN + (255,), anchor="rm")
    bx0, bx1, by = 88, 400, 422
    d.rounded_rectangle([bx0 - 2, by - 2, bx1 + 2, by + 18], 6, fill=(0, 0, 0, 230))
    f = max(0.0, can / can_max)
    col = (110, 220, 120) if f > 0.3 else (240, 70, 60)
    if can <= 0 or f <= 0:
        f = 0.0
    d.rounded_rectangle([bx0, by, bx0 + (bx1 - bx0) * f, by + 16], 6, fill=col + (255,))
    d.text((412, 412), f"{can}/{can_max}", font=fnt(FM, 22), fill=(240, 240, 240, 255))
    if enerji is not None:     # enerji: can çubuğunun altında ince sarı çubuk
        ev, em = enerji
        d.rounded_rectangle([bx0 - 2, 441, bx1 + 2, 451], 4, fill=(0, 0, 0, 230))
        d.rounded_rectangle([bx0, 443, bx0 + (bx1 - bx0) * max(0.0, ev / em), 449], 3, fill=(240, 200, 70, 255))
        d.text((412, 446), f"EN {ev}/{em}", font=fnt(FM, 13), fill=(240, 215, 120, 255), anchor="lm")
    sr = sayac_renk or (ALTIN if sayac_ad in ("KALAN SÜRE", "SAAT") else (255, 90, 80))
    d.rounded_rectangle([720, 372, 960, 454], 14, fill=(10, 8, 14, 200),
                        outline=(GOLD if sayac_ad in ("KALAN SÜRE", "SAAT") else sr) + (230,), width=2)
    d.text((840, 394), sayac_ad, font=fnt(FB, 20), fill=sr + (255,), anchor="mm")
    d.text((840, 428), sure, font=fnt(FM, 34), fill=(245, 240, 230, 255), anchor="mm")
    im.alpha_composite(lay)


def panel(im, y, baslik, satirlar, renk=MAVI, h=None, butonlar=None, secili=None):
    """Sistem paneli (cam). satirlar: [(metin, boyut, renk)]"""
    h = h or (110 + sum(int(s * 1.35) for _, s, _ in satirlar) + (110 if butonlar else 0))
    top = int(y - h / 2)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    g = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).rounded_rectangle([PX0 - 4, top - 4, PX1 + 4, top + h + 4], 26, outline=renk + (255,), width=14)
    lay.alpha_composite(g.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([PX0, top, PX1, top + h], 22, fill=tuple(int(c * 0.2) for c in renk) + (150,))
    for yy in range(top + 4, top + h - 2, 6):
        d.line([(PX0 + 8, yy), (PX1 - 8, yy)], fill=renk + (16,), width=1)
    d.rounded_rectangle([PX0, top, PX1, top + h], 22, outline=renk + (235,), width=3)
    for (cx, cy, sx, sy) in [(PX0, top, 1, 1), (PX1, top, -1, 1), (PX0, top + h, 1, -1), (PX1, top + h, -1, -1)]:
        d.line([(cx + sx * 8, cy + sy * 8), (cx + sx * 60, cy + sy * 8)], fill=(255, 255, 255, 220), width=4)
        d.line([(cx + sx * 8, cy + sy * 8), (cx + sx * 8, cy + sy * 60)], fill=(255, 255, 255, 220), width=4)
    d.text(((PX0 + PX1) / 2, top + 42), baslik, font=fnt(FB, 36), fill=renk + (255,), anchor="mm")
    d.line([(PX0 + 50, top + 76), (PX1 - 50, top + 76)], fill=renk + (150,), width=2)
    yy = top + 100
    for metin, s, col in satirlar:
        d.text(((PX0 + PX1) / 2, yy + s * 0.55), metin, font=fnt(FB, s), fill=col + (255,), anchor="mm",
               stroke_width=2, stroke_fill=(0, 8, 24, 220))
        yy += int(s * 1.35)
    if butonlar:
        bw, gap = 300, 60
        x0 = (PX0 + PX1) / 2 - bw - gap / 2
        for i, b in enumerate(butonlar):
            bx = x0 + i * (bw + gap)
            on = (i == secili)
            d.rounded_rectangle([bx, yy + 14, bx + bw, yy + 88], 16, fill=(renk + (210,)) if on else (0, 10, 24, 200),
                                outline=renk + (255,), width=3)
            d.text((bx + bw / 2, yy + 51), b, font=fnt(FB, 38), fill=(10, 14, 24, 255) if on else renk + (255,), anchor="mm")
    im.alpha_composite(lay)


def altyazi(im, metin, y=1150):
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    f = fnt(FI, 50)
    d.text((W / 2 + 3, y + 4), metin, font=f, fill=(0, 0, 0, 160), anchor="mm")
    lay = lay.filter(ImageFilter.GaussianBlur(4))
    d = ImageDraw.Draw(lay)
    d.text((W / 2, y), metin, font=f, fill=(255, 255, 255, 255), anchor="mm", stroke_width=4, stroke_fill=(20, 14, 18, 255))
    im.alpha_composite(lay)


def hasar_sayisi(im, x, y, metin, renk=(255, 230, 120), boyut=120, ust=None):
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    if ust:
        d.text((x, y - boyut * 0.8), ust, font=fnt(FB, boyut * 0.38), fill=(255, 90, 70, 255), anchor="mm",
               stroke_width=4, stroke_fill=(40, 0, 0, 255))
    d.text((x, y), metin, font=fnt(FB, boyut), fill=renk + (255,), anchor="mm", stroke_width=8, stroke_fill=(60, 10, 0, 255))
    glow = lay.filter(ImageFilter.GaussianBlur(10))
    im.alpha_composite(glow)
    im.alpha_composite(lay)


# ---------------------------------------------------------------- kareler
def kare_kanca():
    """0–3 sn: Kızıl Ay, gözler, kurt kameraya atılıyor + Sistem uyarısı."""
    t = orman_kizil().copy()
    K.ekle(t, goz_isiltisi([(150, 1250, 0.8, 1), (300, 1330, 1.0, -1), (860, 1270, 0.9, 1), (980, 1360, 1.1, 0),
                            (620, 1240, 0.7, 0), (420, 1180, 0.6, 1)]))
    K.yapistir(t, kurt_k(820, 1320, 0.9, "sinsi", ters=False, karanlik=0.35), (8, 4, 8, 0.4))
    # atılan kurt: büyük, kameraya yakın, hareket izleri
    ana = kurt_k(500, 1050, 1.6, "atil", ters=True)
    for k, a in [(60, 0.18), (34, 0.3)]:
        iz = K.kaydir(ana, -k * 1.4, k * 0.5) * a
        K.ustune(t, iz)
    K.yapistir(t, ana, (20, 14, 16, 0.5))
    K.ustune(t, on_cimen())
    K.ekle(t, kul_parcacik())
    im = son_islem(t, 1)
    filigran(im)
    hud(im, 50, 50, 2, "23:11:24")
    panel(im, 650, "⚠  UYARI  ⚠", [("Düşman sayısı: 12", 52, (255, 236, 236))], KIRMIZI)
    return im


def eski_kare(t_b2):
    """Bölüm 2'nin eski motorundan bir kare (kayra2/ep2.py still)."""
    d2 = os.path.join(KOK, "kayra2")
    p = os.path.join(d2, "out", f"s_{t_b2:06.2f}.png")
    if not os.path.exists(p):
        os.makedirs(os.path.join(d2, "out"), exist_ok=True)
        subprocess.run([sys.executable, "ep2.py", "still", str(t_b2)], cwd=d2, check=True)
    return Image.open(p).convert("RGBA")


ESKI_T = 106.0  # Bölüm 2: Kayra'nın gergin yakın çekimi, altyazısız an


def duraklat_penceresi(im_eski, olcek=0.42, y0=812, aci=-2.0):
    """Eski grafik donar ve 'duraklatılmış oyun' penceresi gibi küçülür (yüz panelin altında kalır)."""
    a = np.asarray(im_eski.convert("RGB")).astype(np.float32)
    g = a.mean(axis=2, keepdims=True)
    a = a * 0.45 + g * np.array([0.6, 0.66, 0.82]) * 0.55
    a[::4] *= 0.86
    kucuk = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((int(W * olcek), int(H * olcek)), Image.LANCZOS)
    cer = Image.new("RGBA", (kucuk.width + 24, kucuk.height + 24), (236, 232, 222, 255))
    cer.paste(kucuk, (12, 12))
    cer = cer.rotate(aci, Image.BICUBIC, expand=True)
    bg = Image.new("RGBA", (W, H), (8, 10, 18, 255))
    d = ImageDraw.Draw(bg)
    for yy in range(0, H, 6):
        d.line([(0, yy), (W, yy)], fill=(20, 26, 44, 255))
    x = (W - cer.width) // 2
    gol = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gol.paste((0, 0, 0, 200), (x + 14, y0 + 18, x + cer.width + 14, y0 + cer.height + 18))
    bg.alpha_composite(gol.filter(ImageFilter.GaussianBlur(14)))
    bg.alpha_composite(cer, (x, y0))
    d = ImageDraw.Draw(bg)
    d.text((W / 2, y0 + cer.height + 46), "II  DURAKLATILDI", font=fnt(FM, 30), fill=(150, 200, 255, 220), anchor="mm")
    return bg


def kare_secim():
    """Eski grafik donar; Sistem seçim sorar."""
    im = duraklat_penceresi(eski_kare(ESKI_T))
    filigran(im)
    panel(im, 640, "◆  SİSTEM  ◆", [("Bir kereye mahsus seçim hakkı", 40, (235, 245, 255)),
                                     ("Gerçeklik seviyesi yükseltilsin mi?", 38, ALTIN)], MAVI,
          butonlar=["EVET", "HAYIR"], secili=None)
    return im


def kare_gecis(oran=0.55):
    """Yükseltme: yeni dünya yukarıdan aşağı kâğıt kâğıt iner, sınırda ışık çizgisi."""
    eski = eski_kare(ESKI_T)
    yeni = kare_kayra_yeni()
    sy = int(H * oran)
    out = eski.copy()
    out.paste(yeni.crop((0, 0, W, sy)), (0, 0))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    rnd = random.Random(4)
    for _ in range(70):  # kopan kâğıt parçaları
        x, y = rnd.uniform(0, W), sy + rnd.uniform(-40, 160)
        s = rnd.uniform(8, 26)
        a = rnd.uniform(0, 6.28)
        pts = [(x + math.cos(a + k * 2.1) * s * rnd.uniform(0.6, 1.2), y + math.sin(a + k * 2.1) * s) for k in range(3)]
        d.polygon(pts, fill=(240, 236, 226, 230))
    d.rectangle([0, sy - 3, W, sy + 3], fill=(255, 255, 255, 255))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rectangle([0, sy - 18, W, sy + 18], fill=(120, 210, 255, 200))
    out.alpha_composite(glow.filter(ImageFilter.GaussianBlur(16)))
    out.alpha_composite(lay)
    d = ImageDraw.Draw(out)
    d.text((W / 2, sy - 60), "DÜNYA YENİDEN YÜKLENİYOR  %62", font=fnt(FM, 34), fill=(200, 236, 255, 255), anchor="mm",
           stroke_width=3, stroke_fill=(0, 20, 40, 255))
    filigran(out)
    return out


@functools.lru_cache(None)
def kare_secim_arka():
    im = eski_kare(112.0)
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    g = a.mean(axis=2, keepdims=True)
    a = a * 0.35 + g * np.array([0.55, 0.62, 0.8]) * 0.65
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")


@functools.lru_cache(None)
def kare_kayra_yeni(ifade="sok", agiz="o"):
    """Yükseltmeden sonra ilk görüntü: eski yakın çekimle aynı kadrajda yeni Kayra."""
    t = orman_kizil().copy()
    K.ekle(t, goz_isiltisi([(150, 1260, 0.7, 1), (930, 1280, 0.8, 0)], guc=0.7))
    K.yapistir(t, kayra_k(560, 800, 1.45, "dinlen", ifade, agiz, bak=(0.1, -0.2)), (20, 12, 16, 0.5))
    K.ekle(t, kul_parcacik(4))
    im = son_islem(t, 2)
    filigran(im)
    hud(im, 50, 50, 2, "23:11:26")
    return im


@functools.lru_cache(None)
def kare_orman_bos():
    t = orman_kizil().copy()
    K.ekle(t, kul_parcacik())
    return son_islem(t, 2)


def kare_suru():
    """Ormanda sürü çevreler: Kayra korkuyla geri çekilir, Sistem: düşman 12."""
    t = orman_kizil().copy()
    K.ekle(t, goz_isiltisi([(110, 1210, 0.8, 1), (250, 1290, 1.0, -1), (880, 1230, 0.9, 1), (1000, 1300, 1.0, 0),
                            (560, 1200, 0.6, 0), (700, 1250, 0.7, 1), (400, 1240, 0.7, -1)]))
    K.yapistir(t, kurt_k(170, 1430, 0.75, "sinsi", ters=True, karanlik=0.25), (8, 4, 8, 0.4))
    K.yapistir(t, kurt_k(930, 1440, 0.8, "sinsi", karanlik=0.25), (8, 4, 8, 0.4))
    K.yapistir(t, kayra_k(560, 1030, 0.92, "sok", "korku", "titrek", bak=(0.5, 0.1)), (16, 10, 14, 0.5))
    K.ustune(t, _sis_bandi(1560, 1960, 0.3, (130, 30, 36), 88))
    K.ustune(t, on_cimen())
    K.ekle(t, kul_parcacik(5))
    im = son_islem(t, 3)
    filigran(im)
    hud(im, 50, 50, 2, "23:10:58")
    panel(im, 600, "⚠  UYARI  ⚠", [("Düşman sayısı: 12", 52, (255, 236, 236))], KIRMIZI)
    return im


def kare_kesik():
    """Paslı Kılıç: kritik vuruş, 11 hasar."""
    t = orman_kizil().copy()
    K.ekle(t, goz_isiltisi([(120, 1230, 0.7, 1), (960, 1250, 0.8, 0)]))
    kk = kayra_k(700, 900, 0.95, "kilic", "kararli", "bagir", bak=(-0.8, 0.1), ter=False)
    k2 = kurt_k(-90, 1270, 1.12, "atil", ters=True)
    # savrulma izi (beyaz yay)
    def iz(c):
        c.set_line_cap(K.cairo.LINE_CAP_ROUND)
        for i in range(10):
            a0 = -0.35 + i * 0.006
            c.new_path()
            c.arc(542, 1111, 430 - i * 5, math.radians(150) + a0, math.radians(238) + a0)
            c.set_source_rgba(1, 1, 1, 0.08 + 0.05 * i)
            c.set_line_width(26 - i * 2)
            c.stroke()
    izk = K.ciz(iz)
    K.yapistir(t, k2, (14, 10, 12, 0.5))
    K.yapistir(t, kk, (16, 10, 14, 0.5))
    K.ustune(t, izk)
    K.ekle(t, K.isilti(230, 1190, 240, (255, 230, 180), 0.7, us=2.5))
    K.ustune(t, on_cimen())
    K.ekle(t, kul_parcacik(7, 60, (255, 160, 90)))
    im = son_islem(t, 4)
    filigran(im)
    hud(im, 50, 50, 2, "23:10:43")
    panel(im, 560, "◆  SİSTEM  ◆", [("Kritik vuruş. 11 hasar.", 44, (235, 245, 255))], MAVI)
    hasar_sayisi(im, 250, 840, "11", ust="KRİTİK!")
    return im


# ------------------------------------------------------------------ dere
@functools.lru_cache(None)
def dere_bg():
    ay = (800, 640)
    t = K.bos()
    t[..., 3] = 1

    def gok(c):
        g = K.cairo.LinearGradient(0, 0, 0, 1100)
        g.add_color_stop_rgb(0, *K.rgb((10, 3, 8))[:3])
        g.add_color_stop_rgb(1, *K.rgb((84, 20, 28))[:3])
        c.rectangle(0, 0, W, H)
        c.set_source(g)
        c.fill()
    K.ustune(t, K.doku(K.ciz(gok), 5, 0.5))
    K.ekle(t, K.isilti(*ay, 700, (150, 26, 20), 0.9, us=1.4))
    K.ekle(t, K.isilti(*ay, 260, (255, 100, 70), 0.5, us=2.0))

    def ayf(c):
        daire(c, *ay, 150)
        c.set_source_rgba(*K.rgb((226, 60, 48)))
        c.fill()
    ak = K.ciz(ayf)
    K.cel(ak, (-0.6, -0.8), 50, (0.7, 0.6, 0.6))
    K.ustune(t, K.doku(ak, 6))
    # karşı kıyı ağaçları
    def kiyi(c):
        rnd = random.Random(31)
        for j in range(12):
            x = -40 + j * 100 + rnd.uniform(-20, 20)
            _cam(c, x, 1080, rnd.uniform(260, 420), rnd.uniform(90, 140), (34, 10, 16), 500 + j)
        c.rectangle(-10, 1060, W + 20, 120)
        c.set_source_rgba(*K.rgb((34, 10, 16)))
        c.fill()
    kk = K.ciz(kiyi)
    K.kenar_isigi(kk, (0, -1), 3, (255, 90, 70), 0.7)
    K.atmosfer(kk, (110, 26, 30), 0.35)
    K.yapistir(t, K.doku(kk, 32), (0, -6, 8, 0.3))
    # kaya (Kızıl Diş burada durur)
    def kaya(c):
        egri(c, [(560, 1180), (600, 1010), (700, 950), (860, 940), (980, 990), (1100, 1000), (1100, 1200)])
        c.set_source_rgba(*K.rgb((44, 30, 36)))
        c.fill()
        cizgi(c, [(700, 990), (760, 1060), (740, 1140)], (24, 14, 18), 4, 0.9)
    rk = K.ciz(kaya)
    K.cel(rk, K.norm((-0.3, -1)), 40, (0.6, 0.55, 0.6))
    K.kenar_isigi(rk, K.norm((-0.3, -1)), 4, (255, 110, 90), 1.0)
    K.yapistir(t, K.doku(rk, 33), (12, 8, 10, 0.4))
    return t


def su_katmani(y0=1060):
    def f(c):
        g = K.cairo.LinearGradient(0, y0, 0, H)
        g.add_color_stop_rgba(0, *K.rgb((60, 16, 24))[:3], 0.82)
        g.add_color_stop_rgba(1, *K.rgb((14, 4, 8))[:3], 0.96)
        egri(c, [(-20, y0), (300, y0 + 6), (700, y0 - 4), (1100, y0 + 4), (1100, H + 20), (-20, H + 20)])
        c.set_source(g)
        c.fill()
        rnd = random.Random(8)
        for _ in range(70):  # dalgacıklar + ay yansıması
            y = rnd.uniform(y0 + 10, H)
            ww = rnd.uniform(30, 160) * (0.4 + (y - y0) / 900)
            x = rnd.gauss(800, 90) if rnd.random() < 0.5 else rnd.uniform(0, W)
            yak = abs(x - 800) < 160
            c.new_path()
            c.move_to(x - ww / 2, y)
            c.curve_to(x - ww / 4, y - 4, x + ww / 4, y + 4, x + ww / 2, y)
            c.set_source_rgba(*K.rgb((255, 110, 80) if yak else (150, 60, 66), 0.75 if yak else 0.35))
            c.set_line_width(rnd.uniform(2, 5))
            c.stroke()
    return K.doku(K.ciz(f), 70, 0.4)


def kokler():
    def f(c):
        c.set_source_rgba(*K.rgb((26, 14, 16)))
        for (x0, y0, a, L, w) in [(-40, 1170, 0.2, 430, 60), (-40, 1250, 0.05, 380, 46), (-40, 1060, 0.7, 170, 40),
                                  (-40, 960, 0.4, 120, 30), (560, 1140, 2.6, 160, 22)]:
            pts = [(x0 + math.cos(a) * L * t + math.sin(t * 5) * 14, y0 + math.sin(a) * L * t) for t in (0, 0.35, 0.7, 1)]
            egri(c, boru(pts, [w, w * 0.8, w * 0.5, 4]))
            c.fill()
    k = K.ciz(f)
    K.kenar_isigi(k, K.norm((0.6, -1)), 3, (255, 100, 80), 0.8)
    return K.doku(k, 71)


def kare_kizildis():
    t = dere_bg().copy()
    # Kızıl Diş kayanın üstünde, uluyarak/bakarak
    kd = kurt_k(860, 920, 1.0, "dur", ters=False, yara=True)
    K.yapistir(t, kd, (10, 8, 10, 0.4))
    gx, gy = kurt.goz_konumu(860, 920, 1.0, "dur")
    K.ekle(t, goz_isiltisi([(gx + 15, gy, 0.5, 0)], r=8, guc=0.8))
    K.ekle(t, goz_isiltisi([(380, 1000, 0.6, 1), (480, 1030, 0.6, -1)], guc=0.6))
    # Kayra suda, köklerin arkasında
    kk = kayra_k(330, 990, 0.82, "sok", "korku", "titrek", bak=(0.7, -0.2))
    K.yapistir(t, kk, (10, 6, 8, 0.45))
    K.ustune(t, su_katmani(1090))
    K.yapistir(t, kokler(), (10, 6, 10, 0.5))
    K.ekle(t, kul_parcacik(11, 30))
    im = son_islem(t, 5)
    filigran(im)
    hud(im, 50, 50, 2, "23:10:31")
    panel(im, 576, "⚠  SÜRÜ LİDERİ  ⚠", [("Kızıl Diş", 56, (255, 210, 200)), ("Seviye 9", 40, (255, 150, 140))], KIRMIZI)
    altyazi(im, "Dokuz mu...?")
    return im


@functools.lru_cache(None)
def kolye_bg():
    t = dere_bg().copy()
    t = ndimage.gaussian_filter(t, (10, 10, 0))  # alan derinliği
    K.ustune(t, ndimage.gaussian_filter(su_katmani(1000), (6, 6, 0)))
    return t


@functools.lru_cache(None)
def kolye_el():
    def el(c):
        # önkol + bandaj
        on = boru([(300, 2000), (380, 1700), (450, 1430)], [150, 136, 118])
        egri(c, on)
        doldur(c, kayra.SKIN, K.OUT, 3)
        c.save()
        egri(c, on)
        c.clip()
        for k in range(5):
            y = 1500 + k * 70
            kavisli(c, [(200, y), (640, y - 70), (640, y - 30), (200, y + 40)], 0.02)
            doldur(c, kayra.BANDAGE, K.OUT, 1.6, 1.0, 0.5)
        c.restore()
        # avuç (yukarı açık, hafif kıvrık)
        avuc = [(400, 1420), (420, 1310), (500, 1250), (620, 1236), (700, 1262), (712, 1330), (650, 1400), (520, 1446)]
        egri(c, avuc)
        doldur(c, kayra.SKIN, K.OUT, 3)
        # parmaklar: taban -> orta boğum -> uç (inceliyor, uçlar yuvarlak)
        for (bx, by), (mx, my), (ex, ey), g in [((560, 1250), (600, 1160), (650, 1110), 44),
                                                ((620, 1252), (680, 1170), (740, 1136), 42),
                                                ((672, 1272), (746, 1214), (800, 1196), 38),
                                                ((700, 1316), (766, 1290), (812, 1284), 32)]:
            egri(c, boru([(bx, by), (mx, my), (ex, ey)], [g, g * 0.9, g * 0.78]))
            doldur(c, kayra.SKIN, K.OUT, 2.6)
            cizgi(c, [((bx + mx) / 2 + 8, (by + my) / 2 + 4), ((bx + mx) / 2 + 18, (by + my) / 2 + 10)], kayra.SKIN_D, 2.2, 0.8, False)
        # başparmak
        egri(c, boru([(440, 1330), (440, 1240), (480, 1180)], [54, 46, 38]))
        doldur(c, kayra.SKIN, K.OUT, 2.6)
        cizgi(c, [(470, 1380), (560, 1350), (650, 1360)], kayra.SKIN_D, 4, 0.7)
        # kolye zinciri + madalyon
        c.set_dash([10, 6])
        cizgi(c, [(560, 1330), (600, 1240), (640, 1150), (700, 1060), (690, 960)], (190, 186, 196), 6, 1.0)
        cizgi(c, [(560, 1330), (520, 1270), (500, 1200)], (190, 186, 196), 6, 1.0)
        c.set_dash([])
        daire(c, 560, 1330, 64)
        doldur(c, (188, 180, 196), (30, 24, 30), 4)
        daire(c, 560, 1330, 48)
        doldur(c, (150, 140, 160), (30, 24, 30), 2.5)
        c.select_font_face("DejaVu Serif", K.cairo.FONT_SLANT_NORMAL, K.cairo.FONT_WEIGHT_BOLD)
        c.set_font_size(64)
        e = c.text_extents("U")
        c.move_to(560 - e.width / 2 - e.x_bearing, 1330 + e.height / 2)
        c.text_path("U")
        c.set_source_rgba(*K.rgb((60, 50, 64)))
        c.fill()
        # su damlaları
        for x, y in [(620, 1410), (470, 1440), (700, 1380), (760, 1300)]:
            egri(c, [(x, y), (x + 8, y + 20), (x, y + 28), (x - 8, y + 20)])
            doldur(c, (230, 150, 150), None, a=0.8)
    k = K.ciz(el)
    L = K.norm((0.4, -1))
    K.cel(k, L, 40, (0.8, 0.64, 0.64))
    K.tonla(k, (214, 170, 176))
    K.kenar_isigi(k, L, 4, (255, 130, 110), 0.9)
    K.doku(k, 80, 0.6)
    return k


def kare_kolye():
    """Yakın çekim: Kayra'nın eli sudan kolyeyi çıkarır."""
    t = kolye_bg().copy()
    k = kolye_el()
    K.yapistir(t, k, (16, 10, 16, 0.5))
    K.ekle(t, K.isilti(560, 1330, 200, (160, 210, 255), 0.35, us=2))
    K.ekle(t, kul_parcacik(12, 26, (255, 150, 120)))
    im = son_islem(t, 6)
    filigran(im)
    hud(im, 50, 50, 2, "23:10:16")
    panel(im, 650, "◆  EŞYA BULUNDU  ◆", [("Umay'ın Kolyesi", 50, ALTIN), ("Sahibi: Kayra", 42, (235, 245, 255))], ALTIN)
    return im


KARELER = {
    "01_kanca_1.5sn": kare_kanca,
    "02_secim_18sn": kare_secim,
    "03_gecis_33sn": kare_gecis,
    "03b_yeni_kayra_38sn": lambda: kare_kayra_yeni().copy(),
    "04_suru_46sn": kare_suru,
    "05_kesik_62sn": kare_kesik,
    "06_kizildis_75sn": kare_kizildis,
    "07_kolye_90sn": kare_kolye,
}

if __name__ == "__main__":
    if sys.argv[1] == "kareler":
        out = sys.argv[2]
        os.makedirs(out, exist_ok=True)
        sec = sys.argv[3:] or list(KARELER)
        for ad in sec:
            KARELER[ad]().convert("RGB").save(os.path.join(out, ad + ".png"))
            print("ok", ad, flush=True)
