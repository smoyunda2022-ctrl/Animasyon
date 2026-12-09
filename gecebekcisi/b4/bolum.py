"""Gece Bekçisi – Bölüm 4 "Penceredeki Çocuk".

python3 bolum.py ses | still t.. | render  -> render/GECE_BEKCISI_B4.mp4
B1, B2, B3 yardımcılarını kullanır.
"""
import functools
import importlib.util
import json
import math
import os
import sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import ortak as O  # noqa: E402
from ortak import M, W, H, hx, dol, kont, elips, yuv, koyu, ease, ramp, kisi  # noqa: E402,F401

sys.path.insert(0, O.TD)
import sesmotor as S  # noqa: E402


def _yukle(ad, yol):
    sp = importlib.util.spec_from_file_location(ad, yol)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


B = _yukle("b1bolum_b4", os.path.join(HERE, "..", "b1", "bolum.py"))
B2 = _yukle("b2bolum_b4", os.path.join(HERE, "..", "b2", "bolum.py"))
B3 = _yukle("b3bolum_b4", os.path.join(HERE, "..", "b3", "bolum.py"))

FPS = M.FPS
SR = S.SR
VP = os.path.join(HERE, "voices_p")
AF = dict(B3.AF)
AF["kiz_cam"] = ("highpass=f=160,lowpass=f=5200,acompressor=threshold=-22dB:ratio=3:attack=4:release=80,"
                 "aecho=0.8:0.5:35|80:0.2|0.1")
AF["kiz_kotu"] = (f"asetrate={int(SR * 0.88)},aresample={SR},atempo=1.136,highpass=f=90,lowpass=f=6000,"
                  "acompressor=threshold=-24dB:ratio=3,aecho=0.8:0.6:60|140:0.3|0.18,volume=1.2")

M.KARAKTER["kiz"] = dict(ten="#ecd3c0", sac="#1c1410", sacstil="zeynep", ust="#d9d4c8", ust_tip="bluz",
                         goz="#3a2a20", kadin=True, yanak=0.12)

LINES = {
    "K01": ("kiz_cam", 1.05, ["Abi!", "Abi! Aç ne olur, üşüyorum!"], None),
    "C12": ("cemil", 1.1, ["Bu saatte...", "Bu saatte... mezarlıkta çocuk ne arar?"], None),
    "K02": ("kiz_cam", 1.08, ["Annemi kaybettim...", "Annemi kaybettim...", "Annem buraya gömülü..."], None),
    "C13": ("cemil", 1.1, ["Tamam...", "Tamam... tamam,", "Tamam... tamam, geliyorum..."], None),
    "C14": ("cemil", 1.05, ["Bunlar...", "Bunlar... çocuk izi değil."], None),
    "K03": ("kiz_kotu", 1.0, ["Abi... neden yere bakıyorsun?"], None),
    "F04": ("fisilti", 1.0, ["Yarın...", "Yarın... kendi mezarına bak."], None),
}
CEMIL_L = ("C12", "C13", "C14")
KIZ_L = ("K01", "K02", "K03")


def ses_hazirla():
    B.LINES, B.VP, B.HERE, B.AF = LINES, VP, HERE, AF
    B.ses_hazirla()


@functools.lru_cache(None)
def vox(k):
    x = S.load(os.path.join(VP, k + ".wav"))
    return x / (np.abs(x).max() + 1e-9) * 0.9


@functools.lru_cache(None)
def bosluklar():
    return json.load(open(os.path.join(VP, "bosluk.json")))


def dur(k):
    return len(vox(k)) / SR


@functools.lru_cache(None)
def zarf(k):
    x = vox(k); hop = SR // FPS
    e = np.array([np.sqrt((x[i:i + hop] ** 2).mean()) for i in range(0, len(x), hop)])
    ref = np.percentile(e[e > 0.02], 90) if (e > 0.02).any() else 1
    v = np.clip((e / ref - 0.12) / 0.8, 0, 1)
    for i in range(1, len(v)):
        v[i] = max(v[i], v[i - 1] * 0.55)
    return v


def pbas(C, k, i):
    bl = bosluklar().get(k, [])
    if i == 0 or not bl:
        return C[k][0]
    return C[k][0] + bl[min(i, len(bl)) - 1][1]


# ================================================================ zaman
def zaman():
    C = {}; CEK = []

    def at(k, bas):
        C[k] = (bas, dur(k)); return bas + dur(k)

    def son(k):
        return C[k][0] + C[k][1] - 0.12

    CEK.append((0.0, "pencere"))
    C["vur"] = [0.06, 1.25]
    at("K01", 0.3)
    e = son("K01")
    C["vur"].append(e - 0.25)
    CEK.append((e, "cemil_irk"))
    at("C12", e + 0.05)
    e = son("C12")
    CEK.append((e, "pencere"))
    at("K02", e + 0.08)
    e = son("K02")
    CEK.append((e, "cemil_kapi"))
    at("C13", e + 0.05)
    e = C["C13"][0] + C["C13"][1] - 0.2
    C["uyari"] = (e, 1.6); CEK.append((e, "uyari"))
    e += 1.6
    C["camur"] = (e, 0); CEK.append((e, "camur"))
    C["fener_klik"] = e + 0.25
    at("C14", e + 1.1)
    e = C["C14"][0] + C["C14"][1] + 0.15
    CEK.append((e, "pencere_kotu"))
    C["kotu"] = (e, 0)
    at("K03", e + 0.35)
    e = C["K03"][0] + C["K03"][1] + 0.9
    C["korku"] = (e, 0.85); CEK.append((e, "korku"))
    e += 0.85
    C["bugu"] = (e, 0); CEK.append((e, "bugu"))
    at("F04", e + 0.6)
    e = C["F04"][0] + C["F04"][1] + 0.9
    kart = e
    CEK.append((kart, "kart"))
    return C, CEK, kart, kart + 3.4


def agiz(t, k):
    if k not in C:
        return 0.0
    s, d = C[k]
    if not (s <= t < s + d):
        return 0.0
    z = zarf(k); i = int((t - s) * FPS)
    return float(z[min(i, len(z) - 1)])


def parca(t, k):
    s, d = C[k]; p = LINES[k][2]
    bl = bosluklar().get(k, [])
    i = sum(1 for b0, b1 in bl if t >= s + (b0 + b1) / 2)
    return p[min(i, len(p) - 1)]


def aktif(t, k, pay=0.0):
    return k in C and C[k][0] - pay <= t < C[k][0] + C[k][1] + pay


def aktif_cekim(t):
    son = CEK[0]
    for e in CEK:
        if t >= e[0]:
            son = e
    return son


def son_vurus(t):
    v = [x for x in C["vur"] if x <= t]
    return v[-1] if v else -9


