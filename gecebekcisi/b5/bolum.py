"""Gece Bekçisi – Bölüm 5 "Kendi Mezarı".

python3 bolum.py ses | still t.. | render  -> render/GECE_BEKCISI_B5.mp4
B1-B4 yardımcılarını kullanır.
Karakorşak bu kez Cemil'in kendisini taklit eder. İpucu: zemheri soğuğunda onun nefesi buhar yapmaz.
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


B = _yukle("b1bolum_b5", os.path.join(HERE, "..", "b1", "bolum.py"))
B2 = _yukle("b2bolum_b5", os.path.join(HERE, "..", "b2", "bolum.py"))
B3 = _yukle("b3bolum_b5", os.path.join(HERE, "..", "b3", "bolum.py"))

FPS = M.FPS
SR = S.SR
VP = os.path.join(HERE, "voices_p")
AF = dict(B3.AF)
# çukurun dibinden gelen Cemil sesi: biraz kalın, toprak duvarlarda yankılı
AF["taklit"] = (f"asetrate={int(SR * 0.93)},aresample={SR},atempo=1.075,highpass=f=80,lowpass=f=5200,"
                "acompressor=threshold=-24dB:ratio=3,aecho=0.8:0.55:45|110|190:0.32|0.2|0.1,volume=1.15")
AF["taklit_kotu"] = (f"asetrate={int(SR * 0.86)},aresample={SR},atempo=1.163,highpass=f=60,lowpass=f=5000,"
                     "acompressor=threshold=-24dB:ratio=3,aecho=0.8:0.6:60|150|260:0.35|0.22|0.12,volume=1.25")

LINES = {
    "C15": ("cemil", 1.08, ["Bu...", "Bu... benim adım."], None),
    "C16": ("cemil", 1.1, ["Tarih...", "Tarih... bu gece mi?"], None),
    "T01": ("taklit", 1.0, ["Cemil... düştüm...", "Cemil... düştüm... çek beni."], None),
    "C17": ("cemil", 1.12, ["Kim var orada?!", "Kim var orada?! Bekçiyim ben!"], None),
    "T02": ("taklit", 1.0, ["Uzat elini...", "Uzat elini... ben senim."], None),
    "C18": ("cemil", 1.05, ["Senin...", "Senin... nefesin çıkmıyor."], None),
    "T03": ("taklit_kotu", 1.0, ["Nefes mi?", "Nefes mi? Ne lazım ki..."], None),
    "C19": ("cemil", 1.12, ["Hayır...", "Hayır... hayır, hayır!"], None),
    "C20": ("cemil", 1.05, ["O... ben miyim?"], None),
    "F05": ("fisilti", 1.0, ["Zemheri... daha yeni başladı."], None),
}
CEMIL_L = ("C15", "C16", "C17", "C18", "C19", "C20")
TAKLIT_L = ("T01", "T02", "T03")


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

    CEK.append((0.0, "tas"))
    C["kazi"] = (0.05, 2.2)
    at("C15", 0.55)
    at("C16", son("C15") + 0.15)
    e = son("C16")
    CEK.append((e, "cukur"))
    C["anahtar"] = e + 0.3
    at("T01", e + 0.5)
    e = son("T01")
    CEK.append((e, "cemil_ust"))
    C["fener_klik"] = e + 0.1
    at("C17", e + 0.25)
    e = son("C17")
    CEK.append((e, "dip"))
    at("T02", e + 0.65)
    e = son("T02")
    CEK.append((e, "nefes"))
    at("C18", e + 0.45)
    e = son("C18")
    CEK.append((e, "taklit_yakin"))
    at("T03", e + 0.25)
    e = C["T03"][0] + C["T03"][1] + 0.55
    C["korku"] = (e, 0.85); CEK.append((e, "korku"))
    e += 0.85
    CEK.append((e, "kacis"))
    at("C19", e + 0.15)
    e = son("C19") + 0.1
    C["kapi"] = e
    CEK.append((e, "kulube"))
    at("C20", e + 0.85)
    e = C["C20"][0] + C["C20"][1] + 0.2
    C["son_isik"] = e + 1.2
    at("F05", e + 0.15)
    e = C["F05"][0] + C["F05"][1] + 0.8
    kart = e
    CEK.append((kart, "kart"))
    return C, CEK, kart, kart + 3.6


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


# ================================================================ karakterler
def _agiz_ciz(c, a, ten):
    if a < 0.08:
        return
    elips(c, 0, -86, 34, 20); c.set_source_rgba(*hx(ten)); c.fill()
    elips(c, 0, -86, 10 + 8 * a, 6 + 22 * a); dol(c, "#4a1418", 3.5)


def st_cemil(t, ifade="endise", **kw):
    a = max(agiz(t, k) for k in CEMIL_L)
    ten = M.KARAKTER["cemil"]["ten"]

    def on(c, a=a):
        for sx in (-1, 1):
            c.move_to(sx * 42 - 26, -146); c.curve_to(sx * 42 - 12, -128, sx * 42 + 12, -128, sx * 42 + 26, -146)
            c.set_source_rgba(0.3, 0.2, 0.35, 0.55); c.set_line_width(7); c.stroke()
        _agiz_ciz(c, a, ten)

    st = dict(ifade=ifade, bak=(0, 0), kirp=((t * 0.31) % 1.0) < 0.04 and t > 3, agiz=0.0, on_ciz=on,
              bob=3 * math.sin(t * 5.5) - 3 * a, bas_aci=0.0 if a > 0.05 else 1.5 * math.sin(t * 2.7))
    st.update(kw)
    return st


def taklit_yuz(p, kara, a, aci=0.0):
    """Cemil'in yüzü, ama yanlış: sırıtış kulaklara açılır, gözler kararır. Baş ile birlikte döner."""
    ten = M.KARAKTER["cemil"]["ten"]

    def on(c):
        c.save(); c.rotate(math.radians(aci))
        for sx in (-1, 1):  # göz altı morluğu Cemil'de de var: aynı yüz
            c.move_to(sx * 42 - 26, -146); c.curve_to(sx * 42 - 12, -128, sx * 42 + 12, -128, sx * 42 + 26, -146)
            c.set_source_rgba(0.3, 0.2, 0.35, 0.55); c.set_line_width(7); c.stroke()
        if kara > 0:
            for sx in (-1, 1):
                elips(c, sx * 42, -165, 27, 22); c.set_source_rgba(0.02, 0.0, 0.0, kara); c.fill()
                elips(c, sx * 42, -165, 4.5, 4.5); c.set_source_rgba(1, 0.85, 0.5, kara); c.fill()
        if p > 0.02:
            w = 28 + 74 * p; my = -78
            elips(c, 0, my - 4, w + 10, 26 + 18 * p); c.set_source_rgba(*hx(ten)); c.fill()
            c.move_to(-w, my - 16 - 22 * p); c.curve_to(-w * 0.5, my + 42 * p, w * 0.5, my + 42 * p, w, my - 16 - 22 * p)
            c.curve_to(w * 0.5, my + 4, -w * 0.5, my + 4, -w, my - 16 - 22 * p); c.close_path()
            c.set_source_rgb(0.05, 0.0, 0.01); c.fill_preserve(); kont(c, 3)
            c.save(); c.clip()
            for k in range(-6, 7):
                x = k * w / 6.5
                c.move_to(x - 7, my - 6); c.line_to(x, my + 10 * p); c.line_to(x + 7, my - 6); c.close_path()
                c.set_source_rgb(0.92, 0.9, 0.82); c.fill()
            c.restore()
        else:
            _agiz_ciz(c, a, ten)
        c.restore()
    return on


