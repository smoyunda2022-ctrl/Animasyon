"""Gece Bekçisi – Bölüm 3 "Karakorşak".

python3 bolum.py ses | still t.. | render  -> render/GECE_BEKCISI_B3.mp4
B1 ve B2'nin çizim/ses yardımcılarını kullanır.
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


B = _yukle("b1bolum_b3", os.path.join(HERE, "..", "b1", "bolum.py"))
B2 = _yukle("b2bolum_b3", os.path.join(HERE, "..", "b2", "bolum.py"))

FPS = M.FPS
SR = S.SR
VP = os.path.join(HERE, "voices_p")
AF = dict(B2.AF)
AF["hayri_kapi"] = ("highpass=f=80,lowpass=f=6000,acompressor=threshold=-22dB:ratio=2.5:attack=5:release=90,"
                    "aecho=0.8:0.6:80|170:0.22|0.12")
AF["yaratik"] = (f"asetrate={int(SR * 0.8)},aresample={SR},atempo=1.25,highpass=f=50,"
                 "acompressor=threshold=-24dB:ratio=3,aecho=0.8:0.6:70|160:0.35|0.2,volume=1.3")

# anahtar: (kim, tempo, altyazı parçaları, aralıklar)
LINES = {
    "H08": ("hayri_kapi", 1.05, ["Cemil!", "Cemil! O ben değilim!"], None),
    "H08T": ("hayri_tel", 1.05, ["Cemil!", "Cemil! O ben değilim!"], None),
    "H09": ("hayri_kapi", 1.18, ["Anahtarım bende evlat...", "Ama sen \"gel\" demeden giremem."], None),
    "H10": ("hayri_tel", 1.18, ["Sakın deme!", "O Karakorşak!", "Tanıdığın sesle çağırır!"], None),
    "H11": ("hayri_kapi", 1.16, ["O kuralları sana ben öğrettim evlat..."], None),
    "H12": ("hayri_kapi", 1.14, ["Biri adını seslenirse...", "arkana dönme."], None),
    "C09": ("cemil", 1.12, ["Kural 2 neydi o zaman?"], None),
    "C10": ("cemil", 1.1, ["Tamam...", "Tamam... gel i—"], None),
    "F03": ("yaratik", 1.0, ["Az kalmıştı."], None),
    "H13": ("hayri_tel", 1.18, ["Lambayı söndürme evlat...", "Ben o ışıkla buluyorum yolumu."], None),
    "C11": ("cemil", 1.12, ["Dayı...", "Dayı... sen hastanedeydin..."], None),
    "H14": ("hayri_tel", 1.14, ["Hastanedeydim.", "3 gün önce...", "3 gün önce... öldüm.", "40 gün buradayım.",
                                "40 gün dayan."], None),
}
KAPI_H = ("H08", "H09", "H11", "H12")
TEL_H = ("H08T", "H10", "H13", "H14")
CEMIL_L = ("C09", "C10", "C11")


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
def pbas(C, k, i):
    """k satırının i. parçasının başladığı mutlak an."""
    bl = bosluklar().get(k, [])
    if i == 0 or not bl:
        return C[k][0]
    return C[k][0] + bl[min(i, len(bl)) - 1][1]


def zaman():
    C = {}; CEK = []

    def at(k, bas):
        C[k] = (bas, dur(k)); return bas + dur(k)

    def son(k):           # yankı kuyruğunu sayma: sonraki replik üst üste biner
        return C[k][0] + C[k][1] - 0.12

    CEK.append((0.0, "bolunmus"))
    at("H08T", 0.2)
    at("H08", 0.2)
    e = max(son("H08"), 2.45)
    CEK.append((e, "esik"))
    at("H09", e + 0.1)
    CEK.append((pbas(C, "H09", 1) - 0.05, "esik_ayak"))
    e = son("H09")
    CEK.append((e, "cemil_tel"))
    at("H10", e + 0.04)
    e = son("H10")
    CEK.append((e, "hayri_yakin"))
    at("H11", e + 0.08)
    e = son("H11")
    CEK.append((e, "cemil_yakin"))
    at("C09", e + 0.05)
    e = son("C09")
    CEK.append((e, "hayri_yakin"))
    at("H12", e + 0.08)
    e = son("H12")
    CEK.append((e, "cemil_yakin"))
    at("C10", e + 0.05)
    e = C["C10"][0] + C["C10"][1] - 0.05
    C["toynak"] = (e, 1.85); CEK.append((e, "toynak"))
    C["tik"] = [e + 0.5, e + 1.1]
    s = e + 1.85
    C["sirit"] = (s, 0); CEK.append((s, "sirit"))
    at("F03", s + 0.3)
    e = C["F03"][0] + C["F03"][1]
    C["carp"] = (e + 0.1, 0.75); CEK.append((e + 0.1, "carp"))
    e = e + 0.85
    CEK.append((e, "lamba"))
    C["lamba"] = (e, 0)
    at("H13", e + 0.2)
    e = son("H13")
    CEK.append((e, "cemil_tel2"))
    at("C11", e + 0.05)
    e = son("C11")
    CEK.append((e, "telefon"))
    at("H14", e + 0.1)
    CEK.append((pbas(C, "H14", 3) - 0.1, "sandalye"))
    e = C["H14"][0] + C["H14"][1]
    C["klik"] = (e + 0.1, 0)
    C["kural4"] = (e + 0.25, 1.6)
    C["korku"] = (e + 2.0, 0.8); CEK.append((e + 2.0, "korku"))
    kart = e + 2.85
    CEK.append((kart, "kart"))
    return C, CEK, kart, kart + 2.9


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


def npar(t, k):
    if k not in C:
        return 0
    s = C[k][0]
    return sum(1 for b0, b1 in bosluklar().get(k, []) if t >= s + (b0 + b1) / 2)


def aktif(t, k, pay=0.0):
    return k in C and C[k][0] - pay <= t < C[k][0] + C[k][1] + pay


def aktif_cekim(t):
    son = CEK[0]
    for e in CEK:
        if t >= e[0]:
            son = e
    return son


# ================================================================ karakter durumları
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

    st = dict(ifade=ifade, bak=(0, 0), kirp=t > 2.6 and ((t * 0.31) % 1.0) < 0.04, agiz=0.0, on_ciz=on,
              bob=3 * math.sin(t * 5.5) - 3 * a, bas_aci=0.0 if a > 0.05 else 1.5 * math.sin(t * 2.7))
    st.update(kw)
    return st


def st_hayri(t, grup, ifade="sakin", **kw):
    a = max(agiz(t, k) for k in grup)
    st = dict(ifade=ifade, bak=(0, 0), kirp=((t * 0.23 + 0.4) % 1.0) < 0.03, agiz=a,
              bob=2 * math.sin(t * 2.1), bas_aci=1.2 * math.sin(t * 1.3))
    st.update(kw)
    return st


SEGIRME_KARE = {int(x * 30) for x in (3.7, 10.5, 14.2, 15.7)}


def segirme(t):
    """Kapıdaki Hayri'nin yüzü tek karelik yaratık yüzüne kayar (yalancının ipucu)."""
    f = int(t * FPS)
    return f in SEGIRME_KARE