# ================================================================ karakterler
def st_cemil(t, ifade="endise", **kw):
    a = max(agiz(t, k) for k in CEMIL_L)
    ten = M.KARAKTER["cemil"]["ten"]

    def on(c, a=a):
        for sx in (-1, 1):
            c.move_to(sx * 42 - 26, -146); c.curve_to(sx * 42 - 12, -128, sx * 42 + 12, -128, sx * 42 + 26, -146)
            c.set_source_rgba(0.3, 0.2, 0.35, 0.55); c.set_line_width(7); c.stroke()
        if a < 0.08:
            return
        elips(c, 0, -86, 34, 20); c.set_source_rgba(*hx(ten)); c.fill()
        elips(c, 0, -86, 10 + 8 * a, 6 + 22 * a); dol(c, "#4a1418", 3.5)

    st = dict(ifade=ifade, bak=(0, 0), kirp=((t * 0.31) % 1.0) < 0.04 and t > 3, agiz=0.0, on_ciz=on,
              bob=3 * math.sin(t * 5.5) - 3 * a, bas_aci=0.0 if a > 0.05 else 1.5 * math.sin(t * 2.7))
    st.update(kw)
    return st


def _yumusak(c, pts, kapali=True):
    """Catmull-Rom -> bezier, noktalardan geçen yumuşak yol."""
    n = len(pts)
    c.move_to(*pts[0])
    rng = range(n) if kapali else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if (kapali or i > 0) else pts[i]
        p1 = pts[i]; p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (kapali or i + 2 < n) else p2
        c.curve_to(p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6,
                   p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6, p2[0], p2[1])
    if kapali:
        c.close_path()


KIZ_TEN = (0.91, 0.82, 0.77)
KIZ_SAC = (0.07, 0.05, 0.045)
KIZ_GEC = (0.80, 0.80, 0.76)
PIVOT = (0.0, 100.0)


def el_hali(t):
    """Avuç cama vurma döngüsü: z=1 el geri çekilmiş, 0 camda. b: vuruş sonrası yayvanlaşma."""
    sonraki = [v for v in C["vur"] if v > t]
    z = 0.0
    if sonraki and sonraki[0] - t < 0.24:
        z = ease(min(1.0, (0.24 - (sonraki[0] - t)) / 0.17))
    sv = son_vurus(t)
    b = math.exp(-(t - sv) / 0.09) if 0 <= t - sv < 0.5 else 0.0
    return z, b


def _el(c, hx_, hy_, f, ic, z, b):
    """Cama bastırılmış küçük avuç (ön görünüş). ic: başparmağın yönü (+1 sağa)."""
    c.save(); c.translate(hx_, hy_); c.scale(f * (1 + 0.07 * b), f * (1 - 0.03 * b))
    kar = 1 - 0.35 * z
    ten = (KIZ_TEN[0] * kar, KIZ_TEN[1] * kar, KIZ_TEN[2] * kar)
    parmak = [(-17, 40, -0.30), (-6, 46, -0.10), (6, 44, 0.08), (16, 35, 0.28)]
    for (px, L, a) in parmak:
        x0, y0 = px * ic, -18
        x1, y1 = x0 + math.sin(a * ic) * L, y0 - math.cos(a) * L
        for lw, col in ((17, (0.25, 0.16, 0.13)), (12.5, ten)):
            c.move_to(x0, y0); c.line_to(x1, y1); c.set_source_rgb(*col); c.set_line_width(lw); c.set_line_cap(1); c.stroke()
        if z < 0.5:  # camda ezilmiş parmak ucu
            elips(c, x1, y1 + 2, 5, 4); c.set_source_rgba(1, 0.93, 0.9, 0.55); c.fill()
    for lw, col in ((16, (0.25, 0.16, 0.13)), (11.5, ten)):  # başparmak
        c.move_to(20 * ic, 8); c.line_to(42 * ic, -16); c.set_source_rgb(*col); c.set_line_width(lw); c.set_line_cap(1); c.stroke()
    yuv(c, -24, -24, 48, 50, 18); c.set_source_rgb(*ten); c.fill_preserve(); kont(c, 2.5, (0.25, 0.16, 0.13))
    if z < 0.5:  # bastırılmış avuç: ortası beyazlamış
        g = cairo.RadialGradient(0, 0, 2, 0, 0, 26)
        g.add_color_stop_rgba(0, 1, 0.96, 0.94, 0.6); g.add_color_stop_rgba(1, 1, 0.96, 0.94, 0)
        elips(c, 0, 0, 22, 22); c.set_source(g); c.fill()
    c.restore()


