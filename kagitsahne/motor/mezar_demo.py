"""Kalite önizleme: Bölüm 1 'mezar taşı' anı, yeni motorla tek kare.

python3 mezar_demo.py cikti.png
"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kagit as K
from kagit import egri, kavisli, boru, doldur, cizgi, daire, elips
import kayra

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AY = (250, 590)
AY_R = 92
FENER = (962, 906)
KAYRA_POS = (704, 756)


def yon(frm, to):
    return K.norm((to[0] - frm[0], to[1] - frm[1]))


# ---------------------------------------------------------------- arka plan
def gok():
    def f(c):
        g = K.cairo.LinearGradient(0, 0, 0, 1150)
        g.add_color_stop_rgb(0, *K.rgb((6, 9, 26))[:3])
        g.add_color_stop_rgb(0.55, *K.rgb((18, 28, 58))[:3])
        g.add_color_stop_rgb(1, *K.rgb((40, 58, 92))[:3])
        c.rectangle(0, 0, K.W, K.H)
        c.set_source(g)
        c.fill()
        rnd = random.Random(3)
        for _ in range(260):
            x, y = rnd.uniform(0, K.W), rnd.uniform(0, 1100)
            r = rnd.choice([0.8, 1.0, 1.2, 1.6, 2.2])
            a = rnd.uniform(0.35, 0.95) * (1 - y / 1500)
            daire(c, x, y, r)
            c.set_source_rgba(0.88, 0.9, 1.0, a)
            c.fill()
        for _ in range(9):  # dört köşeli parıltılar
            x, y = rnd.uniform(40, K.W - 40), rnd.uniform(380, 900)
            r = rnd.uniform(5, 9)
            kavisli(c, [(x, y - r), (x + r * 0.22, y), (x, y + r), (x - r * 0.22, y)], -0.15)
            c.set_source_rgba(0.92, 0.94, 1.0, 0.85)
            c.fill()
            kavisli(c, [(x - r, y), (x, y + r * 0.22), (x + r, y), (x, y - r * 0.22)], -0.15)
            c.fill()
    k = K.ciz(f)
    return K.doku(k, 1, 0.5)


def ay():
    def f(c):
        daire(c, *AY, AY_R)
        c.set_source_rgba(*K.rgb((248, 242, 216)))
        c.fill()
        rnd = random.Random(5)
        for _ in range(7):
            a, d = rnd.uniform(0, 6.28), rnd.uniform(0, AY_R * 0.7)
            r = rnd.uniform(8, 22)
            elips(c, AY[0] + math.cos(a) * d, AY[1] + math.sin(a) * d, r, r * 0.85)
            c.set_source_rgba(*K.rgb((226, 218, 190), 0.8))
            c.fill()
    k = K.ciz(f)
    K.doku(k, 2, 0.8)
    return k


def bulutlar():
    def f(c):
        for (x0, y0, w, r, s) in [(-80, 700, 520, 34, 1), (640, 500, 480, 26, 2), (20, 846, 300, 22, 3)]:
            rnd = random.Random(s)
            x = x0
            while x < x0 + w:
                t = (x - x0) / w
                rr = r * (0.6 + 0.9 * math.sin(t * math.pi)) * rnd.uniform(0.8, 1.2)
                daire(c, x, y0 - rr * 0.35, rr)
                x += rr * rnd.uniform(0.9, 1.3)
            c.rectangle(x0, y0 - 6, w, 22)
            c.set_source_rgba(*K.rgb((30, 42, 76)))
            c.fill()
    k = K.ciz(f)
    K.cel(k, (0, -1), 12, (0.78, 0.8, 0.9))
    K.kenar_isigi(k, (-0.3, -1), 4, (200, 214, 245), 1.0)
    return K.doku(k, 3)


def tepeler():
    out = []
    for i, (yb, amp, col, sis, tohum) in enumerate([(1060, 50, (40, 56, 86), 0.45, 11), (1112, 36, (28, 40, 60), 0.25, 12)]):
        def f(c, yb=yb, amp=amp, col=col, tohum=tohum, i=i):
            rnd = random.Random(tohum)
            pts = [(-20, 1300)]
            for j in range(13):
                x = -20 + j * 95
                pts.append((x, yb - amp * (0.5 + 0.5 * math.sin(j * 0.9 + tohum)) - rnd.uniform(0, 14)))
            pts += [(1120, yb), (1120, 1300)]
            egri(c, pts)
            c.set_source_rgba(*K.rgb(col))
            c.fill()
            # uzak çam siluetleri
            for _ in range(26 if i == 0 else 16):
                x = rnd.uniform(0, K.W)
                y = yb - amp * 0.3 + rnd.uniform(-10, 20)
                hh = rnd.uniform(26, 54) * (1 + i * 0.5)
                c.move_to(x, y - hh)
                c.line_to(x + hh * 0.24, y)
                c.line_to(x - hh * 0.24, y)
                c.close_path()
                c.set_source_rgba(*K.rgb(col))
                c.fill()
            if i == 0:  # uzakta kasaba ışıkları (sağ tepe)
                for _ in range(14):
                    x, y = rnd.uniform(880, 1060), rnd.uniform(yb - 52, yb - 24)
                    c.rectangle(x, y, 4, 5)
                    c.set_source_rgba(1.0, 0.78, 0.45, 0.9)
                    c.fill()
        k = K.ciz(f)
        K.kenar_isigi(k, (-0.4, -1), 3, (150, 170, 220), 0.6)
        K.atmosfer(k, (54, 72, 108), sis)
        out.append(K.doku(k, 20 + i))
    return out


def _dal(c, x, y, ang, L, w, d, rnd):
    x2, y2 = x + math.cos(ang) * L, y + math.sin(ang) * L
    mx = (x + x2) / 2 + rnd.uniform(-L, L) * 0.12
    my = (y + y2) / 2 + rnd.uniform(-L, L) * 0.12
    egri(c, boru([(x, y), (mx, my), (x2, y2)], [w, w * 0.8, w * 0.62]))
    c.fill()
    if d == 0 or w < 3:
        return
    for s in (-1, 1):
        if rnd.random() < 0.88:
            _dal(c, x2, y2, ang + s * rnd.uniform(0.28, 0.7), L * rnd.uniform(0.62, 0.8), w * 0.62, d - 1, rnd)


def agac():
    def f(c):
        rnd = random.Random(8)
        c.set_source_rgba(*K.rgb((16, 18, 32)))
        # gövde + kökler
        egri(c, boru([(150, 1240), (170, 1080), (148, 940), (176, 820)], [92, 64, 52, 42]))
        c.fill()
        for dx in (-70, 60, 110):
            egri(c, boru([(150, 1200), (150 + dx * 0.6, 1228), (150 + dx, 1250)], [34, 22, 8]))
            c.fill()
        _dal(c, 176, 830, -1.1, 210, 38, 5, rnd)
        _dal(c, 168, 900, -2.4, 150, 26, 4, rnd)
        _dal(c, 172, 860, -0.45, 180, 24, 4, rnd)
    k = K.ciz(f)
    K.kenar_isigi(k, yon((170, 900), AY), 3, (170, 190, 240), 0.9)
    K.atmosfer(k, (40, 56, 90), 0.2)
    return K.doku(k, 30)


def zemin():
    def f(c):
        g = K.cairo.LinearGradient(0, 1080, 0, K.H)
        g.add_color_stop_rgb(0, *K.rgb((36, 52, 62))[:3])
        g.add_color_stop_rgb(0.35, *K.rgb((24, 36, 40))[:3])
        g.add_color_stop_rgb(1, *K.rgb((12, 18, 20))[:3])
        egri(c, [(-30, 1130), (300, 1112), (700, 1122), (1110, 1104), (1110, 1950), (-30, 1950)])
        c.set_source(g)
        c.fill()
        # patika
        g2 = K.cairo.LinearGradient(0, 1130, 0, K.H)
        g2.add_color_stop_rgb(0, *K.rgb((64, 64, 70))[:3])
        g2.add_color_stop_rgb(1, *K.rgb((70, 56, 50))[:3])
        egri(c, [(726, 1128), (790, 1130), (870, 1300), (1060, 1700), (1120, 1960), (330, 1960), (520, 1600), (660, 1320)])
        c.set_source(g2)
        c.fill()
        rnd = random.Random(14)
        for _ in range(90):  # patika taşları
            y = rnd.uniform(1180, 1900)
            t = (y - 1130) / 800
            x = rnd.uniform(700 - 280 * t, 800 + 230 * t)
            r = 3 + 14 * t * rnd.uniform(0.5, 1)
            elips(c, x, y, r, r * 0.55)
            c.set_source_rgba(*K.rgb((88, 80, 82), 0.8))
            c.fill()
    k = K.ciz(f)
    return K.doku(k, 40)


def uzak_mezarlar():
    def f(c):
        rnd = random.Random(21)
        # demir çit
        for i in range(30):
            x = 420 + i * 22
            if 660 < x < 840:
                continue
            c.rectangle(x - 2, 1078, 4, 66)
            kavisli(c, [(x, 1066), (x + 6, 1080), (x - 6, 1080)], 0)
        c.rectangle(420, 1092, 660, 4)
        c.rectangle(420, 1124, 660, 4)
        c.set_source_rgba(*K.rgb((20, 24, 36)))
        c.fill()
        for x, y, s, tip in [(470, 1168, 0.8, 0), (560, 1150, 0.6, 1), (900, 1160, 0.75, 0), (980, 1186, 0.9, 1),
                             (1050, 1150, 0.6, 0), (640, 1178, 0.7, 0), (850, 1205, 0.85, 1)]:
            if tip == 0:
                egri(c, [(x - 30 * s, y), (x - 30 * s, y - 52 * s), (x, y - 80 * s), (x + 30 * s, y - 52 * s), (x + 30 * s, y)])
            else:
                c.rectangle(x - 7 * s, y - 92 * s, 14 * s, 92 * s)
                c.rectangle(x - 30 * s, y - 70 * s, 60 * s, 13 * s)
            c.set_source_rgba(*K.rgb((62, 70, 90)))
            c.fill()
    k = K.ciz(f)
    K.cel(k, (-0.7, -0.7), 8, (0.7, 0.7, 0.8))
    K.kenar_isigi(k, (-0.7, -0.7), 3, (170, 190, 240), 0.8)
    K.atmosfer(k, (60, 80, 116), 0.3)
    return K.doku(k, 50)


def sis(y0, y1, a, tohum):
    def f(c):
        rnd = random.Random(tohum)
        ust = [(x, y0 + rnd.uniform(-18, 18)) for x in range(-40, 1161, 120)]
        egri(c, [(-40, y1)] + ust + [(1160, y1)])
        g = K.cairo.LinearGradient(0, y0 - 20, 0, y1)
        g.add_color_stop_rgba(0, *K.rgb((140, 160, 200))[:3], a)
        g.add_color_stop_rgba(0.5, *K.rgb((120, 142, 186))[:3], a * 0.75)
        g.add_color_stop_rgba(1, *K.rgb((110, 130, 170))[:3], 0)
        c.set_source(g)
        c.fill()
    k = K.ciz(f)
    return K.doku(k, tohum, 0.6)


def fener_direk():
    def f(c):
        wood = (44, 34, 30)
        egri(c, boru([(1030, 1560), (1024, 1200), (1030, 840)], [30, 26, 24]))
        doldur(c, wood, (14, 10, 10), 2)
        egri(c, boru([(1030, 846), (990, 830), (962, 836)], [14, 12, 10]), )
        doldur(c, wood, (14, 10, 10), 2)
        x, y = FENER
        c.rectangle(x - 2, 836, 4, 30)
        c.set_source_rgba(0.1, 0.08, 0.08, 1)
        c.fill()
        # fener gövdesi
        kavisli(c, [(x - 30, 872), (x + 30, 872), (x + 24, 946), (x - 24, 946)], 0.04)
        doldur(c, (255, 196, 110), (24, 18, 16), 3)
        for dx in (-12, 12):
            c.rectangle(x + dx - 2, 874, 4, 70)
            c.set_source_rgba(0.1, 0.08, 0.08, 1)
            c.fill()
        kavisli(c, [(x - 38, 874), (x, 850), (x + 38, 874)], 0.1)
        doldur(c, (36, 28, 26), (14, 10, 10), 2)
        c.rectangle(x - 28, 944, 56, 10)
        doldur(c, (36, 28, 26), (14, 10, 10), 2)
    k = K.ciz(f)
    K.kenar_isigi(k, (-1, -0.3), 3, (150, 170, 230), 0.6)
    return K.doku(k, 60)


def mezar():
    cx, top, base = 252, 846, 1258

    def f(c):
        # toprak tümsek
        egri(c, [(40, 1300), (120, 1236), (260, 1222), (400, 1240), (470, 1302), (260, 1322)])
        doldur(c, (54, 44, 42), None)
        # taş
        egri(c, [(cx - 165, base), (cx - 168, 1000), (cx - 150, 910), (cx - 90, 862), (cx, top),
                 (cx + 90, 862), (cx + 150, 910), (cx + 168, 1000), (cx + 165, base)])
        doldur(c, (120, 126, 142), (30, 30, 40), 2.6)
        # kırık köşe parçası
        kavisli(c, [(cx + 118, 880), (cx + 152, 912), (cx + 138, 930), (cx + 112, 904)], 0.05)
        doldur(c, (96, 102, 118), (30, 30, 40), 1.6)
        cizgi(c, [(cx + 40, 868), (cx + 22, 920), (cx + 48, 956), (cx + 30, 1000)], (40, 42, 54), 2.6, 0.9, False)
        # yosun
        for (x, y, r) in [(cx - 150, 1236, 30), (cx - 120, 1250, 24), (cx + 150, 1244, 22), (cx - 164, 1180, 16)]:
            kavisli(c, [(x - r, y + 10), (x - r * 0.6, y - r * 0.7), (x, y - r), (x + r * 0.7, y - r * 0.5), (x + r, y + 10)], 0.15)
            c.set_source_rgba(*K.rgb((52, 74, 58)))
            c.fill()
        # kuru çiçekler
        rnd = random.Random(4)
        for i in range(5):
            x0 = cx - 70 + i * 34
            x1, y1 = x0 + rnd.uniform(-22, 22), 1210 - rnd.uniform(20, 60)
            cizgi(c, [(x0, 1266), ((x0 + x1) / 2, 1240), (x1, y1)], (60, 70, 50), 3, 1.0)
            for a in range(5):
                ang = a * 1.256 + i
                elips(c, x1 + math.cos(ang) * 7, y1 + math.sin(ang) * 7, 6, 4, ang)
                c.set_source_rgba(*K.rgb((128, 64, 84) if i % 2 else (150, 120, 70)))
                c.fill()
    k = K.ciz(f)
    L = yon((cx, 1050), AY)
    K.cel(k, L, 34, (0.62, 0.64, 0.78))
    K.tonla(k, (170, 184, 222))
    K.kenar_isigi(k, L, 4, (220, 232, 255), 1.0)
    K.doku(k, 70, 1.2)
    return k


def mezar_yazi():
    """Oyulmuş yazı + hafif soğuk büyü ışıltısı (Sistem rengi)."""
    cx = 252

    def yazi(c, renk, dy, a=1.0):
        c.select_font_face("DejaVu Serif", K.cairo.FONT_SLANT_NORMAL, K.cairo.FONT_WEIGHT_BOLD)
        for txt, size, y in [("KAYRA", 74, 1010), ("Sv. 87", 52, 1092)]:
            c.set_font_size(size)
            e = c.text_extents(txt)
            c.move_to(cx - e.width / 2 - e.x_bearing, y + dy)
            c.text_path(txt)
        c.set_source_rgba(*K.rgb(renk, a))
        c.fill()
        c.new_path()
        c.move_to(cx - 110, 1124 + dy)
        c.line_to(cx + 110, 1124 + dy)
        c.set_line_width(3)
        c.set_source_rgba(*K.rgb(renk, a))
        c.stroke()

    alt = K.ciz(lambda c: yazi(c, (178, 186, 204), 2.5))
    ust = K.ciz(lambda c: yazi(c, (30, 32, 44), 0))
    pari = K.ciz(lambda c: yazi(c, (120, 210, 255), 0))
    pari = ndimage.gaussian_filter(pari, (7, 7, 0)) * 0.9
    return [alt, ust, pari]


def on_cimen():
    def f(c):
        rnd = random.Random(9)
        for (x0, x1, yb, n) in [(-20, 360, 1930, 34), (820, 1100, 1930, 26)]:
            for _ in range(n):
                x = rnd.uniform(x0, x1)
                h = rnd.uniform(120, 300)
                lean = rnd.uniform(-60, 60)
                w = rnd.uniform(12, 22)
                kavisli(c, [(x - w, yb), (x + lean, yb - h), (x + w, yb)], [0.1, -0.1, 0])
                c.set_source_rgba(*K.rgb((10, 16, 18)))
                c.fill()
    k = K.ciz(f)
    k = ndimage.gaussian_filter(k, (2.5, 2.5, 0))
    K.kenar_isigi(k, (-0.6, -0.8), 3, (110, 130, 180), 0.5)
    return k


def parcaciklar():
    rnd = random.Random(17)
    k = K.bos()

    def f(c):
        for _ in range(34):
            x, y = rnd.gauss(300, 190), rnd.gauss(1020, 230)
            r = rnd.uniform(1.6, 3.6)
            daire(c, x, y, r)
            c.set_source_rgba(0.75, 0.9, 1.0, rnd.uniform(0.5, 1))
            c.fill()
    p = K.ciz(f)
    g = ndimage.gaussian_filter(p, (6, 6, 0)) * 2.2
    k[..., :3] = p[..., :3] + g[..., :3]
    return k


# ----------------------------------------------------------------- karakter
CEL = {'bas': (0.84, 0.7, 0.68), 'boyun': (0.84, 0.7, 0.68), 'sac': (0.55, 0.58, 0.72),
       'govde': (0.72, 0.68, 0.74), 'on_kol': (0.8, 0.7, 0.7), 'arka_kol': (0.66, 0.62, 0.7),
       'bacak': (0.62, 0.62, 0.74)}


def karakter():
    L = yon(KAYRA_POS, AY)
    L2 = yon(KAYRA_POS, FENER)
    ch = K.bos()
    for ad, k, g in kayra.kayra_parcalar(*KAYRA_POS, 1.06, "sok", bak=(-0.75, 0.45)):
        if g >= 0:
            K.cel(k, L, 30 if ad == 'bas' else 24, CEL[ad])
            ten = ad in ('bas', 'boyun', 'on_kol', 'arka_kol')
            K.tonla(k, (206, 202, 228) if ten else ((150, 156, 196) if ad == 'bacak' else (190, 190, 218)))
            K.kenar_isigi(k, L, 3, (214, 230, 255), 0.75, 2.0)
            K.kenar_isigi(k, L2, 3, (255, 160, 76), 0.55, 3.0)
        else:
            K.tonla(k, (214, 214, 236))
        K.doku(k, abs(hash(ad)) % 999, 0.5 if ad in ('bas', 'boyun', 'yuz') else 1.0)
        K.yapistir(ch, k, (7, 4, 4, 0.45) if g > 0 else None)
    return ch


# ----------------------------------------------------------------- arayüz
def _font(cands, size):
    for f in cands:
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def arayuz(im, metin):
    wm = Image.open(os.path.join(KOK, "kayra", "assets", "watermark.png")).convert("RGBA")
    a = wm.split()[3].point(lambda v: int(v * 0.8))
    wm.putalpha(a)
    im.paste(wm, (65, 282), wm)
    d = ImageDraw.Draw(im)
    f = _font(["/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf",
               "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"], 50)
    w = d.textlength(metin, font=f)
    x, y = (K.W - w) / 2, 1150 - 30
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((x + 3, y + 4), metin, font=f, fill=(0, 0, 0, 170))
    from PIL import ImageFilter
    sh = sh.filter(ImageFilter.GaussianBlur(4))
    im.paste(sh, (0, 0), sh)
    d.text((x, y), metin, font=f, fill=(255, 255, 255), stroke_width=4, stroke_fill=(20, 16, 22))
    return im


# -------------------------------------------------------------------- kare
def kare(cikti):
    t = K.bos()
    t[..., 3] = 1
    K.ustune(t, gok())
    K.ekle(t, K.isilti(*AY, 640, (70, 96, 160), 0.6, us=1.6))
    K.ekle(t, K.isilti(*AY, 240, (200, 210, 240), 0.35, us=2.0))
    K.ustune(t, ay())
    K.yapistir(t, bulutlar(), (0, 10, 10, 0.35))
    for k in tepeler():
        K.yapistir(t, k, (0, -6, 8, 0.3))
    K.yapistir(t, agac(), (12, 8, 10, 0.35))
    K.yapistir(t, zemin(), (0, -8, 10, 0.4))
    K.yapistir(t, uzak_mezarlar(), (8, 5, 6, 0.4))
    K.ustune(t, sis(1080, 1240, 0.38, 81))
    K.yapistir(t, fener_direk(), (10, 6, 8, 0.4))
    K.ekle(t, K.isilti(*FENER, 420, (255, 150, 60), 0.5, us=1.8))
    K.ekle(t, K.isilti(FENER[0], 1260, 260, (255, 140, 60), 0.18, us=1.5))
    alt, ust, pari = mezar_yazi()
    tas = mezar()
    K.yapistir(t, tas, (16, 10, 12, 0.5))
    K.ustune(t, alt * 0.55)
    K.ustune(t, ust * 0.92)
    K.ekle(t, pari * 0.28)
    K.ustune(t, sis(1236, 1420, 0.22, 82))
    K.yapistir(t, karakter(), (18, 10, 14, 0.5))
    K.ustune(t, sis(1500, 1960, 0.3, 83))
    K.ekle(t, parcaciklar())
    K.ustune(t, on_cimen())
    K.bloom(t, 0.7, 16, 0.5)
    K.renk_tonu(t, (0.9, 1.0, 1.1), (1.08, 1.0, 0.9), 1.05)
    K.vinyet(t, 0.5)
    K.gren(t, 0.014)
    im = Image.fromarray(K.bitir(t)).convert("RGBA")
    im = arayuz(im, "Bu bir... mezar taşı.")
    im.convert("RGB").save(cikti)


if __name__ == "__main__":
    kare(sys.argv[1] if len(sys.argv) > 1 else "mezar_demo.png")