def st_taklit(t, p=0.0, kara=0.0, aci=0.0, ifade="endise", **kw):
    a = max(agiz(t, k) for k in TAKLIT_L)
    st = dict(ifade=ifade, bak=(0, -0.7), kirp=False, agiz=0.0, bas_aci=aci, bob=0.0,
              on_ciz=taklit_yuz(p, kara, a, aci))
    st.update(kw)
    return st


# ================================================================ çizim parçaları
def toprak_doku(c, x0, y0, w, h, seed=3, renk=(0.16, 0.11, 0.08)):
    c.rectangle(x0, y0, w, h); c.set_source_rgb(*renk); c.fill()
    r = np.random.default_rng(seed)
    for _ in range(int(w * h / 2500)):
        x, y = r.uniform(x0, x0 + w), r.uniform(y0, y0 + h)
        elips(c, x, y, r.uniform(3, 14), r.uniform(2, 7))
        k = r.uniform(0.4, 1.4)
        c.set_source_rgba(renk[0] * k, renk[1] * k, renk[2] * k, 0.7); c.fill()
    for _ in range(int(w / 60)):  # kökler
        x = r.uniform(x0, x0 + w); y = r.uniform(y0, y0 + h)
        c.move_to(x, y); c.curve_to(x + r.uniform(-40, 40), y + 30, x + r.uniform(-50, 50), y + 60, x + r.uniform(-60, 60), y + 110)
        c.set_source_rgba(0.08, 0.05, 0.03, 0.8); c.set_line_width(r.uniform(2, 5)); c.stroke()


def kazi_tas(c, t, x, y, s, isik=1.0):
    """B1'deki Cemil'in taşı: 03:33 kırmızı; altına '5. GECE' kendiliğinden kazınıyor."""
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(-280, 0); c.line_to(-280, -430); c.curve_to(-280, -640, 280, -640, 280, -430); c.line_to(280, 0); c.close_path()
    dol(c, "#6b7389", 6)
    c.move_to(-250, -20); c.line_to(-250, -420); c.curve_to(-250, -600, 250, -600, 250, -420); c.line_to(250, -20); c.close_path()
    c.set_source_rgba(0, 0, 0, 0.12); c.set_line_width(4); c.stroke()
    rng = np.random.default_rng(5)
    for _ in range(14):
        elips(c, rng.uniform(-220, 220), rng.uniform(-520, -30), rng.uniform(8, 22), rng.uniform(5, 12))
        c.set_source_rgba(0.1, 0.12, 0.18, 0.2); c.fill()
    c.select_font_face("DejaVu Serif", 0, 1)
    for s_, fs, yy in (("CEMİL", 74, -430), ("YILMAZ", 74, -345), ("1999 – 2026", 44, -265)):
        c.set_font_size(fs); e = c.text_extents(s_)
        c.move_to(-e.x_advance / 2 + 2, yy + 2); c.set_source_rgba(1, 1, 1, 0.22); c.show_text(s_)
        c.move_to(-e.x_advance / 2, yy); c.set_source_rgba(0.06, 0.06, 0.1, 0.95); c.show_text(s_)
    c.set_font_size(70); s_ = "03:33"; e = c.text_extents(s_)
    c.move_to(-e.x_advance / 2, -175); c.set_source_rgba(0.7, 0.04, 0.03, 0.95); c.show_text(s_)
    # yeni kazınan satır: harf harf, taze taş tozu
    s_ = "5. GECE"; c.set_font_size(92); e = c.text_extents(s_)
    k0, kd = C["kazi"]
    p = ramp(t, k0, k0 + kd)
    if p > 0:
        x0 = -e.x_advance / 2
        c.save(); c.rectangle(x0 - 10, -150, (e.x_advance + 20) * p, 140); c.clip()
        c.move_to(x0 + 3, -52 + 3); c.text_path(s_); c.set_source_rgba(1, 1, 1, 0.25); c.fill()
        c.move_to(x0, -52); c.text_path(s_); c.set_source_rgba(0.85, 0.05, 0.03, 1); c.fill()
        c.restore()
        if p < 1:  # kazıma ucu: kıvılcım + toz
            kx = x0 + e.x_advance * p
            rr = np.random.default_rng(int(t * 60))
            for _ in range(10):
                dx, dy = rr.uniform(-30, 40), rr.uniform(-90, 10)
                elips(c, kx + dx, -80 + dy, 3, 3); c.set_source_rgba(1, 0.9, 0.7, rr.uniform(0.4, 1)); c.fill()
            g = cairo.RadialGradient(kx, -90, 2, kx, -90, 70)
            g.add_color_stop_rgba(0, 1, 0.5, 0.3, 0.45); g.add_color_stop_rgba(1, 1, 0.5, 0.3, 0)
            c.arc(kx, -90, 70, 0, 2 * math.pi); c.set_source(g); c.fill()
        # kırmızıdan süzülen damlalar
        for k, dx in enumerate((-120, -30, 60, 140)):
            ln = 70 * ramp(t, k0 + 0.4 + k * 0.35, k0 + 2.8 + k * 0.3)
            if ln > 0 and dx < x0 + e.x_advance * p:
                c.move_to(dx, -50); c.line_to(dx + 1, -50 + ln); c.set_source_rgba(0.55, 0.02, 0.02, 0.9); c.set_line_width(5); c.stroke()
    c.restore()


