"""Gece Bekçisi – Bölüm 2 "Kapıyı Açma".

python3 bolum.py ses | still t.. | render  -> render/GECE_BEKCISI_B2.mp4
B1'in çizim/ses yardımcılarını kullanır (b1/bolum.py).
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

_spec = importlib.util.spec_from_file_location("b1bolum", os.path.join(HERE, "..", "b1", "bolum.py"))
B = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(B)

FPS = M.FPS
SR = S.SR
VP = os.path.join(HERE, "voices_p")
AF = dict(B.AF)
AF["hayri_dis"] = ("highpass=f=110,lowpass=f=2300,acompressor=threshold=-22dB:ratio=3:attack=5:release=90,"
                   "aecho=0.8:0.55:45|95:0.3|0.18")
AF["hayri_tel"] = "highpass=f=380,lowpass=f=3200,acompressor=threshold=-26dB:ratio=4:attack=3:release=60,volume=1.6"
AF["fisilti"] = "highpass=f=70,acompressor=threshold=-24dB:ratio=3,aecho=0.8:0.6:70|160:0.32|0.2"

# anahtar: (kim, tempo, altyazı parçaları, aralıklar)
LINES = {
    "H05": ("hayri_dis", 1.08, ["Cemil!", "Cemil! Aç kapıyı oğlum, benim, Hayri!"], None),
    "C07": ("cemil", 1.12, ["Kural 5...", "Saat 3'te kapı çalarsa,", "Saat 3'te kapı çalarsa, AÇMA.", "Hayri Dayı...", "Hayri Dayı... anahtarla girer."], None),
    "H06": ("hayri_dis", 1.1, ["Anahtarı düşürdüm oğlum...", "donuyorum burada...", "aç hadi, ne olur!"], None),
    "C08": ("cemil", 1.05, ["Alo...", "Alo... Hayri Dayı?"], None),
    "H07": ("hayri_tel", 1.08, ["Cemil...", "Cemil... sakın kapıyı açma.", "Ben 3 gündür hastanedeyim."], None),
    "F02": ("fisilti", 1.0, ["Anahtarı...", "Anahtarı... buldum."], None),
}
VURUS = [0.04, 0.24, 0.46, 0.66, 0.87, 1.08, 1.3, 1.51, 1.74, 1.98]     # SFX03 yumruk anları
KLIK = [0.82 - 0.5, 2.02 - 0.5]                                       # SFX04[0.5:2.4] içinde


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

    CEK.append((0.0, "kapi"))
    e = at("H05", 0.55)
    e = max(e, 2.4)
    CEK.append((e + 0.1, "defter"))
    e = at("C07", e + 0.2)
    CEK.append((C["C07"][0] + C["C07"][1] * 0.6, "sandalye"))
    CEK.append((e + 0.05, "kilit_el"))
    e = at("H06", e + 0.2)
    C["zil"] = (e + 0.15, 1.5); CEK.append((e + 0.15, "telefon"))
    CEK.append((e + 1.6, "cemil_tel"))
    e = at("C08", e + 1.65)
    CEK.append((e + 0.1, "telefon2"))
    e = at("H07", e + 0.2)
    C["sessiz"] = (e + 0.2, 1.4); CEK.append((e + 0.2, "sessiz"))
    C["kilit"] = (e + 1.6, 2.0); CEK.append((e + 1.6, "kilit"))
    C["acilis"] = (e + 3.6, 3.0); CEK.append((e + 3.6, "acilis"))
    e = at("F02", e + 4.6)
    C["korku"] = (e + 0.45, 0.85); CEK.append((e + 0.45, "korku"))
    kart = e + 1.3
    CEK.append((kart, "kart"))
    return C, CEK, kart, kart + 2.8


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


def vurus_anlari():
    """Kapıya vurulan tüm anlar (görsel sarsıntı için)."""
    v = list(VURUS)
    for t0 in (C["H06"][0] - 0.3, C["H06"][0] + 1.6):
        v += [t0 + x for x in VURUS[:4]]
    return v


def st_cemil(t, ifade="endise", **kw):
    a = max(agiz(t, k) for k in ("C07", "C08"))
    ten = M.KARAKTER["cemil"]["ten"]

    def on(c, a=a):
        for sx in (-1, 1):
            c.move_to(sx * 42 - 26, -146); c.curve_to(sx * 42 - 12, -128, sx * 42 + 12, -128, sx * 42 + 26, -146)
            c.set_source_rgba(0.3, 0.2, 0.35, 0.55); c.set_line_width(7); c.stroke()
        if a < 0.08:
            return
        elips(c, 0, -86, 34, 20); c.set_source_rgba(*hx(ten)); c.fill()
        elips(c, 0, -86, 10 + 8 * a, 6 + 22 * a); dol(c, "#4a1418", 3.5)

    st = dict(ifade=ifade, bak=(0, 0), kirp=t > 2.5 and ((t * 0.31) % 1.0) < 0.04, agiz=0.0, on_ciz=on,
              bob=3 * math.sin(t * 5.5) - 3 * a, bas_aci=0.0 if a > 0.05 else 1.5 * math.sin(t * 2.7))
    st.update(kw)
    return st


# ================================================================ setler
def kapi(c, x0, y0, w, h, titre=0.0):
    c.save(); c.translate(titre, 0)
    c.rectangle(x0, y0, w, h); dol(c, "#3e2a1a", 10)
    for j in range(4):
        c.move_to(x0 + 40 + j * w / 4.3, y0 + 20); c.line_to(x0 + 40 + j * w / 4.3, y0 + h); kont(c, 4, (0.12, 0.07, 0.04))
    c.restore()


def toz(c, t, t0, x0, x1, y):
    u = t - t0
    if u < 0 or u > 0.8:
        return
    r = np.random.default_rng(int(t0 * 100))
    for _ in range(18):
        x = r.uniform(x0, x1); v = r.uniform(200, 500)
        elips(c, x, y + v * u + 200 * u * u, 3, 3); c.set_source_rgba(0.85, 0.75, 0.6, 0.7 * (1 - u / 0.8)); c.fill()


def son_vurus(t):
    v = [x for x in vurus_anlari() if x <= t]
    return v[-1] if v else -9


def set_kapi(c, t, u):
    B.kulube_ic(c, t)
    sv = son_vurus(t)
    tt = 14 * math.exp(-(t - sv) / 0.06) * math.sin((t - sv) * 90) if t - sv < 0.3 else 0
    kapi(c, 260, 420, 560, 1500, tt)
    toz(c, t, sv, 280, 800, 420)
    x, y, s = 540 + tt * 0.6, 1290, 1.9
    st = st_cemil(t, "panik", bak=(0.8 * math.sin(t * 3), -0.2), eller={"sol": (-175, 200), "sag": (175, 200)})
    kisi(c, x, y, s, "cemil", st, t)
    M.ter(c, x - 200, y - 560, 1.5, ramp(u, 0, 1.0))
    B.lamba(c, 920, 1500, 1.0, t)
    O.karanlik(c, isiklar=[(880, 1400, 1150, 0.95)], taban=0.86, renk=(0.03, 0.015, 0.0))
    O.isik_parla(c, 920, 1540, 650, (1, 0.72, 0.38), 0.3)
    # kapı altından sızan soğuk ay ışığı + gölge (dışarıda biri var)
    c.rectangle(260 + tt, 1905, 560, 15); c.set_source_rgba(0.6, 0.7, 1, 0.5); c.fill()
    c.rectangle(470 + tt, 1905, 140, 15); c.set_source_rgba(0, 0, 0, 0.9); c.fill()


def set_defter(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(*hx("#3a2718")[:3]); c.fill()
    z = 1.0 + 0.12 * ease(u / 4)
    c.save(); c.translate(540, 1050); c.scale(z, z); c.translate(-540, -1050)
    n = npar(t, "C07")
    kirm = (0.5, 0.03, 0.03, 0.55)
    koyu_ = (0.15, 0.08, 0.05, 1)
    sat = [("4.", -390, -200, 44, kirm, True), ("Kulübede", -390, -140, 36, kirm, True), ("YALNIZ", -390, -90, 40, kirm, True),
           ("DEĞİLSİN.", -390, -40, 40, kirm, True), ("— Cemil", -250, 120, 32, kirm, False),
           ("5.", 40, -200, 60, (0.55, 0.06, 0.06, 1), True)]
    if n >= 1:
        sat += [("Saat 3'te kapı", 40, -120, 36, koyu_, False), ("çalarsa", 40, -70, 36, koyu_, False)]
    if n >= 2:
        sat += [("AÇMA.", 40, 10, 66, (0.55, 0.06, 0.06, 1), True)]
    if n >= 3:
        sat += [("Hayri anahtarla", 40, 90, 34, koyu_, False), ("girer.", 40, 135, 34, koyu_, False),
                ("— Hayri", 170, 220, 34, (0.2, 0.12, 0.08, 0.8), False)]
    B.defter_sayfa(c, 540, 1050, 1.12, sat, -0.03)
    c.restore()
    B.lamba(c, 900, 520, 1.0, t)
    O.karanlik(c, isiklar=[(820, 760, 1000, 0.97)], taban=0.85, renk=(0.03, 0.015, 0.0))
    O.isik_parla(c, 900, 560, 620, (1, 0.75, 0.4), 0.3)


def set_sandalye(c, t, u):
    B.kulube_ic(c, t)
    z = 1.0 + 0.18 * ease(u / 2.5)
    c.save(); c.translate(540, 1200); c.scale(z, z); c.translate(-540, -1200)
    sal = 0.05 * math.sin(t * 2.6)          # kendi kendine sallanan sandalye
    c.save(); c.translate(540, 1560); c.rotate(sal)
    c.move_to(-260, 40); c.curve_to(-120, 90, 120, 90, 260, 40); kont(c, 22, (0.14, 0.08, 0.04))
    for sx in (-1, 1):
        c.move_to(sx * 190, 40); c.line_to(sx * 170, -230); kont(c, 22, (0.17, 0.1, 0.05))
        c.move_to(sx * 170, -230); c.line_to(sx * 160, -720); kont(c, 24, (0.17, 0.1, 0.05))
    yuv(c, -200, -270, 400, 46, 10); dol(c, "#3a2414", 5)
    for k in range(4):
        c.move_to(-150 + k * 100, -320); c.line_to(-150 + k * 100, -680); kont(c, 12, (0.2, 0.12, 0.06))
    c.move_to(-170, -700); c.line_to(170, -700); kont(c, 22, (0.17, 0.1, 0.05))
    # oturağın üstünde Hayri'nin beresi
    c.save(); c.translate(30, -300); c.scale(0.9, 0.9)
    c.move_to(-110, 10); c.curve_to(-120, -130, 120, -130, 110, 10); c.close_path(); dol(c, "#2e2a26", 5)
    yuv(c, -118, -12, 236, 34, 14); dol(c, koyu("#2e2a26", 0.85), 4)
    c.restore()
    c.restore()
    c.restore()
    B.lamba(c, 930, 1650, 0.8, t)
    O.karanlik(c, isiklar=[(760, 1450, 1000, 0.95), (540, 1250, 650, 0.85)], taban=0.85, renk=(0.02, 0.01, 0.0))
    O.isik_parla(c, 800, 1500, 700, (1, 0.72, 0.38), 0.3)


def set_kilit_el(c, t, u, el=True):
    B.kulube_ic(c, t)
    sv = son_vurus(t)
    tt = 10 * math.exp(-(t - sv) / 0.06) * math.sin((t - sv) * 90) if t - sv < 0.3 else 0
    kapi(c, -40, 300, 470, 1640, tt)
    # sürgü kilit
    c.save(); c.translate(tt, 0)
    yuv(c, 250, 1080, 200, 70, 10); dol(c, "#5a5048", 4)
    yuv(c, 330 - 70 * (1 if el else 0) * 0, 1098, 160, 34, 8); dol(c, "#8a8076", 3)
    elips(c, 380, 1080, 16, 16); dol(c, "#a09486", 3)
    c.restore()
    x, y, s = 740, 1300, 1.7
    hedef = ((395 - x) / s, (1100 - y) / s) if el else (-120, 380)
    titre = np.random.default_rng(int(t * 30)).uniform(-6, 6, 2)
    st = st_cemil(t, "panik", bak=(-0.9, 0.2), eller={"sol": (hedef[0] + titre[0], hedef[1] + titre[1]), "sag": (120, 380)},
                  el_sol="acik")
    kisi(c, x, y, s, "cemil", st, t)
    M.ter(c, x + 180, y - 520, 1.4, ramp(u, 0, 1))
    B.lamba(c, 960, 1650, 1.0, t)
    O.karanlik(c, isiklar=[(800, 1300, 1000, 0.92)], taban=0.86, renk=(0.03, 0.015, 0.0))
    O.isik_parla(c, 900, 1550, 650, (1, 0.72, 0.38), 0.25)


def telefon_ciz(c, x, y, s, t, mod, sure=0.0):
    """Eski tuşlu telefon; mod 'ariyor' | 'gorusme'."""
    c.save(); c.translate(x, y); c.scale(s, s)
    yuv(c, -120, -260, 240, 520, 40); dol(c, "#1d1f24", 6)
    yuv(c, -95, -220, 190, 200, 12)
    renk = (0.55, 0.95, 0.6) if mod == "gorusme" else (0.75, 0.9, 1.0)
    c.set_source_rgb(*renk); c.fill()
    c.select_font_face("DejaVu Sans", 0, 1)
    for s_, fs, yy in (("HAYRİ DAYI", 26, -150), ("arıyor..." if mod == "ariyor" else f"00:{int(sure):02d}", 24, -100)):
        c.set_font_size(fs); e = c.text_extents(s_)
        c.move_to(-e.x_advance / 2, yy); c.set_source_rgb(0.05, 0.08, 0.05); c.show_text(s_)
    for r_ in range(4):
        for k in range(3):
            yuv(c, -80 + k * 58, 10 + r_ * 55, 46, 38, 10); dol(c, "#3a3e46", 3)
    c.restore()


def set_telefon(c, t, u, mod="ariyor"):
    c.rectangle(0, 0, W, H); c.set_source_rgb(*hx("#3a2718")[:3]); c.fill()
    for j in range(9):
        c.move_to(0, j * 230 + 40); c.line_to(W, j * 230 + 40); c.set_source_rgba(0, 0, 0, 0.4); c.set_line_width(5); c.stroke()
    tit = 8 * math.sin(t * 70) if (mod == "ariyor" and (u % 0.6) < 0.4) else 0
    sure = (t - C["H07"][0] + 2) if mod == "gorusme" else 0
    telefon_ciz(c, 540 + tit, 1050, 1.9, t, mod, sure)
    O.karanlik(c, isiklar=[(540, 700, 700, 0.9)], taban=0.88, renk=(0.02, 0.01, 0.0))
    O.isik_parla(c, 540, 700, 450, (0.6, 0.9, 1) if mod == "ariyor" else (0.6, 1, 0.65), 0.35)


def set_cemil_tel(c, t, u):
    B.kulube_ic(c, t)
    x, y, s = 540, 1290, 1.9
    st = st_cemil(t, "endise", bak=(0.5, 0), eller={"sol": (-120, 380), "sag": (105, -110)}, el_sag="yumruk")
    kisi(c, x, y, s, "cemil", st, t)
    hx_, hy_ = st["_el"]["sag"]
    telefon_ciz(c, x + hx_ * s + 10, y + hy_ * s - 40, 0.42, t, "gorusme", 1)
    B.lamba(c, 920, 1550, 1.0, t)
    O.karanlik(c, isiklar=[(820, 1300, 1100, 0.93)], taban=0.86, renk=(0.03, 0.015, 0.0))
    O.isik_parla(c, 920, 1580, 650, (1, 0.72, 0.38), 0.28)


def set_sessiz(c, t, u):
    set_kilit_el(c, t, u, el=False)


def set_kilit(c, t, u):
    """Sürgünün yakın çekimi: anahtar dışarıdan dönüyor, sürgü iki tıkta geri kayıyor."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(*hx("#3e2a1a")[:3]); c.fill()
    for j in range(5):
        c.move_to(j * 260 + 60, 0); c.line_to(j * 260 + 60, H); kont(c, 8, (0.12, 0.07, 0.04))
    z = 1 + 0.08 * ease(u / 2)
    c.save(); c.translate(540, 1000); c.scale(z, z)
    yuv(c, -360, -110, 720, 220, 24); dol(c, "#4d453e", 6)
    for sx in (-1, 1):
        elips(c, sx * 310, -60, 14, 14); dol(c, "#2a2420", 3); elips(c, sx * 310, 60, 14, 14); dol(c, "#2a2420", 3)
    adim = sum(1 for k in KLIK if u >= k)
    p = adim / 2 + (0 if adim == 2 else 0.5 * ease((u - (KLIK[adim - 1] if adim else 0)) / 0.12) * 0)
    sx_ = -200 * p
    yuv(c, -220 + sx_, -40, 520, 80, 14); dol(c, "#9a8f82", 5)
    elips(c, 100 + sx_, -90, 34, 34); dol(c, "#b3a693", 4)
    c.restore()
    # anahtar deliği plakası (altta), içinde dönen anahtar ucu
    c.save(); c.translate(540, 1420)
    yuv(c, -90, -170, 180, 340, 40); dol(c, "#8f7330", 5)
    a = min(1, u / KLIK[1]) * math.pi
    elips(c, 0, -40, 26, 26); c.set_source_rgb(0.03, 0.02, 0.02); c.fill()
    c.save(); c.translate(0, -40); c.rotate(a)
    c.rectangle(-8, -30, 16, 60); c.set_source_rgb(0.75, 0.68, 0.5); c.fill()
    c.restore()
    c.move_to(-14, -20); c.line_to(14, -20); c.line_to(22, 70); c.line_to(-22, 70); c.close_path(); c.set_source_rgb(0.03, 0.02, 0.02); c.fill()
    c.restore()
    O.karanlik(c, isiklar=[(700, 1100, 800, 0.9)], taban=0.88, renk=(0.03, 0.015, 0.0))
    O.isik_parla(c, 820, 1200, 500, (1, 0.72, 0.38), 0.2)


