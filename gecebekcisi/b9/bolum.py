"""Gece Bekçisi – Bölüm 9 "İki Anne".

python3 bolum.py ses | still t.. | render  -> render/GECE_BEKCISI_B9.mp4
Mezarlık kapısında annesi; telefonda da annesi. Biri insan değil.
İpucu: zemheri soğuğunda kapıdakinin nefesi buhar yapmıyor.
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
import altyazi2 as A2  # noqa: E402
from ortak import M, W, H, dol, kont, elips, yuv, ease, ramp, kisi  # noqa: E402

sys.path.insert(0, O.TD)
import sesmotor as S  # noqa: E402


def _yukle(ad, yol):
    sp = importlib.util.spec_from_file_location(ad, yol)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


B = _yukle("b1bolum_b9", os.path.join(HERE, "..", "b1", "bolum.py"))
B3 = _yukle("b3bolum_b9", os.path.join(HERE, "..", "b3", "bolum.py"))
B5 = _yukle("b5bolum_b9", os.path.join(HERE, "..", "b5", "bolum.py"))
B6 = _yukle("b6bolum_b9", os.path.join(HERE, "..", "b6", "bolum.py"))
B8 = _yukle("b8bolum_b9", os.path.join(HERE, "..", "b8", "bolum.py"))

FPS = M.FPS
SR = S.SR
VP = os.path.join(HERE, "voices_p")
AF = dict(B8.AF)
AF["anne_kapi"] = "highpass=f=110,lowpass=f=7000,acompressor=threshold=-24dB:ratio=3,aecho=0.8:0.5:70|160:0.22|0.1,volume=1.25"
AF["anne_kapi_bozuk"] = (f"asetrate={int(SR * 0.97)},aresample={SR},atempo=1.031,vibrato=f=5.5:d=0.25,"
                         "highpass=f=110,lowpass=f=6500,aecho=0.8:0.55:80|170:0.25|0.12,volume=1.25")
AF["kapi_arkasi"] = (f"asetrate={int(SR * 0.95)},aresample={SR},atempo=1.053,lowpass=f=1400,highpass=f=90,"
                     "aecho=0.8:0.6:30|75:0.3|0.15,volume=1.8")

M.KARAKTER["anne_dis"] = dict(M.KARAKTER["anne"], ust="#3b3036")

LINES = {
    "A08": ("anne_tel", 1.05, ["Cemil!", "Cemil! O ben değilim!"], None),
    "K03": ("anne_kapi", 1.05, ["Cemil!", "Cemil! O ben değilim!"], None),
    "C32": ("cemil", 1.05, ["Anne?", "Anne? Sen...", "Anne? Sen... burada mısın?"], None),
    "K01": ("anne_kapi", 1.1, ["Cemil!", "Cemil! Ah! O şey evdeydi!"], None),
    "A05": ("anne_tel", 1.05, ["Cemil...", "Cemil... yatak boş.", "Pencere açık."], None),
    "C33": ("cemil", 1.08, ["Anne...", "Anne... beni uyuturken hangi şarkıyı söylerdin?"], None),
    "K02": ("anne_kapi_bozuk", 1.0, ["♪ Dandini dandini dastana"], None),
    "A06": ("anne_tel", 1.0, ["♪ Dandini dandini dastana"], None),
    "H16": ("hayri_lamba", 1.0, ["Nefesine bak, evlat."], None),
    "C34": ("cemil", 1.0, ["Nefesi...", "Nefesi... çıkmıyor."], None),
    "C35": ("cemil", 1.05, ["Kapıyı açmayacağım."], None),
    "T08": ("kapi_arkasi", 1.0, ["Anne...", "Anne... benim."], [(None, 1.92)]),
    "A03": ("anne_ev", 1.0, ["Cemil...", "Cemil... oğlum...", "Cemil... oğlum... sen misin?"], None),
}
CEMIL_L = ("C32", "C33", "C34", "C35")
KAPI_L = ("K03", "K01", "K02")
EV_L = ("A08", "A05", "A06", "A03")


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


# ================================================================ zaman
def zaman():
    C = {}; CEK = []

    def at(k, bas):
        C[k] = (bas, dur(k)); return bas + dur(k)

    def son(k):
        return C[k][0] + C[k][1] - 0.1

    CEK.append((0.0, "kanca_yuz"))
    C["yuz_ses"] = 0.04
    CEK.append((0.9, "kanca"))
    at("A08", 0.95); at("K03", 0.0)
    e = son("A08") + 0.35
    C["kanca_son"] = e
    CEK.append((e, "anne_kapi"))
    at("K01", e + 0.05); e = son("K01")
    CEK.append((e, "ev_bos"))
    C["ev_bos"] = e
    at("A05", e + 0.3); e = son("A05") + 0.25
    CEK.append((e, "cemil_yakin"))
    at("C33", e + 0.05); e = son("C33")
    CEK.append((e, "anne_kapi2"))
    at("K02", e + 0.1); e = son("K02")
    CEK.append((e, "ev_anne"))
    at("A06", e + 0.1); e = son("A06")
    CEK.append((e, "lamba"))
    C["lamba"] = e
    at("H16", e + 0.25); e = son("H16") + 0.2
    CEK.append((e, "nefes"))
    C["nefes"] = e
    at("C34", e + 0.7); e = son("C34")
    CEK.append((e, "cemil_geri"))
    at("C35", e + 0.05); e = son("C35")
    CEK.append((e, "gulumse"))
    C["gulumse"] = e
    C["kaybol"] = e + 1.5
    e += 2.2
    CEK.append((e, "ev_kapi"))
    C["ev_kapi"] = e
    C["tak"] = [e + 0.3 + d for d in (0.0, 0.64, 1.26)]
    at("T08", e + 2.05); e = son("T08")
    at("A03", e + 0.35); e = C["A03"][0] + C["A03"][1]
    C["kesik"] = e + 0.15
    CEK.append((C["kesik"], "siyah"))
    kart = C["kesik"] + 0.7
    CEK.append((kart, "kart"))
    return C, CEK, kart, kart + 3.8


def agiz(t, k):
    if k not in C:
        return 0.0
    s, d = C[k]
    if not (s <= t < s + d):
        return 0.0
    z = zarf(k); i = int((t - s) * FPS)
    return float(z[min(i, len(z) - 1)])


def agiz_l(t, ks):
    return max([agiz(t, k) for k in ks] + [0.0])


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


def st_cemil(t, ifade="endise", **kw):
    a = agiz_l(t, CEMIL_L)
    ten = M.KARAKTER["cemil"]["ten"]

    def on(c, a=a):
        for sx in (-1, 1):
            c.move_to(sx * 42 - 26, -146); c.curve_to(sx * 42 - 12, -128, sx * 42 + 12, -128, sx * 42 + 26, -146)
            c.set_source_rgba(0.3, 0.2, 0.35, 0.55); c.set_line_width(7); c.stroke()
        B5._agiz_ciz(c, a, ten)

    st = dict(ifade=ifade, bak=(0, 0), kirp=((t * 0.31) % 1.0) < 0.04 and t > 3, agiz=0.0, on_ciz=on,
              bob=3 * math.sin(t * 5.5) - 3 * a, bas_aci=0.0 if a > 0.05 else 1.5 * math.sin(t * 2.7))
    st.update(kw)
    return st


def st_anne(t, ks, ifade="endise", **kw):
    a = agiz_l(t, ks)
    st = dict(ifade=ifade, bak=(0, 0), kirp=((t * 0.27) % 1.0) < 0.04, agiz=a, bob=2 * math.sin(t * 3))
    st.update(kw)
    return st


# ================================================================ dünya
def kar(c, t, x0, x1, n, seed, hiz, boy, a, ruzgar=220):
    """Lapa lapa kar; derinlik katmanı için boy/hız/alfa farklı çağrılır."""
    r = np.random.default_rng(seed)
    xs, ys, ph = r.uniform(0, 1, n), r.uniform(0, 1, n), r.uniform(0, 6.3, n)
    w = x1 - x0
    for i in range(n):
        y = (ys[i] * (H + 200) + hiz * t) % (H + 200) - 100
        x = x0 + (xs[i] * (w + 300) + ruzgar * t + 18 * math.sin(t * 2 + ph[i])) % (w + 300) - 150
        g = cairo.RadialGradient(x, y, 0, x, y, boy)
        g.add_color_stop_rgba(0, 0.95, 0.97, 1, a); g.add_color_stop_rgba(1, 0.95, 0.97, 1, 0)
        c.arc(x, y, boy, 0, 6.3); c.set_source(g); c.fill()


def kar_on(c, t, x0=0, x1=W):
    kar(c, t, x0, x1, 16, 12, 560, 14, 0.45, 420)


def kar_arka(c, t, x0=0, x1=W):
    kar(c, t, x0, x1, 80, 11, 230, 5, 0.55, 200)


def demir_kapi(c, x0, x1, y0, y1, sars, ara=80):
    c.rectangle(x0, y0 + 60, x1 - x0, 24); dol(c, "#15161a", 4)
    c.rectangle(x0, y1 - 320, x1 - x0, 24); dol(c, "#15161a", 4)
    for i, x in enumerate(np.arange(x0 + 20, x1, ara)):
        dx = sars * math.sin(i * 1.7)
        c.rectangle(x + dx - 10, y0, 20, y1 - y0); dol(c, "#1c1d22", 4)
        c.move_to(x + dx - 20, y0); c.line_to(x + dx, y0 - 55); c.line_to(x + dx + 20, y0); c.close_path(); dol(c, "#1c1d22", 4)
        c.rectangle(x + dx - 3, y0, 4, y1 - y0); c.set_source_rgba(0.55, 0.6, 0.75, 0.35); c.fill()
        # demirde kar birikintisi
        elips(c, x + dx, y0 + 58, 16, 6); c.set_source_rgba(0.9, 0.93, 1, 0.7); c.fill()


def zemin_kar(c, y, x0=0, x1=W):
    g = cairo.LinearGradient(0, y, 0, H)
    g.add_color_stop_rgb(0, 0.55, 0.6, 0.72); g.add_color_stop_rgb(1, 0.3, 0.33, 0.42)
    c.rectangle(x0, y, x1 - x0, H - y); c.set_source(g); c.fill()


def dis_arka(c, t, x0=0, x1=W, ay=(760, 520)):
    B3.gece_disari(c, x0, 0, x1 - x0, H, t, ay)
    zemin_kar(c, 1560, x0, x1)
    kar_arka(c, t, x0, x1)


def el_kapat(c, st, x, y, s, ten):
    for hx_, hy_ in st["_el"].values():
        elips(c, x + hx_ * s, y + hy_ * s, 30 * s / 1.25, 34 * s / 1.25); dol(c, ten, 4)


def anne_kapida(c, t, x, y, s, ifade="panik", sars=0.0, ks=KAPI_L, gulus=0.0, bak=(0.1, 0)):
    """Kapıdaki anne: demirleri tutuyor; NEFES BUHARI YOK."""
    st = st_anne(t, ks, ifade if gulus < 0.5 else "gulumse", bak=bak, bob=4 * math.sin(t * 20) * (sars > 1),
                 bas_aci=3 * math.sin(t * 13) * (sars > 1) + 12 * gulus, eller={"sol": (-150, -40), "sag": (150, -40)})
    kisi(c, x, y, s, "anne_dis", st, t)
    return st


def cemil_fenerli(c, t, x, y, s, ifade="endise", nefes_a=0.7, **kw):
    st = st_cemil(t, ifade, eller={"sol": (-140, 330), "sag": (120, 360)}, **kw)
    kisi(c, x, y, s, "cemil", st, t)
    lx, ly = st["_el"]["sol"]
    lx, ly = x + lx * s, y + ly * s
    c.move_to(lx, ly - 10); c.line_to(lx, ly + 40); kont(c, 4, (0.2, 0.18, 0.15))
    sal = 0.15 * math.sin(t * 2.3)
    B.lamba(c, lx + 60 * sal, ly + 130 * s / 1.6, 1.0, t)
    O.nefes(c, x - 10 * s, y - 90 * s, t, 1.1 * s, nefes_a, 1.4)
    return (lx, ly + 130 * s / 1.6)


# ================================================================ setler
def set_kanca(c, t, u):
    """KANCA: sol kapıda anne, sağ telefonda anne. İkisi aynı anda bağırıyor."""
    c.save(); c.rectangle(0, 0, 535, H); c.clip()
    dis_arka(c, t, 0, 540, (380, 520))
    sars = 7 * math.sin(t * 38) * (0.6 + 0.4 * math.sin(t * 5))
    x, y, s = 270 + sars * 0.6, 1230, 1.25
    st = anne_kapida(c, t, x, y, s, "bos", sars, ())
    demir_kapi(c, 0, 540, 520, H, sars, 70)
    el_kapat(c, st, x, y, s, M.KARAKTER["anne"]["ten"])
    kar_on(c, t, 0, 540)
    O.karanlik(c, isiklar=[(270, 950, 640, 0.85), (380, 520, 260, 0.8)], taban=0.82, renk=(0.0, 0.01, 0.05))
    c.restore()
    c.save(); c.rectangle(545, 0, 535, H); c.clip()
    c.translate(540, 0)
    B8.ev_ic(c, t)
    yuv(c, 300, 380, 200, 260, 8); dol(c, "#0f1a36", 6)
    c.save(); c.rectangle(306, 386, 188, 248); c.clip(); kar(c, t, 300, 500, 18, 3, 200, 4, 0.7); c.restore()
    x, y, s = 250, 1230, 1.25
    st = st_anne(t, ("A08",), "panik", bak=(-0.2, 0), bas_aci=-2 * math.sin(t * 11),
                 eller={"sol": (-110, 380), "sag": (100, -110)})
    kisi(c, x, y, s, "anne", st, t)
    hx_, hy_ = st["_el"]["sag"]
    B8.telefon(c, x + hx_ * s + 10, y + hy_ * s - 40, 0.28, "CEMİL", "00:07")
    c.translate(-540, 0)
    O.karanlik(c, isiklar=[(810, 980, 520, 0.9), (940, 510, 200, 0.6)], taban=0.86, renk=(0.02, 0.01, 0.02))
    O.isik_parla(c, 870, 940, 300, (0.6, 0.85, 1), 0.25 + 0.05 * math.sin(t * 30))
    c.restore()
    c.rectangle(533, 0, 14, H); c.set_source_rgb(0.85, 0.05, 0.05); c.fill()
    for xx, tag in ((270, "KAPIDA"), (810, "TELEFONDA")):
        c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(38)
        e = c.text_extents(tag)
        yuv(c, xx - e.x_advance / 2 - 18, 1640, e.x_advance + 36, 60, 14); c.set_source_rgba(0, 0, 0, 0.65); c.fill()
        c.move_to(xx - e.x_advance / 2, 1683); c.set_source_rgb(1, 0.82, 0.25); c.show_text(tag); c.restore()


def kapi_yuz(c, x, y, s, t, gul=1.0, egik=None):
    """Kapıdaki şeyin yakın yüzü (anne kılığı). gul 0: normal anne, 1: kulaklara uzanan gülüş, simsiyah göz."""
    ten = (0.86, 0.75, 0.66)
    egik = (0.42 * ease(gul)) if egik is None else egik
    c.save(); c.translate(x, y); c.rotate(egik); c.scale(s, s)
    # saç arkası
    c.move_to(-300, -40); c.curve_to(-330, -420, 330, -420, 300, -40); c.line_to(330, 520); c.curve_to(150, 560, -150, 560, -330, 520)
    c.close_path(); c.set_source_rgb(0.1, 0.07, 0.05); c.fill()
    # yüz (gülerken aşağı uzar)
    uz = 1 + 0.12 * gul
    c.save(); c.scale(1, uz)
    elips(c, 0, 0, 230, 270); c.set_source_rgb(*[v * (1 - 0.18 * gul) for v in ten]); c.fill_preserve(); kont(c, 6, (0.15, 0.1, 0.08))
    c.restore()
    # yüz gölgeleri: çökük göz altları
    for sx in (-1, 1):
        g = cairo.RadialGradient(sx * 85, -30, 10, sx * 85, -30, 110)
        g.add_color_stop_rgba(0, 0.2, 0.05, 0.08, 0.55 * gul); g.add_color_stop_rgba(1, 0.2, 0.05, 0.08, 0)
        c.arc(sx * 85, -30, 110, 0, 6.3); c.set_source(g); c.fill()
    # kâkül + pembe saç bandı
    c.move_to(-235, -120); c.curve_to(-200, -300, 200, -300, 235, -120); c.curve_to(120, -200, -120, -200, -235, -120)
    c.set_source_rgb(0.1, 0.07, 0.05); c.fill()
    c.move_to(-225, -170); c.curve_to(-160, -300, 160, -300, 225, -170); c.set_source_rgb(0.85, 0.42, 0.45); c.set_line_width(26); c.stroke()
    # gözler
    for sx in (-1, 1):
        gx, gy = sx * 88, -40
        if gul < 0.5:
            elips(c, gx, gy, 44, 30); c.set_source_rgb(0.97, 0.97, 0.95); c.fill_preserve(); kont(c, 4, (0.1, 0.08, 0.06))
            elips(c, gx, gy, 18, 18); c.set_source_rgb(0.2, 0.13, 0.1); c.fill()
        k = ease(ramp(gul, 0.35, 0.8))
        if k > 0:
            elips(c, gx, gy + 2, 48 + 6 * k, 34 + 10 * k); c.set_source_rgba(0.0, 0.0, 0.0, k); c.fill()
            r = 9 + 2 * math.sin(t * 9)
            g = cairo.RadialGradient(gx, gy, 0, gx, gy, 60)
            g.add_color_stop_rgba(0, 1, 0.15, 0.1, 0.9 * k); g.add_color_stop_rgba(0.25, 1, 0.1, 0.05, 0.35 * k); g.add_color_stop_rgba(1, 1, 0, 0, 0)
            c.arc(gx, gy, 60, 0, 6.3); c.set_source(g); c.fill()
            elips(c, gx, gy, r, r); c.set_source_rgba(1, 0.3, 0.2, k); c.fill()
    # burun
    c.move_to(0, 10); c.line_to(-12, 70); c.line_to(8, 74); c.set_source_rgba(0.3, 0.18, 0.12, 0.6); c.set_line_width(4); c.stroke()
    # ağız: küçük gülümsemeden kulaklara uzanan yarığa
    gw = 60 + 150 * ease(gul); gy = 125 + 20 * gul; ac = 12 + 70 * ease(gul)
    c.move_to(-gw, gy - 20 * gul); c.curve_to(-gw * 0.5, gy + ac, gw * 0.5, gy + ac, gw, gy - 20 * gul)
    c.curve_to(gw * 0.5, gy + ac * 0.35, -gw * 0.5, gy + ac * 0.35, -gw, gy - 20 * gul); c.close_path()
    c.set_source_rgb(0.12, 0.02, 0.03); c.fill_preserve(); kont(c, 4, (0.08, 0.02, 0.02))
    if gul > 0.4:  # dişler
        n = 14
        for i in range(n):
            px = -gw * 0.85 + i * (1.7 * gw / (n - 1))
            yy = gy + ac * 0.36 - 4 * abs(px / gw)
            c.move_to(px - 7, yy); c.line_to(px + 7, yy); c.line_to(px, yy + 22 * (gul - 0.3)); c.close_path()
            c.set_source_rgba(0.92, 0.88, 0.78, min(1, (gul - 0.4) * 3)); c.fill()
        for sx in (-1, 1):  # gerilmiş deri çizgileri
            c.move_to(sx * gw, gy - 20 * gul); c.curve_to(sx * (gw + 25), gy - 45, sx * (gw + 30), gy - 70, sx * (gw + 20), gy - 95)
            c.set_source_rgba(0.25, 0.1, 0.1, 0.6 * gul); c.set_line_width(4); c.stroke()
    c.restore()


def set_kanca_yuz(c, t, u, gul=None):
    """KANCA ilk kare: kapıdaki şey yüzünü demirlerin arasından itiyor."""
    dis_arka(c, t, 0, W, (820, 380))
    z = 1.0 + 0.18 * ease(u / 0.9)
    sars = 10 * math.sin(t * 40)
    c.save(); c.translate(540, 1000); c.scale(z, z); c.translate(-540, -1000)
    kapi_yuz(c, 540 + sars * 0.4, 1170, 1.4, t, 1.0 if gul is None else gul)
    demir_kapi(c, -80, W + 80, 300, H + 200, sars, 300)
    c.restore()
    kar_on(c, t)
    O.karanlik(c, isiklar=[(540, 1000, 900, 0.92)], taban=0.85, renk=(0.0, 0.01, 0.05))


def set_cemil_kapi(c, t, u):
    """Annenin tarafından: demirlerin arkasında fenerli Cemil; nefesi buhar yapıyor."""
    B.arka_mezarlik(c, t, 1300, (240, 420))
    zemin_kar(c, 1600)
    kar_arka(c, t)
    z = 1 + 0.05 * ease(u / 3)
    c.save(); c.translate(540, 1100); c.scale(z, z); c.translate(-540, -1100)
    lx, ly = cemil_fenerli(c, t, 560, 1240, 1.55, "saskin", 0.8, bak=(0, 0.1))
    c.restore()
    demir_kapi(c, 0, W, 430, H, 0.0, 150)
    kar_on(c, t)
    O.karanlik(c, isiklar=[(560, 1000, 900, 0.95), (240, 420, 300, 0.6)], taban=0.86, renk=(0.0, 0.01, 0.05))
    O.isik_parla(c, 560, 1150, 620, (1, 0.72, 0.38), 0.3)


def set_anne_kapi(c, t, u, mod="yalvar"):
    """Cemil'in tarafından: demirlerin ardında anne; kar yağıyor, nefes yok."""
    dis_arka(c, t, 0, W, (820, 420))
    yalvar = mod == "yalvar"
    sars = 9 * math.sin(t * 36) * (1 if yalvar else 0.0)
    z = 1.0 + 0.08 * ease(u / 3)
    c.save(); c.translate(540, 1100); c.scale(z, z); c.translate(-540, -1100)
    x, y, s = 540 + sars * 0.5, 1270, 1.8
    st = anne_kapida(c, t, x, y, s, "panik" if yalvar else "uzgun", sars + (2 if yalvar else 0),
                     ("K01",) if yalvar else ("K02",), bak=(0, 0) if yalvar else (0.2, 0.1))
    demir_kapi(c, -40, W + 40, 380, H, sars, 160)
    el_kapat(c, st, x, y, s, M.KARAKTER["anne"]["ten"])
    c.restore()
    kar_on(c, t)
    O.karanlik(c, isiklar=[(540, 900, 820, 0.9), (820, 420, 300, 0.6)], taban=0.86, renk=(0.0, 0.01, 0.05))
    O.isik_parla(c, 540, 1100, 650, (1, 0.72, 0.38), 0.15)