def anahtar_parla(c, x, y, s, t):
    B3.anahtar(c, x, y, s, -0.4)
    a = 0.5 + 0.5 * math.sin(t * 6)
    g = cairo.RadialGradient(x, y, 2, x, y, 60 * s)
    g.add_color_stop_rgba(0, 1, 0.9, 0.6, 0.5 * a); g.add_color_stop_rgba(1, 1, 0.9, 0.6, 0)
    c.arc(x, y, 60 * s, 0, 2 * math.pi); c.set_source(g); c.fill()


def sandalye(c, x, y, s, sal):
    c.save(); c.translate(x, y); c.scale(s, s); c.rotate(sal)
    c.move_to(-260, 40); c.curve_to(-120, 90, 120, 90, 260, 40); kont(c, 22, (0.14, 0.08, 0.04))
    for sx in (-1, 1):
        c.move_to(sx * 190, 40); c.line_to(sx * 170, -230); kont(c, 22, (0.17, 0.1, 0.05))
        c.move_to(sx * 170, -230); c.line_to(sx * 160, -720); kont(c, 24, (0.17, 0.1, 0.05))
    for k in range(4):
        c.move_to(-150 + k * 100, -320); c.line_to(-150 + k * 100, -680); kont(c, 12, (0.2, 0.12, 0.06))
    c.move_to(-170, -700); c.line_to(170, -700); kont(c, 22, (0.17, 0.1, 0.05))
    c.restore()


def oturan(c, t, x, y, s, sal, st):
    """Sallanan sandalyede oturan ikinci Cemil: gövde oturağın üstünde, dizler öne."""
    c.save(); c.translate(x, y); c.rotate(sal); c.translate(-x, -y)
    c.save(); c.rectangle(0, 0, W, y - 250 * s); c.clip()
    kisi(c, x, y - 250 * s - 240 * s, s, "cemil", st, t)
    c.restore()
    yuv(c, x - 200 * s, y - 270 * s, 400 * s, 46 * s, 10 * s); dol(c, "#3a2414", 5)
    for sx in (-1, 1):  # uyluk + baldır
        yuv(c, x + sx * 70 * s - 52 * s, y - 300 * s, 104 * s, 150 * s, 40 * s); dol(c, "#2c3340", 4)
        yuv(c, x + sx * 80 * s - 44 * s, y - 190 * s, 88 * s, 200 * s, 30 * s); dol(c, "#2c3340", 4)
        elips(c, x + sx * 84 * s, y + 14 * s, 62 * s, 26 * s); dol(c, "#1c1712", 4)
    c.restore()


# ================================================================ setler
def gece_zemin(c, t, ufuk=900):
    B.arka_mezarlik(c, t, ufuk, (820, 300))


def set_tas(c, t, u):
    """KANCA: fener taşta. B1'deki taş; '5. GECE' gözümüzün önünde kazınıyor."""
    gece_zemin(c, t, 1000)
    z = 1.0 + 0.08 * ease(u / 4)
    c.save(); c.translate(540, 1150); c.scale(z, z); c.translate(-540, -1150)
    jx = 3 * math.sin(t * 9)
    kazi_tas(c, t, 540 + jx, 1430, 1.3)
    O.toprak_yigini(c, 540, 1640, 1000, 200)
    c.restore()
    titre = 0.03 * math.sin(t * 47) + (0.25 if 1.6 < t < 1.68 else 0.0)
    O.karanlik(c, isiklar=[(540 + 20 * math.sin(t * 5), 1100, 640, 0.98 - titre)], taban=0.88)
    O.isik_parla(c, 540, 1100, 520, (1, 0.9, 0.62), 0.24)
    O.nefes(c, 860, 1900, t, 2.2, 0.6, 1.4)  # kameranın (Cemil'in) nefesi kadraja giriyor


