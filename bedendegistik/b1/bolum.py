"""Beden Değiştik – Bölüm 1 "Uyanış" (sitcom havası).

python3 bolum.py ses | still t.. | render  -> render/BEDEN_DEGISTIK_B1.mp4
"""
import functools
import importlib.util
import json
import math
import os
import subprocess
import sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TD = os.path.join(HERE, "..", "..", "tupludamat")
sys.path.insert(0, TD)
import motor as M
from motor import W, H, FPS, hx, dol, kont, elips, yuv, koyu, ease, ramp, kisi
import sesmotor as S

_spec = importlib.util.spec_from_file_location("salon", os.path.join(TD, "b1", "bolum.py"))
SB = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(SB)

TEMPO = 1.12
VP = os.path.join(HERE, "voices_p")
# anahtar: (ruh, beden, altyazı parçaları)
LINES = {
    "Z01": ("zeynep", "nermin", ["AAAAAH!", "Bu...", "Bu... bu benim yüzüm değil!"]),
    "N01": ("nermin", "zeynep", ["AAAAAH!", "Oğlum?!", "Ben neden senin yatağındayım?!"]),
    "E01": ("emre", "emre", ["Zeynep... sabah sabah ne bağırıyorsun?"]),
    "Z02": ("zeynep", "nermin", ["Baba!", "Baba, ben Zeynep'im!"]),
    "R01": ("riza", "riza", ["Nermin...", "Nermin... sen ilaçlarını içtin mi?"]),
    "Z03": ("zeynep", "nermin", ["Sen benim yüzümle ne yapıyorsun?!"]),
    "N02": ("nermin", "zeynep", ["Sen benim yüzümle ne yapıyorsun?!"]),
    "R02": ("riza", "riza", ["Gelin!", "Gelin! Kahvaltı nerede?!"]),
    "Z04": ("zeynep", "nermin", ["Duydun mu gelin hanım?", "Kahvaltı."]),
    "N03": ("nermin", "zeynep", ["Ben bu evin hanımıyım!"]),
    "R03": ("riza", "riza", ["Gelin, çay!"]),
    "E02": ("emre", "emre", ["Zeynep,", "Zeynep, çorabım nerede?"]),
    "R04": ("riza", "riza", ["Çay soğudu!"]),
    "N04": ("nermin", "zeynep", ["Bu kız...", "her gün bunu mu yaşıyor?"]),
}
N04_VAR = os.path.exists(os.path.join(HERE, "voices", "N04.mp3"))
SESLER = [k for k in LINES if k != "N04" or N04_VAR]


# ================================================================ ses hazırlığı
def ses_hazirla():
    os.makedirs(VP, exist_ok=True)
    bilgi = {}
    for k in SESLER:
        src = os.path.join(HERE, "voices", k + ".mp3")
        x = S.load(src)
        a, b, bos = SB._konusma_araligi(x, S.SR)
        a0, b0 = max(0, a - 0.04), b + 0.1
        out = os.path.join(VP, k + ".wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a0:.3f}", "-to", f"{b0:.3f}", "-i", src, "-af",
                        f"atempo={TEMPO},highpass=f=80,acompressor=threshold=-22dB:ratio=2.6:attack=4:release=70,aecho=0.7:0.3:22:0.08",
                        "-ac", "1", "-ar", str(S.SR), out], check=True)
        bilgi[k] = [((p0 - a0) / TEMPO, (p1 - a0) / TEMPO) for p0, p1 in bos]
    json.dump(bilgi, open(os.path.join(VP, "bosluk.json"), "w"))


@functools.lru_cache(None)
def vox(k):
    x = S.load(os.path.join(VP, k + ".wav"))
    return x / (np.abs(x).max() + 1e-9) * 0.9


@functools.lru_cache(None)
def bosluklar():
    return json.load(open(os.path.join(VP, "bosluk.json")))


def dur(k):
    return len(vox(k)) / S.SR


@functools.lru_cache(None)
def zarf(k):
    x = vox(k); hop = S.SR // FPS
    e = np.array([np.sqrt((x[i:i + hop] ** 2).mean()) for i in range(0, len(x), hop)])
    ref = np.percentile(e[e > 0.02], 90) if (e > 0.02).any() else 1
    v = np.clip((e / ref - 0.12) / 0.8, 0, 1)
    for i in range(1, len(v)):
        v[i] = max(v[i], v[i - 1] * 0.55)
    return v


# ================================================================ zaman çizelgesi
# (anahtar, çekim, önceki boşluk, sahte süre)  – sahte süre: sessiz görsel vuruş
AKIS = [("Z01", "ayna", 0.0), ("N01", "yatak_z", 0.12), ("E01", "yatak_e", 0.08), ("Z02", "salon", 0.25),
        ("R01", "riza_salon", 0.08), ("VS", "vs", 0.45), ("R02", "r_masa", 0.25), ("Z04", "n_masa", 0.35),
        ("N03", "z_masa", 0.25), ("R03", "r_masa", 0.4), ("M", "mutfak", 0.1), ("E02", "mutfak_y", 0.0),
        ("R04", "r_masa", 0.12), ("F", "cokus", 0.4)]