def yaratik_yuz(u):
    """Hayri'nin yüzünde kulaktan kulağa açılan sırıtış ve kararan gözler (gövde yerel koordinatı)."""
    ten = M.KARAKTER["hayri"]["ten"]
    p = ease(ramp(u, 0.0, 0.9))

    def on(c):
        # gözler: önce beyaz kararır, ortada küçük ışık
        for sx in (-1, 1):
            elips(c, sx * 42, -165, 27 + 3 * p, 21 + 3 * p); c.set_source_rgba(0.02, 0.0, 0.0, min(1, p * 1.6)); c.fill()
            elips(c, sx * 42, -165, 5, 5); c.set_source_rgba(1, 0.85, 0.5, p); c.fill()
        # sırıtış (bıyığın altından yanaklara)
        if p > 0.02:
            w = 30 + 72 * p; my = -72
            elips(c, 0, my - 4, w + 10, 26 + 18 * p); c.set_source_rgba(*hx(ten)); c.fill()
            c.move_to(-w, my - 18 - 20 * p); c.curve_to(-w * 0.5, my + 40 * p, w * 0.5, my + 40 * p, w, my - 18 - 20 * p)
            c.curve_to(w * 0.5, my + 4, -w * 0.5, my + 4, -w, my - 18 - 20 * p); c.close_path()
            c.set_source_rgb(0.05, 0.0, 0.01); c.fill_preserve(); kont(c, 3)
            c.save(); c.clip()
            for k in range(-6, 7):
                x = k * w / 6.5
                c.move_to(x - 7, my - 6); c.line_to(x, my + 10 * p); c.line_to(x + 7, my - 6); c.close_path()
                c.set_source_rgb(0.92, 0.9, 0.82); c.fill()
            c.restore()
    return on


# ================================================================ çizim parçaları
def anahtar(c, x, y, s=1.0, aci=0.3):
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    c.arc(0, 0, 22, 0, 2 * math.pi); c.set_source_rgb(0.78, 0.66, 0.36); c.set_line_width(9); c.stroke()
    c.rectangle(18, -5, 70, 10); c.fill()
    c.rectangle(66, 5, 9, 14); c.fill(); c.rectangle(80, 5, 8, 10); c.fill()
    c.restore()


def bacak(c, x, y, s, toynak=0.0, kald=0.0):
    """Gövdenin altına pantolon; ayak ucu karanlıkta ya da (toynak>0) ay ışığında keçi toynağı."""
    c.save(); c.translate(x, y); c.scale(s, s)
    for sx in (-1, 1):
        dy = -kald * 40 if sx == 1 else 0
        c.move_to(sx * 18, 500); c.line_to(sx * 120, 500); c.line_to(sx * 108, 960 + dy); c.line_to(sx * 26, 960 + dy)
        c.close_path(); dol(c, "#24201c", 5)
        if toynak > 0:
            # yarık toynak
            for k in (-1, 1):
                cx = sx * 67 + k * 20
                c.move_to(cx - 18, 955 + dy); c.line_to(cx + 18, 955 + dy); c.line_to(cx + 14 + k * 4, 1010 + dy)
                c.line_to(cx - 14 + k * 4, 1010 + dy); c.close_path()
                c.set_source_rgba(0.16, 0.13, 0.1, toynak); c.fill_preserve()
                c.set_source_rgba(0.7, 0.75, 0.9, 0.6 * toynak); c.set_line_width(3); c.stroke()
            c.move_to(sx * 67, 958 + dy); c.line_to(sx * 67, 1008 + dy); c.set_source_rgba(0, 0, 0, toynak); c.set_line_width(5); c.stroke()
        else:
            elips(c, sx * 67, 985, 60, 26); c.set_source_rgb(0.02, 0.02, 0.03); c.fill()
    c.restore()


def gece_disari(c, x0, y0, w, h, t, ay_xy=(700, 560)):
    c.save(); c.rectangle(x0, y0, w, h); c.clip()
    g = cairo.LinearGradient(0, y0, 0, y0 + h)
    g.add_color_stop_rgb(0, 0.12, 0.15, 0.28); g.add_color_stop_rgb(1, 0.05, 0.06, 0.12)
    c.rectangle(x0, y0, w, h); c.set_source(g); c.fill()
    O.ay(c, ay_xy[0], ay_xy[1], 60)
    for xx, hh in ((x0 + 40, 520), (x0 + w - 60, 600)):
        O.servi(c, xx, y0 + h * 0.62, hh, renk="#080b18")
    O.mezar_tasi(c, x0 + w * 0.3, y0 + h * 0.66, 0.5, 1)
    O.mezar_tasi(c, x0 + w * 0.75, y0 + h * 0.7, 0.45, 0)
    O.sis(c, y0 + h * 0.75, t, 0.5, 200)
    c.restore()


def kapi_cerceve(c, x0, y0, w, h):
    c.rectangle(x0, y0, w, h); kont(c, 18, (0.12, 0.07, 0.04))
    c.rectangle(x0 - 30, y0 - 30, 30, h + 30); dol(c, "#3a2616", 4)
    c.rectangle(x0 + w, y0 - 30, 30, h + 30); dol(c, "#3a2616", 4)
    c.rectangle(x0 - 30, y0 - 30, w + 60, 30); dol(c, "#3a2616", 4)


def kapi_kanadi(c, x0, y0, w, h, p):
    ww = w * (1 - p)
    c.move_to(x0, y0); c.line_to(x0 + ww, y0 - 60 * p); c.line_to(x0 + ww, y0 + h + 60 * p); c.line_to(x0, y0 + h); c.close_path()
    dol(c, "#3e2a1a", 10)