def oda_pencere(c, t, x, y, w, h, acik=1.0):
    """Açık pencere: dışarıda kar, perde rüzgârla dalgalanıyor."""
    yuv(c, x - 12, y - 12, w + 24, h + 24, 8); dol(c, "#4a3424", 5)
    c.save(); c.rectangle(x, y, w, h); c.clip()
    g = cairo.LinearGradient(0, y, 0, y + h); g.add_color_stop_rgb(0, 0.07, 0.1, 0.22); g.add_color_stop_rgb(1, 0.15, 0.18, 0.3)
    c.rectangle(x, y, w, h); c.set_source(g); c.fill()
    kar(c, t, x, x + w, 26, 5, 260, 6, 0.8, 300)
    c.restore()
    # açık kanat
    c.move_to(x + w, y); c.line_to(x + w + 90 * acik, y + 30); c.line_to(x + w + 90 * acik, y + h - 30); c.line_to(x + w, y + h)
    c.close_path(); c.set_source_rgba(0.6, 0.7, 0.9, 0.25); c.fill_preserve(); kont(c, 5, (0.3, 0.2, 0.15))
    # perde
    for k in range(2):
        xs = x - 30 + k * (w + 30)
        c.move_to(xs, y - 20)
        for j in range(12):
            yy = y - 20 + j * (h + 120) / 11
            c.line_to(xs + 40 * math.sin(t * 3 + j * 0.6 + k) * (j / 11) * acik + (60 if k == 0 else -60) * (j / 11) * acik, yy)
        c.line_to(xs + (60 if k == 0 else -60), y + h + 100); c.line_to(xs + 70 * (1 if k == 0 else -1), y - 20); c.close_path()
        c.set_source_rgba(0.85, 0.82, 0.75, 0.75); c.fill()