def zaman():
    t = 0.0; C = {}; CEK = []
    for k, cek, gap in AKIS:
        bas = t + gap
        if k == "VS":
            d = max(dur("Z03"), dur("N02")); C["Z03"] = (bas, dur("Z03")); C["N02"] = (bas + 0.05, dur("N02"))
        elif k == "M":
            d = 1.0
        elif k == "F":
            d = 0.9
        else:
            d = dur(k)
        C[k] = (bas, d)
        CEK.append((max(0.0, bas - (0.06 if k not in ("M", "F") else 0)), cek, k))
        t = bas + d
    if N04_VAR:
        bas = t + 0.15; C["N04"] = (bas, dur("N04")); CEK.append((bas - 0.05, "cokus", "N04")); t = bas + dur("N04")
    CEK.append((t + 0.12, "keyif", None)); C["keyif"] = (t + 0.12, 1.35); t += 1.47
    CEK.append((t, "kart", None))
    return C, CEK, t, t + 2.6


def agiz(t, k):
    if k not in C or k in ("VS", "M", "F", "keyif"):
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


def konusan(t):
    """t anında konuşan satır anahtarları."""
    return [k for k in SESLER if C[k][0] <= t < C[k][0] + C[k][1]]


# ================================================================ ortak çizim yardımcıları
def kirp(t, o):
    return ((t + o) * 0.29) % 1.0 < 0.045


def st0(t, beden, k_list, ifade="sakin", bak=(0, 0), **kw):
    """beden: çizilen karakter; ağız, o bedenden konuşan ruhun satırından gelir."""
    a = 0.0
    for k in k_list:
        if k in LINES and LINES[k][1] == beden:
            a = max(a, agiz(t, k))
    st = dict(ifade=ifade, bak=bak, kirp=kirp(t, len(beden)), agiz=a,
              bob=2.5 * math.sin(t * 2.1 + len(beden)) - 5 * a, bas_aci=2.2 * math.sin(t * 3.3 + len(beden)) * (1 if a > 0 else 0.3))
    st.update(kw)
    return st


def etiket(c, x, y, ruh, a=1.0, s=1.0):
    """Başın üstünde 'içinde ZEYNEP' rozeti."""
    if a <= 0.01:
        return
    col = "#ff5f97" if ruh == "zeynep" else "#8e5ad8"
    metin = "içinde " + ("ZEYNEP" if ruh == "zeynep" else "NERMİN")
    c.save(); c.translate(x, y); c.scale(s * (0.8 + 0.2 * a), s * (0.8 + 0.2 * a))
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    e = c.text_extents(metin); w = e.x_advance + 70
    yuv(c, -w / 2, -34, w, 62, 31); c.set_source_rgba(*hx(col, a)); c.fill_preserve()
    c.set_source_rgba(0.1, 0.05, 0.1, a); c.set_line_width(5); c.stroke()
    c.move_to(-12, 28); c.line_to(12, 28); c.line_to(0, 46); c.close_path(); c.set_source_rgba(*hx(col, a)); c.fill()
    c.move_to(-e.x_advance / 2, 10); c.set_source_rgba(1, 1, 1, a); c.show_text(metin)
    c.restore()


def sars(t, t0, guc=14, sure=0.35):
    u = t - t0
    if u < 0 or u > sure:
        return 0.0, 0.0
    k = (1 - u / sure) ** 2 * guc
    return k * math.sin(u * 95), k * math.cos(u * 77)


def punch(t, t0, z):
    return z * (1 + 0.07 * (1 - ease((t - t0) / 0.22))) * (1 + 0.012 * max(0, t - t0))


def hiz_cizgileri(c, a):
    if a <= 0:
        return
    rng = np.random.default_rng(int(a * 1000) % 97)
    for j in range(40):
        ang = rng.uniform(0, 2 * math.pi); r0 = rng.uniform(560, 700)
        c.move_to(540 + r0 * math.cos(ang), 960 + r0 * math.sin(ang) * 1.6)
        c.line_to(540 + 1400 * math.cos(ang), 960 + 1400 * math.sin(ang) * 1.6)
        c.set_source_rgba(1, 1, 1, 0.5 * a); c.set_line_width(rng.uniform(3, 9)); c.stroke()


# ================================================================ setler
def set_ayna(c, t, k):
    """Ekran koordinatlarında: banyo fayansı, ayna, içinde Nermin bedeni (ruh Zeynep)."""
    c.rectangle(0, 0, W, H); c.set_source_rgba(*hx("#cfe9f2")); c.fill()
    for x in range(0, W, 120):
        c.move_to(x, 0); c.line_to(x, H)
    for y in range(0, H, 120):
        c.move_to(0, y); c.line_to(W, y)
    c.set_source_rgba(1, 1, 1, 0.8); c.set_line_width(5); c.stroke()
    elips(c, 540, 830, 420, 560); dol(c, "#d9a441", 10)
    elips(c, 540, 830, 390, 530)
    c.save(); c.clip()
    g = cairo.LinearGradient(0, 300, 0, 1400); g.add_color_stop_rgb(0, *hx("#e7f6fb")[:3]); g.add_color_stop_rgb(1, *hx("#b7dbe8")[:3])
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    w = 10 * math.sin(t * 24)
    kisi(c, 540, 1010, 2.3, "nermin", st0(t, "nermin", ["Z01"], ifade="panik", bak=(0, 0),
                                          eller={"sol": (-140 + w, -60), "sag": (140 - w, -60)}, el_sol="acik", el_sag="acik"), t)
    c.move_to(140, 380); c.line_to(300, 300); c.line_to(220, 520); c.close_path(); c.set_source_rgba(1, 1, 1, 0.35); c.fill()
    c.restore()
    # lavabo
    yuv(c, 160, 1450, 760, 130, 50); dol(c, "#ffffff", 8)
    c.rectangle(500, 1360, 80, 100); dol(c, "#c0c6cf", 6)
    c.rectangle(200, 1580, 680, 400); dol(c, "#e9eef2", 8)
    for x, col in ((260, "#ff7aa8"), (330, "#7ad1ff")):
        yuv(c, x, 1370, 46, 90, 12); dol(c, col, 5)