def set_acilis(c, t, u):
    """Kapı içeri doğru açılıyor; aralıkta karanlık, sis ve tanıdık gözler."""
    B.kulube_ic(c, t)
    p = ease(ramp(u, 0.4, 2.4)) * 0.55
    # dış dünya (aralık)
    c.save(); c.rectangle(260, 420, 560, 1500); c.clip()
    g = cairo.LinearGradient(0, 420, 0, 1920)
    g.add_color_stop_rgb(0, 0.12, 0.15, 0.28); g.add_color_stop_rgb(1, 0.05, 0.06, 0.12)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    O.ay(c, 700, 560, 60)
    O.sis(c, 1600, t, 0.6, 220)
    # eşikte duran siluet (beresiyle Hayri'ye benziyor)
    c.save(); c.translate(560, 1180); c.scale(1.1, 1.1)
    c.move_to(-130, 40); c.curve_to(-150, 300, -170, 600, -170, 800); c.line_to(170, 800); c.curve_to(170, 600, 150, 300, 130, 40)
    c.close_path(); c.set_source_rgb(0.0, 0.0, 0.01); c.fill()
    elips(c, 0, -150, 112, 125); c.fill()
    c.move_to(-122, -200); c.curve_to(-130, -340, 130, -340, 122, -200); c.close_path(); c.fill()
    c.restore()
    c.restore()
    O.parlayan_goz(c, 560, 1180 - 165 * 1.1, 1.1, ramp(u, 1.3, 1.6), (1, 0.95, 0.75))
    # kapı kanadı (menteşe solda, içeri açılırken daralır)
    w = 560 * (1 - p)
    c.move_to(260, 420); c.line_to(260 + w, 420 - 60 * p); c.line_to(260 + w, 1920 + 60 * p); c.line_to(260, 1920); c.close_path()
    dol(c, "#3e2a1a", 10)
    c.rectangle(260, 420, 560, 1500); kont(c, 14, (0.1, 0.06, 0.04))
    B.lamba(c, 940, 1550, 0.6, t)
    O.karanlik(c, isiklar=[(900, 1450, 800, 0.85), (260 + w + (560 - w) / 2, 1100, 600 * p + 1, 0.9 * min(1, p * 3))],
               taban=0.88, renk=(0.02, 0.01, 0.0))
    O.parlayan_goz(c, 560, 1180 - 165 * 1.1, 1.1, ramp(u, 1.3, 1.6), (1, 0.95, 0.75))
    # içeri yayılan soğuk ışık
    O.isik_parla(c, 260 + w + 120, 1300, 500 * p, (0.6, 0.7, 1), 0.15)