def toynak_izi(c, x, y, s, a=1.0, aci=0.0):
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    for sx in (-1, 1):
        c.move_to(sx * 4, -22); c.curve_to(sx * 26, -22, sx * 28, 18, sx * 6, 22); c.close_path()
        c.set_source_rgba(0.18, 0.12, 0.07, 0.85 * a); c.fill()
    c.restore()


def set_ev_bos(c, t, u):
    """Annenin evi, Cemil'in odası: yatak boş, pencere açık, yerde çamurlu toynak izleri."""
    B8.ev_ic(c, t)
    z = 1 + 0.12 * ease(u / 3.5)
    c.save(); c.translate(560, 1300); c.scale(z, z); c.translate(-560, -1300)
    oda_pencere(c, t, 640, 480, 260, 420)
    # boş yatak: düz battaniye, çökmüş yastık
    c.save(); c.translate(400, 1380)
    yuv(c, -460, -260, 50, 380, 10); dol(c, "#5a3a22", 5)
    yuv(c, 420, -120, 40, 240, 8); dol(c, "#5a3a22", 5)
    yuv(c, -420, -20, 850, 90, 10); dol(c, "#e6e0d4", 4)
    yuv(c, -400, -70, 200, 60, 30); dol(c, "#f0ece4", 4)
    c.move_to(-200, -20); c.curve_to(-100, -60, 200, -50, 330, -30); c.line_to(430, 60); c.line_to(-200, 60); c.close_path()
    dol(c, "#5a3e4c", 4)
    c.restore()
    # izler yataktan pencereye
    for i in range(7):
        p = i / 6
        a = ramp(u, 0.3 + i * 0.12, 0.5 + i * 0.12)
        toynak_izi(c, 560 + 220 * p + (14 if i % 2 else -14), 1720 - 640 * p, 1.4 - 0.6 * p, a, -0.5)
    c.restore()
    kar(c, t, 600, 1000, 10, 8, 180, 6, 0.6, 260)
    B8.gece_isik(c, 620, 1100, 1000, 0.84, ((760, 700, 400, 0.7),))
    O.isik_parla(c, 760, 700, 500, (0.6, 0.7, 1), 0.15)