# ================================================================ setler
def set_bolunmus(c, t, u):
    """Kanca: solda kapıdaki Hayri, sağda telefondaki Hayri; aynı anda bağırıyorlar."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(0, 0, 0); c.fill()
    # sol: kapı eşiği, ay ışığı
    c.save(); c.rectangle(0, 0, 535, H); c.clip()
    gece_disari(c, 0, 0, 535, H, t, (300, 620))
    st = st_hayri(t, ("H08",), "panik", bak=(0.3, 0), eller={"sol": (-130, 380), "sag": (60, -40)}, el_sag="acik")
    kisi(c, 270, 1180, 1.15, "hayri", st, t)
    hx_, hy_ = st["_el"]["sag"]
    anahtar(c, 270 + hx_ * 1.15 + 20, 1180 + hy_ * 1.15 - 40, 1.1, -0.5)
    O.karanlik(c, isiklar=[(270, 950, 700, 0.8), (300, 620, 300, 0.9)], taban=0.8, renk=(0.0, 0.01, 0.04))
    c.restore()
    # sağ: karanlık oda, yeşil monitör ışığı, telefon kulağında
    c.save(); c.rectangle(545, 0, 535, H); c.clip()
    c.rectangle(545, 0, 535, H); c.set_source_rgb(0.02, 0.05, 0.04); c.fill()
    yuv(c, 640, 420, 340, 230, 14); dol(c, "#0d1512", 6)
    c.save(); c.rectangle(660, 440, 300, 190); c.clip()
    c.move_to(660, 540)
    for i in range(30):
        x = 660 + i * 10; ph = (i + int(t * 20)) % 12
        c.line_to(x, 540 - (70 if ph == 5 else (-30 if ph == 6 else 0)))
    c.set_source_rgb(0.3, 1, 0.5); c.set_line_width(4); c.stroke(); c.restore()
    st = st_hayri(t, ("H08T",), "panik", bak=(-0.3, 0), eller={"sol": (-130, 380), "sag": (105, -110)})
    kisi(c, 810, 1180, 1.15, "hayri", st, t)
    hx_, hy_ = st["_el"]["sag"]
    B2.telefon_ciz(c, 810 + hx_ * 1.15 + 8, 1180 + hy_ * 1.15 - 30, 0.3, t, "gorusme", 47)
    O.karanlik(c, isiklar=[(800, 600, 750, 0.85)], taban=0.82, renk=(0.0, 0.02, 0.01))
    O.isik_parla(c, 800, 540, 500, (0.4, 1, 0.6), 0.2)
    c.restore()
    c.rectangle(535, 0, 10, H); c.set_source_rgb(0.85, 0.05, 0.05); c.fill()


def set_esik(c, t, u):
    """İçeriden açık kapıya bakış: Hayri eşikte, Cemil önde telefonla."""
    B.kulube_ic(c, t)
    gece_disari(c, 260, 420, 560, 1500, t)
    st = st_hayri(t, KAPI_H, "sakin", bak=(0.5, 0.1), eller={"sol": (-130, 380), "sag": (70, -30)}, el_sag="acik")
    if segirme(t):
        st["on_ciz"] = yaratik_yuz(0.9); st["agiz"] = 0.0
    x, y, s = 540, 860, 0.95
    bacak(c, x, y, s)
    kisi(c, x, y, s, "hayri", st, t)
    hx_, hy_ = st["_el"]["sag"]
    vur = max([math.exp(-(t - v) / 0.06) for v in anahtar_vuruslari() if v <= t] + [0.0])
    anahtar(c, x + hx_ * s + 18 + 10 * vur, y + hy_ * s - 36, 0.95, -0.5 + 0.08 * math.sin(t * 3) + 0.35 * vur)
    kapi_kanadi(c, 260, 420, 560, 1500, 0.86)
    kapi_cerceve(c, 260, 420, 560, 1500)
    # eşik çizgisi
    c.rectangle(240, 1880, 600, 40); dol(c, "#4a3220", 4)
    # Cemil önde sağda, telefon kulağında
    xc, yc, sc = 900, 1520, 1.35
    stc = st_cemil(t, "panik", bak=(-0.9, -0.2), eller={"sol": (-120, 380), "sag": (105, -110)})
    kisi(c, xc, yc, sc, "cemil", stc, t)
    hx_, hy_ = stc["_el"]["sag"]
    B2.telefon_ciz(c, xc + hx_ * sc + 8, yc + hy_ * sc - 34, 0.32, t, "gorusme", 1)
    O.nefes(c, xc - 30, yc - 120 * sc, t, 1.1, 0.7, 1.4)
    B.lamba(c, 120, 1620, 1.0, t)
    O.karanlik(c, isiklar=[(540, 900, 650, 0.8), (150, 1600, 700, 0.9), (880, 1350, 650, 0.7)], taban=0.86,
               renk=(0.01, 0.012, 0.03))
    O.isik_parla(c, 120, 1650, 500, (1, 0.72, 0.38), 0.25)


def esik_yakin(c, t, u, toynak=0.0, kald=0.0):
    """Eşiğin alçak açıdan yakın çekimi."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(*hx("#24170f")[:3]); c.fill()
    z = 1 + 0.06 * ease(u / 2.5)
    c.save(); c.translate(540, 1300); c.scale(z, z); c.translate(-540, -1300)
    # dışarısı (üst)
    gece_disari(c, 0, 0, W, 1260, t, (840, 300))
    c.rectangle(0, 1100, W, 160); c.set_source_rgba(0.06, 0.07, 0.1, 1); c.fill()
    # içerinin döşeme tahtaları (alt)
    c.rectangle(0, 1330, W, 600); c.set_source_rgb(*hx("#3a2616")[:3]); c.fill()
    for j in range(8):
        c.move_to(0, 1380 + j * 80); c.line_to(W, 1380 + j * 80 + 10); kont(c, 5, (0.12, 0.07, 0.04))
    # eşik tahtası
    c.rectangle(0, 1250, W, 80); dol(c, "#5a3e26", 5)
    # ay ışığı şeridi
    c.move_to(260, 1250); c.line_to(820, 1250); c.line_to(980, 1920); c.line_to(100, 1920); c.close_path()
    c.set_source_rgba(0.55, 0.65, 0.95, 0.12); c.fill()
    # bacaklar eşiğin hemen dışında
    bacak(c, 540, 1270 - 1010 * 1.25, 1.25, toynak, kald)
    c.restore()
    O.karanlik(c, isiklar=[(540, 1250, 700, 0.75 + 0.15 * toynak)], taban=0.86, renk=(0.01, 0.012, 0.03))