def set_cukur(c, t, u):
    """Taşın önünde yeni kazılmış, içi kapkara çukur. Kenarda Hayri'nin anahtarı."""
    gece_zemin(c, t, 620)
    p = ease(ramp(u, 0, 2.5))
    c.save(); c.translate(540, 1250); z = 1 + 0.12 * p; c.scale(z, z); c.translate(-540, -1250)
    kazi_tas(c, t, 540, 760, 0.55)
    toprak_doku(c, 0, 760, W, H - 760, 4, (0.13, 0.1, 0.08))
    O.toprak_yigini(c, 180, 900, 420, 160)
    O.toprak_yigini(c, 930, 880, 360, 120)
    # çukur: perspektifli ağız + içeri bakan duvarlar
    c.move_to(250, 1000); c.line_to(830, 1000); c.line_to(940, 1640); c.line_to(140, 1640); c.close_path()
    c.set_source_rgb(0.12, 0.08, 0.06); c.fill()
    c.move_to(290, 1040); c.line_to(790, 1040); c.line_to(860, 1600); c.line_to(220, 1600); c.close_path()
    g = cairo.LinearGradient(0, 1040, 0, 1600)
    g.add_color_stop_rgb(0, 0.06, 0.04, 0.03); g.add_color_stop_rgb(0.5, 0.01, 0.01, 0.01); g.add_color_stop_rgb(1, 0.0, 0.0, 0.0)
    c.set_source(g); c.fill()
    for k in range(9):  # kenardan dökülen toprak
        x = 300 + k * 60 + 10 * math.sin(k)
        dy = ((t * 260 + k * 137) % 520)
        elips(c, x, 1050 + dy, 5, 6); c.set_source_rgba(0.2, 0.14, 0.1, max(0, 1 - dy / 520)); c.fill()
    # kürek
    c.save(); c.translate(900, 1480); c.rotate(0.5)
    c.rectangle(-8, -420, 16, 380); c.set_source_rgb(0.3, 0.2, 0.12); c.fill()
    c.move_to(-40, -40); c.line_to(40, -40); c.line_to(30, 60); c.curve_to(10, 90, -10, 90, -30, 60); c.close_path()
    dol(c, "#4a4f58", 4)
    c.restore()
    # T01'in sonunda çukurun kenarına toprak bulaşık bir el tutunur
    if "T01" in C:
        h = ease(ramp(t, pbas(C, "T01", 1), pbas(C, "T01", 1) + 0.5))
        if h > 0:
            for k in range(4):
                x0 = 470 + k * 42; L = (70 - abs(k - 1.5) * 12) * h
                c.move_to(x0, 1050); c.line_to(x0 + 6, 1050 - L)
                c.set_source_rgb(0.62, 0.5, 0.42); c.set_line_width(26); c.set_line_cap(1); c.stroke()
                c.move_to(x0 + 6, 1050 - L); c.line_to(x0 + 8, 1050 - L - 6)
                c.set_source_rgb(0.12, 0.08, 0.06); c.set_line_width(14); c.stroke()
    anahtar_parla(c, 360, 1690, 1.6, t)
    c.restore()
    O.karanlik(c, isiklar=[(520 + 30 * math.sin(t * 3), 1150, 900, 0.99), (360, 1690, 300, 0.95)], taban=0.72)
    O.isik_parla(c, 520, 1250, 650, (1, 0.9, 0.62), 0.2)


def set_cemil_ust(c, t, u):
    """Çukurun içinden yukarı bakış: gök dikdörtgeni, kenardan eğilen Cemil, fener gözümüze."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(0, 0, 0); c.fill()
    # açıklık: gök
    x0, y0, x1, y1 = 150, 260, 930, 1180
    c.save(); c.rectangle(x0, y0, x1 - x0, y1 - y0); c.clip()
    O.gok(c, x0, y0, x1 - x0, y1 - y0, ufuk=y1)
    O.ay(c, 760, 420, 70)
    x, y, s = 540, 1230, 1.9
    st = st_cemil(t, "panik", bak=(0, 0.8), eller={"sol": (-160, 140), "sag": (120, -40)}, el_sag="yumruk",
                  bas_aci=6 * math.sin(t * 1.3))
    kisi(c, x, y, s, "cemil", st, t)
    O.nefes(c, x, y - 86 * s, t, s, 0.75, 1.2)
    hx_, hy_ = st["_el"]["sag"]
    fx, fy = x + hx_ * s, y + hy_ * s
    c.restore()
    # toprak duvarlar: ağızdan aşağı (kameraya) genişler
    for pts in (((0, 0), (x0, y0), (x0, y1), (0, H)), ((W, 0), (x1, y0), (x1, y1), (W, H)),
                ((0, 0), (W, 0), (x1, y0), (x0, y0)), ((0, H), (W, H), (x1, y1), (x0, y1))):
        c.move_to(*pts[0])
        for p_ in pts[1:]:
            c.line_to(*p_)
        c.close_path(); c.save(); c.clip()
        toprak_doku(c, 0, 0, W, H, 7, (0.12, 0.08, 0.06))
        c.restore()
    g = cairo.RadialGradient(540, 720, 300, 540, 720, 1300)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.95)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    # fener: aşağı, kameraya
    on = t >= C["fener_klik"]
    if on:
        g = cairo.RadialGradient(fx, fy, 5, fx, fy, 520)
        g.add_color_stop_rgba(0, 1, 0.97, 0.85, 0.95); g.add_color_stop_rgba(0.25, 1, 0.9, 0.6, 0.35)
        g.add_color_stop_rgba(1, 1, 0.9, 0.6, 0)
        c.arc(fx, fy, 520, 0, 2 * math.pi); c.set_source(g); c.fill()
        for k in range(6):  # ışın çizgileri
            a_ = k * math.pi / 3 + t * 0.2
            c.move_to(fx, fy); c.line_to(fx + 700 * math.cos(a_), fy + 700 * math.sin(a_))
            c.set_source_rgba(1, 0.95, 0.8, 0.06); c.set_line_width(26); c.stroke()


def set_dip(c, t, u):
    """Fener aşağıda: çukurun dibinde bir Cemil daha. Aynı bere, aynı yüz, yukarı bakıyor."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.02, 0.015, 0.01); c.fill()
    # duvarlar perspektif: ekran kenarı = ağız, ortadaki dikdörtgen = taban
    bx0, by0, bx1, by1 = 230, 560, 850, 1640
    for pts, sd in ((((0, 0), (bx0, by0), (bx0, by1), (0, H)), 11), (((W, 0), (bx1, by0), (bx1, by1), (W, H)), 12),
                    (((0, 0), (W, 0), (bx1, by0), (bx0, by0)), 13), (((0, H), (W, H), (bx1, by1), (bx0, by1)), 14)):
        c.move_to(*pts[0])
        for p_ in pts[1:]:
            c.line_to(*p_)
        c.close_path(); c.save(); c.clip()
        toprak_doku(c, 0, 0, W, H, sd, (0.15, 0.1, 0.07))
        c.restore()
    toprak_doku(c, bx0, by0, bx1 - bx0, by1 - by0, 15, (0.1, 0.07, 0.05))
    # dipteki Cemil: yukarı bakıyor, bir eli bize uzanmış
    p = ease(ramp(u, 0, 1.2))
    x, y, s = 540, 1180, 1.3
    el = (-60 - 60 * p, -250 - 180 * p)
    st = st_taklit(t, 0.0, 0.0, 0.0, "endise", bak=(0, -0.8), eller={"sol": (-120, 300), "sag": (-el[0], el[1])},
                   el_sag="acik")
    kisi(c, x, y, s, "cemil", st, t)
    # fener konisi yukarıdan
    sw = 0.25 * math.sin(ease(ramp(u, 0, 0.9)) * math.pi / 2 - math.pi / 2) + 0.02 * math.sin(t * 7)
    O.karanlik(c, koniler=[(540, -200, math.pi / 2 + sw, 0.3, 2200, 0.97)], taban=0.96, renk=(0, 0, 0))
    O.koni_parla(c, 540, -200, math.pi / 2 + sw, 0.3, 2200, 0.1)
    # nefes yok: soğuk, kımıltısız hava. Sadece yukarıdan toprak serpintisi
    for k in range(14):
        xx = 380 + (k * 97) % 330; yy = (t * 300 + k * 211) % 1400 + 200
        elips(c, xx, yy, 3, 4); c.set_source_rgba(0.5, 0.42, 0.33, 0.6); c.fill()