def set_yatak(c, t, cek, k):
    c.rectangle(-500, -500, 2200, 3000); c.set_source_rgba(*hx("#f9d6e0")); c.fill()
    for x in range(-500, 1700, 90):
        c.rectangle(x, -500, 30, 3000); c.set_source_rgba(1, 1, 1, 0.25); c.fill()
    c.rectangle(-500, 1450, 2200, 1500); dol(c, "#b5835a", 0, kontur=False)
    # pencere + perde
    c.rectangle(1080, 300, 300, 420); dol(c, "#bfe6f7", 6)
    c.rectangle(1040, 270, 80, 520); dol(c, "#ffb3c7", 5); c.rectangle(1340, 270, 80, 520); dol(c, "#ffb3c7", 5)
    # başlık
    yuv(c, 60, 820, 1000, 560, 120); dol(c, "#a0522d", 8)
    yuv(c, 110, 870, 900, 460, 90); c.set_source_rgba(*koyu("#a0522d", 0.85)); c.fill()
    for x in (360, 760):
        yuv(c, x - 150, 1110, 300, 150, 60); dol(c, "#ffffff", 6)
    # komodin + lamba
    c.rectangle(1120, 1180, 220, 300); dol(c, "#c08a58", 6)
    c.move_to(1230, 1180); c.line_to(1230, 1060); kont(c, 8)
    c.move_to(1160, 1060); c.line_to(1300, 1060); c.line_to(1270, 960); c.line_to(1190, 960); c.close_path(); dol(c, "#ffd45c", 6)
    ns = 1.0
    # Zeynep bedeni (ruh Nermin) – oturmuş, panik
    w = 8 * math.sin(t * 26)
    if k == "N01":
        stz = st0(t, "zeynep", ["N01"], ifade="panik", bak=(1, 0), eller={"sol": (-160 + w, -30), "sag": (150 - w, -30)},
                  el_sol="acik", el_sag="acik")
    else:
        stz = st0(t, "zeynep", [], ifade="kizgin", bak=(1, 0))
    kisi(c, 360, 1180, ns, "zeynep", stz, t)
    # Emre – uykulu
    ste = st0(t, "emre", ["E01"], ifade="bos", bak=(-1, 0.2), kirp=(k == "E01" and (t * 0.8) % 1 < 0.3))
    kisi(c, 760, 1190, ns, "emre", ste, t)
    # yorgan
    c.move_to(-100, 1360); c.curve_to(300, 1320, 800, 1340, 1100, 1370); c.line_to(1100, 2500); c.line_to(-100, 2500); c.close_path()
    dol(c, "#7ec8e3", 8)
    for x in range(0, 1100, 110):
        elips(c, x + 40, 1480 + (x % 220) * 0.3, 18, 18); c.set_source_rgba(1, 1, 1, 0.6); c.fill()
    c.move_to(-100, 1400); c.curve_to(300, 1370, 800, 1390, 1100, 1410); c.set_source_rgba(1, 1, 1, 0.8); c.set_line_width(14); c.stroke()


def sehpa(c):
    c.move_to(1040, 1470); c.line_to(1500, 1470); c.line_to(1530, 1520); c.line_to(1010, 1520); c.close_path(); dol(c, "#a8703f", 4)
    c.rectangle(1030, 1520, 480, 480); dol(c, "#8b5a35", 4)
    elips(c, 1180, 1460, 80, 22); dol(c, "#e8e2d4", 3)
    for dx, col in ((-30, "#e04b3a"), (5, "#f2a33a"), (35, "#7cbf4a")):
        elips(c, 1180 + dx, 1440, 22, 20); dol(c, col, 3)


def set_salon(c, t, cek, k):
    c.set_source_surface(SB._arka_plan_cache(), 0, 0); c.paint()
    # TV yerine radyo + saksı (yeni dizi)
    yuv(c, 1880, 1120, 260, 140, 24); dol(c, "#c0392b", 6)
    elips(c, 1950, 1190, 40, 40); dol(c, "#e8e2d4", 4)
    for j in range(4):
        c.move_to(2010, 1150 + j * 22); c.line_to(2110, 1150 + j * 22); kont(c, 5)
    rz = st0(t, "riza", ["R01"], ifade="bos" if k != "R01" else "endise", bak=(-1, 0), eller={"sag": (90, 330), "sol": (-90, 330)})
    kisi(c, 1570, 1165, 1.0, "riza", rz, t)
    SB.koltuk_on(c)
    # Nermin bedeni (ruh Zeynep) koşarak girer
    s0 = C["Z02"][0]
    x = 1000 + 250 * ease(ramp(t, s0 - 0.35, s0 + 0.1))
    w = 10 * math.sin(t * 20)
    sn = st0(t, "nermin", ["Z02"], ifade="panik", bak=(1, 0), eller={"sol": (-170 + w, 40), "sag": (175, -30 - w)}, el_sol="acik", el_sag="acik")
    kisi(c, x, 1110, 1.0, "nermin", sn, t)
    sehpa(c)
    return x