def set_cemil_yakin(c, t, u, ifade="endise", buhar=0.9):
    B.arka_mezarlik(c, t, 1300, (820, 420))
    zemin_kar(c, 1650)
    kar_arka(c, t)
    z = 1.0 + 0.06 * ease(u / 3)
    c.save(); c.translate(540, 1100); c.scale(z, z); c.translate(-540, -1100)
    lx, ly = cemil_fenerli(c, t, 540, 1420, 2.1, ifade, buhar, bak=(0.3, 0))
    c.restore()
    kar_on(c, t)
    O.karanlik(c, isiklar=[(520, 1050, 950, 0.95), (lx, ly, 500, 0.9)], taban=0.86, renk=(0.0, 0.01, 0.05))
    O.isik_parla(c, 520, 1150, 650, (1, 0.72, 0.38), 0.3)


def set_ev_anne(c, t, u):
    """Evde telefondaki anne, gece lambası; ninni söylüyor, gözleri dolu."""
    B8.ev_ic(c, t)
    B8.cerceve_foto(c, 820, 620, 1.0)
    z = 1 + 0.06 * ease(u / 3)
    c.save(); c.translate(540, 900); c.scale(z, z); c.translate(-540, -900)
    x, y, s = 500, 1420, 2.3
    st = st_anne(t, EV_L, "uzgun", bak=(-0.3, 0.1), eller={"sol": (-110, 380), "sag": (100, -110)})
    kisi(c, x, y, s, "anne", st, t)
    hx_, hy_ = st["_el"]["sag"]
    B8.telefon(c, x + hx_ * s + 10, y + hy_ * s - 40, 0.22 * s, "CEMİL", "01:%02d" % int(t % 60))
    c.restore()
    B8.gece_isik(c, 540, 900, 900, 0.86, ((820, 620, 260, 0.5),))
    O.isik_parla(c, 620, 860, 400, (0.6, 0.85, 1), 0.18)