def kiz_ciz(c, x, y, s, t, aci=0.0, kara=0.0, agiz_k=0.0, a_konus=0.0, eller=True, aglama=1.0, el_dy=0.0):
    """8 yaşında kız: iri baş, dar omuz, ince kollar, uzun ıslak düz saç, beyaz gecelik.
    (x, y) baş merkezi, s ölçek. Baş PIVOT etrafında döner; uzun saçın ucu yerçekimiyle sarkar.
    Döndürür: avuç merkezleri (ekran koordinatı, cama basılı konum)."""
    z, b = el_hali(t) if eller else (0.0, 0.0)
    titre = 1.3 * math.sin(t * 43) * (1 - kara)
    ra = math.radians(aci)

    def R(p):  # başa bağlı nokta
        dx, dy = p[0] - PIVOT[0], p[1] - PIVOT[1]
        return (PIVOT[0] + dx * math.cos(ra) - dy * math.sin(ra), PIVOT[1] + dx * math.sin(ra) + dy * math.cos(ra))

    c.save(); c.translate(x + titre, y); c.scale(s, s)
    c.translate(0, 6 * z - 3 * b)  # vuruşta gövde hafifçe öne, baş sabit kalır
    # ---- arka saç (üstü başa bağlı, ucu sarkık)
    ust = [R(p) for p in ((112, 10), (104, -78), (55, -122), (0, -130), (-55, -122), (-104, -78), (-112, 10))]
    alt = [(-128, 150), (-148, 290), (-120, 360), (-60, 330), (0, 370), (60, 335), (122, 362), (150, 290), (130, 150)]
    _yumusak(c, ust + alt); c.set_source_rgb(*KIZ_SAC); c.fill()
    # ---- gövde: gecelik
    c.move_to(-34, 128); c.curve_to(-70, 150, -112, 158, -128, 190)
    c.curve_to(-150, 260, -150, 400, -158, 520); c.line_to(158, 520)
    c.curve_to(150, 400, 150, 260, 128, 190); c.curve_to(112, 158, 70, 150, 34, 128); c.close_path()
    g = cairo.LinearGradient(-150, 0, 150, 0)
    g.add_color_stop_rgb(0, *(v * 0.62 for v in KIZ_GEC)); g.add_color_stop_rgb(0.45, *KIZ_GEC)
    g.add_color_stop_rgb(1, *(v * 0.7 for v in KIZ_GEC))
    c.set_source(g); c.fill_preserve(); kont(c, 3, (0.2, 0.18, 0.17))
    for k in range(5):  # ıslak, yapışık kumaş kıvrımları
        xx = -110 + k * 55
        c.move_to(xx, 230); c.curve_to(xx + 10, 320, xx - 8, 420, xx + 6, 520)
        c.set_source_rgba(0.35, 0.36, 0.38, 0.35); c.set_line_width(5); c.stroke()
    # ---- boyun + yaka
    c.rectangle(-27, 60, 54, 80); c.set_source_rgb(*(v * 0.8 for v in KIZ_TEN)); c.fill()
    c.move_to(-46, 132); c.curve_to(-20, 158, 20, 158, 46, 132)
    c.set_source_rgb(*(v * 0.9 for v in KIZ_GEC)); c.set_line_width(14); c.stroke()
    for k in range(-3, 4):  # fırfır
        elips(c, k * 13, 150 - abs(k) * 3, 7, 5); c.set_source_rgb(*KIZ_GEC); c.fill()
    # ---- kollar (uzun kollu gecelik) + eller
    avuc = []
    if eller:
        for sx in (-1, 1):
            hxp, hyp = sx * 182, 30 + el_dy
            ex, ey = hxp * (1 - 0.1 * z), hyp + 26 * z  # geri çekilince ele yaklaşır
            omuz = (sx * 118, 190); dir_ = (sx * 178, 300 - 20 * z)
            bilek = (ex - sx * 4, ey + 34)
            for lw, col in ((50, (0.2, 0.18, 0.17)), (44, tuple(v * (0.82 - 0.2 * z) for v in KIZ_GEC))):
                c.move_to(*omuz); c.curve_to(dir_[0], dir_[1], dir_[0], dir_[1], bilek[0], bilek[1])
                c.set_source_rgb(*col); c.set_line_width(lw); c.set_line_cap(1); c.stroke()
            _el(c, ex, ey, 1 - 0.16 * z, -sx, z, b)
            avuc.append((x + titre + s * hxp, y + s * hyp))
    # ---- baş (döner)
    c.save(); c.translate(*PIVOT); c.rotate(ra); c.translate(-PIVOT[0], -PIVOT[1])
    c.move_to(0, -112); c.curve_to(56, -112, 96, -72, 95, -12); c.curve_to(94, 40, 66, 94, 0, 110)
    c.curve_to(-66, 94, -94, 40, -95, -12); c.curve_to(-96, -72, -56, -112, 0, -112); c.close_path()
    g = cairo.RadialGradient(-10, 0, 20, 0, 10, 125)
    g.add_color_stop_rgb(0, *KIZ_TEN); g.add_color_stop_rgb(0.7, *(v * 0.88 for v in KIZ_TEN))
    g.add_color_stop_rgb(1, *(v * 0.66 for v in KIZ_TEN))
    c.set_source(g); c.fill_preserve(); kont(c, 3, (0.3, 0.2, 0.17))
    # yanaklar: soğuk ve ağlamaktan kızarmış
    for sx in (-1, 1):
        gg = cairo.RadialGradient(sx * 52, 40, 2, sx * 52, 40, 34)
        gg.add_color_stop_rgba(0, 0.95, 0.45, 0.45, 0.4 * aglama * (1 - kara)); gg.add_color_stop_rgba(1, 0.95, 0.45, 0.45, 0)
        elips(c, sx * 52, 40, 34, 30); c.set_source(gg); c.fill()
    # kaşlar (üzgün: iç uçlar yukarı)
    for sx in (-1, 1):
        kalk = 10 * aglama * (1 - kara)
        c.move_to(sx * 16, -34 - kalk); c.curve_to(sx * 30, -40 - kalk * 0.6, sx * 48, -38, sx * 62, -28)
        c.set_source_rgba(0.22, 0.15, 0.12, 0.85); c.set_line_width(5.5); c.set_line_cap(1); c.stroke()
    # gözler: iri, ıslak
    kirp = aglama > 0.5 and kara < 0.1 and (t * 0.33) % 1.0 < 0.035
    for sx in (-1, 1):
        ex, ey = sx * 38, 6
        elips(c, ex, ey + 15, 24, 8); c.set_source_rgba(0.85, 0.4, 0.42, 0.35 * aglama); c.fill()  # kızarık alt kapak
        elips(c, ex, ey + 22, 20, 6); c.set_source_rgba(0.3, 0.2, 0.3, 0.18); c.fill()  # göz altı
        if kirp:
            c.move_to(ex - 21, ey + 2); c.curve_to(ex - 8, ey + 8, ex + 8, ey + 8, ex + 21, ey + 2); kont(c, 4.5)
            continue
        c.save(); elips(c, ex, ey, 21, 15); c.clip()
        c.rectangle(ex - 30, ey - 20, 60, 40); c.set_source_rgb(0.95, 0.92, 0.9); c.fill()
        elips(c, ex + sx * -1, ey + 1, 13, 13); c.set_source_rgb(0.24, 0.15, 0.1); c.fill()
        elips(c, ex + sx * -1, ey + 1, 6.5, 6.5); c.set_source_rgb(0.02, 0.01, 0.01); c.fill()
        if kara > 0:
            c.rectangle(ex - 30, ey - 20, 60, 40); c.set_source_rgba(0, 0, 0, kara); c.fill()
        c.rectangle(ex - 30, ey - 20, 60, 9); c.set_source_rgba(0.3, 0.2, 0.18, 0.35); c.fill()  # üst kapak gölgesi
        c.restore()
        elips(c, ex + 5 - sx, ey - 5, 4.5, 4.5); c.set_source_rgba(1, 1, 1, 0.95 * (1 - 0.6 * kara)); c.fill()
        elips(c, ex - 6, ey + 6, 2.2, 2.2); c.set_source_rgba(1, 1, 1, 0.7 * (1 - kara)); c.fill()
        elips(c, ex, ey + 12, 17, 3); c.set_source_rgba(0.8, 0.9, 1, 0.45 * aglama * (1 - kara)); c.fill()  # dolmuş yaş
        c.move_to(ex - 22, ey + 1); c.curve_to(ex - 10, ey - 17, ex + 10, ey - 17, ex + 22, ey - 1)
        c.set_source_rgb(0.1, 0.06, 0.05); c.set_line_width(4.5); c.stroke()
        for k in range(3):  # kirpikler
            lx = ex + sx * (10 + 5 * k)
            c.move_to(lx, ey - 12 + 3 * k); c.line_to(lx + sx * 5, ey - 18 + 4 * k); c.set_line_width(2.5); c.stroke()
    # burun: küçük, ucu kızarık
    elips(c, 0, 44, 9, 6); c.set_source_rgba(0.95, 0.55, 0.52, 0.45 * aglama); c.fill()
    for sx in (-1, 1):
        elips(c, sx * 6, 49, 3, 2); c.set_source_rgba(0.35, 0.2, 0.18, 0.7); c.fill()
    c.move_to(-4, 26); c.curve_to(-6, 36, -8, 42, -5, 46); c.set_source_rgba(0.5, 0.35, 0.3, 0.35); c.set_line_width(2.5); c.stroke()
    # ağız
    if agiz_k > 0.05:  # korkunç: çene uzar, kapkara açılır
        c.move_to(-20 - 10 * agiz_k, 70)
        c.curve_to(-26, 70 + 110 * agiz_k, 26, 70 + 110 * agiz_k, 20 + 10 * agiz_k, 70)
        c.curve_to(10, 64, -10, 64, -20 - 10 * agiz_k, 70); c.close_path()
        c.set_source_rgb(0.02, 0.0, 0.0); c.fill_preserve(); kont(c, 3, (0.25, 0.08, 0.08))
    elif aglama > 0.5 and kara < 0.5:
        o = 0.25 + 0.75 * min(1.0, a_konus * 1.4)
        c.move_to(-23, 76); c.curve_to(-12, 68, 12, 68, 23, 76)
        c.curve_to(16, 76 + 26 * o, -16, 76 + 26 * o, -23, 76); c.close_path()
        c.set_source_rgb(0.32, 0.08, 0.1); c.fill_preserve(); kont(c, 3, (0.55, 0.3, 0.33))
        elips(c, 0, 72 + 18 * o, 10, 5 * o); c.set_source_rgba(0.75, 0.35, 0.4, 0.8); c.fill()  # dil
        c.rectangle(-12, 70, 24, 4); c.set_source_rgba(0.95, 0.93, 0.9, 0.8 * o); c.fill()  # üst dişler
    else:  # boş, mavimsi düz dudak
        c.move_to(-18, 78); c.curve_to(-6, 75, 6, 75, 18, 78); c.set_source_rgb(0.45, 0.42, 0.5); c.set_line_width(4); c.stroke()
    # gözyaşı izleri + akan damla
    if aglama > 0.5 and kara < 0.5:
        for sx in (-1, 1):
            c.move_to(sx * 42, 20); c.curve_to(sx * 46, 45, sx * 40, 65, sx * 46, 92)
            c.set_source_rgba(0.75, 0.88, 1, 0.5); c.set_line_width(4); c.stroke()
            ph = (t * 0.7 + (0.5 if sx > 0 else 0)) % 1.0
            elips(c, sx * (42 + 4 * ph), 22 + 70 * ph, 3.5, 5); c.set_source_rgba(0.85, 0.94, 1, 0.8); c.fill()
    if kara > 0:  # gözlerden sızan siyahlık
        for sx in (-1, 1):
            c.move_to(sx * 38, 20); c.curve_to(sx * 41, 50 * kara, sx * 35, 80 * kara, sx * 40, 20 + 110 * kara)
            c.set_source_rgba(0.02, 0, 0, 0.85 * kara); c.set_line_width(6); c.stroke()
    c.restore()
    # ---- ön saç: ortadan ayrık, yüze ve omuzlara yapışmış ıslak perdeler
    for sx in (-1, 1):
        bas = [R((sx * x_, y_)) for (x_, y_) in ((4, -122), (60, -118), (106, -70), (114, 0), (110, 85))]
        sark = [(sx * 128, 200), (sx * 138, 300), (sx * 118, 345), (sx * 100, 300), (sx * 96, 230), (sx * 86, 150)]
        ic = [R((sx * x_, y_)) for (x_, y_) in ((80, 75), (86, 5), (80, -48), (52, -90), (10, -104))]
        _yumusak(c, bas + sark + ic); c.set_source_rgb(*KIZ_SAC); c.fill()
        for k in range(4):  # ıslak parıltı çizgileri
            p0 = R((sx * (30 + 18 * k), -112 + 6 * k)); p1 = R((sx * (90 + 5 * k), -20)); p2 = (sx * (108 + 6 * k), 200 + 30 * k)
            c.move_to(*p0); c.curve_to(p1[0], p1[1], p1[0], p1[1] + 60, p2[0], p2[1])
            c.set_source_rgba(0.55, 0.62, 0.75, 0.16); c.set_line_width(3); c.stroke()
        tutam = ((26, -100, 46, 3), (54, -88, 70, 5)) if sx < 0 else ((38, -96, 58, 4),)
        for (x_, y_, L, sap) in tutam:  # alna yapışık ince ıslak tutam, uca doğru incelir
            p0 = R((sx * x_ - 6, y_)); p1 = R((sx * (x_ + sap), y_ + L * 0.55)); p2 = R((sx * (x_ + sap * 2), y_ + L))
            p0b = R((sx * x_ + 6, y_))
            c.move_to(*p0); c.curve_to(p1[0], p1[1], p1[0], p1[1], p2[0], p2[1])
            c.curve_to(p1[0], p1[1], p1[0], p1[1], p0b[0], p0b[1]); c.close_path()
            c.set_source_rgb(*KIZ_SAC); c.fill()
    c.restore()
    return avuc