def set_vs(c, t, k):
    s0 = C["Z03"][0]
    for yan, beden, ruh, col, kk in ((-1, "zeynep", "nermin", "#ff8fb8", "N02"), (1, "nermin", "zeynep", "#8e5ad8", "Z03")):
        c.save()
        if yan < 0:
            c.move_to(0, 0); c.line_to(620, 0); c.line_to(460, H); c.line_to(0, H)
        else:
            c.move_to(620, 0); c.line_to(W, 0); c.line_to(W, H); c.line_to(460, H)
        c.close_path(); c.clip()
        c.rectangle(0, 0, W, H); c.set_source_rgba(*hx(col)); c.fill()
        for j in range(20):
            a = j * math.pi / 10 + t * 0.4 * yan
            cx = 270 if yan < 0 else 810
            c.move_to(cx, 900); c.line_to(cx + 1500 * math.cos(a), 900 + 1500 * math.sin(a))
            c.line_to(cx + 1500 * math.cos(a + 0.14), 900 + 1500 * math.sin(a + 0.14)); c.close_path(); c.set_source_rgba(1, 1, 1, 0.12); c.fill()
        gir = ease(ramp(t, s0 - 0.1, s0 + 0.2))
        x = (290 if yan < 0 else 790) + yan * 500 * (1 - gir)
        st = st0(t, beden, [kk], ifade="kizgin", bak=(-yan, 0), eller={"sol": (-150, 380), "sag": (150, 380)})
        if yan < 0:
            st["eller"] = {"sol": (-150, 380), "sag": (230, -20)}; st["el_sag"] = "acik"
        else:
            st["eller"] = {"sol": (-230, -20), "sag": (150, 380)}; st["el_sol"] = "acik"
        kisi(c, x, 1080, 1.65, beden, st, t)
        etiket(c, x, 560, ruh, gir, 1.15)
        c.restore()
    c.move_to(620, 0); c.line_to(460, H); c.set_source_rgb(1, 1, 1); c.set_line_width(18); c.stroke()
    u = ease(ramp(t, s0, s0 + 0.25))
    sc = 0.4 + 0.8 * u + 0.06 * math.sin(t * 30) * u
    if sc > 0.05:
        c.save(); c.translate(540, 300); c.scale(sc, sc); c.rotate(-0.12)
        c.move_to(-40, -190); c.line_to(40, -190); c.line_to(0, -60); c.line_to(55, -60); c.line_to(-30, 120); c.line_to(0, -20)
        c.line_to(-50, -20); c.close_path(); dol(c, "#ffe066", 8)
        c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(170)
        e = c.text_extents("VS"); c.move_to(-e.x_advance / 2, 60); c.text_path("VS")
        c.set_source_rgb(0.1, 0.05, 0.1); c.set_line_width(22); c.set_line_join(1); c.stroke_preserve()
        c.set_source_rgba(*hx("#ffe066")); c.fill(); c.restore()


YEMEK_Y = 1400
MASA_POS = {"zeynep": (200, 1090, 1.0), "emre": (405, 1170, 1.0), "nermin": (660, 1170, 0.98), "riza": (930, 1165, 1.0)}


def kahvalti_masa(c):
    c.move_to(-50, YEMEK_Y + 30); c.curve_to(300, YEMEK_Y - 10, 800, YEMEK_Y - 10, 1180, YEMEK_Y + 30)
    c.line_to(1180, 2000); c.line_to(-50, 2000); c.close_path(); dol(c, "#fbf6ec", 5)
    for x in range(-40, 1180, 46):
        c.arc(x, YEMEK_Y + 150, 23, 0, math.pi); c.set_source_rgba(*hx("#6aa8e0")); c.set_line_width(5); c.stroke()
    for x in (405, 660, 930):
        elips(c, x, YEMEK_Y + 60, 70, 18); dol(c, "#ffffff", 3)
        SB.cay(c, x + 90, YEMEK_Y + 40)
    # simit, peynir, zeytin, domates
    for x in (480, 760):
        c.arc(x, YEMEK_Y + 45, 32, 0, 2 * math.pi); c.set_source_rgba(*hx("#b8732f")); c.set_line_width(18); c.stroke()
        for j in range(6):
            elips(c, x + 30 * math.cos(j), YEMEK_Y + 45 + 30 * math.sin(j), 2.5, 2.5); c.set_source_rgb(1, 0.95, 0.8); c.fill()
    yuv(c, 560, YEMEK_Y + 50, 70, 34, 6); dol(c, "#ffffff", 3)
    for j in range(5):
        elips(c, 850 + j * 14, YEMEK_Y + 70 + (j % 2) * 6, 8, 6); c.set_source_rgba(*hx("#2e2e2e")); c.fill()
    for j in range(3):
        elips(c, 300 + j * 26, YEMEK_Y + 70, 18, 14); dol(c, "#e0402f", 3)


def set_masa(c, t, cek, k):
    c.set_source_surface(SB._arka_plan_cache(), 0, 0); c.paint()
    zb = st0(t, "zeynep", ["N03"], ifade="kizgin" if k in ("N03", "R03") else ("saskin" if k == "Z04" else "endise"), bak=(1, 0))
    if k == "N03":
        zb.update(eller={"sol": (-170, 60), "sag": (120, 300)}, el_sol="acik")
    kisi(c, *MASA_POS["zeynep"], "zeynep", zb, t)
    em = st0(t, "emre", [], ifade="saskin" if k in ("R02", "R03") else "sakin", bak=(1, 0) if k in ("R02", "R03", "R04") else (-1, 0))
    kisi(c, *MASA_POS["emre"], "emre", em, t)
    nb = st0(t, "nermin", ["Z04"], ifade="sinsi" if k in ("Z04", "N03", "R03", "R04") else "gulumse", bak=(-1, 0),
             eller={"sag": (60, 300), "sol": (-60, 300)})
    kisi(c, *MASA_POS["nermin"], "nermin", nb, t)
    rz = st0(t, "riza", ["R02", "R03", "R04"], ifade="kizgin" if k in ("R02", "R03", "R04") else "bos", bak=(-1, 0))
    if k == "R04":
        rz.update(eller={"sag": (120, 120), "sol": (-90, 330)})
        rz["on_ciz"] = lambda c: SB.cay(c, 128, 110)
    kisi(c, *MASA_POS["riza"], "riza", rz, t)
    kahvalti_masa(c)