def set_kart(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.01, 0.01, 0.02); c.fill()
    O.ay(c, 540, 480, 110)
    for x, h in ((140, 900), (940, 980), (300, 600), (780, 640)):
        O.servi(c, x, 1150, h, renk="#020309")
    sc = 0.7 + 0.3 * ease(u / 0.35)
    c.save(); c.translate(540, 930); c.scale(sc, sc)
    B._buyuk(c, "SEN KAPIYI", 0, -60, 110, (1, 1, 1, 1))
    B._buyuk(c, "AÇAR MIYDIN?", 0, 75, 100, (0.9, 0.08, 0.06, 1))
    c.restore()
    a = ramp(u, 0.7, 1.1)
    if a > 0:
        M.altyazi(c, "3. GECE YAKINDA", 1300, "#ffd23f", a=a, boyut=56)
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(40)
    e = c.text_extents(O.FILIGRAN); c.move_to(540 - e.x_advance / 2, 1700)
    c.set_source_rgba(1, 1, 1, 0.85); c.show_text(O.FILIGRAN); c.restore()


SET = {"kapi": set_kapi, "defter": set_defter, "sandalye": set_sandalye, "kilit_el": set_kilit_el,
       "telefon": set_telefon, "cemil_tel": set_cemil_tel, "telefon2": lambda c, t, u: set_telefon(c, t, u, "gorusme"),
       "sessiz": set_sessiz, "kilit": set_kilit, "acilis": set_acilis, "korku": B.set_korku2, "kart": set_kart}