def kiz_agiz(t):
    return max(agiz(t, k) for k in KIZ_L)


# ================================================================ setler
def cam_ustu(c, t, x0, y0, w, h, eller=()):
    """Camın kendisi: yansıma, yağmur damlaları, avuç buğusu."""
    g = cairo.LinearGradient(x0, y0, x0 + w, y0 + h)
    g.add_color_stop_rgba(0, 0.7, 0.8, 1, 0.08); g.add_color_stop_rgba(0.5, 0.7, 0.8, 1, 0.0)
    g.add_color_stop_rgba(0.55, 0.7, 0.8, 1, 0.06); g.add_color_stop_rgba(1, 0.7, 0.8, 1, 0.0)
    c.rectangle(x0, y0, w, h); c.set_source(g); c.fill()
    r = np.random.default_rng(17)
    for _ in range(60):
        x = r.uniform(x0, x0 + w); y = (r.uniform(y0, y0 + h) + t * r.uniform(30, 120)) % h + y0
        L = r.uniform(10, 50)
        c.move_to(x, y); c.line_to(x + 2, y + L); c.set_source_rgba(0.8, 0.9, 1, 0.25); c.set_line_width(3); c.stroke()
        elips(c, x + 2, y + L, 4, 5); c.set_source_rgba(0.85, 0.92, 1, 0.35); c.fill()
    for (ex, ey) in eller:
        gg = cairo.RadialGradient(ex, ey, 10, ex, ey, 130)
        gg.add_color_stop_rgba(0, 0.9, 0.93, 1, 0.22); gg.add_color_stop_rgba(1, 0.9, 0.93, 1, 0)
        c.arc(ex, ey, 130, 0, 2 * math.pi); c.set_source(gg); c.fill()