def set_esik_ayak(c, t, u):
    esik_yakin(c, t, u)


def toynak_yakin(c, t, u, toy, kald):
    """Ayakların çok yakını: pantolon paçası, kıl püskülü ve yarık toynak, ay ışığında."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(*hx("#24170f")[:3]); c.fill()
    z = 1 + 0.08 * ease(u / 2.3)
    c.save(); c.translate(540, 1300); c.scale(z, z); c.translate(-540, -1300)
    gece_disari(c, 0, 0, W, 1300, t, (900, 200))
    c.rectangle(0, 1080, W, 220); c.set_source_rgb(0.06, 0.07, 0.1); c.fill()
    c.rectangle(0, 1370, W, 560); c.set_source_rgb(*hx("#3a2616")[:3]); c.fill()
    for j in range(6):
        c.move_to(0, 1430 + j * 90); c.line_to(W, 1440 + j * 90); kont(c, 6, (0.12, 0.07, 0.04))
    c.rectangle(0, 1290, W, 90); dol(c, "#5a3e26", 6)
    c.move_to(200, 1290); c.line_to(880, 1290); c.line_to(1080, 1920); c.line_to(0, 1920); c.close_path()
    c.set_source_rgba(0.55, 0.65, 0.95, 0.12); c.fill()
    for sx, kk in ((-1, 0.0), (1, kald)):
        x = 540 + sx * 190; yb = 1290 - kk * 90
        # paça
        c.move_to(x - 120, -50); c.line_to(x + 120, -50); c.line_to(x + 135, yb - 150); c.line_to(x - 135, yb - 150)
        c.close_path(); dol(c, "#24201c", 7)
        for j in range(3):
            c.move_to(x - 135 + j * 10, yb - 150 - j * 6); c.line_to(x + 135 - j * 10, yb - 150 - j * 6)
            c.set_source_rgba(0, 0, 0, 0.4); c.set_line_width(4); c.stroke()
        if toy <= 0:
            elips(c, x, yb - 40, 150, 60); c.set_source_rgb(0.02, 0.02, 0.03); c.fill()
            continue
        # kıl püskülü
        rr = np.random.default_rng(3 + sx)
        for k in range(26):
            xx = x - 110 + k * 8.6
            c.move_to(xx, yb - 160); c.line_to(xx + rr.uniform(-14, 14), yb - 92 + rr.uniform(-12, 12))
            c.set_source_rgba(0.28, 0.24, 0.2, toy); c.set_line_width(7); c.stroke()
        # yarık toynak: iki sivri, parlak siyah tırnak
        for k in (-1, 1):
            cx = x + k * 48
            top = yb - 112
            c.move_to(cx - 50, top); c.curve_to(cx - 20, top - 10, cx + 20, top - 10, cx + 50, top)
            c.curve_to(cx + 46, top + 60, cx + 30 + k * 18, top + 100, cx + k * 26, top + 132)
            c.curve_to(cx - 30 + k * 18, top + 110, cx - 52, top + 60, cx - 50, top)
            c.close_path()
            g = cairo.LinearGradient(cx - 50, 0, cx + 50, 0)
            g.add_color_stop_rgba(0, 0.02, 0.02, 0.03, toy); g.add_color_stop_rgba(0.7, 0.12, 0.11, 0.12, toy)
            g.add_color_stop_rgba(1, 0.05, 0.05, 0.06, toy)
            c.set_source(g); c.fill_preserve()
            c.set_source_rgba(0.75, 0.82, 1, 0.75 * toy); c.set_line_width(4); c.stroke()
            c.move_to(cx + 22, top + 20); c.curve_to(cx + 30, top + 60, cx + 22, top + 90, cx + k * 22, top + 118)
            c.set_source_rgba(0.85, 0.9, 1, 0.45 * toy); c.set_line_width(5); c.stroke()
    c.restore()
    O.karanlik(c, isiklar=[(540, 1250, 800, 0.85)], taban=0.86, renk=(0.01, 0.012, 0.03))
    O.isik_parla(c, 540, 1250, 500, (0.6, 0.7, 1), 0.1 * toy)


def set_toynak(c, t, u):
    t1, t2 = C["tik"][0] - C["toynak"][0], C["tik"][1] - C["toynak"][0]
    toy = ramp(u, t1 - 0.25, t1)
    kald = 0.0
    if t1 - 0.25 <= u < t1:
        kald = math.sin((u - (t1 - 0.25)) / 0.25 * math.pi) * 0.6
    if t2 - 0.25 <= u < t2:
        kald = math.sin((u - (t2 - 0.25)) / 0.25 * math.pi) * 0.6
    toynak_yakin(c, t, u, toy, kald)


def set_cemil_tel(c, t, u, kisik=False):
    B.kulube_ic(c, t)
    x, y, s = 540, 1290, 1.9
    st = st_cemil(t, "panik" if not kisik else "uzgun", bak=(0.5, 0), eller={"sol": (-120, 380), "sag": (105, -110)})
    kisi(c, x, y, s, "cemil", st, t)
    hx_, hy_ = st["_el"]["sag"]
    B2.telefon_ciz(c, x + hx_ * s + 10, y + hy_ * s - 40, 0.42, t, "gorusme", 1)
    M.ter(c, x - 190, y - 540, 1.4, ramp(u, 0, 1.0))
    O.nefes(c, x - 20, y - 150 * s, t, 1.4, 0.6, 1.5)
    lm = 0.35 + 0.1 * math.sin(t * 17) if kisik else 1.0
    B.lamba(c, 920, 1550, lm, t)
    O.karanlik(c, isiklar=[(820, 1300, 1100 * (0.7 if kisik else 1), 0.93)], taban=0.88 if kisik else 0.86,
               renk=(0.03, 0.015, 0.0))
    O.isik_parla(c, 920, 1580, 650, (1, 0.72, 0.38), 0.28 * lm)


def set_hayri_yakin(c, t, u, yaratik=False):
    c.rectangle(0, 0, W, H); c.set_source_rgb(0, 0, 0); c.fill()
    gece_disari(c, 0, 0, W, H, t, (850, 380))
    kapi_cerceve(c, 60, 200, 960, 1800)
    z = 1 + 0.07 * ease(u / 3)
    c.save(); c.translate(540, 1100); c.scale(z, z); c.translate(-540, -1100)
    if yaratik:
        j = np.random.default_rng(int(t * 30)).uniform(-5, 5, 2)
        st = dict(ifade="sinsi", agiz=0.0, bak=(0, 0), on_ciz=yaratik_yuz(u), bas_aci=-6 * ease(ramp(u, 0, 0.9)),
                  eller={"sol": (-130, 380), "sag": (130, 380)})
        kisi(c, 540 + j[0], 1350 + j[1], 1.85, "hayri", st, t)
    else:
        ifade = "uzgun" if aktif(t, "H11", 0.2) else "sakin"
        st = st_hayri(t, KAPI_H, ifade, bak=(0, 0.1), eller={"sol": (-130, 380), "sag": (130, 380)})
        sx_ = 0
        if segirme(t):
            st["on_ciz"] = yaratik_yuz(0.9); st["agiz"] = 0.0; sx_ = 14
        kisi(c, 540 + sx_, 1350, 1.85, "hayri", st, t)
    c.restore()
    # ay arkadan (kenar ışığı), lamba önden
    O.karanlik(c, isiklar=[(540, 1050, 900, 0.82), (850, 380, 300, 0.9)], taban=0.85, renk=(0.0, 0.01, 0.04))
    O.isik_parla(c, 540, 1600, 700, (1, 0.7, 0.4), 0.12)
    if yaratik:
        c.rectangle(-50, -50, W + 100, H + 100); c.set_source_rgba(0.5, 0, 0, 0.18 * ramp(u, 0, 0.6)); c.fill()


def set_cemil_yakin(c, t, u):
    B.kulube_ic(c, t)
    z = 1 + 0.05 * ease(u / 2)
    c.save(); c.translate(540, 1100); c.scale(z, z); c.translate(-540, -1100)
    x, y, s = 540, 1350, 2.1
    rahat = aktif(t, "C10", 0.05) and npar(t, "C10") >= 1
    st = st_cemil(t, "endise" if rahat else "panik", bak=(-0.6, -0.1), eller={"sol": (-120, 380), "sag": (120, 380)})
    kisi(c, x, y, s, "cemil", st, t)
    O.nefes(c, x - 10, y - 160 * s, t, 1.6, 0.7, 1.3)
    if not rahat:
        M.ter(c, x + 200, y - 560, 1.5, ramp(u, 0, 1))
    c.restore()
    B.lamba(c, 960, 1700, 0.9, t)
    O.karanlik(c, isiklar=[(760, 1300, 1000, 0.9), (200, 700, 500, 0.5)], taban=0.86, renk=(0.02, 0.015, 0.02))
    O.isik_parla(c, 960, 1720, 600, (1, 0.72, 0.38), 0.25)


def set_carp(c, t, u):
    B.kulube_ic(c, t)
    B2.kapi(c, 260, 420, 560, 1500, 30 * math.exp(-u / 0.1) * math.sin(u * 80))
    B2.toz(c, t, C["carp"][0], 280, 800, 420)
    lm = 0.15 + 0.85 * (0.5 + 0.5 * math.sin(u * 47)) * math.exp(-u / 0.25)
    B.lamba(c, 920, 1500, lm, t)
    O.karanlik(c, isiklar=[(900, 1450, 1100 * lm + 120, 0.95)], taban=0.92, renk=(0.0, 0.0, 0.0))


def set_lamba(c, t, u):
    """Lambanın yakın çekimi; alev sönmek üzere, Cemil'in elleri alevi korur."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(*hx("#1c120b")[:3]); c.fill()
    d = C["H13"][0] + C["H13"][1] - C["lamba"][0]
    can = 0.15 + 0.85 * ease(ramp(u, 0.3, d)) + 0.08 * math.sin(t * 23)
    c.save(); c.translate(540, 1050); c.scale(3.2, 3.2)
    yuv(c, -60, 105, 120, 40, 10); dol(c, "#5a4632", 3)
    elips(c, 0, 40, 70, 84); c.set_source_rgba(1, 0.85, 0.5, 0.12 + 0.3 * can); c.fill_preserve(); kont(c, 4)
    yuv(c, -45, -55, 90, 28, 8); dol(c, "#3a2f25", 3)
    fh = 26 * can * (0.85 + 0.15 * math.sin(t * 13))
    c.move_to(0, 70 - fh * 2); c.curve_to(10, 60 - fh, 10, 66, 0, 72); c.curve_to(-10, 66, -10, 60 - fh, 0, 70 - fh * 2)
    c.set_source_rgba(1, 0.7, 0.3, 0.9); c.fill()
    c.restore()
    ten = M.KARAKTER["cemil"]["ten"]
    for sx in (-1, 1):
        c.save(); c.translate(540 + sx * 330, 1250); c.rotate(-sx * 0.35)
        elips(c, 0, 0, 90, 150); dol(c, ten, 5)
        for k in range(4):
            elips(c, -sx * 60, -110 + k * 50, 40, 22); dol(c, ten, 4)
        c.restore()
    O.karanlik(c, isiklar=[(540, 1250, 300 + 650 * can, 0.95)], taban=0.93, renk=(0.0, 0.0, 0.0))
    O.isik_parla(c, 540, 1230, 260 + 500 * can, (1, 0.7, 0.35), 0.35 * can)