# ================================================================ HUD / yazılar
def saat_metni(t):
    tablo = [(0, "03:30"), (C["H06"][0], "03:31"), (C["zil"][0], "03:32"), (C["kilit"][0], "03:33")]
    m = tablo[0][1]
    for t0, s in tablo:
        if t >= t0:
            m = s
    return m


def hud_saat(c, t):
    m = saat_metni(t)
    kirm = m == "03:33"
    c.save()
    yuv(c, 380, 150, 320, 110, 22); c.set_source_rgba(0, 0, 0, 0.6); c.fill()
    c.select_font_face("DejaVu Sans Mono", 0, 1); c.set_font_size(76)
    goster = m if (int(t * 2) % 2 == 0) else m.replace(":", " ")
    e = c.text_extents(m)
    c.move_to(540 - e.x_advance / 2, 232)
    c.set_source_rgba(1, 0.15, 0.1, 1) if kirm else c.set_source_rgba(0.95, 0.95, 1, 0.95)
    c.show_text(goster)
    c.restore()


RENK = {"H05": "#ffd9a0", "H06": "#ffd9a0", "H07": "#9fe8a0", "F02": "#ff4a3a"}


def altyazilar(c, t):
    for k in LINES:
        if aktif(t, k, 0.1):
            M.altyazi(c, parca(min(t, C[k][0] + C[k][1] - 0.01), k), 1480, RENK.get(k, "#ffffff"),
                      italik=k in ("H05", "H06", "H07"), boyut=56)