def pencere_cerceve(c, x0, y0, w, h):
    for (rx, ry, rw, rh) in ((x0 - 60, y0 - 60, w + 120, 60), (x0 - 60, y0 + h, w + 120, 80),
                             (x0 - 60, y0 - 60, 60, h + 140), (x0 + w, y0 - 60, 60, h + 140)):
        c.rectangle(rx, ry, rw, rh); dol(c, "#3a2616", 5)
    c.rectangle(x0, y0, w, h); kont(c, 10, (0.1, 0.06, 0.04))


def set_pencere(c, t, u, kotu=False):
    """İçeriden pencere: kız cama yapışık. kotu=True: ağlama durur, baş fazla yana yatar, gözler kararır."""
    B.kulube_ic(c, t)
    x0, y0, w, h = 90, 330, 900, 1360
    # dışarısı
    c.save(); c.rectangle(x0, y0, w, h); c.clip()
    g = cairo.LinearGradient(0, y0, 0, y0 + h)
    g.add_color_stop_rgb(0, 0.08, 0.1, 0.2); g.add_color_stop_rgb(1, 0.03, 0.04, 0.08)
    c.rectangle(x0, y0, w, h); c.set_source(g); c.fill()
    O.servi(c, 200, 1100, 600, renk="#060814"); O.servi(c, 900, 1150, 700, renk="#060814")
    if kotu:
        k0 = C["kotu"][0]
        aci = -62 * ease(ramp(t, k0 + 0.6, k0 + 2.6))
        kara = ramp(t, k0 + 1.2, k0 + 2.0)
        avuc = kiz_ciz(c, 540, 830, 2.0, t, aci=aci, kara=kara, aglama=1 - ramp(t, k0, k0 + 0.6),
                       a_konus=kiz_agiz(t), el_dy=-40 * ease(ramp(t, k0 + 0.6, k0 + 2.6)))
    else:
        avuc = kiz_ciz(c, 540, 830, 2.0, t, a_konus=kiz_agiz(t), el_dy=18 * ramp(t, 4.0, 12.0))
    c.restore()
    cam_ustu(c, t, x0, y0, w, h, avuc)
    pencere_cerceve(c, x0, y0, w, h)
    # lamba içeriden yüzü aydınlatır
    lm = 1.0
    O.karanlik(c, isiklar=[(540, 860, 900, 0.9 if not kotu else 0.75), (900, 1780, 500, 0.8)], taban=0.7 if not kotu else 0.8,
               renk=(0.02, 0.02, 0.04))
    O.isik_parla(c, 540, 900, 700, (1, 0.78, 0.5), 0.18 * lm)
    sv = son_vurus(t)
    if 0 <= t - sv < 0.2:  # vuruşta cam titrer: ince parlama
        c.rectangle(x0, y0, w, h); c.set_source_rgba(1, 1, 1, 0.05 * math.exp(-(t - sv) / 0.05)); c.fill()


def set_cemil_irk(c, t, u):
    B.kulube_ic(c, t)
    z = 1 + 0.06 * ease(u / 2)
    c.save(); c.translate(540, 1100); c.scale(z, z); c.translate(-540, -1100)
    x, y, s = 520, 1330, 2.1
    st = st_cemil(t, "panik", bak=(0.9, -0.2), eller={"sol": (-120, 380), "sag": (120, 380)})
    kisi(c, x, y + 40 * math.exp(-u / 0.15), s, "cemil", st, t)
    M.ter(c, x + 210, y - 560, 1.5, ramp(u, 0, 1))
    O.nefes(c, x - 10, y - 160 * s, t, 1.5, 0.6, 1.3)
    c.restore()
    B.lamba(c, 120, 1650, 1.0, t)
    O.karanlik(c, isiklar=[(520, 1000, 1000, 0.92), (120, 1650, 600, 0.9)], taban=0.82, renk=(0.03, 0.015, 0.0))
    O.isik_parla(c, 120, 1680, 600, (1, 0.72, 0.38), 0.3)


def set_cemil_kapi(c, t, u):
    """Cemil kapıya doğru yürür, eli sürgüye uzanır; arkada lamba ve boş sandalye."""
    B.kulube_ic(c, t)
    B2.kapi(c, 60, 420, 470, 1500, 0)
    yuv(c, 380, 1080, 160, 60, 10); dol(c, "#5a5048", 4)
    yuv(c, 400, 1094, 130, 30, 8); dol(c, "#8a8076", 3)
    p = ease(ramp(u, 0, 1.6))
    x, y, s = 860 - 260 * p, 1350, 1.6
    st = st_cemil(t, "endise", bak=(-0.9, 0), eller={"sol": (-200 * p - 80, 260 - 200 * p), "sag": (120, 380)}, el_sol="acik",
                  bob=10 * abs(math.sin(u * 6)) * (1 - p))
    kisi(c, x, y, s, "cemil", st, t)
    B.lamba(c, 960, 1560, 1.0, t)
    O.karanlik(c, isiklar=[(820, 1300, 1000, 0.9)], taban=0.85, renk=(0.03, 0.015, 0.0))
    O.isik_parla(c, 960, 1600, 600, (1, 0.72, 0.38), 0.28)


def set_uyari(c, t, u):
    """Hayri'nin uyarısı: lamba aniden küçülür, arkada boş sandalye gıcırdayıp sallanır."""
    B.kulube_ic(c, t)
    # sandalye arkada
    sal = 0.16 * math.exp(-u / 0.9) * math.sin(u * 5)
    c.save(); c.translate(300, 1500); c.scale(0.7, 0.7); c.rotate(sal)
    c.move_to(-260, 40); c.curve_to(-120, 90, 120, 90, 260, 40); kont(c, 22, (0.14, 0.08, 0.04))
    for sx in (-1, 1):
        c.move_to(sx * 190, 40); c.line_to(sx * 170, -230); kont(c, 22, (0.17, 0.1, 0.05))
        c.move_to(sx * 170, -230); c.line_to(sx * 160, -720); kont(c, 24, (0.17, 0.1, 0.05))
    yuv(c, -200, -270, 400, 46, 10); dol(c, "#3a2414", 5)
    for k in range(4):
        c.move_to(-150 + k * 100, -320); c.line_to(-150 + k * 100, -680); kont(c, 12, (0.2, 0.12, 0.06))
    c.move_to(-170, -700); c.line_to(170, -700); kont(c, 22, (0.17, 0.1, 0.05))
    c.save(); c.translate(30, -300); c.scale(0.9, 0.9)
    c.move_to(-110, 10); c.curve_to(-120, -130, 120, -130, 110, 10); c.close_path(); dol(c, "#2e2a26", 5)
    c.restore()
    c.restore()
    # lamba önde, büyük; alev sönüp tutunuyor
    can = 0.12 + 0.88 * (1 - math.exp(-max(0, u - 0.9) / 0.4)) if u > 0.9 else max(0.12, 1 - u / 0.15)
    can = min(1, can + 0.1 * math.sin(t * 31))
    c.save(); c.translate(720, 1150); c.scale(2.6, 2.6)
    yuv(c, -60, 105, 120, 40, 10); dol(c, "#5a4632", 3)
    elips(c, 0, 40, 70, 84); c.set_source_rgba(1, 0.85, 0.5, 0.12 + 0.3 * can); c.fill_preserve(); kont(c, 4)
    yuv(c, -45, -55, 90, 28, 8); dol(c, "#3a2f25", 3)
    fh = 26 * can
    lean = -8 * math.exp(-u / 0.5)
    c.move_to(lean, 70 - fh * 2); c.curve_to(10, 60 - fh, 10, 66, 0, 72); c.curve_to(-10, 66, -10, 60 - fh, lean, 70 - fh * 2)
    c.set_source_rgba(1, 0.7, 0.3, 0.9); c.fill()
    c.restore()
    O.karanlik(c, isiklar=[(720, 1250, 420 + 800 * can, 0.95), (300, 1200, 520, 0.6)], taban=0.86, renk=(0.0, 0.0, 0.0))
    O.isik_parla(c, 720, 1250, 200 + 500 * can, (1, 0.7, 0.35), 0.3 * can)