def set_nefes(c, t, u):
    """Bölünmüş: üstte gerçek Cemil (nefesi buhar), altta çukurdaki (buhar yok). İpucu burada."""
    z = 1 + 0.05 * ease(u / 2.5)
    # üst yarı
    c.save(); c.rectangle(0, 0, W, 940); c.clip()
    O.gok(c, 0, 0, W, 940, ufuk=940); O.ay(c, 880, 180, 60)
    c.translate(540, 700); c.scale(z, z); c.translate(-540, -700)
    x, y, s = 540, 1040, 2.4
    st = st_cemil(t, "panik", bak=(0, 0.8))
    kisi(c, x, y, s, "cemil", st, t)
    O.nefes(c, x, y - 86 * s, t, s * 1.1, 0.95, 1.1)
    O.nefes(c, x, y - 86 * s, t + 0.55, s * 0.9, 0.7, 1.1)
    c.restore()
    O.karanlik(c, isiklar=[(540, 600, 700, 0.95)], taban=0.85)
    # alt yarı
    c.save(); c.rectangle(0, 980, W, H - 980); c.clip()
    toprak_doku(c, 0, 980, W, H - 980, 21, (0.1, 0.07, 0.05))
    c.translate(540, 1450); c.scale(z, z); c.translate(-540, -1450)
    x, y, s = 540, 1840, 2.4
    st = st_taklit(t, 0.0, 0.0, 0.0, "bos", bak=(0, -0.8))
    kisi(c, x, y, s, "cemil", st, t)
    c.restore()
    # alt yarıyı soğuk mavi bir ışık; buhar yok
    c.save(); c.rectangle(0, 980, W, H - 980); c.clip()
    g = cairo.RadialGradient(540, 1400, 200, 540, 1400, 800)
    g.add_color_stop_rgba(0, 0.3, 0.4, 0.7, 0.0); g.add_color_stop_rgba(1, 0.0, 0.0, 0.03, 0.92)
    c.rectangle(0, 980, W, H - 980); c.set_source(g); c.fill()
    c.restore()
    # ayırıcı: toprak kenarı
    c.move_to(0, 930)
    for i in range(28):
        c.line_to(i * 40, 940 + 30 * math.sin(i * 1.7) * 0.6 + (i % 3) * 8)
    c.line_to(W, 990); c.line_to(0, 990); c.close_path(); dol(c, "#2a1d14", 4)
    # ipucu çemberi: C18'in ikinci parçasında iki ağız işaretlenir
    if "C18" in C:
        a = ramp(t, pbas(C, "C18", 1), pbas(C, "C18", 1) + 0.25)
        if a > 0:
            for (yy, ok) in ((1040 - 86 * 2.4, True), (1840 - 86 * 2.4, False)):
                c.arc(540, yy, 120, 0, 2 * math.pi)
                c.set_source_rgba(*((1, 0.85, 0.3) if ok else (1, 0.15, 0.1)), 0.9 * a); c.set_line_width(7); c.stroke()


def set_taklit_yakin(c, t, u):
    """Çukurdaki yüz: sırıtış kulaktan kulağa açılır, gözler kararır, baş yana yatar."""
    toprak_doku(c, 0, 0, W, H, 31, (0.1, 0.07, 0.05))
    t0 = C["T03"][0]
    p = ease(ramp(t, t0 + 0.9, t0 + 2.2))
    kara = ramp(t, t0 + 0.3, t0 + 1.0)
    aci = -24 * ease(ramp(t, t0 + 0.5, t0 + 2.4))
    z = 1 + 0.15 * ease(u / 3)
    x, y, s = 540, 1560 + 40 * (1 - z), 3.0 * z
    st = st_taklit(t, p, kara, aci, "bos", bak=(0, -0.9))
    kisi(c, x, y, s, "cemil", st, t)
    O.karanlik(c, isiklar=[(540 + 15 * math.sin(t * 8), y - 170 * s, 720, 0.97)], taban=0.93, renk=(0, 0, 0))
    O.isik_parla(c, 540, y - 170 * s, 500, (0.7, 0.8, 1), 0.12)


def set_korku(c, t, u):
    """Çukurdan fırlar: kapkara gözler, sonuna kadar açık sırıtış, pençeler kenara."""
    c.rectangle(-50, -50, W + 100, H + 100); c.set_source_rgb(0, 0, 0); c.fill()
    p = ease(u / 0.14)
    sc = 1.6 + 3.0 * p
    j = np.random.default_rng(int(t * 60) + 5).uniform(-18, 18, 2)
    st = st_taklit(t, 1.0, 1.0, -24 + 16 * p, "bos", bak=(0, 0))
    kisi(c, 540 + j[0], 1250 + 600 * p + j[1], sc, "cemil", st, t)
    # kenarı kavrayan uzun, toprak bulaşık parmaklar
    for sx in (-1, 1):
        for k in range(4):
            x0 = 540 + sx * (330 + k * 55); y0 = 1900
            L = 260 + 140 * p - k * 20
            c.move_to(x0, y0); c.curve_to(x0 + sx * 10, y0 - L * 0.5, x0 - sx * 20, y0 - L * 0.8, x0 - sx * 40, y0 - L)
            c.set_source_rgb(0.75, 0.62, 0.52); c.set_line_width(30); c.set_line_cap(1); c.stroke()
            c.move_to(x0 - sx * 40, y0 - L); c.line_to(x0 - sx * 52, y0 - L - 30)
            c.set_source_rgb(0.1, 0.08, 0.06); c.set_line_width(14); c.stroke()
    g = cairo.RadialGradient(540, 900, 60, 540, 900, 850)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.85)
    c.rectangle(-50, -50, W + 100, H + 100); c.set_source(g); c.fill()
    c.rectangle(-50, -50, W + 100, H + 100); c.set_source_rgba(0.55, 0, 0, 0.22 * (1 - u / 0.85)); c.fill()