def set_mutfak(c, t, cek, k):
    c.rectangle(-400, -400, 2400, 2800); c.set_source_rgba(*hx("#fdf3e1")); c.fill()
    for x in range(-400, 2000, 100):
        for y in range(700, 1400, 100):
            c.rectangle(x + 3, y + 3, 94, 94); c.set_source_rgba(*hx("#d8eef5")); c.fill()
    for x0 in range(60, 1500, 360):
        c.rectangle(x0, 220, 330, 400); dol(c, "#e8a35c", 6)
        elips(c, x0 + 300, 420, 9, 9); dol(c, "#ffffff", 3)
    c.rectangle(-400, 1380, 2400, 40); dol(c, "#8b5a35", 6)
    c.rectangle(-400, 1420, 2400, 1200); dol(c, "#e8a35c", 6)
    for x0 in range(-380, 2000, 300):
        c.rectangle(x0, 1460, 270, 400); c.set_source_rgba(*koyu("#e8a35c", 0.92)); c.fill_preserve(); kont(c, 4)
    # ocak + çaydanlık (iki katlı)
    c.rectangle(950, 1340, 420, 50); dol(c, "#3a3a40", 5)
    yuv(c, 1040, 1180, 220, 170, 40); dol(c, "#c8ccd4", 6)
    yuv(c, 1080, 1060, 140, 130, 34); dol(c, "#d9dde4", 6)
    c.move_to(1260, 1250); c.curve_to(1330, 1240, 1340, 1200, 1350, 1170); kont(c, 10)
    elips(c, 1150, 1052, 22, 12); dol(c, "#3a3a40", 4)
    for j in range(4):
        u = (t * 0.9 + j * 0.25) % 1
        elips(c, 1160 + 30 * math.sin(u * 6 + j), 1020 - u * 380, 30 + 40 * u, 26 + 36 * u); c.set_source_rgba(1, 1, 1, 0.6 * (1 - u)); c.fill()
    # Zeynep bedeni (ruh Nermin): koşturma / çöküş
    if cek == "cokus":
        dy = 40 * ease(ramp(t, C["F"][0], C["F"][0] + 0.5))
        st = st0(t, "zeynep", ["N04"], ifade="uzgun", bak=(0, 0.6), bas_dy=dy * 0.4,
                 eller={"sol": (-140, 280), "sag": (140, 280)})
        kisi(c, 600, 1110 + dy, 1.0, "zeynep", st, t)
        M.ter(c, 720, 930 + dy, 1.3, (t * 0.7) % 1); M.ter(c, 470, 920 + dy, 1.1, (t * 0.8 + 0.5) % 1)
        return 600
    x = 600 + (230 * math.sin(t * 7) if k == "M" else 0)
    st = st0(t, "zeynep", [], ifade="panik" if k == "M" else "saskin", bak=(-1, 0) if k == "E02" else (1, 0),
             eller={"sol": (-110, 160), "sag": (110, 160)}, el_sol="acik", el_sag="acik")
    st["on_ciz"] = lambda c: (yuv(c, -150, 150, 300, 26, 10), dol(c, "#c8ccd4", 5), SB.cay(c, -60, 110), SB.cay(c, 60, 110))
    kisi(c, x, 1110, 1.0, "zeynep", st, t)
    M.ter(c, x + 120, 930, 1.3, (t * 1.2) % 1)
    return x


def set_keyif(c, t):
    c.set_source_surface(SB._arka_plan_cache(), 0, 0); c.paint()
    st = st0(t, "nermin", [], ifade="gulumse_kapali", bak=(0, 0), eller={"sag": (120, 110), "sol": (-90, 330)})
    st["on_ciz"] = lambda c: SB.cay(c, 128, 100)
    kisi(c, 1570, 1165, 1.0, "nermin", st, t)
    SB.koltuk_on(c)
    for j in range(5):
        M.parilti(c, 1400 + j * 80, 900 + 60 * math.sin(t * 3 + j), 0.9, 0.5 + 0.5 * math.sin(t * 6 + j))


# ================================================================ kare
def aktif_cekim(t):
    i = max(j for j, (t0, _, _) in enumerate(CEK) if t >= t0)
    return CEK[i]