def toynak_izi(c, x, y, s, aci, a):
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s * 0.55)
    for k in (-1, 1):
        cx = k * 15
        c.move_to(cx - 13, -30); c.curve_to(cx - 18, 0, cx - 10, 26, cx + k * 4, 34)
        c.curve_to(cx + 12, 22, cx + 14, -10, cx + 8, -32); c.close_path()
        c.set_source_rgba(0.05, 0.03, 0.02, 0.85 * a); c.fill_preserve()
        c.set_source_rgba(0.45, 0.4, 0.33, 0.6 * a); c.set_line_width(2.5); c.stroke()
    c.restore()


def set_camur(c, t, u):
    """Pencereden aşağı, çamura fener: kulübenin çevresinde dönen toynak izleri, çocuk izi yok."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.1, 0.08, 0.06); c.fill()
    r = np.random.default_rng(23)
    for _ in range(260):
        x, y = r.uniform(0, W), r.uniform(200, H)
        elips(c, x, y, r.uniform(8, 40), r.uniform(3, 12)); c.set_source_rgba(0.04, 0.03, 0.02, 0.35); c.fill()
    for _ in range(18):
        x, y = r.uniform(0, W), r.uniform(400, H)
        elips(c, x, y, r.uniform(40, 110), r.uniform(8, 22)); c.set_source_rgba(0.45, 0.5, 0.65, 0.18); c.fill()
    # kulübe duvarının dibi (üstte)
    c.rectangle(0, 0, W, 240); c.set_source_rgb(*hx("#2b1d14")[:3]); c.fill()
    for j in range(14):
        c.move_to(j * 80, 0); c.line_to(j * 80, 240); c.set_source_rgba(0, 0, 0, 0.35); c.set_line_width(4); c.stroke()
    # duvar boyunca dönen toynak izi halkası
    for i in range(26):
        a_ = -0.3 + i * 0.25
        x = 540 + 470 * math.cos(a_ * 0.75 + 0.5)
        y = 820 + 640 * math.sin(a_ * 0.75 + 0.5) * 0.9
        if not (0 < x < W and 260 < y < H):
            continue
        sol = (i % 2) * 2 - 1
        toynak_izi(c, x + sol * 30, y, 2.1, a_ * 0.75 + 0.5 + math.pi, 1.0)
    for i in range(12):
        x = 120 + i * 80; y = 560 + 60 * math.sin(i * 0.6) + (i % 2) * 40
        toynak_izi(c, x, y, 2.3, -math.pi / 2 + 0.15 * math.sin(i), 1.0)
    # fener konisi: pencereden aşağı süpürür
    fx, fy = 540, -80
    aci = math.pi / 2 + 0.35 * math.sin(ease(ramp(u, 0.2, 2.4)) * math.pi - math.pi / 2) * (1 if u < 3 else 0.3)
    on = u >= (C["fener_klik"] - C["camur"][0])
    g = 1.0 if on else 0.0
    O.karanlik(c, koniler=[(fx, fy, aci, 0.45, 2300, 0.97 * g)] if on else [], taban=0.95, renk=(0.0, 0.0, 0.0))
    if on:
        O.koni_parla(c, fx, fy, aci, 0.45, 2300, 0.12)


def set_bugu(c, t, u):
    """Buğulanan camda dışarıdan parmakla yazılan yazı belirir."""
    B.kulube_ic(c, t)
    x0, y0, w, h = 90, 330, 900, 1360
    c.save(); c.rectangle(x0, y0, w, h); c.clip()
    c.rectangle(x0, y0, w, h); c.set_source_rgb(0.04, 0.05, 0.09); c.fill()
    # buğu
    bu = ramp(u, 0, 0.5)
    c.rectangle(x0, y0, w, h); c.set_source_rgba(0.72, 0.75, 0.8, 0.55 * bu); c.fill()
    f0, fd = C["F04"]
    for i, (sat, yy) in enumerate((("YARIN KENDİ", 900), ("MEZARINA BAK.", 1080))):
        p = ramp(t, f0 + i * fd * 0.45, f0 + (i + 1) * fd * 0.45 + 0.1)
        if p <= 0:
            continue
        c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(96)
        e = c.text_extents(sat)
        xx = 540 - e.x_advance / 2
        c.rectangle(xx - 10, yy - 140, (e.x_advance + 20) * p, 200); c.clip()
        c.move_to(xx, yy); c.text_path(sat)
        c.set_source_rgba(0.03, 0.04, 0.08, 0.95); c.fill()
        # damlalar
        rr = np.random.default_rng(40 + i)
        for _ in range(9):
            dx = rr.uniform(0, e.x_advance); L = 30 + 160 * ramp(t, f0 + 0.4, f0 + 3) * rr.uniform(0.3, 1)
            c.move_to(xx + dx, yy + 4); c.line_to(xx + dx, yy + 4 + L)
            c.set_source_rgba(0.03, 0.04, 0.08, 0.8); c.set_line_width(7); c.stroke()
        c.restore()
    c.restore()
    pencere_cerceve(c, x0, y0, w, h)
    B.lamba(c, 900, 1780, 0.9, t)
    O.karanlik(c, isiklar=[(540, 1000, 900, 0.85), (900, 1780, 500, 0.85)], taban=0.82, renk=(0.02, 0.02, 0.04))
    O.isik_parla(c, 700, 1300, 700, (1, 0.75, 0.45), 0.15)


def set_korku(c, t, u):
    """Kız ekrana atılır: kararmış gözler, sonuna kadar açılmış ağız, yana yatık baş."""
    c.rectangle(-50, -50, W + 100, H + 100); c.set_source_rgb(0, 0, 0); c.fill()
    p = ease(u / 0.16)
    sc = 1.4 + 2.6 * p
    j = np.random.default_rng(int(t * 60) + 3).uniform(-16, 16, 2)
    kiz_ciz(c, 540 + j[0], 760 + 140 * p + j[1], sc * 0.95, t, aci=-62 + 40 * p, kara=1.0, agiz_k=1.0,
            eller=False, aglama=0.0)
    g = cairo.RadialGradient(540, 900, 60, 540, 900, 800)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.85)
    c.rectangle(-50, -50, W + 100, H + 100); c.set_source(g); c.fill()
    c.rectangle(-50, -50, W + 100, H + 100); c.set_source_rgba(0.5, 0, 0, 0.2 * (1 - u / 0.85)); c.fill()


def set_kart(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.01, 0.01, 0.02); c.fill()
    O.ay(c, 540, 400, 110)
    for x, h in ((140, 900), (940, 980), (300, 600), (780, 640)):
        O.servi(c, x, 1150, h, renk="#020309")
    sc = 0.7 + 0.3 * ease(u / 0.35)
    c.save(); c.translate(540, 780); c.scale(sc, sc)
    B._buyuk(c, "HAYRİ'NİN", 0, -70, 100, (1, 1, 1, 1))
    B._buyuk(c, "36 GECESİ KALDI.", 0, 60, 92, (0.9, 0.08, 0.06, 1))
    c.restore()
    a = ramp(u, 0.5, 0.9)
    if a > 0:
        M.altyazi(c, "Bunu gece tek başına izleyen birine gönder.", 1060, "#ffffff", a=a, boyut=52)
    a = ramp(u, 1.0, 1.4)
    if a > 0:
        M.altyazi(c, "5. GECE YAKINDA", 1290, "#ffd23f", a=a, boyut=56)
        M.altyazi(c, "Mezarlık bekçisi. Kurallara uymazsa sabahı göremez.", 1420, "#bbbbbb", a=a * 0.9, boyut=36)
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(40)
    e = c.text_extents(O.FILIGRAN); c.move_to(540 - e.x_advance / 2, 1700)
    c.set_source_rgba(1, 1, 1, 0.85); c.show_text(O.FILIGRAN); c.restore()


SET = {"pencere": set_pencere, "cemil_irk": set_cemil_irk, "cemil_kapi": set_cemil_kapi, "uyari": set_uyari,
       "camur": set_camur, "pencere_kotu": lambda c, t, u: set_pencere(c, t, u, True), "korku": set_korku,
       "bugu": set_bugu, "kart": set_kart}


# ================================================================ HUD / yazılar
def hud(c, t):
    m = "03:00" if t < C["uyari"][0] else ("03:01" if t < C["korku"][0] else "03:02")
    c.save()
    yuv(c, 380, 150, 320, 150, 22); c.set_source_rgba(0, 0, 0, 0.6); c.fill()
    c.select_font_face("DejaVu Sans Mono", 0, 1); c.set_font_size(76)
    goster = m if (int(t * 2) % 2 == 0) else m.replace(":", " ")
    e = c.text_extents(m)
    c.move_to(540 - e.x_advance / 2, 232); c.set_source_rgba(0.95, 0.95, 1, 0.95); c.show_text(goster)
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    e = c.text_extents("GECE 4")
    c.move_to(540 - e.x_advance / 2, 285); c.set_source_rgba(1, 0.2, 0.15, 0.95); c.show_text("GECE 4")
    c.restore()


RENK = {"K01": "#ffd0dc", "K02": "#ffd0dc", "K03": "#ff4a3a", "F04": "#ff4a3a"}


def altyazilar(c, t):
    ak = [k for k in LINES if aktif(t, k, 0.1)]
    if ak:
        k = max(ak, key=lambda q: C[q][0])
        M.altyazi(c, parca(min(t, C[k][0] + C[k][1] - 0.01), k), 1500, RENK.get(k, "#ffffff"),
                  italik=k[0] in "KF", boyut=56)


def kare(t):
    s = M.yuzey(); c = cairo.Context(s)
    t0, cek = aktif_cekim(t)
    u = t - t0
    dx, dy = 4 * math.sin(t * 1.3), 3 * math.sin(t * 1.7 + 1)
    if cek in ("cemil_irk", "cemil_kapi", "pencere_kotu", "camur"):
        r = np.random.default_rng(int(t * 30)).uniform(-3, 3, 2); dx += r[0]; dy += r[1]
    for t_, g in [(v, 9) for v in C["vur"]] + [(C["uyari"][0], 16), (C["korku"][0], 40)]:
        a, b = B.sars(t, t_, g, 0.3); dx += a; dy += b
    egim = {"pencere_kotu": -0.04, "uyari": 0.05, "camur": 0.03}.get(cek, 0.0)
    pz = 0.045 * math.exp(-u / 0.12) if (t0 > 0 and cek not in ("korku", "kart")) else 0.0
    zz = 1.03 + abs(egim) * 0.9 + pz
    c.save(); c.translate(dx, dy)
    c.translate(540, 960); c.rotate(egim); c.scale(zz, zz); c.translate(-540, -960)
    SET[cek](c, t, u)
    c.restore()
    if cek not in ("kart", "korku"):
        B.renk_ayar(s, 0.25)
    if cek != "kart":
        O.vinyet(c, 0.7)
        O.gren(c, t, 0.05)
        if cek != "korku":
            hud(c, t)
            altyazilar(c, t)
        M.filigran(c, O.FILIGRAN)
    # kanca: ilk kareden dev yazı, cama vuruşlarla nabız
    if t < 3.0:
        sv = son_vurus(t)
        pul = 1 + 0.07 * math.exp(-(t - sv) / 0.08) if sv >= 0 else 1.0
        a = 1 - ramp(t, 2.7, 3.0)
        c.save(); c.translate(540, 470); c.scale(pul, pul)
        B._buyuk(c, "SAAT 3'TE PENCEREDE", 0, -60, 72, (1, 1, 1, a))
        B._buyuk(c, "BİR ÇOCUK VAR.", 0, 50, 100, (0.92, 0.06, 0.05, a))
        c.restore()
    gl = 0.0
    for t_, d, g in ((C["kotu"][0] + 1.2, 0.2, 0.5), (C["korku"][0], 0.85, 1.0), (C["bugu"][0], 0.15, 0.4)):
        if t_ <= t < t_ + d:
            gl = max(gl, g * (1 - (t - t_) / d * 0.6))
    if gl > 0:
        B.glitch(s, t, gl)
    return s


# ================================================================ ses
def cam_vurus():
    """Avuç cama çarpar: tok gövde + titreyen cam."""
    n = int(0.9 * SR); t = np.arange(n) / SR
    r = np.random.default_rng(2)
    tok = S.lp(S.kick(0.5), 220)[:n] if len(S.kick(0.5)) >= n else np.pad(S.lp(S.kick(0.5), 220), (0, n - len(S.kick(0.5))))
    cam = S.bp(r.standard_normal(n), 2500, 7000) * np.exp(-t / 0.25) * (0.6 + 0.4 * np.sin(2 * np.pi * 38 * t))
    tin = sum(np.sin(2 * np.pi * f * t) for f in (1870, 2730, 3510)) * np.exp(-t / 0.35) * 0.08
    sap = S.bp(r.standard_normal(n), 300, 3000) * np.exp(-t / 0.015)
    return tok * 1.3 + cam * 0.5 + tin + sap * 1.2


def yagmur(d):
    n = int(d * SR); r = np.random.default_rng(6)
    x = S.bp(r.standard_normal(n), 1500, 8000) * 0.12
    damla = (r.random(n) > 0.9993) * r.uniform(0.3, 1, n)
    return x + S.bp(damla, 2000, 6000) * 2.5


def gicirti(d=1.2):
    n = int(d * SR); t = np.arange(n) / SR
    f = 380 + 160 * np.sin(2 * np.pi * 0.9 * t) + 40 * np.sin(2 * np.pi * 7 * t)
    saw = 2 * ((np.cumsum(f) / SR) % 1) - 1
    am = (np.sin(2 * np.pi * 23 * t) > 0) * 0.6 + 0.4
    return S.bp(saw * am, 300, 2500) * np.sin(np.pi * t / d) * 0.6


def alev_puf():
    n = int(0.5 * SR); t = np.arange(n) / SR
    return S.lp(np.random.default_rng(3).standard_normal(n), 500) * np.exp(-t / 0.1) * 1.4


def parmak_cam(d):
    """Buğulu camda parmak gıcırtısı."""
    n = int(d * SR); t = np.arange(n) / SR
    r = np.random.default_rng(13)
    f = 1800 + 900 * np.sin(2 * np.pi * 1.7 * t)
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * (np.sin(2 * np.pi * 3.1 * t) > -0.2)
    return (tone * 0.12 + S.bp(r.standard_normal(n), 3000, 9000) * 0.08) * np.minimum(t / 0.05, 1) * np.clip((d - t) / 0.1, 0, 1)


def miks(yol):
    m = S.Miks(TOPLAM)
    m.put(m.muz, B.drone(TOPLAM - 0.2, 52, 1.0), 0.0, 1.0)
    m.put(m.sfx, yagmur(C["korku"][0]), 0.0, 0.7, -0.1)
    m.put(m.sfx, S.lp(B.ruzgar(TOPLAM), 1000), 0.0, 0.5)
    m.put(m.sfx, B.vurgu(2.0, 1.0), 0.0, 1.0)
    for v in C["vur"]:
        m.put(m.sfx, cam_vurus(), v, 1.5)
    for t0, cek in CEK[1:]:
        if cek not in ("korku", "kart", "uyari", "bugu"):
            m.put(m.sfx, S.whoosh(0.28), max(0, t0 - 0.12), 0.35)
    m.put(m.sfx, B.kalp_hiz(85, 140, C["uyari"][0] - C["C12"][0]) if hasattr(B, "kalp_hiz") else
          B3.kalp_hiz(85, 140, C["uyari"][0] - C["C12"][0]), C["C12"][0], 0.7)
    m.put(m.sfx, B3.yukselen(C["uyari"][0] - C["C13"][0] + 0.2), C["C13"][0] - 0.2, 0.5)
    # uyarı: alev püfü + sandalye gıcırtısı + darbe
    u0 = C["uyari"][0]
    m.put(m.sfx, alev_puf(), u0, 1.2)
    m.put(m.sfx, gicirti(1.3), u0 + 0.15, 1.0, -0.3)
    m.put(m.sfx, B.vurgu(1.6, 0.8), u0, 0.8)
    # çamur: fener klik, kalp yavaş ve ağır
    m.put(m.sfx, B3.klik(), C["fener_klik"], 1.0)
    m.put(m.sfx, B.kalp(60, C["korku"][0] - C["camur"][0]), C["camur"][0], 0.8)
    m.put(m.sfx, B3.yukselen(C["korku"][0] - C["kotu"][0]), C["kotu"][0], 0.45)
    # korku
    sc = B2.bolum_sfx("SFX01")
    ds = S.lp(np.interp(np.arange(0, len(sc), 0.8), np.arange(len(sc)), sc), 5000)
    m.put(m.sfx, ds[:int(1.6 * SR)], C["korku"][0], 1.4)
    m.put(m.sfx, B.vurgu(2.0, 1.3), C["korku"][0], 1.0)
    m.put(m.sfx, parmak_cam(C["F04"][1] * 0.95), C["F04"][0], 0.9, 0.1)
    m.put(m.sfx, B.vurgu(2.2, 0.6), KART, 0.6)
    # sessizlikler: K03 öncesi ve korkudan hemen önce
    B3.sessiz(m, C["kotu"][0] - 0.05, C["K03"][0] - 0.05, 0.25, 0.2)
    B3.sessiz(m, C["K03"][0] + C["K03"][1] + 0.1, C["korku"][0])
    for k in LINES:
        m.ses(vox(k), C[k][0], 1.0)
    # K03'ün altına kalın ikinci ses
    x = vox("K03")
    kalin = S.lp(np.interp(np.arange(0, len(x), 0.62), np.arange(len(x)), x), 2500)
    m.ses(kalin[:len(x)], C["K03"][0], 0.35)
    m.yaz(yol)


if os.path.exists(os.path.join(VP, "bosluk.json")):
    C, CEK, KART, TOPLAM = zaman()

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "ses":
        ses_hazirla()
        for f in (vox, bosluklar, zarf):
            f.cache_clear()
        C, CEK, KART, TOPLAM = zaman()
        os.makedirs(os.path.join(HERE, "render"), exist_ok=True)
        miks(os.path.join(HERE, "render", "audio.wav"))
        for t0, cek in CEK:
            print(f"{t0:6.2f} {cek}")
        for k in LINES:
            print(k, round(C[k][0], 2), round(C[k][1], 2))
        print(f"kart {KART:.2f} toplam {TOPLAM:.2f}")
    elif cmd == "still":
        os.makedirs(os.path.join(HERE, "kontrol"), exist_ok=True)
        for t in sys.argv[2:]:
            kare(float(t)).write_to_png(os.path.join(HERE, "kontrol", f"k_{float(t):05.2f}.png"))
    elif cmd == "render":
        M.render(kare, TOPLAM, os.path.join(HERE, "render", "GECE_BEKCISI_B4.mp4"), os.path.join(HERE, "render", "audio.wav"))
        for f in ("_liste.txt", "_video.mp4"):
            p = os.path.join(HERE, "render", f)
            if os.path.exists(p):
                os.remove(p)
        print("hazır")