def set_kacis(c, t, u):
    """Cemil mezarların arasından kameraya koşar, omzunun üstünden bakar."""
    kay = -u * 420
    B.arka_mezarlik(c, t, 1150, (300, 330), 1.0, kay)
    r = np.random.default_rng(41)
    for j in range(6):  # önden geçen taşlar
        x = (r.uniform(0, 1400) + u * 900 * (1 + j % 2)) % 1500 - 200
        O.mezar_tasi(c, x if j % 2 else W - x, 1700 + j * 30, 1.2, int(r.integers(0, 3)), "#3f4658")
    x, y, s = 540 + 30 * math.sin(u * 4), 1420, 1.7 + 0.25 * ease(u / 2.5)
    bak = (-0.9, 0) if (u % 1.2) < 0.55 else (0, 0)
    st = st_cemil(t, "panik", bak=bak, bob=-30 * abs(math.sin(u * 11)),
                  eller={"sol": (-170 + 80 * math.sin(u * 11), 260), "sag": (170 - 80 * math.sin(u * 11), 260)},
                  bas_aci=-14 if bak[0] < 0 else 4)
    kisi(c, x, y, s, "cemil", st, t)
    O.nefes(c, x, y - 86 * s, t, s, 0.9, 0.45)
    hx_, hy_ = st["_el"]["sag"]
    aci = -math.pi / 2 + 0.6 * math.sin(u * 11)
    O.karanlik(c, isiklar=[(x, y - 200 * s, 560, 0.93), (300, 330, 300, 0.5)],
               koniler=[(x + hx_ * s, y + hy_ * s, aci, 0.35, 1400, 0.9)], taban=0.9)
    O.koni_parla(c, x + hx_ * s, y + hy_ * s, aci, 0.35, 1400, 0.08)


def set_kulube(c, t, u):
    """Kapı çarparak açılır: içeride Hayri'nin sallanan sandalyesinde bir Cemil daha oturuyor."""
    B.kulube_ic(c, t)
    sal = 0.09 * math.sin(u * 2.2)
    yukari = ease(ramp(t, C["C20"][0] - 0.6, C["C20"][0] + 0.8))
    p = ease(ramp(t, C["F05"][0], C["F05"][0] + 1.6))
    st = st_taklit(t, 0.35 * p, 0.0, -8 * p, "bos", bak=(0, 0.9 - 0.9 * yukari),
                   eller={"sol": (-150, 300), "sag": (150, 300)}, bas_dy=40 * (1 - yukari))
    sandalye(c, 540, 1700, 1.2, sal)
    oturan(c, t, 540, 1700, 1.15, sal, st)
    # lamba: sönüyor
    ls = C["son_isik"]
    can = 1.0 if t < ls - 0.6 else max(0.0, 1 - (t - ls + 0.6) / 0.6)
    can *= 0.85 + 0.15 * math.sin(t * 29) if t > ls - 1.4 else 1.0
    B.lamba(c, 900, 1500, can, t)
    # gözlerde ışık kalır
    if can < 0.4:
        ey = 1700 - 250 * 1.15 - 240 * 1.15 + 40 * (1 - yukari) * 1.15 - 165 * 1.15
        for sx in (-1, 1):
            O.parlayan_goz(c, 540 + sx * 40, ey, 0.9, 1 - can / 0.4)
    # kapı kasası, ön planda Cemil'in omzu
    a0 = ease(ramp(u, 0, 0.25))
    c.rectangle(0, 0, 90 + 40 * (1 - a0), H); c.set_source_rgb(0.08, 0.05, 0.03); c.fill()
    c.rectangle(W - 90, 0, 90, H); c.set_source_rgb(0.08, 0.05, 0.03); c.fill()
    elips(c, 150, 1820, 260, 210); c.set_source_rgb(0.12, 0.14, 0.1); c.fill()
    elips(c, 120, 1560, 130, 150); c.set_source_rgb(0.1, 0.05, 0.05); c.fill()  # bere silueti
    O.nefes(c, 250, 1600, t, 1.8, 0.7, 0.6)
    O.karanlik(c, isiklar=[(900, 1550, 900 * can + 120, 0.92 * max(can, 0.3)), (540, 1150, 700, 0.6 * can + 0.3)],
               taban=0.9, renk=(0.03, 0.015, 0.0))
    if can > 0:
        O.isik_parla(c, 900, 1550, 600, (1, 0.72, 0.38), 0.25 * can)