def kare(t):
    s = M.yuzey(); c = cairo.Context(s)
    t0, cek, k = aktif_cekim(t)
    if cek == "kart":
        son_kart(c, t, t0); return s
    dx, dy = 0.0, 0.0
    for kk, guc in (("Z01", 18), ("N01", 18), ("R02", 16), ("R03", 16), ("R04", 10), ("Z03", 14)):
        if kk in C:
            a, b = sars(t, C[kk][0], guc); dx += a; dy += b
    if "Z01" in C:     # ilk çığlıkta ayna "şıng" sarsıntısı
        a, b = sars(t, 0.0, 22, 0.5); dx += a; dy += b
    c.save(); c.translate(dx, dy)
    tag = None
    if cek == "ayna":
        z = 1.0 + 0.08 * ease(ramp(t, 0, C["Z01"][1]))
        c.translate(540, 960); c.scale(z, z); c.translate(-540, -960)
        set_ayna(c, t, k); tag = (540, 230, "zeynep", 1.0, 1.4, True)
    elif cek in ("yatak_z", "yatak_e"):
        if cek == "yatak_z":
            M.kamera(c, 430, 1010, punch(t, t0, 1.75))
        else:
            M.kamera(c, 640, 1020, punch(t, t0, 1.45))
        set_yatak(c, t, cek, k)
        if cek == "yatak_z":
            tag = (360, 760, "nermin", ramp(t, t0 + 0.2, t0 + 0.4), 1.0, False)
    elif cek in ("salon", "riza_salon"):
        if cek == "salon":
            M.kamera(c, 1420, 1030, punch(t, t0, 1.3))
        else:
            M.kamera(c, 1480, 1010, punch(t, t0, 1.55))
        x = set_salon(c, t, cek, k)
        if cek == "salon":
            tag = (x, 730, "zeynep", ramp(t, C["Z02"][0], C["Z02"][0] + 0.2), 1.0, False)
    elif cek == "vs":
        set_vs(c, t, k)
    elif cek in ("r_masa", "n_masa", "z_masa"):
        ad = {"r_masa": "riza", "n_masa": "nermin", "z_masa": "zeynep"}[cek]
        x, y, sc = MASA_POS[ad]
        M.kamera(c, max(330, x), y - 160 * sc + 175, punch(t, t0, 1.8 if ad != "zeynep" else 1.7))
        set_masa(c, t, cek, k)
        if ad == "nermin":
            tag = (x, y - 160 * sc - 200, "zeynep", ramp(t, t0 + 0.1, t0 + 0.3), 1.0, False)
        if ad == "zeynep":
            tag = (x, y - 160 - 200, "nermin", ramp(t, t0 + 0.1, t0 + 0.3), 1.0, False)
    elif cek in ("mutfak", "mutfak_y", "cokus"):
        if cek == "mutfak":
            M.kamera(c, 700, 1050, punch(t, t0, 1.05))
        else:
            M.kamera(c, 600, 1110 - 160 + 175, punch(t, t0, 1.75))
        x = set_mutfak(c, t, cek, k)
        if k == "N04":
            tag = (600, 760, "nermin", ramp(t, C["N04"][0] - 0.1, C["N04"][0] + 0.15), 1.0, False)
        if cek == "mutfak_y":
            M.isaret(c, x + 150, 770, 0.8 * ease(ramp(t, t0, t0 + 0.2)), "?")
    elif cek == "keyif":
        M.kamera(c, 1570, 1010, punch(t, t0, 1.6))
        set_keyif(c, t)
        tag = (1570, 760, "zeynep", ramp(t, t0 + 0.1, t0 + 0.3), 1.0, False)
    if tag and not tag[5]:
        etiket(c, tag[0], tag[1], tag[2], tag[3], tag[4])
    c.restore()
    if tag and tag[5]:
        etiket(c, tag[0], tag[1], tag[2], ramp(t, 0.15, 0.35), tag[4])
    if cek == "mutfak":
        hiz_cizgileri(c, 0.7)
    if t < 0.3:      # kanca: beden değişimi "büyü" flaşı
        f = 1 - t / 0.3
        c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, 0.85 * f); c.fill()
        hiz_cizgileri(c, f)
    # altyazı
    for kk in konusan(t):
        if kk == "N02":
            continue
        M.altyazi(c, parca(t, kk), 1420, "#ffffff")
        break
    if cek == "mutfak":
        M.altyazi(c, "10 dakika sonra...", 1420, "#ffe066", italik=True)
    if cek == "cokus" and k == "F":
        M.altyazi(c, "...", 1420)
    # kanca bandı
    a = 1 - ramp(t, 2.6, 2.9)
    if a > 0:
        sc = 0.8 + 0.2 * ease(t / 0.18)
        c.save(); c.translate(W / 2, 1650); c.scale(sc, sc)
        c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(66)
        for j, (s_, col) in enumerate((("GELİN İLE KAYNANA", "#ffffff"), ("BEDEN DEĞİŞTİRDİ!", "#ffe066"))):
            e = c.text_extents(s_); c.move_to(-e.x_advance / 2, j * 84); c.text_path(s_)
            c.set_source_rgba(0.1, 0.02, 0.08, a); c.set_line_width(14); c.set_line_join(1); c.stroke_preserve()
            c.set_source_rgba(*hx(col, a)); c.fill()
        c.restore()
    M.filigran(c, "@bedendegistik")
    return s


def son_kart(c, t, t0):
    u = t - t0
    c.rectangle(0, 0, W, H); c.set_source_rgba(*hx("#ff8fb8")); c.fill()
    c.move_to(620, 0); c.line_to(W, 0); c.line_to(W, H); c.line_to(460, H); c.close_path(); c.set_source_rgba(*hx("#8e5ad8")); c.fill()
    for j in range(24):
        a = j * math.pi / 12 + u * 0.3
        c.move_to(540, 900); c.line_to(540 + 1600 * math.cos(a), 900 + 1600 * math.sin(a))
        c.line_to(540 + 1600 * math.cos(a + 0.12), 900 + 1600 * math.sin(a + 0.12)); c.close_path(); c.set_source_rgba(1, 1, 1, 0.1); c.fill()
    c.save(); c.translate(540, 900); c.rotate(u * 2.5)
    for kk in (0, 1):
        c.save(); c.rotate(kk * math.pi)
        c.arc(0, 0, 150, math.radians(200), math.radians(330)); c.set_source_rgb(0.12, 0.06, 0.15); c.set_line_width(56); c.set_line_cap(1); c.stroke_preserve()
        c.set_source_rgba(*hx("#ffe066")); c.set_line_width(34); c.stroke(); c.restore()
    c.restore()
    sc = 0.6 + 0.4 * ease(u / 0.3)
    c.save(); c.translate(540, 480); c.scale(sc, sc)
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(92)
    for s_, col, y in (("BÖLÜM 2", "#ffffff", -110), ("GELİN, KAYNANANIN", "#ffe066", 0), ("SIRRINI BULDU!", "#ffe066", 105)):
        c.save(); e = c.text_extents(s_); k_ = min(1, 960 / e.x_advance); c.scale(k_, k_)
        c.move_to(-e.x_advance / 2, y / k_); c.text_path(s_)
        c.set_source_rgb(0.12, 0.04, 0.12); c.set_line_width(14); c.set_line_join(1); c.stroke_preserve()
        c.set_source_rgba(*hx(col)); c.fill(); c.restore()
    c.restore()
    M.altyazi(c, "Takip et, kaçırma!", 1320, "#ffffff", a=ramp(u, 0.4, 0.7), boyut=50)
    M.filigran(c, "@bedendegistik")