def set_telefon(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(*hx("#3a2718")[:3]); c.fill()
    for j in range(9):
        c.move_to(0, j * 230 + 40); c.line_to(W, j * 230 + 40); c.set_source_rgba(0, 0, 0, 0.4); c.set_line_width(5); c.stroke()
    sure = 41 + (t - C["H14"][0])
    B2.telefon_ciz(c, 540, 1050, 1.9, t, "gorusme", sure)
    # "öldüm" anında ekran titrer
    if npar(t, "H14") >= 2 and (int(t * 24) % 3 == 0):
        c.rectangle(0, 0, W, H); c.set_source_rgba(0, 0, 0, 0.5); c.fill()
    O.karanlik(c, isiklar=[(540, 700, 700, 0.9)], taban=0.9, renk=(0.02, 0.01, 0.0))
    O.isik_parla(c, 540, 700, 450, (0.6, 1, 0.65), 0.35)


def set_sandalye(c, t, u):
    # son "dayan"da tek, güçlü bir sallanma
    t_day = pbas(C, "H14", 4)
    ek = 0.18 * math.exp(-(t - t_day) / 0.8) * math.sin((t - t_day) * 4) if t >= t_day else 0.0
    B.kulube_ic(c, t)
    z = 1.0 + 0.18 * ease(u / 3)
    c.save(); c.translate(540, 1200); c.scale(z, z); c.translate(-540, -1200)
    sal = 0.05 * math.sin(t * 2.6) + ek
    c.save(); c.translate(540, 1560); c.rotate(sal)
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
    yuv(c, -118, -12, 236, 34, 14); dol(c, koyu("#2e2a26", 0.85), 4)
    c.restore()
    c.restore()
    c.restore()
    B.lamba(c, 930, 1650, 0.8, t)
    O.karanlik(c, isiklar=[(760, 1450, 1150, 0.97), (540, 1200, 800, 0.9)], taban=0.8, renk=(0.02, 0.01, 0.0))
    O.isik_parla(c, 800, 1500, 800, (1, 0.72, 0.38), 0.38)
    # Kural 4 yazısı
    k0, kd = C["kural4"]
    a = ramp(t, k0, k0 + 0.3)
    if a > 0:
        c.save(); c.translate(540, 520); c.rotate(-0.04)
        B._buyuk(c, "KURAL 4:", 0, -90, 78, (0.95, 0.9, 0.85, a))
        B._buyuk(c, "KULÜBEDE", 0, 10, 96, (0.9, 0.08, 0.06, a))
        B._buyuk(c, "YALNIZ DEĞİLSİN.", 0, 115, 90, (0.9, 0.08, 0.06, a))
        c.restore()


def set_kart(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.01, 0.01, 0.02); c.fill()
    O.ay(c, 540, 420, 110)
    for x, h in ((140, 900), (940, 980), (300, 600), (780, 640)):
        O.servi(c, x, 1150, h, renk="#020309")
    sc = 0.7 + 0.3 * ease(u / 0.35)
    c.save(); c.translate(540, 820); c.scale(sc, sc)
    B._buyuk(c, "HAYRİ'NİN", 0, -70, 100, (1, 1, 1, 1))
    B._buyuk(c, "37 GECESİ KALDI.", 0, 60, 92, (0.9, 0.08, 0.06, 1))
    c.restore()
    a = ramp(u, 0.6, 1.0)
    if a > 0:
        c.save(); c.translate(540, 1130)
        B._buyuk(c, "SEN \"GEL\" DER MİYDİN?", 0, 0, 66, (1, 1, 1, a))
        c.restore()
    a = ramp(u, 1.1, 1.5)
    if a > 0:
        M.altyazi(c, "4. GECE YAKINDA", 1330, "#ffd23f", a=a, boyut=56)
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(40)
    e = c.text_extents(O.FILIGRAN); c.move_to(540 - e.x_advance / 2, 1700)
    c.set_source_rgba(1, 1, 1, 0.85); c.show_text(O.FILIGRAN); c.restore()


SET = {"bolunmus": set_bolunmus, "esik": set_esik, "esik_ayak": set_esik_ayak, "cemil_tel": set_cemil_tel,
       "hayri_yakin": set_hayri_yakin, "cemil_yakin": set_cemil_yakin, "toynak": set_toynak,
       "sirit": lambda c, t, u: set_hayri_yakin(c, t, u, True), "carp": set_carp, "lamba": set_lamba,
       "cemil_tel2": lambda c, t, u: set_cemil_tel(c, t, u, True), "telefon": set_telefon,
       "sandalye": set_sandalye, "korku": B.set_korku2, "kart": set_kart}


# ================================================================ HUD / yazılar
def saat_metni(t):
    tablo = [(0, "03:34"), (C["carp"][0], "03:35"), (C["H14"][0], "03:36")]
    m = tablo[0][1]
    for t0, s in tablo:
        if t >= t0:
            m = s
    return m


def hud(c, t):
    m = saat_metni(t)
    c.save()
    yuv(c, 380, 150, 320, 150, 22); c.set_source_rgba(0, 0, 0, 0.6); c.fill()
    c.select_font_face("DejaVu Sans Mono", 0, 1); c.set_font_size(76)
    goster = m if (int(t * 2) % 2 == 0) else m.replace(":", " ")
    e = c.text_extents(m)
    c.move_to(540 - e.x_advance / 2, 232); c.set_source_rgba(0.95, 0.95, 1, 0.95); c.show_text(goster)
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    e = c.text_extents("GECE 3")
    c.move_to(540 - e.x_advance / 2, 285); c.set_source_rgba(1, 0.2, 0.15, 0.95); c.show_text("GECE 3")
    c.restore()


RENK = {k: "#ffd9a0" for k in KAPI_H}
RENK.update({k: "#9fe8a0" for k in TEL_H})
RENK["F03"] = "#ff4a3a"


def altyazilar(c, t):
    # üst üste binen repliklerde yalnız en son başlayanın altyazısı
    ak = [k for k in LINES if k != "H08T" and aktif(t, k, 0.1)]
    if ak:
        k = max(ak, key=lambda q: C[q][0])
        M.altyazi(c, parca(min(t, C[k][0] + C[k][1] - 0.01), k), 1480, RENK.get(k, "#ffffff"),
                  italik=k.startswith("H"), boyut=56)


def bilgi_notu(c, t):
    """Karakorşak açıklaması (gerçek halk inancı)."""
    if "H10" not in C:
        return
    t0 = pbas(C, "H10", 1)
    a = ramp(t, t0, t0 + 0.2) * (1 - ramp(t, t0 + 3.8, t0 + 4.1))
    if a <= 0:
        return
    c.save()
    yuv(c, 60, 1640, 960, 160, 18); c.set_source_rgba(0, 0, 0, 0.72 * a); c.fill()
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    c.move_to(90, 1695); c.set_source_rgba(1, 0.82, 0.25, a); c.show_text("KARAKORŞAK:")
    c.select_font_face("DejaVu Sans", 0, 0); c.set_font_size(33)
    c.move_to(90, 1745); c.set_source_rgba(1, 1, 1, a)
    c.show_text("Türkmen inancında gece kapı çalan,")
    c.move_to(90, 1782); c.show_text("tanıdık birinin sesine ve kılığına giren varlık.")
    c.restore()


def kare(t):
    s = M.yuzey(); c = cairo.Context(s)
    t0, cek = aktif_cekim(t)
    u = t - t0
    dx, dy = 4 * math.sin(t * 1.3), 3 * math.sin(t * 1.7 + 1)
    if cek in ("esik", "cemil_tel", "cemil_yakin", "cemil_tel2", "sirit"):
        r = np.random.default_rng(int(t * 30)).uniform(-3, 3, 2); dx += r[0]; dy += r[1]
    for t_, g in ((0.2, 14), (C["tik"][0], 9), (C["tik"][1], 12), (C["sirit"][0], 20), (C["carp"][0], 40), (C["korku"][0], 40)):
        a, b = B.sars(t, t_, g, 0.35); dx += a; dy += b
    egim = {"esik_ayak": 0.03, "toynak": 0.05, "sirit": -0.06, "sandalye": 0.05, "cemil_tel2": 0.03}.get(cek, 0.0)
    c.save(); c.translate(dx, dy)
    pz = 0.045 * math.exp(-u / 0.12) if (t0 > 0 and cek not in ("korku", "kart")) else 0.0
    zz = 1.03 + abs(egim) * 0.9 + pz
    c.translate(540, 960); c.rotate(egim); c.scale(zz, zz); c.translate(-540, -960)
    SET[cek](c, t, u)
    c.restore()
    if cek not in ("kart", "korku"):
        B.renk_ayar(s, 0.3)
    if cek != "kart":
        O.vinyet(c, 0.75)
        O.gren(c, t, 0.05)
        if cek != "korku":
            hud(c, t)
            altyazilar(c, t)
            bilgi_notu(c, t)
        M.filigran(c, O.FILIGRAN)
    # kanca: ilk kareden dev yazı
    if t < 2.6:
        pul = 1 + 0.06 * math.exp(-(t - 0.2) / 0.1) if t >= 0.2 else 1.0
        a = 1 - ramp(t, 2.3, 2.6)
        c.save(); c.translate(540, 560); c.scale(pul, pul)
        B._buyuk(c, "İKİSİ DE HAYRİ.", 0, -80, 104, (1, 1, 1, a))
        B._buyuk(c, "BİRİ İNSAN DEĞİL.", 0, 60, 96, (0.9, 0.06, 0.05, a))
        c.restore()
    if 2.6 <= t < 6.3 and cek in ("esik", "esik_ayak"):
        a = ramp(t, 2.6, 2.8) * (1 - ramp(t, 5.9, 6.3))
        M.altyazi(c, "Mezarlık bekçisi. Kurallara uymazsa sabahı göremez.", 1660, "#ffd23f", a=a, boyut=44)
    gl = 0.0
    for t_, d, g in ((0.0, 0.25, 0.9), (C["sirit"][0], 0.3, 0.5), (C["F03"][0], 0.4, 0.8), (C["carp"][0], 0.3, 0.7),
                     (C["korku"][0], 0.85, 1.0)):
        if t_ <= t < t_ + d:
            gl = max(gl, g * (1 - (t - t_) / d * 0.6))
    if cek == "telefon" and npar(t, "H14") == 2:
        gl = max(gl, 0.35)
    if gl > 0:
        B.glitch(s, t, gl)
    return s


# ================================================================ ses
def toynak_ses(g=1.0):
    n = int(0.25 * SR); t = np.arange(n) / SR
    r = np.random.default_rng(5)
    tok = S.bp(r.standard_normal(n), 700, 2600) * np.exp(-t / 0.018)
    govde = S.lp(S.kick(0.25), 300)[:n] * 0.7
    ikinci = np.zeros(n); d = int(0.035 * SR); ikinci[d:] = tok[:-d] * 0.6
    return (tok * 1.2 + govde + ikinci) * g


def anahtar_vuruslari():
    """Bekleyen yaratık anahtarı kapı kasasına vurur: H09'dan Cemil'in 'gel i-'sine kadar ikili vuruşlar."""
    if "H09" not in C:
        return []
    out = []; t = C["H09"][0] + 0.6; son = C["C10"][0]
    while t < son:
        out += [t, t + 0.16]; t += 1.35
    return out


def anahtar_tik():
    n = int(0.12 * SR); t = np.arange(n) / SR
    r = np.random.default_rng(12)
    metal = sum(np.sin(2 * np.pi * f * t) for f in (2900, 4170, 5230)) * np.exp(-t / 0.03) * 0.25
    tok = S.bp(r.standard_normal(n), 1200, 4000) * np.exp(-t / 0.006)
    return metal + tok * 0.8


def hirilti(d):
    """Kapıdaki Hayri'nin altında duyulan çok kısık hırıltı."""
    n = int(d * SR); t = np.arange(n) / SR
    r = np.random.default_rng(31)
    x = S.bp(r.standard_normal(n), 60, 320)
    am = 0.5 + 0.5 * np.sin(2 * np.pi * 14 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * t))
    return x * am * np.minimum(t / 0.2, 1) * np.clip((d - t) / 0.2, 0, 1) * 1.6