def set_lamba(c, t, u):
    """Fener yakın: alev titrer, camda Hayri'nin silik yüzü belirir."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.02, 0.02, 0.04); c.fill()
    kar_arka(c, t)
    tit = 0.55 + 0.45 * abs(math.sin(t * 23) * math.sin(t * 7.3))
    B6.lamba_buyuk(c, 540, 1050, 2.4, t, tit, 0.05 * math.sin(t * 3), catlak=1.0)
    a = 0.45 * ramp(u, 0.3, 0.9)
    if a > 0:
        O.hayalet(c, 540, 1080, 0.55, a, t) if False else None
        st = dict(ifade="uzgun", bak=(0, 0), kirp=False, agiz=agiz(t, "H16"), bob=0)
        c.push_group()
        kisi(c, 540, 1150, 0.7, "hayri", st, t)
        c.pop_group_to_source(); c.paint_with_alpha(a)
    O.isik_parla(c, 540, 1000, 600 * tit, (1, 0.72, 0.38), 0.35 * tit)
    kar_on(c, t)


def set_nefes(c, t, u):
    """İpucu: solda Cemil (buhar), sağda kapıdaki anne (buhar YOK). Halka + yazı."""
    c.save(); c.rectangle(0, 0, 535, H); c.clip()
    B.arka_mezarlik(c, t, 1300, (300, 420)); kar_arka(c, t, 0, 540)
    st = st_cemil(t, "panik", bak=(0.5, 0))
    kisi(c, 270, 1250, 1.6, "cemil", st, t)
    for of in (0.0, 0.45, 0.9):
        O.nefes(c, 270 - 10, 1250 - 80 * 1.6, t + of, 2.0, 1.5, 1.35)
    O.karanlik(c, isiklar=[(270, 1000, 650, 0.9)], taban=0.82, renk=(0.0, 0.01, 0.05))
    O.isik_parla(c, 270, 1100, 400, (1, 0.72, 0.38), 0.2)
    c.restore()
    c.save(); c.rectangle(545, 0, 535, H); c.clip()
    dis_arka(c, t, 540, W, (900, 420))
    st = anne_kapida(c, t, 810, 1250, 1.6, "bos", 0.0, ("K02",), bak=(-0.4, 0))
    demir_kapi(c, 540, W, 520, H, 0.0, 120)
    el_kapat(c, st, 810, 1250, 1.6, M.KARAKTER["anne"]["ten"])
    O.karanlik(c, isiklar=[(810, 1000, 650, 0.9)], taban=0.82, renk=(0.0, 0.01, 0.05))
    c.restore()
    c.rectangle(533, 0, 14, H); c.set_source_rgb(0.85, 0.05, 0.05); c.fill()
    kar_on(c, t)
    a = ramp(u, 0.5, 0.8)
    if a > 0:
        for x_, ok in ((260, True), (810, False)):
            r = 120 + 8 * math.sin(t * 8)
            c.arc(x_, 1250 - 70 * 1.6, r, 0, 6.3)
            c.set_source_rgba(*((0.3, 1, 0.5) if ok else (1, 0.15, 0.1)), a); c.set_line_width(9); c.stroke()
    if a > 0:
        c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(46)
        for x_, s_, col in ((270, "BUHAR VAR", (0.5, 1, 0.6)), (810, "NEFES YOK", (1, 0.2, 0.15))):
            e = c.text_extents(s_)
            yuv(c, x_ - e.x_advance / 2 - 16, 690, e.x_advance + 32, 66, 14); c.set_source_rgba(0, 0, 0, 0.7 * a); c.fill()
            c.move_to(x_ - e.x_advance / 2, 738); c.set_source_rgba(*col, a); c.show_text(s_)
        c.restore()


def set_cemil_geri(c, t, u):
    """Cemil geri adım atar; fener sallanır."""
    B.arka_mezarlik(c, t, 1300, (820, 420))
    zemin_kar(c, 1650); kar_arka(c, t)
    p = ease(ramp(u, 0, 1.2))
    s = 2.0 - 0.35 * p
    lx, ly = cemil_fenerli(c, t, 540, 1420 - 120 * p, s, "kizgin", 0.9, bak=(0, 0))
    kar_on(c, t)
    O.karanlik(c, isiklar=[(520, 1050, 900, 0.95), (lx, ly, 500, 0.9)], taban=0.86, renk=(0.0, 0.01, 0.05))
    O.isik_parla(c, 520, 1150, 600, (1, 0.72, 0.38), 0.3)


def set_gulumse(c, t, u):
    """Kapıdaki anne yavaşça gülümser, gözleri kararır, karın içinde silinir."""
    dis_arka(c, t, 0, W, (820, 420))
    kay = ramp(t, C["kaybol"], C["kaybol"] + 0.6)
    gul = ease(ramp(u, 0.15, 1.2))
    z = 1.0 + 0.15 * ease(u / 1.6)
    c.save(); c.translate(540, 1000); c.scale(z, z); c.translate(-540, -1000)
    c.push_group()
    kapi_yuz(c, 540, 1050, 1.35, t, gul)
    c.pop_group_to_source(); c.paint_with_alpha(1 - kay)
    if kay > 0:
        for i in range(4):
            toynak_izi(c, 480 + (i % 2) * 90, 1800 - i * 70, 1.2, ramp(kay, i * 0.15, i * 0.15 + 0.2))
    demir_kapi(c, -40, W + 40, 300, H + 200, 0.0, 260)
    c.restore()
    kar_on(c, t)
    O.karanlik(c, isiklar=[(540, 1000, 820, 0.92)], taban=0.86, renk=(0.0, 0.01, 0.05))


def set_ev_kapi(c, t, u):
    """Annenin evi: dış kapı vurulur; annesi kapıya döner. 'Anne... benim.'"""
    B8.ev_ic(c, t)
    # dış kapı solda
    tak = max([math.exp(-(t - k) / 0.06) if t >= k else 0 for k in C["tak"]] + [0])
    dx = 6 * tak
    c.rectangle(60 + dx, 420, 360, 1080); dol(c, "#4a3020", 6)
    for yy in (520, 900, 1250):
        c.rectangle(100 + dx, yy, 280, 200); kont(c, 4, (0.25, 0.15, 0.1))
    elips(c, 360 + dx, 980, 18, 18); dol(c, "#b08d3a", 3)
    elips(c, 240 + dx, 620, 10, 10); c.set_source_rgba(0.7, 0.8, 1, 0.5 + 0.4 * tak); c.fill()  # kapı gözü
    c.rectangle(60, 1490, 360, 10); c.set_source_rgba(0.6, 0.75, 1, 0.5); c.fill()  # kapı altı soğuk ışık
    z = 1 + 0.1 * ease(u / 3)
    c.save(); c.translate(700, 1000); c.scale(z, z); c.translate(-700, -1000)
    x, y, s = 760, 1380, 2.0
    st = st_anne(t, ("A03",), "saskin", bak=(-0.8, 0), bas_aci=-6, eller={"sol": (-110, 380), "sag": (100, -110)})
    kisi(c, x, y, s, "anne", st, t)
    hx_, hy_ = st["_el"]["sag"]
    B8.telefon(c, x + hx_ * s + 10, y + hy_ * s - 40, 0.44, "CEMİL", "BAĞLANTI YOK", (0.9, 0.35, 0.3))
    if aktif(t, "T08"):
        M.ter(c, x + 150, y - 520, 1.3, 1.0)
    c.restore()
    B8.gece_isik(c, 560, 1000, 900, 0.88, ((240, 1490, 260, 0.6),))
    if tak > 0.3:
        c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, 0.05 * tak); c.fill()


def set_siyah(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.01, 0.01, 0.02); c.fill()


def set_kart(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.01, 0.01, 0.02); c.fill()
    kar(c, t, 0, W, 40, 21, 120, 5, 0.35, 80)
    B6.lamba_buyuk(c, 540, 360, 0.85, t, 1.0, catlak=1.0)
    O.isik_parla(c, 540, 360, 300, (1, 0.72, 0.38), 0.3)
    a = ramp(u, 0.0, 0.3)
    M.altyazi(c, "KURAL 7: Nefes almayanla konuşma.", 620, "#ff4a3a", a=a, boyut=46)
    sc = 0.7 + 0.3 * ease(ramp(u, 0.3, 0.65))
    c.save(); c.translate(540, 830); c.scale(sc, sc)
    B._buyuk(c, "HAYRİ'NİN", 0, -70, 100, (1, 1, 1, ramp(u, 0.3, 0.5)))
    B._buyuk(c, "31 GECESİ KALDI.", 0, 60, 92, (0.9, 0.08, 0.06, ramp(u, 0.3, 0.5)))
    c.restore()
    a = ramp(u, 0.9, 1.3)
    if a > 0:
        M.altyazi(c, "Sen kapıyı açar mıydın?", 1100, "#ffffff", a=a, boyut=50)
        M.altyazi(c, "EVET ya da HAYIR yaz.", 1175, "#ffd23f", a=a, boyut=46)
    a = ramp(u, 1.5, 1.9)
    if a > 0:
        M.altyazi(c, "10. GECE YAKINDA", 1390, "#ff4a3a", a=a, boyut=56)
        M.altyazi(c, "Mezarlık bekçisi. Kurallara uymazsa sabahı göremez.", 1500, "#bbbbbb", a=a * 0.9, boyut=36)
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(40)
    e = c.text_extents(O.FILIGRAN); c.move_to(540 - e.x_advance / 2, 1730)
    c.set_source_rgba(1, 1, 1, 0.85); c.show_text(O.FILIGRAN); c.restore()


SET = {"kanca_yuz": set_kanca_yuz, "kanca": set_kanca, "cemil_kapi": set_cemil_kapi, "anne_kapi": set_anne_kapi,
       "ev_bos": set_ev_bos, "cemil_yakin": set_cemil_yakin,
       "anne_kapi2": lambda c, t, u: set_anne_kapi(c, t, u, "ninni"),
       "ev_anne": set_ev_anne, "lamba": set_lamba, "nefes": set_nefes, "cemil_geri": set_cemil_geri,
       "gulumse": set_gulumse, "ev_kapi": set_ev_kapi, "siyah": set_siyah, "kart": set_kart}


# ================================================================ HUD / yazılar
def saat(t):
    return "03:10" if t < C["lamba"] else "03:11"


def hud(c, t):
    m = saat(t)
    c.save()
    yuv(c, 380, 150, 320, 150, 22); c.set_source_rgba(0, 0, 0, 0.6); c.fill()
    c.select_font_face("DejaVu Sans Mono", 0, 1); c.set_font_size(76)
    goster = m if (int(t * 2) % 2 == 0) else m.replace(":", " ")
    e = c.text_extents(m)
    c.move_to(540 - e.x_advance / 2, 232); c.set_source_rgba(0.95, 0.95, 1, 0.95); c.show_text(goster)
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    e = c.text_extents("GECE 9")
    c.move_to(540 - e.x_advance / 2, 285); c.set_source_rgba(1, 0.2, 0.15, 0.95); c.show_text("GECE 9")
    c.restore()


RENK = {"A08": "#ffe0c0", "A05": "#ffe0c0", "A06": "#ffe0c0", "A03": "#ffe0c0",
        "K03": "#ff9a8a", "K01": "#ff9a8a", "K02": "#ff9a8a", "T08": "#ff4a3a", "H16": "#ffd23f"}


VURGU = {"C": (1.0, 0.55, 0.1), "A": (1.0, 0.82, 0.25), "K": (1.0, 0.22, 0.15), "T": (1.0, 0.22, 0.15),
         "H": (0.55, 0.85, 1.0)}


@functools.lru_cache(None)
def hiz():
    return json.load(open(os.path.join(VP, "hizalama.json")))


def altyazilar(c, t):
    if t < 0.9:
        A2.ciz(c, t, C["yuz_ses"], [("Cemil!", 0.0, 0.75)], VURGU["K"], son_pay=0.1, y=1720)
        return
    ak = [k for k in LINES if aktif(t, k, 0.4) and k != "K03"]
    for k in sorted(ak, key=lambda q: -C[q][0]):
        if A2.ciz(c, t, C[k][0], hiz()[k]["kelimeler"], VURGU[k[0]]):
            return


def kare(t):
    s = M.yuzey(); c = cairo.Context(s)
    t0, cek = aktif_cekim(t)
    u = t - t0
    dx, dy = 4 * math.sin(t * 1.3), 3 * math.sin(t * 1.7 + 1)
    if cek in ("kanca_yuz", "kanca", "anne_kapi", "nefes", "ev_kapi", "cemil_geri"):
        r = np.random.default_rng(int(t * 30)).uniform(-3, 3, 2); dx += r[0]; dy += r[1]
    for t_, g in [(0.0, 22), (C["kaybol"], 14), (C["kesik"], 20)] + [(k, 10) for k in C["tak"]]:
        a, b = B.sars(t, t_, g, 0.3); dx += a; dy += b
    egim = {"anne_kapi2": 0.03, "gulumse": -0.03, "ev_kapi": 0.02}.get(cek, 0.0)
    pz = 0.045 * math.exp(-u / 0.12) if (t0 > 0 and cek not in ("kart", "siyah")) else 0.0
    zz = 1.03 + abs(egim) * 0.9 + pz + (0.05 * math.exp(-t / 0.1) if cek == "kanca" else 0)
    c.save(); c.translate(dx, dy)
    c.translate(540, 960); c.rotate(egim); c.scale(zz, zz); c.translate(-540, -960)
    SET[cek](c, t, u)
    c.restore()
    if cek not in ("kart", "siyah", "kanca", "nefes", "kanca_yuz"):
        B.renk_ayar(s, 0.25)
    if cek not in ("kart", "siyah"):
        O.vinyet(c, 0.7)
        O.gren(c, t, 0.05)
        hud(c, t)
        altyazilar(c, t)
        M.filigran(c, O.FILIGRAN)
    if cek == "siyah":
        altyazilar(c, t)
    if t < C["cemil_kapi_t"]:
        pul = 1 + 0.08 * math.exp(-t / 0.1)
        a = 1 - ramp(t, C["cemil_kapi_t"] - 0.3, C["cemil_kapi_t"])
        c.save(); c.translate(540, 470); c.scale(pul, pul)
        B._buyuk(c, "ANNEM", 0, -60, 110, (1, 1, 1, a))
        B._buyuk(c, "NEFES ALMIYOR.", 0, 60, 96, (0.92, 0.06, 0.05, a))
        c.restore()
    gl = 0.0
    for t_, d, g in ((0.0, 0.1, 0.6), (C["nefes"], 0.12, 0.4), (C["kaybol"], 0.3, 0.8), (C["T08"][0], 0.15, 0.5),
                     (C["kesik"], 0.3, 0.9)):
        if t_ <= t < t_ + d:
            gl = max(gl, g * (1 - (t - t_) / d * 0.6))
    if gl > 0:
        B.glitch(s, t, gl)
    return s


# ================================================================ ses
def demir_sangirti(d, seed=4):
    r = np.random.default_rng(seed)
    out = np.zeros(int(d * SR)); t0 = 0.0
    while t0 < d - 0.1:
        n = int(0.09 * SR); tt = np.arange(n) / SR
        x = S.bp(r.standard_normal(n), 1800, 6000) * np.exp(-tt / 0.03) + np.sin(2 * np.pi * (780 + 90 * r.random()) * tt) * np.exp(-tt / 0.05) * 0.4
        i = int(t0 * SR); out[i:i + n] += x[:len(out) - i] * 0.6
        t0 += 0.12 + 0.05 * r.random()
    return out


def ruzgar(d):
    n = int(d * SR); tt = np.arange(n) / SR; r = np.random.default_rng(31)
    x = S.bp(r.standard_normal(n), 300, 1400) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.17 * tt) ** 2)
    return x * 0.25


def kapi_tak():
    n = int(0.25 * SR); tt = np.arange(n) / SR; r = np.random.default_rng(5)
    return (S.lp(S.kick(0.25), 180) * 0.9 + S.bp(r.standard_normal(n), 200, 1500) * np.exp(-tt / 0.03)) * 0.9


def gerilim(d):
    n = int(d * SR); t = np.arange(n) / SR
    out = np.zeros(n)
    tepe, bitis = C["gulumse"], C["kesik"]
    tt = 0.0
    while tt < bitis - 0.2:
        if C["nefes"] - 0.3 < tt < C["nefes"] + 0.6:
            tt += 0.3; continue
        hiz = 0.7 - 0.38 * min(1, tt / tepe)
        k = S.lp(S.kick(0.35), 130)
        i = int(tt * SR); j = min(n, i + len(k))
        out[i:j] += k[:j - i] * (0.6 + 0.6 * min(1, tt / tepe))
        tt += hiz
    yay = np.zeros(n)
    for f in (87.3, 92.5, 130.8, 138.6):
        ph = np.cumsum(f * (1 + 0.003 * np.sin(2 * np.pi * 0.25 * t))) / SR
        yay += 2 * (ph % 1) - 1
    yay = S.lp(yay, 1300) * (0.6 + 0.4 * np.sin(2 * np.pi * 6.5 * t))
    z = np.clip(t / 2.0, 0, 1) * (0.35 + 0.65 * np.clip(t / tepe, 0, 1))
    z *= np.where(t > bitis, np.exp(-(t - bitis) / 0.15), 1.0)
    return out + yay * z * 0.12


SFX = os.path.join(HERE, "..", "sfx")


@functools.lru_cache(None)
def fx(ad):
    x = S.load(os.path.join(SFX, ad + ".mp3"))
    return x / (np.abs(x).max() + 1e-9)


def dongu(x, d):
    n = int(d * SR); out = np.zeros(n); i = 0; f = int(0.5 * SR)
    while i < n:
        k = min(len(x), n - i); out[i:i + k] += x[:k]
        i += len(x) - f
    return out


def miks(yol):
    m = S.Miks(TOPLAM)
    m.put(m.muz, B.drone(TOPLAM - 0.2, 41, 1.0), 0.0, 0.45)
    # ortam: rüzgâr tüm dış sahnelerde; ev içinde kısık
    r = dongu(fx("ruzgar"), C["kesik"])
    tt = np.arange(len(r)) / SR
    ic = np.zeros(len(r))
    for t0, cek in CEK:
        if cek in ("ev_bos", "ev_anne", "ev_kapi"):
            nxt = [e for e, _ in CEK if e > t0][0]
            ic[int(t0 * SR):int(nxt * SR)] = 1
    ic = np.convolve(ic, np.ones(int(0.15 * SR)) / int(0.15 * SR), "same")
    m.put(m.sfx, r * (0.55 - 0.4 * ic), 0.0, 1.0)
    # kanca: zil + demir + darbe, ilk karede
    m.put(m.sfx, fx("vurus"), 0.0, 1.1)
    m.put(m.sfx, fx("demir_kapi"), 0.0, 0.8, -0.3)
    m.put(m.sfx, fx("gulus"), 0.3, 0.5, 0.3)
    m.put(m.sfx, fx("vurus"), 0.9, 0.7)
    m.put(m.sfx, fx("zil"), 0.9, 0.45, -0.5)
    # yüzün sesi: K03'ün ilk kelimesi, kalın ve bozuk
    x = vox("K03")[:int(0.75 * SR)]
    yav = np.interp(np.arange(0, len(x), 0.8), np.arange(len(x)), x)
    m.ses(yav * 1.0, C["yuz_ses"], 1.0)
    m.ses(np.interp(np.arange(0, len(x), 1.0), np.arange(len(x)), x) * 0.35, C["yuz_ses"] + 0.01, 1.0)
    m.put(m.sfx, fx("demir_kapi"), C["K01"][0] - 0.2, 0.7)
    m.put(m.sfx, fx("kar_adim"), CEKD["cemil_yakin"], 0.45, 0.2)
    for t0, cek in CEK[1:]:
        if cek not in ("kart", "siyah", "nefes"):
            m.put(m.sfx, S.whoosh(0.28), max(0, t0 - 0.12), 0.3)
    # kalp atışı: gerilim boyunca, giderek yükselir
    kt = dongu(fx("kalp"), C["kesik"] - 0.9)
    kt *= np.linspace(0.25, 0.8, len(kt))
    m.put(m.sfx, kt, 0.9, 1.0)
    for k in ("C33", "C34", "C35"):
        m.put(m.sfx, fx("nefes_korku"), C[k][0] - 0.6, 0.35, -0.2)
    m.put(m.sfx, fx("alev"), C["lamba"] + 0.05, 0.9)
    m.put(m.sfx, fx("vurus"), C["nefes"], 0.75)
    m.put(m.sfx, fx("yukselen"), C["gulumse"] - 0.4, 0.5)
    m.put(m.sfx, fx("gulus"), C["gulumse"] + 0.5, 0.75, 0.2)
    m.put(m.sfx, fx("vurus"), C["kaybol"], 1.0)
    m.put(m.sfx, fx("toynak"), C["kaybol"] + 0.2, 0.7, 0.4)
    m.put(m.sfx, fx("kapi_vurma")[:int(2.05 * SR)], C["tak"][0] - 0.40, 1.0, -0.4)
    m.put(m.sfx, fx("yukselen"), C["kesik"] - 4.8, 0.55)
    m.put(m.sfx, fx("vurus"), C["kesik"], 1.0)
    m.put(m.sfx, fx("hat_kesik"), C["kesik"] + 0.05, 0.6)
    m.put(m.sfx, fx("vurus"), KART, 0.5)
    B3.sessiz(m, C["nefes"] - 0.1, C["nefes"] + 0.7, 0.3, 0.5)
    B3.sessiz(m, C["ev_kapi"] - 0.1, C["tak"][0] - 0.1, 0.3, 0.4)
    for k in LINES:
        if k not in ("K03", "C32"):
            m.ses(vox(k), C[k][0], 1.0)
    m.yaz(yol)


if os.path.exists(os.path.join(VP, "bosluk.json")):
    C, CEK, KART, TOPLAM = zaman()
    CEKD = {k: v for v, k in CEK}
    C["cemil_kapi_t"] = C["kanca_son"]

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "ses":
        ses_hazirla()
        A2.hizala(VP, LINES)
        for f in (vox, bosluklar, zarf, hiz):
            f.cache_clear()
        C, CEK, KART, TOPLAM = zaman()
        CEKD = {k: v for v, k in CEK}
        C["cemil_kapi_t"] = C["kanca_son"]
        os.makedirs(os.path.join(HERE, "render"), exist_ok=True)
        miks(os.path.join(HERE, "render", "audio.wav"))
        for t0, cek in CEK:
            print(f"{t0:6.2f} {cek}")
        print(f"kart {KART:.2f} toplam {TOPLAM:.2f}")
    elif cmd == "still":
        os.makedirs(os.path.join(HERE, "kontrol"), exist_ok=True)
        for t in sys.argv[2:]:
            kare(float(t)).write_to_png(os.path.join(HERE, "kontrol", f"k_{float(t):05.2f}.png"))
    elif cmd == "render":
        M.render(kare, TOPLAM, os.path.join(HERE, "render", "GECE_BEKCISI_B9.mp4"), os.path.join(HERE, "render", "audio.wav"))
        for f in ("_liste.txt", "_video.mp4"):
            p = os.path.join(HERE, "render", f)
            if os.path.exists(p):
                os.remove(p)
        print("hazır")