# ================================================================ ses efektleri (sitcom)
rng = np.random.default_rng(11)


def kahkaha(d=1.8, n=26, g=1.0):
    """Sitcom seyirci kahkahası: çok sesli 'ha-ha' heceleri + formant süzgeci."""
    N = int(d * S.SR); out = np.zeros(N)
    for _ in range(n):
        t0 = rng.uniform(0, 0.35); f0 = rng.uniform(150, 330); rate = rng.uniform(5.0, 7.5)
        hece = int(rng.integers(4, 9)); amp = rng.uniform(0.4, 1.0)
        for j in range(hece):
            s0 = t0 + j / rate
            n = int(0.11 * S.SR); i = int(s0 * S.SR)
            if i + n >= N:
                break
            tt = np.arange(n) / S.SR
            f = f0 * (1 + 0.04 * rng.standard_normal()) * (1 - 0.15 * tt / 0.11)
            ph = 2 * np.pi * np.cumsum(f) / S.SR
            v = (np.mod(ph, 2 * np.pi) / np.pi - 1) * 0.6 + rng.standard_normal(n) * 0.35
            e = np.minimum(tt / 0.012, 1) * np.exp(-tt / 0.06)
            out[i:i + n] += v * e * amp * (0.85 ** j)
    out = S.bp(out, 450, 1300) * 1.0 + S.bp(out, 1700, 3200) * 0.45 + S.bp(out, 250, 500) * 0.3
    tt = np.arange(N) / S.SR
    out *= np.minimum(tt / 0.08, 1) * np.clip((d - tt) / (d * 0.55), 0, 1)
    ek = np.zeros(N); dl = int(0.045 * S.SR); ek[dl:] = out[:-dl] * 0.35
    out = out + ek
    return out / (np.abs(out).max() + 1e-9) * 0.5 * g


def gong(d=2.2):
    n = int(d * S.SR); t = np.arange(n) / S.SR
    s = sum(a * np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 3 * t)) * np.exp(-t / dd)
            for f, a, dd in ((98, 1, 1.4), (139, 0.7, 1.0), (211, 0.5, 0.8), (293, 0.35, 0.6), (417, 0.25, 0.4)))
    s += S.bp(rng.standard_normal(n), 300, 3000) * np.exp(-t / 0.05) * 0.6
    return s * 0.35


def caydanlik(d=1.1):
    n = int(d * S.SR); t = np.arange(n) / S.SR
    f = 1900 + 700 * np.minimum(t / 0.6, 1) + 40 * np.sin(2 * np.pi * 6 * t)
    s = np.sin(2 * np.pi * np.cumsum(f) / S.SR) * 0.25 + S.bp(rng.standard_normal(n), 1800, 3200) * 0.15
    return s * np.minimum(t / 0.15, 1) * np.clip((d - t) / 0.1, 0, 1)


def kasik():
    out = np.zeros(int(0.6 * S.SR))
    for j, f in enumerate((3520, 4186, 3729)):
        s = S.ding(f, 0.25) * 0.5; i = int(j * 0.12 * S.SR); out[i:i + len(s)] += s[:len(out) - i]
    return out


def ayak(d=0.4, hiz=0.09):
    out = np.zeros(int(d * S.SR))
    for j in range(int(d / hiz)):
        k = S.kick(0.08) * 0.4; k[:1323] += S.tik(0.03) * 0.3; i = int(j * hiz * S.SR); out[i:i + len(k)] += k[:len(out) - i]
    return out


def uzgun_trombon():
    """Klasik 'wah wah wah waaah'."""
    out = []
    for f, d in ((233, 0.32), (220, 0.32), (208, 0.32), (196, 1.1)):
        n = int(d * S.SR); t = np.arange(n) / S.SR
        ff = f * (1 + (0.02 * np.sin(2 * np.pi * 6 * t) if d > 1 else 0))
        ph = 2 * np.pi * np.cumsum(ff) / S.SR
        s = sum(np.sin(h * ph) / h for h in range(1, 7))
        wah = 0.5 + 0.5 * np.sin(np.pi * np.minimum(t / (d * 0.7), 1))
        s = S.lp(s * wah, 1400) * np.minimum(t / 0.03, 1) * np.clip((d - t) / 0.08, 0, 1)
        out.append(s * 0.35)
    return np.concatenate(out)