def hat_cizirti(d, g0=0.2, g1=1.0):
    n = int(d * SR); r = np.random.default_rng(44)
    x = S.bp(r.standard_normal(n), 1500, 7000)
    pat = (r.random(n // 600 + 1).repeat(600)[:n] > 0.82) * 1.0
    return x * (0.25 + pat) * np.linspace(g0, g1, n) * 0.25


def yukselen(d):
    """Gerilim yükselişi: kayan sinüs salkımı + açılan gürültü."""
    n = int(d * SR); t = np.arange(n) / SR
    r = np.random.default_rng(8)
    f = 80 * 2 ** (2.2 * t / d)
    s_ = sum(np.sin(2 * np.pi * np.cumsum(f * m) / SR) / (1 + j) for j, m in enumerate((1, 1.5, 2.01, 3.02)))
    nz = S.bp(r.standard_normal(n), 400, 4000) * (t / d) ** 2
    return (s_ * 0.35 + nz * 0.5) * (t / d) ** 1.5


def kalp_hiz(b0, b1, d, g=1.0):
    out = np.zeros(int(d * SR)); t = 0.0
    while t < d - 0.3:
        bpm = b0 + (b1 - b0) * (t / d)
        for off, a in ((0, 1.0), (0.15, 0.7)):
            k = S.lp(S.kick(0.2), 160) * a; i = int((t + off) * SR)
            if i < len(out):
                out[i:i + len(k)] += k[:len(out) - i]
        t += 60 / bpm
    return out * 0.75 * g


def nefes_ses(d):
    x = S.load(os.path.join(HERE, "..", "b1", "voices", "SFX02.mp3"))
    x = x / (np.abs(x).max() + 1e-9)
    n = int(d * SR)
    x = np.tile(x, n // len(x) + 1)[:n]
    tt = np.arange(n) / SR
    return S.lp(x, 3000) * np.minimum(tt / 0.1, 1) * np.clip((d - tt) / 0.1, 0, 1)


def mesgul(d=1.6):
    n = int(d * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * 425 * t) * ((t % 0.5) < 0.25) * 0.22


def klik():
    n = int(0.08 * SR); t = np.arange(n) / SR
    return S.bp(np.random.default_rng(9).standard_normal(n), 1500, 5000) * np.exp(-t / 0.008) * 0.9


def cizirti_alev(d):
    n = int(d * SR); r = np.random.default_rng(4)
    x = S.bp(r.standard_normal(n), 2000, 7000) * (r.random(n) > 0.997) * 6
    return S.lp(x, 6000) * 0.25 + S.bp(r.standard_normal(n), 200, 800) * 0.04


def sessiz(m, a_, b_, km=0.2, ks=0.12):
    i, j = int(a_ * SR), int(b_ * SR)
    if j <= i:
        return
    f = np.ones(j - i); n = min(int(0.1 * SR), len(f))
    f[:n] = np.linspace(1, 0, n); f[n:] = 0.0
    m.muz[i:j] *= f[:, None] * km
    m.sfx[i:j] *= f[:, None] * ks


def miks(yol):
    m = S.Miks(TOPLAM)
    m.put(m.muz, B.drone(TOPLAM - 0.2, 55, 1.0), 0.0, 1.0)
    m.put(m.sfx, S.lp(B.ruzgar(C["carp"][0]), 1400), 0.0, 0.9)
    m.put(m.sfx, S.lp(B.ruzgar(TOPLAM - C["carp"][0]), 600), C["carp"][0], 0.4)
    m.put(m.sfx, B.vurgu(2.0, 0.9), 0.0, 1.0)
    # her kesmede whoosh
    for t0, cek in CEK[1:]:
        if cek not in ("korku", "kart", "toynak", "carp", "sirit"):
            m.put(m.sfx, S.whoosh(0.28), max(0, t0 - 0.12), 0.35)
    # kapıdaki Hayri: hırıltı + anahtar vuruşları
    for k in ("H09", "H11", "H12"):
        m.put(m.sfx, hirilti(C[k][1] + 0.3), C[k][0] - 0.1, 0.55)
    for v in anahtar_vuruslari():
        m.put(m.sfx, anahtar_tik(), v, 0.9, -0.2)
    # telefon hattı: yaratık yaklaştıkça artan cızırtı
    for k, g0, g1 in (("H08T", 0.4, 0.6), ("H10", 0.4, 1.0), ("H13", 0.6, 1.0), ("H14", 0.5, 1.3)):
        m.put(m.sfx, hat_cizirti(C[k][1], g0, g1), C[k][0], 0.8, 0.15)
    # kalp: Karakorşak adı geçince hızlanmaya başlar
    t_k = C["H10"][0]
    m.put(m.sfx, kalp_hiz(90, 150, C["toynak"][0] - t_k), t_k, 0.75)
    m.put(m.sfx, yukselen(C["toynak"][0] - C["C09"][0]), C["C09"][0], 0.55)
    tel = C["H14"][0] + C["H14"][1]
    m.put(m.sfx, B.kalp(72, tel - C["lamba"][0]), C["lamba"][0], 0.45)
    m.put(m.sfx, B.vurgu(2.0, 1.1), C["sirit"][0], 1.0)
    m.put(m.sfx, B.kapi_carp(), C["carp"][0], 1.6)
    m.put(m.sfx, B.vurgu(1.4, 0.7), C["carp"][0], 0.7)
    m.put(m.sfx, cizirti_alev(C["H13"][0] + C["H13"][1] - C["lamba"][0]), C["lamba"][0], 1.0)
    m.put(m.sfx, klik(), C["klik"][0], 1.0)
    m.put(m.sfx, mesgul(1.6), C["klik"][0] + 0.2, 0.9, 0.15)
    sc = B2.bolum_sfx("SFX01")
    ds = S.lp(np.interp(np.arange(0, len(sc), 0.85), np.arange(len(sc)), sc), 5000)
    m.put(m.sfx, ds[:int(1.6 * SR)], C["korku"][0], 1.4)
    m.put(m.sfx, B.vurgu(2.0, 1.3), C["korku"][0], 1.0)
    m.put(m.sfx, B.vurgu(2.2, 0.6), KART, 0.6)
    # sessizlik: "gel i-" kesilince toynağa kadar, ve korkudan hemen önce
    c10_son = C["C10"][0] + C["C10"][1]
    sessiz(m, c10_son - 0.05, C["tik"][0])
    sessiz(m, C["klik"][0] + 1.5, C["korku"][0])
    # sessizliğin içinde: Cemil'in titrek nefesi, sonra sert yankılı toynaklar
    m.put(m.sfx, nefes_ses(C["tik"][0] - c10_son + 0.1), c10_son, 0.55)
    for i, tt in enumerate(C["tik"]):
        tk = toynak_ses(1.4 + 0.3 * i)
        yank = np.zeros(len(tk) + int(0.5 * SR))
        for dl, g in ((0, 1.0), (0.11, 0.45), (0.23, 0.25), (0.37, 0.12)):
            j = int(dl * SR); yank[j:j + len(tk)] += tk * g
        m.put(m.sfx, yank, tt, 1.3)
        m.put(m.sfx, S.lp(S.kick(0.6), 110) * 1.2, tt, 1.0)
    for k in LINES:
        g = 0.85 if k in ("H08", "H08T") else 1.0
        m.ses(vox(k), C[k][0], g)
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
        M.render(kare, TOPLAM, os.path.join(HERE, "render", "GECE_BEKCISI_B3.mp4"), os.path.join(HERE, "render", "audio.wav"))
        for f in ("_liste.txt", "_video.mp4"):
            p = os.path.join(HERE, "render", f)
            if os.path.exists(p):
                os.remove(p)
        print("hazır")