def kare(t):
    s = M.yuzey(); c = cairo.Context(s)
    t0, cek = aktif_cekim(t)
    u = t - t0
    dx, dy = 4 * math.sin(t * 1.3), 3 * math.sin(t * 1.7 + 1)
    if cek in ("kapi", "kilit_el", "cemil_tel", "sessiz", "acilis"):
        r = np.random.default_rng(int(t * 30)).uniform(-3, 3, 2); dx += r[0]; dy += r[1]
    for tv in vurus_anlari():
        a, b = B.sars(t, tv, 16, 0.18); dx += a; dy += b
    for t_, g in ((C["kilit"][0] + KLIK[0], 10), (C["kilit"][0] + KLIK[1], 14), (C["korku"][0], 40)):
        a, b = B.sars(t, t_, g, 0.35); dx += a; dy += b
    egim = {"sandalye": 0.05, "acilis": -0.04, "sessiz": 0.03}.get(cek, 0.0)
    c.save(); c.translate(dx, dy)
    c.translate(540, 960); c.rotate(egim); c.scale(1.03 + abs(egim) * 0.9, 1.03 + abs(egim) * 0.9); c.translate(-540, -960)
    SET[cek](c, t, u)
    c.restore()
    if cek not in ("kart", "korku"):
        B.renk_ayar(s, 0.3)
    if cek != "kart":
        O.vinyet(c, 0.75)
        O.gren(c, t, 0.05)
        if cek != "korku":
            hud_saat(c, t)
            altyazilar(c, t)
        M.filigran(c, O.FILIGRAN)
    # açılış: ilk saniyeden dev uyarı
    if t < 2.3:
        sv = son_vurus(t)
        pul = 1 + 0.08 * math.exp(-(t - sv) / 0.08)
        a = 1 - ramp(t, 2.0, 2.3)
        c.save(); c.translate(540, 560); c.scale(pul, pul)
        B._buyuk(c, "KAPIYI", 0, -80, 170, (1, 1, 1, a))
        B._buyuk(c, "AÇMA.", 0, 90, 190, (0.9, 0.06, 0.05, a))
        c.restore()
    if 2.3 <= t < 6.0 and cek in ("kapi", "defter"):
        a = ramp(t, 2.3, 2.5) * (1 - ramp(t, 5.6, 6.0))
        M.altyazi(c, "Mezarlık bekçisi. Kurallara uymazsa sabahı göremez.", 1660, "#ffd23f", a=a, boyut=44)
    gl = 0.0
    for t_, d, g in ((0.0, 0.25, 0.9), (C["kilit"][0] + KLIK[1], 0.25, 0.6), (C["korku"][0], 0.85, 1.0), (C["acilis"][0] + 1.3, 0.2, 0.5)):
        if t_ <= t < t_ + d:
            gl = max(gl, g * (1 - (t - t_) / d * 0.6))
    if gl > 0:
        B.glitch(s, t, gl)
    return s