def riff(kok=110.0):
    """Sitcom sahne geçişi: hızlı slap-bas koşusu + klap."""
    beat = 0.09; out = np.zeros(int(0.9 * S.SR))
    for j, o in enumerate((1, 1.5, 2, 2.25, 2.5, 3)):
        s = S._pizz_hizli(kok * o, 0.3, 0.8) * 0.9; i = int(j * beat * S.SR); out[i:i + len(s)] += s[:len(out) - i]
    cl = S.hp(rng.standard_normal(int(0.08 * S.SR)), 1200) * S.env(int(0.08 * S.SR), 0.001, 0.015) * 0.6
    i = int(6 * beat * S.SR); out[i:i + len(cl)] += cl
    return out


def miks(yol):
    m = S.Miks(TOPLAM)
    # kanca: ayna şıngı + boom, sessizlik yok
    m.put(m.sfx, S.ding(2637, 1.0) * 0.8 + 0 * 0, 0.0, 0.5)
    m.put(m.sfx, S.parilti_ses(0.6), 0.0, 0.3)
    m.put(m.sfx, S.kick(0.4), 0.0, 0.7)
    n = int(0.45 * S.SR); tt = np.arange(n) / S.SR       # "vııın-zap" büyü sesi
    zap = np.sin(2 * np.pi * np.cumsum(300 + 2600 * (tt / 0.45) ** 2) / S.SR) * np.exp(-tt / 0.25) * 0.4
    m.put(m.sfx, zap + S.hp(rng.standard_normal(n), 4000) * np.exp(-tt / 0.08) * 0.3, 0.0, 0.6)
    m.put(m.sfx, S.whoosh(0.25), C["N01"][0] - 0.15, 0.3)
    m.put(m.sfx, S.kick(0.35), C["N01"][0], 0.55)
    # müzik: sitcom altlığı E01'den R02'ye
    S.komik_muzik(m, C["E01"][0] - 0.1, C["R02"][0] - 0.05, 120, 0.14)
    for kk in ("Z02", "VS", "R02", "M"):
        m.put(m.sfx, riff(), C[kk][0] - 0.45, 0.45, 0.1)
    m.put(m.sfx, ayak(0.45), C["Z02"][0] - 0.45, 0.6, -0.2)
    m.put(m.sfx, S.boing(0.35, 400, 700), C["R01"][0] + C["R01"][1] - 0.05, 0.25)
    m.put(m.sfx, kahkaha(1.9, g=1.0), C["R01"][0] + C["R01"][1] + 0.05, 0.55)
    m.put(m.sfx, gong(), C["Z03"][0] - 0.05, 0.6)
    m.put(m.sfx, S.whoosh(0.3), C["Z03"][0] - 0.25, 0.35)
    m.put(m.sfx, kahkaha(1.5, 20), C["VS"][0] + C["VS"][1] + 0.1, 0.45)
    m.put(m.sfx, S.kick(0.3), C["R02"][0], 0.5)
    m.put(m.sfx, S.kayit_cizik(0.45), C["R02"][0] + C["R02"][1] + 0.02, 0.55)
    S.komik_muzik(m, C["Z04"][0] - 0.2, C["R03"][0] - 0.1, 96, 0.11, 110.0)
    m.put(m.sfx, kahkaha(2.0, 30), C["Z04"][0] + C["Z04"][1] + 0.02, 0.6)
    m.put(m.sfx, S.boing(0.4, 160, 90), C["N03"][0] + C["N03"][1] - 0.1, 0.3)
    m.put(m.sfx, S.kick(0.3), C["R03"][0], 0.5)
    # montaj: hızlı müzik, çaydanlık, kaşık, ayak sesi
    S.komik_muzik(m, C["M"][0] - 0.1, C["R04"][0] + C["R04"][1], 150, 0.16)
    m.put(m.sfx, caydanlik(1.1), C["M"][0], 0.35, 0.3)
    m.put(m.sfx, ayak(0.9, 0.08), C["M"][0], 0.5, -0.3)
    m.put(m.sfx, kasik(), C["M"][0] + 0.3, 0.3, 0.2)
    m.put(m.sfx, S.whoosh(0.22), C["E02"][0] - 0.1, 0.25)
    m.put(m.sfx, S.kick(0.3), C["R04"][0], 0.4)
    m.put(m.sfx, kahkaha(1.6, 24), C["R04"][0] + C["R04"][1] + 0.02, 0.5)
    m.put(m.sfx, uzgun_trombon(), C["F"][0] + 0.05, 0.5)
    m.put(m.sfx, S.parilti_ses(0.8), C["keyif"][0], 0.35)
    m.put(m.sfx, kahkaha(2.2, 34), C["keyif"][0] + 0.25, 0.65)
    S.komik_muzik(m, C["keyif"][0], TOPLAM - 0.1, 124, 0.13)
    m.put(m.sfx, riff(146.8), KART - 0.3, 0.5)
    m.put(m.sfx, S.parilti_ses(0.8), KART + 0.05, 0.3)
    for kk in SESLER:
        m.ses(vox(kk), C[kk][0], 1.0)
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
        miks(os.path.join(HERE, "render", "audio.wav"))
        for t0, cek, k in CEK:
            print(f"{t0:6.2f} {cek:12s} {k}")
        print(f"kart {KART:.2f} toplam {TOPLAM:.2f}")
    elif cmd == "still":
        os.makedirs(os.path.join(HERE, "kontrol"), exist_ok=True)
        for t in sys.argv[2:]:
            kare(float(t)).write_to_png(os.path.join(HERE, "kontrol", f"k_{float(t):05.2f}.png"))
    elif cmd == "render":
        M.render(kare, TOPLAM, os.path.join(HERE, "render", "BEDEN_DEGISTIK_B1.mp4"), os.path.join(HERE, "render", "audio.wav"))
        print("hazır")