def set_kart(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.01, 0.01, 0.02); c.fill()
    O.ay(c, 540, 330, 100)
    for x, h in ((140, 900), (940, 980), (300, 600), (780, 640)):
        O.servi(c, x, 1150, h, renk="#020309")
    a = ramp(u, 0.0, 0.3)
    M.altyazi(c, "Karakorşak sadece zemherinin", 560, "#bbbbbb", a=a, boyut=40)
    M.altyazi(c, "40 gecesi dolaşır.", 620, "#bbbbbb", a=a, boyut=40)
    sc = 0.7 + 0.3 * ease(ramp(u, 0.3, 0.65))
    c.save(); c.translate(540, 820); c.scale(sc, sc)
    B._buyuk(c, "HAYRİ'NİN", 0, -70, 100, (1, 1, 1, ramp(u, 0.3, 0.5)))
    B._buyuk(c, "35 GECESİ KALDI.", 0, 60, 92, (0.9, 0.08, 0.06, ramp(u, 0.3, 0.5)))
    c.restore()
    a = ramp(u, 0.8, 1.2)
    if a > 0:
        M.altyazi(c, "Sence kaçan hangisiydi?", 1080, "#ffffff", a=a, boyut=54)
        M.altyazi(c, "Yorumlara yaz: GERÇEK mi, TAKLİT mi?", 1160, "#ffd23f", a=a, boyut=38)
    a = ramp(u, 1.4, 1.8)
    if a > 0:
        M.altyazi(c, "6. GECE YAKINDA", 1360, "#ff4a3a", a=a, boyut=56)
        M.altyazi(c, "Mezarlık bekçisi. Kurallara uymazsa sabahı göremez.", 1480, "#bbbbbb", a=a * 0.9, boyut=36)
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(40)
    e = c.text_extents(O.FILIGRAN); c.move_to(540 - e.x_advance / 2, 1720)
    c.set_source_rgba(1, 1, 1, 0.85); c.show_text(O.FILIGRAN); c.restore()


SET = {"tas": set_tas, "cukur": set_cukur, "cemil_ust": set_cemil_ust, "dip": set_dip, "nefes": set_nefes,
       "taklit_yakin": set_taklit_yakin, "korku": set_korku, "kacis": set_kacis, "kulube": set_kulube, "kart": set_kart}


# ================================================================ HUD / yazılar
def saat(t):
    if t < CEKD["dip"]:
        return "03:31"
    if t < C["korku"][0]:
        return "03:32"
    return "03:33"


def hud(c, t):
    m = saat(t)
    kirmizi = m == "03:33"
    c.save()
    yuv(c, 380, 150, 320, 150, 22); c.set_source_rgba(0.35 if kirmizi else 0, 0, 0, 0.6); c.fill()
    c.select_font_face("DejaVu Sans Mono", 0, 1); c.set_font_size(76)
    goster = m if (int(t * 2) % 2 == 0) else m.replace(":", " ")
    e = c.text_extents(m)
    c.move_to(540 - e.x_advance / 2, 232)
    c.set_source_rgba(*((1, 0.25, 0.2, 1) if kirmizi else (0.95, 0.95, 1, 0.95))); c.show_text(goster)
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    e = c.text_extents("GECE 5")
    c.move_to(540 - e.x_advance / 2, 285); c.set_source_rgba(1, 0.2, 0.15, 0.95); c.show_text("GECE 5")
    c.restore()


RENK = {"T01": "#ffb0a0", "T02": "#ffb0a0", "T03": "#ff4a3a", "F05": "#ff4a3a"}


def altyazilar(c, t):
    ak = [k for k in LINES if aktif(t, k, 0.1)]
    if ak:
        k = max(ak, key=lambda q: C[q][0])
        M.altyazi(c, parca(min(t, C[k][0] + C[k][1] - 0.01), k), 1500, RENK.get(k, "#ffffff"),
                  italik=k[0] in "TF", boyut=56)


def bilgi_notu(c, t):
    """Zemheri: gerçek halk inancı."""
    t0 = C["F05"][0]
    a = ramp(t, t0, t0 + 0.2) * (1 - ramp(t, KART - 0.2, KART))
    if a <= 0:
        return
    c.save()
    yuv(c, 60, 1640, 960, 160, 18); c.set_source_rgba(0, 0, 0, 0.72 * a); c.fill()
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    c.move_to(90, 1695); c.set_source_rgba(1, 0.82, 0.25, a); c.show_text("ZEMHERİ:")
    c.select_font_face("DejaVu Sans", 0, 0); c.set_font_size(33)
    c.move_to(90, 1745); c.set_source_rgba(1, 1, 1, a)
    c.show_text("Kışın en soğuk 40 gecesi. İnanışa göre")
    c.move_to(90, 1782); c.show_text("Karakoncolos yalnız bu gecelerde dolaşır.")
    c.restore()


def kare(t):
    s = M.yuzey(); c = cairo.Context(s)
    t0, cek = aktif_cekim(t)
    u = t - t0
    dx, dy = 4 * math.sin(t * 1.3), 3 * math.sin(t * 1.7 + 1)
    if cek in ("cemil_ust", "dip", "kacis", "taklit_yakin"):
        g_ = 9 if cek == "kacis" else 3
        r = np.random.default_rng(int(t * 30)).uniform(-g_, g_, 2); dx += r[0]; dy += r[1]
    for t_, g in ((0.0, 14), (C["korku"][0], 40), (C["kapi"], 22), (CEKD["cemil_ust"], 10)):
        a, b = B.sars(t, t_, g, 0.3); dx += a; dy += b
    egim = {"taklit_yakin": -0.03, "kacis": 0.04 * math.sin(t * 5), "cemil_ust": 0.03}.get(cek, 0.0)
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
            bilgi_notu(c, t)
        M.filigran(c, O.FILIGRAN)
    # kanca yazısı: ilk kareden, kazıma ile nabız
    if t < 3.0:
        pul = 1 + 0.05 * math.exp(-t / 0.12) + 0.02 * math.sin(t * 20) * (t < C["kazi"][0] + C["kazi"][1])
        a = 1 - ramp(t, 2.7, 3.0)
        c.save(); c.translate(540, 470); c.scale(pul, pul)
        B._buyuk(c, "MEZAR TAŞIMDA", 0, -60, 80, (1, 1, 1, a))
        B._buyuk(c, "BU GECE YAZIYOR.", 0, 50, 96, (0.92, 0.06, 0.05, a))
        c.restore()
    gl = 0.0
    for t_, d, g in ((0.0, 0.12, 0.5), (C["T03"][0] + 1.0, 0.18, 0.5), (C["korku"][0], 0.85, 1.0), (C["son_isik"], 0.15, 0.5)):
        if t_ <= t < t_ + d:
            gl = max(gl, g * (1 - (t - t_) / d * 0.6))
    if gl > 0:
        B.glitch(s, t, gl)
    return s