# ================================================================ ses
def telefon_zil(d=1.5):
    n = int(d * SR); tt = np.arange(n) / SR
    s = (np.sin(2 * np.pi * 1300 * tt) + 0.6 * np.sin(2 * np.pi * 1650 * tt)) * (np.sin(2 * np.pi * 22 * tt) > 0)
    kap = ((tt % 0.6) < 0.4).astype(float)
    titres = S.bp(np.random.default_rng(1).standard_normal(n), 120, 300) * 0.6 * kap
    return (s * kap * 0.25 + titres * 0.5) * np.clip((d - tt) / 0.05, 0, 1)


def bolum_sfx(ad, a=None, b=None):
    x = S.load(os.path.join(HERE, "voices", ad + ".mp3"))
    x = x / (np.abs(x).max() + 1e-9)
    if a is not None:
        x = x[int(a * SR):int(b * SR)]
        n = len(x); f = np.ones(n); m = min(int(0.03 * SR), n)
        f[:m] = np.linspace(0, 1, m); f[-m:] = np.linspace(1, 0, m)
        x = x * f
    return x


def miks(yol):
    m = S.Miks(TOPLAM)
    m.put(m.muz, B.drone(TOPLAM - 0.2, 55, 1.0), 0.0, 0.9)
    m.put(m.sfx, S.lp(B.ruzgar(TOPLAM), 900), 0.0, 0.7)
    vur = bolum_sfx("SFX03")
    m.put(m.sfx, vur, 0.0, 1.2)
    m.put(m.sfx, B.vurgu(1.8, 0.8), 0.0, 0.9)
    for t0 in (C["H06"][0] - 0.3, C["H06"][0] + 1.6):
        m.put(m.sfx, S.lp(vur[:int(0.85 * SR)], 2500), t0, 0.8)
    m.put(m.sfx, B.kalp(110, C["zil"][0] - 0.5), 0.5, 0.7)
    m.put(m.sfx, telefon_zil(C["zil"][1]), C["zil"][0], 0.9, 0.2)
    m.put(m.sfx, B.kalp(80, C["kilit"][0] - C["C08"][0]), C["C08"][0], 0.6)
    m.put(m.sfx, bolum_sfx("SFX04", 0.5, 2.4), C["kilit"][0], 1.3)
    m.put(m.sfx, B.kalp(140, C["korku"][0] - C["kilit"][0]), C["kilit"][0], 0.9)
    m.put(m.sfx, bolum_sfx("SFX04", 5.0, 8.0), C["acilis"][0], 1.2)
    m.put(m.sfx, B.vurgu(1.5, 0.5), C["acilis"][0] + 1.3, 0.6)
    sc = bolum_sfx("SFX01")
    ds = S.lp(np.interp(np.arange(0, len(sc), 0.85), np.arange(len(sc)), sc), 5000)
    m.put(m.sfx, ds[:int(1.6 * SR)], C["korku"][0], 1.4)
    m.put(m.sfx, B.vurgu(2.0, 1.3), C["korku"][0], 1.0)
    m.put(m.sfx, B.vurgu(2.2, 0.6), KART, 0.6)
    # sessizlik: telefon kapandıktan sonra ve korkudan hemen önce
    for a_, b_ in ((C["sessiz"][0], C["kilit"][0]), (C["F02"][0] + C["F02"][1] + 0.05, C["korku"][0])):
        i, j = int(a_ * SR), int(b_ * SR)
        f = np.ones(j - i); n = min(int(0.12 * SR), len(f))
        f[:n] = np.linspace(1, 0, n); f[n:] = 0.0
        m.muz[i:j] *= f[:, None] * 0.2; m.sfx[i:j] *= f[:, None] * 0.15
    for k in LINES:
        m.ses(vox(k), C[k][0], 0.9 if k.startswith("H0") and k != "H07" else 1.0)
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
        M.render(kare, TOPLAM, os.path.join(HERE, "render", "GECE_BEKCISI_B2.mp4"), os.path.join(HERE, "render", "audio.wav"))
        for f in ("_liste.txt", "_video.mp4"):
            p = os.path.join(HERE, "render", f)
            if os.path.exists(p):
                os.remove(p)
        print("hazır")