# ================================================================ ses
def kazima(d):
    """Taşa sivri bir uçla kazıma: kesik kesik, tiz sürtünme."""
    n = int(d * SR); t = np.arange(n) / SR
    r = np.random.default_rng(12)
    nz = S.bp(r.standard_normal(n), 2500, 9000)
    am = (np.sin(2 * np.pi * 5.5 * t + 2 * np.sin(2 * np.pi * 1.3 * t)) > -0.1) * (0.6 + 0.4 * np.sin(2 * np.pi * 31 * t))
    tiz = np.sin(2 * np.pi * np.cumsum(3100 + 500 * np.sin(2 * np.pi * 2.3 * t)) / SR) * 0.06
    return (nz * 0.5 + tiz) * am * np.minimum(t / 0.03, 1) * np.clip((d - t) / 0.08, 0, 1)


def toprak_dokul(d, g=1.0):
    n = int(d * SR); t = np.arange(n) / SR
    r = np.random.default_rng(17)
    tane = (r.random(n) > 0.997) * r.uniform(0.2, 1, n)
    return (S.bp(tane, 800, 5000) * 3 + S.lp(r.standard_normal(n), 400) * 0.08) * np.sin(np.pi * t / d) * g


def gicirti(d=1.2):
    n = int(d * SR); t = np.arange(n) / SR
    f = 380 + 160 * np.sin(2 * np.pi * 0.9 * t) + 40 * np.sin(2 * np.pi * 7 * t)
    saw = 2 * ((np.cumsum(f) / SR) % 1) - 1
    am = (np.sin(2 * np.pi * 23 * t) > 0) * 0.6 + 0.4
    return S.bp(saw * am, 300, 2500) * np.sin(np.pi * t / d) * 0.6


def alev_puf():
    n = int(0.5 * SR); t = np.arange(n) / SR
    return S.lp(np.random.default_rng(3).standard_normal(n), 500) * np.exp(-t / 0.1) * 1.4


def kosu_adimlari(m, a_, b_):
    t = a_
    while t < b_:
        m.put(m.sfx, B.adim(1.2), t, 0.9, -0.2 if int(t * 10) % 2 else 0.2)
        t += 0.27


def miks(yol):
    m = S.Miks(TOPLAM)
    m.put(m.muz, B.drone(TOPLAM - 0.2, 49, 1.0), 0.0, 1.0)
    m.put(m.sfx, S.lp(B.ruzgar(TOPLAM), 1100), 0.0, 0.6)
    m.put(m.sfx, B.vurgu(2.2, 1.1), 0.0, 1.0)
    k0, kd = C["kazi"]
    m.put(m.sfx, kazima(kd), k0, 1.1, 0.1)
    for t0, cek in CEK[1:]:
        if cek not in ("korku", "kart", "kulube"):
            m.put(m.sfx, S.whoosh(0.28), max(0, t0 - 0.12), 0.35)
    # çukur: anahtar şıngırtısı, toprak dökülmesi
    m.put(m.sfx, B3.anahtar_tik(), C["anahtar"], 0.9, -0.3)
    m.put(m.sfx, toprak_dokul(CEKD["korku"] - CEKD["cukur"], 0.8), CEKD["cukur"], 0.6)
    m.put(m.sfx, B3.kalp_hiz(80, 150, C["korku"][0] - C["T01"][0]), C["T01"][0], 0.7)
    m.put(m.sfx, B3.klik(), C["fener_klik"], 1.0)
    m.put(m.sfx, B3.yukselen(C["korku"][0] - C["T03"][0]), C["T03"][0], 0.5)
    # korku
    sc = B2.bolum_sfx("SFX01")
    ds = S.lp(np.interp(np.arange(0, len(sc), 0.75), np.arange(len(sc)), sc), 5000)
    m.put(m.sfx, ds[:int(1.6 * SR)], C["korku"][0], 1.4)
    m.put(m.sfx, B.vurgu(2.0, 1.3), C["korku"][0], 1.0)
    m.put(m.sfx, toprak_dokul(0.6, 2.0), C["korku"][0], 1.0)
    # kaçış
    kosu_adimlari(m, CEKD["kacis"] + 0.05, C["kapi"] - 0.1)
    m.put(m.sfx, B3.nefes_ses(C["kapi"] - CEKD["kacis"]), CEKD["kacis"], 0.8)
    m.put(m.sfx, B.kapi_carp(), C["kapi"], 1.2)
    # kulübe: sandalye gıcırtısı, lamba söner
    for k in range(4):
        m.put(m.sfx, gicirti(1.1), C["kapi"] + 0.4 + k * 1.45, 0.55, -0.2)
    m.put(m.sfx, alev_puf(), C["son_isik"], 1.2)
    m.put(m.sfx, B.vurgu(1.8, 0.7), C["son_isik"], 0.7)
    m.put(m.sfx, B.vurgu(2.2, 0.6), KART, 0.6)
    # sessizlikler: T03 sonrası korkudan önce nefes kesilir
    B3.sessiz(m, C["T03"][0] + C["T03"][1] + 0.05, C["korku"][0])
    for k in LINES:
        m.ses(vox(k), C[k][0], 1.0)
    # T03'ün altına kalın ikinci ses
    x = vox("T03")
    kalin = S.lp(np.interp(np.arange(0, len(x), 0.7), np.arange(len(x)), x), 2200)
    m.ses(kalin[:len(x)], C["T03"][0], 0.35)
    m.yaz(yol)


if os.path.exists(os.path.join(VP, "bosluk.json")):
    C, CEK, KART, TOPLAM = zaman()
    CEKD = {k: v for v, k in CEK}

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "ses":
        ses_hazirla()
        for f in (vox, bosluklar, zarf):
            f.cache_clear()
        C, CEK, KART, TOPLAM = zaman()
        CEKD = {k: v for v, k in CEK}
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
        M.render(kare, TOPLAM, os.path.join(HERE, "render", "GECE_BEKCISI_B5.mp4"), os.path.join(HERE, "render", "audio.wav"))
        for f in ("_liste.txt", "_video.mp4"):
            p = os.path.join(HERE, "render", f)
            if os.path.exists(p):
                os.remove(p)
        print("hazır")
